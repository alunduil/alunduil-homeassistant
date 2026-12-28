# alunduil-homeassistant

Home Assistant automation blueprints under `blueprints/`, plus a workspace
for reading the live Home Assistant configuration.

## Live configuration

`config/` links to a read-only mount of Home Assistant's `/config`, which
the `SessionStart` hook starts. When the mount fails, `config/` is empty and
`systemctl --user status homeassistant-config.service` says why.

Standard layout:

- `configuration.yaml`: the entry point. It includes the files below and
  holds template, sensor, and rest blocks.
- `automations.yaml`, `scripts.yaml`, `scenes.yaml`: written by the UI
  editors as well as by hand.
- `customize.yaml`, `groups.yaml`, `packages/`: included from
  `configuration.yaml` when present.
- `blueprints/`: imported blueprints.
- `.storage/`: registries, automation traces, restored state, and
  integration credentials.
- `secrets.yaml`: credentials, referenced by `!secret` key.

Reads of `secrets.yaml` and the credential files in `.storage/` are denied.

The repository is public. Commit nothing from `config/` and nothing that
describes the house's devices, automations, or occupancy; keep that in
`config/` or memory.

## Changing the configuration

The mount is read-only, and the operator applies every change by hand
through the File editor app. For each change:

1. Name the file, quote the YAML to replace with enough context to find it,
   and give the replacement.
2. Name the reload under Developer tools > YAML that applies it, or say that
   it needs a restart.
3. Give the check that confirms it, such as an entity state or an automation
   trace.
