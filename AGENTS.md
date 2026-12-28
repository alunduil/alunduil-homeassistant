# alunduil-homeassistant

Home Assistant automation blueprints under `blueprints/`, plus a workspace
for reading the live Home Assistant configuration.

## Live configuration

Three links point at read-only mounts of Home Assistant's directories:

- `config/`: Home Assistant's `/config`, the YAML configuration and
  `.storage/`.
- `backup/`: `/backup`, the backup archives. List them to confirm backups
  ran; Claude Code denies reading them, since each holds the secrets.
- `addon_configs/`: `/addon_configs`, one folder per app.

When a mount is down, its directory is empty and
`systemctl --user status homeassistant.target` says why;
`homeassistant-mount@<dir>.service` covers one directory, such as
`homeassistant-mount@backup.service`.

Leave `secrets.yaml` and the credential files in `.storage/` unread; Claude
Code denies them. The rest of `.storage/`, including registries, automation
traces, and restored state, is readable.

The repository is public. Commit nothing from these directories and nothing
that describes the house's devices, automations, or occupancy; keep that in
the mounts or memory.

## Changing the configuration

The mount is read-only, and the operator applies every change by hand
through the File editor app. For each change:

1. Name the file, quote the YAML to replace with enough context to find it,
   and give the replacement.
2. Name the reload that applies it, from Developer tools > YAML, or say that
   it needs a restart.
3. Give the check that confirms it, such as an entity state or an automation
   trace.
