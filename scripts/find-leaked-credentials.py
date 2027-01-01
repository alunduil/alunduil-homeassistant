#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml==6.0.5"]
# ///
"""Report which Home Assistant credentials appear in Claude transcripts.

Prints each match as the credential's name and the path of the file it
appears in. The script never prints a credential value. On an error, it
prints the error's type, plus the file's path when reading a file fails.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

CREDENTIAL_KEY = re.compile(
    r"(?i)token|passw|secret|api_?key|credential|passkey|bindkey"
    r"|(^|_)(private|encryption|local|access|noise)_(key|psk)$|(^|_)(psk|pin)$"
)
MIN_LENGTH = 8


def scalars(value):
    """Return the strings a credential value holds, with each integer as its
    decimal digits."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, int) and not isinstance(value, bool):
        return [str(value)]
    if isinstance(value, list):
        return [s for item in value for s in scalars(item)]
    return []


def credential_leaves(node, path=()):
    """Yield (key path, value) for each scalar whose own key names a
    credential, including each scalar in a list under such a key. The search
    goes into every nested mapping, including one under a credential key whose
    value holds no scalar, and yields a scalar only when its own key names a
    credential."""
    if isinstance(node, dict):
        for key, value in node.items():
            where = (*path, str(key))
            found = scalars(value) if CREDENTIAL_KEY.search(str(key)) else []
            for scalar in found:
                yield ".".join(where), scalar
            if not found:
                yield from credential_leaves(value, where)
    elif isinstance(node, list):
        for value in node:
            yield from credential_leaves(value, (*path, "[]"))


def is_searchable(value):
    return len(value) >= MIN_LENGTH and not value.startswith("!secret")


def load_yaml(path):
    # BaseLoader keeps every scalar as the text the file holds, so 00012345
    # stays that string rather than becoming the octal int 5349.
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader) or {}


def secrets_yaml(config):
    for key, value in load_yaml(config / "secrets.yaml").items():
        for scalar in scalars(value):
            yield f"secrets.yaml:{key}", scalar


def config_entries(config):
    path = config / ".storage" / "core.config_entries"
    for entry in json.loads(path.read_text())["data"]["entries"]:
        section = {"data": entry.get("data"), "options": entry.get("options")}
        for where, value in credential_leaves(section):
            yield f"core.config_entries:{entry.get('domain')}.{where}", value


def zigbee2mqtt(config):
    data = load_yaml(config / "zigbee2mqtt" / "configuration.yaml")
    for where, value in credential_leaves(data):
        yield f"zigbee2mqtt:{where}", value


def network_key_patterns(config):
    """Return (name, pattern) pairs that match the Zigbee network key written
    as decimal integers or as hex bytes. The Zigbee2MQTT configuration
    normally stores the key as a list of integers. When the key is not a list
    of integers, print that it was not searched and return an empty list."""
    data = load_yaml(config / "zigbee2mqtt" / "configuration.yaml")
    key = (data.get("advanced") or {}).get("network_key")
    try:
        if not isinstance(key, list) or not key:
            raise TypeError
        key = [int(b) for b in key]
    except (TypeError, ValueError):
        print(
            "Zigbee network key not searched: not a list of integers",
            file=sys.stderr,
        )
        return []
    # The decimal pattern allows up to 24 non-digits between adjacent
    # integers of the network key, such as list punctuation and the "\n"
    # escapes of a JSON transcript line. After those non-digits, the gap may
    # also hold a line number in the form cat -n prints ("12" and a tab, raw
    # or escaped) or grep -n prints ("12:"), then up to 24 more non-digits.
    decimal = rb"\D{1,24}(?:\d{1,6}(?:\\t|\t|:)\D{0,24})?".join(
        str(b).encode() for b in key
    )
    hexadecimal = rb"(?:[\s,:\-]|\\[nrt]){0,8}".join(rb"(?:0x)?%02x" % b for b in key)
    return [
        (
            "zigbee2mqtt:advanced.network_key",
            re.compile(rb"(?<!\d)" + decimal + rb"(?!\d)"),
        ),
        (
            "zigbee2mqtt:advanced.network_key",
            re.compile(rb"(?i)(?<![0-9a-f])" + hexadecimal + rb"(?![0-9a-f])"),
        ),
    ]


def value_files(pairs):
    for pair in pairs:
        name, _, path = pair.partition("=")
        yield name, Path(path).expanduser().read_text().strip()


def needles(name, value):
    """Return (credential name, form) pairs, one for each distinct form of a
    value to search for: the raw value; the value with each single quote (')
    doubled, as a YAML single-quoted string writes it; and the raw value
    escaped once and twice as JSON.

    A JSON file such as core.config_entries holds each value escaped once as
    JSON. When Claude reads the file, the transcript stores the file's text
    as a JSON string, which escapes each value a second time.
    """
    once = json.dumps(value)[1:-1]
    twice = json.dumps(once)[1:-1]
    forms = {value, value.replace("'", "''"), once, twice}
    return [(name, form.encode()) for form in forms]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("~/.local/state/homeassistant/config").expanduser(),
        help="Home Assistant configuration directory (default: %(default)s)",
    )
    parser.add_argument(
        "--value-file",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help=(
            "also search for the contents of PATH, stripped of surrounding"
            " whitespace,"
            " reported as NAME; repeatable"
        ),
    )
    parser.add_argument(
        "transcripts",
        nargs="*",
        type=Path,
        default=[Path("~/.claude/projects").expanduser()],
        help="files or directories to search (default: ~/.claude/projects)",
    )
    args = parser.parse_args()

    literals, skipped = [], set()
    sources = [secrets_yaml, config_entries, zigbee2mqtt]
    for source in sources:
        for name, value in source(args.config):
            if is_searchable(value):
                literals += needles(name, value)
            else:
                skipped.add(name)
    for name, value in value_files(args.value_file):
        if is_searchable(value):
            literals += needles(name, value)
        else:
            skipped.add(name)
    patterns = network_key_patterns(args.config)

    files = []
    for root in args.transcripts:
        # Search every file, not only transcripts, because Claude Code saves
        # a large tool result in a file under a folder beside the transcript.
        files += (
            [root]
            if root.is_file()
            else sorted(p for p in root.rglob("*") if p.is_file())
        )

    found = set()
    for path in files:
        text = path.read_bytes()
        for name, needle in literals:
            if needle in text:
                found.add((name, str(path)))
        for name, pattern in patterns:
            if pattern.search(text):
                found.add((name, str(path)))

    for name, path in sorted(found):
        print(f"{name}\t{path}")
    names = {name for name, _ in literals} | {name for name, _ in patterns}
    print(
        f"{len(found)} matches; searched {len(files)} files for "
        f"{len(names)} credentials; also skipped {len(skipped)} credentials "
        f"with a value shorter than {MIN_LENGTH} characters or set to !secret",
        file=sys.stderr,
    )
    for name in sorted(skipped):
        print(f"skipped\t{name}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        print(f"failed: {type(error).__name__}: {error.filename}", file=sys.stderr)
        sys.exit(1)
    # Any other error's message can quote the value it failed on.
    except Exception as error:  # noqa: BLE001
        print(f"failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
