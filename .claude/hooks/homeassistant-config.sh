#!/usr/bin/env bash
# SessionStart and SessionEnd hook: keeps homeassistant-config.service, the
# read-only mount of Home Assistant's /config, up while any workspace session
# runs, and links it into the checkout as config/.
#
# Every checkout and worktree shares the mount, so it stops only when no live
# Claude process holds a registration. A process that crashed never ran
# SessionEnd, so its registration doesn't count.
#
# Usage: homeassistant-config.sh start|end, with the hook's JSON on stdin.

set -euo pipefail

service=homeassistant-config.service
mount="$HOME/.local/state/homeassistant/config"
sessions="${XDG_RUNTIME_DIR:?}/homeassistant-workspace"

is_claude() {
  [ "$(cat "/proc/$1/comm" 2>/dev/null)" = claude ]
}

# Registrations key on the Claude process, not session_id: /clear and
# --resume end a session but keep the process running.
claude_pid() {
  local pid=$PPID
  while [ "$pid" -gt 1 ]; do
    if is_claude "$pid"; then
      echo "$pid"
      return
    fi
    pid=$(awk '/^PPid:/ { print $2 }' "/proc/$pid/status")
  done
  echo "homeassistant-config: no claude ancestor of $$" >&2
  exit 1
}

prune_dead_sessions() {
  local registered
  for registered in "$sessions"/*; do
    [ -e "$registered" ] || continue
    is_claude "$(basename "$registered")" || rm -f "$registered"
  done
}

no_sessions_remain() {
  ! compgen -G "$sessions/*" >/dev/null
}

start_session() {
  touch "$sessions/$1"
  ln -sfn "$mount" "${CLAUDE_PROJECT_DIR:?}/config"
  if ! systemctl --user start "$service"; then
    echo "$service failed to start, so config/ is empty." \
      "Check: systemctl --user status $service"
  fi
}

end_session() {
  case $(jq -r '.reason // ""') in
  clear | resume) return ;;
  esac
  rm -f "$sessions/$1"
  prune_dead_sessions
  if no_sessions_remain; then
    systemctl --user stop --no-block "$service"
  fi
}

pid=$(claude_pid)
mkdir -p "$sessions"
exec 9>"$sessions/.lock"
flock 9

case "${1:-}" in
start) start_session "$pid" ;;
end) end_session "$pid" ;;
*)
  echo "usage: $0 start|end" >&2
  exit 1
  ;;
esac
