# alunduil-homeassistant

Home Assistant automation blueprints under `blueprints/`, plus a workspace
for reading the live Home Assistant configuration.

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
Code denies them. The rest of `.storage/`, including registries, automation
traces, and restored state, is readable.

## Reading the running system

Each question has one source:

- Entity states: the `home-assistant` MCP server's `GetLiveContext` tool.
  It sees only the entities exposed to Assist.
- Configuration, registries, and automation traces: `config/`. Traces are in
  `config/.storage/trace.saved_traces`.
- Logs: `gcx`, which queries Grafana Cloud.

The MCP server's Read-only option removes every tool that changes Home
Assistant. `.claude/settings.json` denies those tools again by name pattern,
in case the option is switched off.

## Keeping the house private

The repository is public. Commit nothing from the mounted directories and
nothing that describes the house's devices, automations, or occupancy.
Record those details in memory instead.

## Changing the configuration

The mount is read-only, and the operator applies every change by hand
through the File editor app. For each change:

1. Name the file, quote the YAML to replace with enough context to find it,
   and give the replacement.
2. Name the reload that applies it, from Developer tools > YAML, or say that
   it needs a restart.
3. Give the check that confirms it, such as an entity state or an automation
   trace.

## Switching a device off

Before asking the operator to switch off or power-cycle a device, read its
labels in `config/.storage/core.device_registry` and `core.entity_registry`.
Leave a device labelled `critical_power` on; the label's description in
`core.label_registry` says what switching it off strands. Once such a device
is off, only someone standing at it can turn it back on. For a device without
that label, ask what it powers.

## Recording follow-ups

- File code changes and verifications, such as firmware checks and error
  follow-ups, as issues in this repository. Issues are public too, so
  describe devices by category.
- When a verification can't start before a date, add a
  `Blocked until: YYYY-MM-DD` line to its body.
- Put personal tasks and tasks for a Todoist project in Todoist.
