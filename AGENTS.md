# alunduil-homeassistant

Home Assistant automation blueprints under `blueprints/`, plus a workspace
for reading the live Home Assistant configuration.

## Blueprints

`blueprints/<domain>/<file>.yaml` holds blueprints shared for anyone to
import. The live configuration imports each one from its URL on `main`.
Home Assistant saves a blueprint imported from GitHub as
`<account>/<file>.yaml`, whatever folder it sits in, so keep a file's
name when changing it. After a change merges, apply it to the live
configuration with Re-import on the blueprint's menu.

## Live configuration

Three links point at read-only mounts of Home Assistant's directories:

- `config/`: `/config`, the YAML configuration and `.storage/`.
- `backup/`: `/backup`, the backup archives. List them to confirm backups
  ran. Claude Code denies reading them, because each archive contains
  `secrets.yaml` and `.storage/`.
- `addon_configs/`: `/addon_configs`, one folder per app.

When a mount is down, its directory is empty.
`systemctl --user status homeassistant.target` shows why. For a single
directory, check `homeassistant-mount@<dir>.service`.

Leave `secrets.yaml` and the credential files in `.storage/` unread; Claude
Code denies them. The rest of `.storage/` is readable, including registries,
restored state, and automation traces in `trace.saved_traces`.

## Finding credentials in transcripts

`scripts/find-leaked-credentials.py` reports which Home Assistant
credentials appear in Claude transcripts, by the name of each credential and
the path of the file it appears in. Ask the operator to run
`! scripts/find-leaked-credentials.py`, because the script reads files that
`permissions.deny` blocks. The script reads `secrets.yaml`,
`.storage/core.config_entries`, and the Zigbee2MQTT configuration, and
misses the other credential files in `.storage/`. Add
`--value-file NAME=PATH` for each credential kept elsewhere in a file of its
own. The script finds only current values, so ask the operator to run it
before removing or rotating a credential.

## Choose where to read state, traces, and logs

- Entity states: the `home-assistant` MCP server's `GetLiveContext` tool.
  It sees only the entities exposed to Assist.
- Entity state history: the recorder database `config/home-assistant_v2.db`.
  Open it with Python's `sqlite3` module and the `mode=ro&immutable=1` URI
  parameters, because the mount is read-only. That connection misses writes
  still in the write-ahead log, so the newest state changes may be absent.
- Configuration, registries, and traces: `config/`.
- Logs: `gcx`, which queries Grafana Cloud.

The MCP server's Read-only option hides every tool that changes Home
Assistant.

## Keeping the house private

The repository is public. Commit nothing from the mounted directories and
nothing that describes the house's devices, automations, or occupancy.
Record those details in memory instead.

## Changing the configuration

Give each change as steps in the Home Assistant UI for the operator to apply
by hand, because `config/` is read-only. Where the UI has a YAML editor, as
automations and scripts do, give YAML to paste there. Use the File editor app
only for configuration the UI can't change. For each change:

1. Name the UI page by its menu path, such as Settings > Automations &
   scenes. For a File editor change, name the file.
2. Give the steps. For YAML, quote the YAML to replace with enough context to
   find it, and give the replacement.
3. Say whether saving applies the change. If it doesn't, name the reload from
   Developer tools > YAML, or say that the change needs a restart.
4. Give the check that confirms it, such as an entity state or an automation
   trace.

## Switching a device off

Before asking the operator to switch off or power-cycle a device, read its
labels in `config/.storage/core.device_registry` and `core.entity_registry`.
Leave a device labelled `critical_power` on; the label's description in
`core.label_registry` says what switching it off strands. Once such a device
is off, only someone standing at it can turn it back on. For a device without
that label, ask what it powers.

## Diagnosing an unavailable device

Before reporting an unavailable device as faulty, find the socket that powers
it. The Energy dashboard can record that socket as an upstream device. In
`config/.storage/energy`, find the entry for the device's energy sensor, then
follow its upstream entries until one belongs to a socket. Map each entry's
sensor to its device through `config/.storage/core.entity_registry`. When the
device has no energy sensor, or its upstream entries reach no socket, ask the
operator which socket powers it. If Home Assistant controls that socket, read
its state history to see whether the socket was off while the device was
unavailable; otherwise ask the operator. A device on a switched socket goes
unavailable whenever that socket is off.

## Recording follow-ups

- File code changes and verifications, such as firmware checks and error
  follow-ups, as issues in this repository. Issues are public too, so
  describe devices by category.
- When a verification can't start before a date, add a
  `Blocked until: YYYY-MM-DD` line to its body.
- Put personal tasks and tasks for a Todoist project in Todoist.
