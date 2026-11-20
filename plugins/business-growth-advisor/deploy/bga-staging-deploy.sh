#!/bin/bash
# Install the reviewed copy as /usr/local/sbin/bga-staging-control.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
unset CDPATH
umask 077
cd /

fail() {
  printf '%s\n' "$1" >&2
  exit 1
}

[[ "$EUID" == 0 && "$#" == 1 ]] || fail "Requires root and exactly one operation."
operation=$1
case "$operation" in
  prepare|start|stop) ;;
  *) fail "Invalid staging operation." ;;
esac

repo=/opt/bga/repository
server_path=plugins/business-growth-advisor/server
python=/opt/bga/venv/bin/python
state=/etc/bga/staging
service=bga-api.service
socket=bga-api.socket

if [[ -L /etc/bga || ! -d /etc/bga ]]; then
  fail "Missing protected /etc/bga directory."
fi
case "$(stat -c '%u:%a' /etc/bga)" in
  0:700|0:750|0:755) ;;
  *) fail "Unexpected ownership or permissions on /etc/bga." ;;
esac
[[ ! -L "$state" && -d "$state" && "$(stat -c '%u:%a' "$state")" == 0:700 ]] ||
  fail "Missing protected staging configuration. See the deployment runbook."
exec 9>"$state/lock"
flock -n 9 || fail "Another staging operation is in progress."

# Verify systemd has loaded the administrator-installed units without overrides.
for unit in "$service" "$socket"; do
  fragment="/etc/systemd/system/$unit"
  [[ ! -L "$fragment" && -f "$fragment" && "$(stat -c '%u:%a' "$fragment")" == 0:644 ]] &&
    cmp -s "$state/$unit" "$fragment" &&
    [[ "$(systemctl show --property=FragmentPath --value "$unit")" == "$fragment" ]] &&
    [[ -z "$(systemctl show --property=DropInPaths --value "$unit")" ]] &&
    [[ "$(systemctl show --property=NeedDaemonReload --value "$unit")" == no ]] ||
    fail "Unexpected staging unit or override. Administrator review required."
done

if [[ "$operation" == stop ]]; then
  systemctl stop "$socket" "$service"
  [[ "$(systemctl show --property=ActiveState --value "$socket")" == inactive &&
     "$(systemctl show --property=ActiveState --value "$service")" == inactive ]] ||
    fail "Staging units did not stop cleanly."
  echo "STOPPED: BGA staging API and listener."
  exit
fi

for unit in "$service" "$socket"; do
  [[ "$(systemctl show --property=UnitFileState --value "$unit")" == static ]] ||
    fail "Staging units must be static. Check for old enablement links."
done

# Keep the sudo policy exact. Only prepare and start take a revision on stdin.
IFS= read -r -n 41 -t 5 revision && [[ "$revision" =~ ^[0-9a-f]{40}$ ]] ||
  fail "Expected the full approved main commit SHA on stdin."
[[ -d "$repo/.git" && ! -L "$repo" && "$(stat -c %U "$repo")" == bga_service ]] ||
  fail "Missing BGA checkout owned by bga_service."
[[ -x "$python" ]] || fail "Missing BGA virtual environment."
[[ ! -L /etc/bga/bga.env && -f /etc/bga/bga.env &&
   "$(stat -c '%u:%a' /etc/bga/bga.env)" == 0:600 ]] ||
  fail "Expected root-owned /etc/bga/bga.env with mode 0600."

repo_git() {
  runuser -u bga_service -- env GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \
    git -c core.hooksPath=/dev/null -C "$repo" "$@" </dev/null 9>&-
}

branch=$(repo_git symbolic-ref --quiet --short HEAD) || fail "The checkout must be on main."
[[ "$branch" == main ]] || fail "The checkout must be on main."
dirty=$(repo_git status --porcelain --untracked-files=all --ignored=matching) ||
  fail "Cannot verify the BGA checkout."
[[ -z "$dirty" ]] || fail "The BGA checkout contains local changes or generated files."
head=$(repo_git rev-parse --verify HEAD)

