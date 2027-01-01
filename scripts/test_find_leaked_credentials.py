"""Run find-leaked-credentials.py against made-up credentials and transcripts."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("find-leaked-credentials.py")
NETWORK_KEY = [17, 34, 51, 68, 85, 102, 119, 136, 153, 170, 187, 204, 221, 238, 255, 1]
TODOIST_TOKEN = "TESTtodoist0123456789"
ACCESS_TOKEN = "TESTaccess9876543210"
QUOTED_PASSWORD = 'TEST"pass\\word'
MQTT_PASSWORD = "TESTmqttpassword"


def transcript_line(text):
    return json.dumps({"message": {"content": text}}) + "\n"


@pytest.fixture
def config(tmp_path):
    root = tmp_path / "config"
    (root / ".storage").mkdir(parents=True)
    (root / "zigbee2mqtt").mkdir()
    (root / "secrets.yaml").write_text(
        f"todoist_api_token: {TODOIST_TOKEN}\n"
        "short: abc\n"
        "pin_code: 00012345\n"
        "quoted: 'TESTit''s12345'\n"
    )
    entries = [
        {"domain": "todoist", "data": {"token": TODOIST_TOKEN}},
        {
            "domain": "oauth",
            "data": {
                "auth_implementation": "oauth_implementation",
                "token": {"access_token": ACCESS_TOKEN, "token_type": "Bearer"},
            },
        },
        {"domain": "quoted", "options": {"password": QUOTED_PASSWORD}},
        {"domain": "esphome", "data": {"noise_psk": "TESTnoisepsk00000000"}},
    ]
    (root / ".storage" / "core.config_entries").write_text(
        json.dumps({"data": {"entries": entries}}, indent=2)
    )
    (root / "zigbee2mqtt" / "configuration.yaml").write_text(
        f"mqtt:\n  password: {MQTT_PASSWORD}\nadvanced:\n  network_key:\n"
        + "".join(f"    - {b}\n" for b in NETWORK_KEY)
    )
    return root


def run(config, transcripts, *extra):
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--config",
            str(config),
            *extra,
            str(transcripts),
        ],
        capture_output=True,
        check=False,
        text=True,
    )


def matches(result, root):
    rows = [line.split("\t") for line in result.stdout.splitlines()]
    return {(name, str(Path(path).relative_to(root))) for name, path in rows}


NETWORK_KEY_FORMS = {
    "block": "advanced:\n  network_key:\n"
    + "".join(f"    - {b}\n" for b in NETWORK_KEY),
    "flow": f"network_key: {NETWORK_KEY}",
    "cat-n": "".join(f"    {20 + i}\t    - {b}\n" for i, b in enumerate(NETWORK_KEY)),
    "grep-n": "".join(f"{20 + i}:    - {b}\n" for i, b in enumerate(NETWORK_KEY)),
    "crlf": "".join(f"    - {b}\r\n" for b in NETWORK_KEY),
    "hex": "".join(f"{b:02x}" for b in NETWORK_KEY),
    "hex-0x": ", ".join(f"0x{b:02X}" for b in NETWORK_KEY),
    "hex-lines": ", ".join(f"0x{b:02x}" for b in NETWORK_KEY[:8])
    + "\n"
    + ", ".join(f"0x{b:02x}" for b in NETWORK_KEY[8:]),
}


@pytest.mark.parametrize("form", NETWORK_KEY_FORMS)
def test_network_key_forms(config, tmp_path, form):
    transcripts = tmp_path / "t"
    transcripts.mkdir()
    (transcripts / "a.jsonl").write_text(transcript_line(NETWORK_KEY_FORMS[form]))
    result = run(config, transcripts)
    assert matches(result, transcripts) == {
        ("zigbee2mqtt:advanced.network_key", "a.jsonl")
    }


def test_network_key_in_unescaped_tool_result(config, tmp_path):
    transcripts = tmp_path / "t"
    transcripts.mkdir()
    (transcripts / "out.txt").write_text(NETWORK_KEY_FORMS["cat-n"])
    result = run(config, transcripts)
    assert matches(result, transcripts) == {
        ("zigbee2mqtt:advanced.network_key", "out.txt")
    }


def test_values_in_each_form_and_location(config, tmp_path):
    transcripts = tmp_path / "t"
    (transcripts / "sub" / "tool-results").mkdir(parents=True)
    (transcripts / "quoted.jsonl").write_text(
        transcript_line(f"was {QUOTED_PASSWORD} ok")
    )
    entries = (config / ".storage" / "core.config_entries").read_text()
    (transcripts / "doubled.jsonl").write_text(transcript_line(entries))
    secrets = (config / "secrets.yaml").read_text()
    (transcripts / "yaml.jsonl").write_text(transcript_line(secrets))
    (transcripts / "sub" / "agent.jsonl").write_text(transcript_line(ACCESS_TOKEN))
    (transcripts / "sub" / "tool-results" / "out.txt").write_text(MQTT_PASSWORD)
    found = matches(run(config, transcripts), transcripts)
    assert {
        ("core.config_entries:quoted.options.password", "quoted.jsonl"),
        ("core.config_entries:quoted.options.password", "doubled.jsonl"),
        ("core.config_entries:esphome.data.noise_psk", "doubled.jsonl"),
        ("secrets.yaml:pin_code", "yaml.jsonl"),
        ("secrets.yaml:quoted", "yaml.jsonl"),
        ("core.config_entries:oauth.data.token.access_token", "sub/agent.jsonl"),
        ("zigbee2mqtt:mqtt.password", "sub/tool-results/out.txt"),
    } <= found


def test_no_match_without_a_full_credential_value(config, tmp_path):
    transcripts = tmp_path / "t"
    transcripts.mkdir()
    (transcripts / "clean.jsonl").write_text(
        transcript_line("abc Bearer oauth_implementation 5349 17 34 51")
    )
    result = run(config, transcripts)
    assert result.returncode == 0
    assert result.stdout == ""


def test_output_holds_no_credential_value(config, tmp_path):
    transcripts = tmp_path / "t"
    transcripts.mkdir()
    everything = [
        TODOIST_TOKEN,
        ACCESS_TOKEN,
        QUOTED_PASSWORD,
        MQTT_PASSWORD,
        NETWORK_KEY_FORMS["flow"],
    ]
    (transcripts / "all.jsonl").write_text(transcript_line(" ".join(everything)))
    result = run(config, transcripts)
    assert result.stdout
    assert "TEST" not in result.stdout + result.stderr
    assert str(NETWORK_KEY[:4])[1:-1] not in result.stdout + result.stderr


def test_empty_value_file_is_skipped(config, tmp_path):
    transcripts = tmp_path / "t"
    transcripts.mkdir()
    (transcripts / "a.jsonl").write_text(transcript_line("anything"))
    empty = tmp_path / "empty.txt"
    empty.write_text("\n")
    result = run(config, transcripts, "--value-file", f"empty={empty}")
    assert result.stdout == ""
    assert "skipped\tempty\n" in result.stderr


@pytest.mark.parametrize("value", ["[]", "'12345678'"])
def test_network_key_not_a_list_of_integers_is_not_searched(config, tmp_path, value):
    (config / "zigbee2mqtt" / "configuration.yaml").write_text(
        f"advanced:\n  network_key: {value}\n"
    )
    transcripts = tmp_path / "t"
    transcripts.mkdir()
    (transcripts / "a.jsonl").write_text(transcript_line("[1, 2, 3, 4, 5]"))
    result = run(config, transcripts)
    assert result.stdout == ""
    assert "Zigbee network key not searched" in result.stderr


def test_missing_file_names_the_file(config, tmp_path):
    (config / "secrets.yaml").unlink()
    result = run(config, tmp_path)
    assert result.returncode == 1
    assert result.stderr.strip() == (
        f"failed: FileNotFoundError: {config / 'secrets.yaml'}"
    )
