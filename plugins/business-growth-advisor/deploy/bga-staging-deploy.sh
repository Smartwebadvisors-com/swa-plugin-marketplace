#!/usr/bin/env bash
# Install as /usr/local/sbin/bga-staging-deploy, owned root:root, mode 0755.
# NEVER execute this script from the repository with sudo.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
if [[ "${EUID}" -ne 0 || "$#" -ne 1 ]]; then
  echo "Requires root and exactly one operation" >&2; exit 2
fi
case "$1" in prepare|start|stop) operation="$1";; *) echo "Invalid operation" >&2; exit 2;; esac
repo=/opt/bga/repository
server="$repo/plugins/business-growth-advisor/server"
unit=/etc/systemd/system/bga-api.service
test -d "$repo/.git"
test -f /etc/bga/bga.env
test -x /opt/bga/venv/bin/uvicorn
test "$(stat -c %U "$repo")" = bga_service
if [[ "$operation" == prepare ]]; then
  test -z "$(runuser -u bga_service -- git -C "$repo" status --porcelain)"
  # Fetch a fixed branch only. Never execute arbitrary workflow-supplied code as root.
  runuser -u bga_service -- git -C "$repo" fetch --no-tags origin main
  current="$(runuser -u bga_service -- git -C "$repo" branch --show-current)"
  if [[ "$current" == main ]]; then
    runuser -u bga_service -- git -C "$repo" merge --ff-only origin/main
  else
    # Only switch from an existing branch with a clean tree.
    runuser -u bga_service -- git -C "$repo" switch -C main origin/main
  fi
  runuser -u bga_service -- /opt/bga/venv/bin/python -m compileall -q "$server"
  if [[ -e "$unit" ]]; then
    echo "Service unit already exists; refusing to replace it. Administrator review required." >&2
    exit 1
  fi
  cat > "$unit" <<'UNIT'
[Unit]
Description=Business Growth Advisor staging API
After=network-online.target postgresql.service
Wants=network-online.target

[Service]
Type=simple
User=bga_service
Group=bga_service
WorkingDirectory=/opt/bga/repository/plugins/business-growth-advisor/server
EnvironmentFile=/etc/bga/bga.env
ExecStart=/opt/bga/venv/bin/uvicorn app:app --host 127.0.0.1 --port 8765
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
UMask=0077

[Install]
WantedBy=multi-user.target
UNIT
  chmod 0644 "$unit"
  systemctl daemon-reload
  echo "PREPARED: code updated, service unit installed but NOT started or enabled."
elif [[ "$operation" == start ]]; then
  test -f "$unit"
  test "$(systemctl show -p User --value bga-api.service)" = bga_service
  systemctl start bga-api.service
  systemctl is-active --quiet bga-api.service
  echo "STARTED: loopback-only BGA staging API; no Nginx change."
else
  test -f "$unit"
  systemctl stop bga-api.service
  echo "STOPPED: BGA staging API."
fi
