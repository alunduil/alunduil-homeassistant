#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Report which Home Assistant credentials appear in Claude transcripts.

Prints each match as the credential's name and the transcript's path. It
never prints a credential value: errors report their type only, because a
traceback can quote the data it failed on.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

CREDENTIAL_KEY = re.compile(r"(?i)token|password|passwd|secret|api_?key|credential")
MIN_LENGTH = 8


def leaves(node, path=()):
    """Yield (path, value) for each string whose own key names a credential."""
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, str) and CREDENTIAL_KEY.search(str(key)):
                yield ".".join((*path, str(key))), value
            else:
                yield from leaves(value, (*path, str(key)))
    elif isinstance(node, list):
        for value in node:
            yield from leaves(value, (*path, "[]"))


def is_secret_like(value):
    return (
        len(value) >= MIN_LENGTH
        and not value.startswith("!")
        and not re.search(r"\s", value)
    )


def secrets_yaml(config):
    data = yaml.safe_load((config / "secrets.yaml").read_text()) or {}
    for key, value in data.items():
        if value is not None:
            yield f"secrets.yaml:{key}", str(value)


def config_entries(config):
    path = config / ".storage" / "core.config_entries"
    for entry in json.loads(path.read_text())["data"]["entries"]:
        section = {"data": entry.get("data"), "options": entry.get("options")}
        for where, value in leaves(section):
            yield f"core.config_entries:{entry.get('domain')}.{where}", value


def zigbee2mqtt(config):
    data = yaml.safe_load((config / "zigbee2mqtt" / "configuration.yaml").read_text())
    for where, value in leaves(data):
        yield f"zigbee2mqtt:{where}", value


def network_key_patterns(config):
    """Match the Zigbee network key as a YAML list of integers or as hex."""
    data = yaml.safe_load((config / "zigbee2mqtt" / "configuration.yaml").read_text())
    key = (data.get("advanced") or {}).get("network_key")
    if not isinstance(key, list) or not all(isinstance(b, int) for b in key):
        return []
    # Between integers: commas, spaces, list dashes, and the "\n" escapes a
    # block list carries inside a JSON transcript line.
    decimal = rb"[\s,\-\[\]\\n]{1,24}".join(str(b).encode() for b in key)
    hexa = rb"[\s,:\-]{0,3}".join(rb"(?:0x)?%02x" % b for b in key)
    return [
        (
            "zigbee2mqtt:advanced.network_key",
            re.compile(rb"(?<!\d)" + decimal + rb"(?!\d)"),
        ),
        (
            "zigbee2mqtt:advanced.network_key",
            re.compile(rb"(?i)(?<![0-9a-f])" + hexa + rb"(?![0-9a-f])"),
        ),
    ]


def value_files(pairs):
    for pair in pairs:
        name, _, path = pair.partition("=")
        yield name, Path(path).expanduser().read_text().strip()


def needles(name, value):
    """A value as it appears raw and as JSON escapes it inside a transcript."""
    forms = {value.encode(), json.dumps(value)[1:-1].encode()}
    return [(name, form) for form in forms]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("~/.local/state/homeassistant/config").expanduser(),
        help="Home Assistant configuration directory",
    )
    parser.add_argument(
        "--value-file",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="also search for the value stored in PATH, reported as NAME",
    )
    parser.add_argument(
        "transcripts",
        nargs="*",
        type=Path,
        default=[Path("~/.claude/projects").expanduser()],
        help="files or directories to search",
    )
    args = parser.parse_args()

    literals, skipped = [], set()
    sources = [secrets_yaml, config_entries, zigbee2mqtt]
    for source in sources:
        for name, value in source(args.config):
            if is_secret_like(value):
                literals += needles(name, value)
            else:
                skipped.add(name)
    for name, value in value_files(args.value_file):
        literals += needles(name, value)
    patterns = network_key_patterns(args.config)

    files = []
    for root in args.transcripts:
        # Every file, because a large tool result is saved beside the
        # transcript rather than inside it.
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
        f"{len(names)} credentials; skipped {len(skipped)} values too short "
        f"or not secret-like",
        file=sys.stderr,
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # noqa: BLE001
        print(f"failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
