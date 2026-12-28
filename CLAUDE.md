# alunduil-homeassistant

Home Assistant automation blueprints under `blueprints/`, plus a workspace
for reading the live Home Assistant configuration.

## Live configuration

`config/` links to a read-only mount of Home Assistant's `/config`. The
`SessionStart` hook creates the link and starts the mount. It is empty when
the mount fails; `systemctl --user status homeassistant-config.service`
says why.

Standard layout:

- `configuration.yaml`: entry point, `!include`-ing the files below and
  holding template, sensor, and rest blocks.
- `automations.yaml`, `scripts.yaml`, `scenes.yaml`: written by the UI
  editors as well as by hand.
- `customize.yaml`, `groups.yaml`, `packages/`: included from
  `configuration.yaml` when present.
- `blueprints/`: imported blueprints.
- `secrets.yaml`, `.storage/`: credentials, config entries, and registries.
  Reads are denied; refer to a secret by its `!secret` key.

Don't commit anything from `config/`, or describe the house's devices,
automations, or occupancy in a committed file. The repository is public.
Keep that knowledge in `config/` or memory.

## Changing the configuration

The mount is read-only, and the operator applies every change by hand
through the File editor app. For each change:

1. Name the file and give the exact YAML to replace, with enough context to
   find it, and the replacement.
2. Say which reload applies it (Developer tools, YAML, the matching reload)
   or whether it needs a restart.
3. Give the check that confirms it, such as an entity state or an automation
   trace.