if [[ "$operation" == prepare ]]; then
  for unit in "$service" "$socket"; do
    [[ "$(systemctl show --property=ActiveState --value "$unit")" == inactive ]] ||
      fail "Stop the staging API and listener before preparing a revision."
  done
  origin=$(repo_git remote get-url origin) || fail "Missing BGA Git origin."
  case "$origin" in
    https://github.com/Smartwebadvisors-com/swa-plugin-marketplace.git|git@github.com:Smartwebadvisors-com/swa-plugin-marketplace.git) ;;
    *) fail "Unexpected BGA Git origin." ;;
  esac
  # Read FETCH_HEAD from this fetch. A stale origin/main cannot select a revision.
  repo_git fetch --no-tags --no-recurse-submodules origin refs/heads/main >/dev/null 2>&1 ||
    fail "Could not fetch main. Check the staging checkout credential."
  fetched=$(repo_git rev-parse --verify 'FETCH_HEAD^{commit}')
  [[ "$fetched" == "$revision" ]] || fail "Main changed since dispatch. Review and dispatch again."
  repo_git merge-base --is-ancestor "$head" "$revision" ||
    fail "The BGA checkout cannot fast-forward. Administrator review required."
  requirements=$(repo_git rev-parse --verify "$revision:$server_path/requirements.txt")
  [[ "$requirements" == "$(cat "$state/requirements.blob")" ]] ||
    fail "BGA requirements changed. Refresh the staging virtual environment before preparing."
  runuser -u bga_service -- "$python" -I -B -m pip --disable-pip-version-check check </dev/null 9>&- >/dev/null 2>&1 ||
    fail "The BGA virtual environment failed pip check."
  runuser -u bga_service -- "$python" -I -B -c 'import fastapi, jsonschema, jwt, psycopg, uvicorn' </dev/null 9>&- >/dev/null 2>&1 ||
    fail "The BGA virtual environment is missing a working runtime dependency."

  # Invalidate the previous preparation before changing any runtime files.
  rm -f -- "$state/prepared"
  repo_git merge --ff-only --no-edit "$revision" >/dev/null ||
    fail "Fast-forward failed. Staging remains stopped."
  [[ "$(repo_git rev-parse --verify HEAD)" == "$revision" ]] || fail "Unexpected checkout revision."
  runuser -u bga_service -- "$python" -I -B - "$repo/$server_path" 9>&- <<'PY'
import sys
from pathlib import Path

server = Path(sys.argv[1])
for source in sorted(server.glob("*.py")):
    compile(source.read_bytes(), str(source), "exec")
if not (server / "app.py").is_file():
    raise SystemExit("Missing staging application")
PY
  marker=$(mktemp "$state/prepared.XXXXXX")
  trap 'rm -f -- "$marker"' EXIT
  printf '%s\n' "$revision" >"$marker"
  mv -fT -- "$marker" "$state/prepared"
  printf 'PREPARED: %s. Staging remains stopped.\n' "$revision"
  exit
fi

[[ -f "$state/prepared" && "$(cat "$state/prepared")" == "$revision" &&
   "$head" == "$revision" ]] || fail "Prepare this main revision successfully before starting."

# Confirm the new service owns the health check by starting the reviewed unit
# and probing its inherited socket. Stop both units on start/readiness failure.
stop_after_failure() {
  systemctl stop "$socket" "$service" || echo "Automatic stop failed. Administrator intervention required." >&2
}
trap stop_after_failure EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'exit 129' HUP
if systemctl start "$service"; then
  for ((attempt = 0; attempt < 20; attempt++)); do
    if systemctl is-active --quiet "$service" &&
       [[ "$(curl -q --noproxy '*' --fail --silent --max-time 1 http://127.0.0.1:8765/health)" == '{"status":"running"}' ]]; then
      trap - EXIT
      printf 'STARTED: %s on 127.0.0.1:8765.\n' "$revision"
      exit
    fi
    sleep 1
  done
fi
fail "Staging startup or loopback health check failed."
