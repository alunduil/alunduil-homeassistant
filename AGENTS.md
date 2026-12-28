# alunduil-homeassistant

Home Assistant automation blueprints under `blueprints/`, plus a workspace
for reading the live Home Assistant configuration.

## Live configuration

`config/` links to a read-only mount of Home Assistant's `/config`. When the
mount is down, `config/` is empty and
`systemctl --user status homeassistant-config.service` says why.

Leave `secrets.yaml` and the credential files in `.storage/` unread; Claude
Code denies them. The rest of `.storage/`, including registries, automation
traces, and restored state, is readable.

The repository is public. Commit nothing from `config/` and nothing that
describes the house's devices, automations, or occupancy; keep that in
`config/` or memory.

## Changing the configuration

The mount is read-only, and the operator applies every change by hand
through the File editor app. For each change:

1. Name the file, quote the YAML to replace with enough context to find it,
   and give the replacement.
2. Name the reload that applies it, from Developer tools > YAML, or say that
   it needs a restart.
3. Give the check that confirms it, such as an entity state or an automation
   trace.
