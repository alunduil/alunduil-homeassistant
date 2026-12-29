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

## Public repository

The repository is public. Commit nothing from the mounted directories and
nothing that describes the house's devices, automations, or occupancy;
record that in memory.

## Changing the configuration

The mount is read-only, and the operator applies every change by hand
through the File editor app. For each change:

1. Name the file, quote the YAML to replace with enough context to find it,
   and give the replacement.
2. Name the reload that applies it, from Developer tools > YAML, or say that
   it needs a restart.
3. Give the check that confirms it, such as an entity state or an automation
   trace.

## Switching devices

Before asking the operator to switch, power-cycle, or test a device, ask
what it powers. Some sockets power equipment Home Assistant depends on, and
once they're off, nothing remote turns them back on.

## Recording follow-ups

- File code changes and verifications, such as firmware checks and error
  follow-ups, as issues in this repository. Issues are public too, so
  describe devices by category.
- Give a verification that waits for a date a `Blocked until: YYYY-MM-DD`
  line in its body.
- Put personal tasks, and tasks that belong to a Todoist project, in
  Todoist.
