#!/usr/bin/env bash
# One-time BGA privileged health check installation. No API activation.
set -euo pipefail
SOURCE=/opt/bga/repository/plugins/business-growth-advisor/server/privileged_audit_template.py
TARGET=/usr/local/libexec/bga-preflight/audit.py
if [[ $(id -u) != 0 ]]; then echo "Run as root"; exit 1; fi
if [[ ! -f "$SOURCE" ]]; then echo "Missing helper source; update BGA repository first"; exit 1; fi
if [[ ! -f /etc/bga/bga.env ]]; then echo "Missing BGA configuration"; exit 1; fi
if ! id bga_runner >/dev/null 2>&1; then echo "Missing restricted runner"; exit 1; fi
if ! id bga_service >/dev/null 2>&1; then echo "Missing BGA service account"; exit 1; fi
if [[ -e /etc/systemd/system/bga-preflight.service || -e /etc/systemd/system/bga-preflight.timer ]]; then
  echo "Existing preflight units found. Refusing overwrite."; exit 1
fi
if [[ -e "$TARGET" ]]; then echo "Existing installed audit found. Refusing overwrite."; exit 1; fi
# A root operator must review the pinned helper source before invoking this installer.
install -d -o root -g root -m 0755 /usr/local/libexec/bga-preflight
install -o root -g root -m 0644 "$SOURCE" "$TARGET"
python3 -m py_compile "$TARGET"
install -d -o root -g root -m 0755 /var/lib/bga-preflight
cat > /etc/systemd/system/bga-preflight.service <<'EOF'
[Unit]
Description=BGA privileged read-only preflight audit
After=postgresql.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=root
Group=root
ExecStart=/usr/bin/python3 /usr/local/libexec/bga-preflight/audit.py
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=strict
ReadWritePaths=/var/lib/bga-preflight
UMask=0077
TimeoutStartSec=240
EOF
cat > /etc/systemd/system/bga-preflight.timer <<'EOF'
[Unit]
Description=Daily BGA privileged preflight audit

[Timer]
OnBootSec=10min
OnUnitActiveSec=24h
Persistent=true
Unit=bga-preflight.service

[Install]
WantedBy=timers.target
EOF
chmod 0644 /etc/systemd/system/bga-preflight.service /etc/systemd/system/bga-preflight.timer
systemctl daemon-reload
# Start a health check now and schedule daily checks. Never start BGA API.
systemctl enable --now bga-preflight.timer
if systemctl start bga-preflight.service; then
  echo "Preflight audit: PASS"
else
  echo "Preflight audit: checks failed; inspect sanitized status in GitHub Actions."
fi
echo "Timer: $(systemctl is-active bga-preflight.timer)"
echo "API activated: NO"
echo "Run BGA VPS staging validation in GitHub to read the sanitized report."
