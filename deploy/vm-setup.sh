#!/usr/bin/env bash
# One-time setup of the eval VM (Ubuntu 22.04 or 24.04, x86_64) for `cueval compare`.
# Installs Chrome, a virtual screen with remote viewing, and this repo. NOT YET RUN ON A VM: treat the first run as a test.
# Usage: sudo bash deploy/vm-setup.sh         then follow docs/compare-runbook.md
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
RUN_AS="${SUDO_USER:-$USER}"

apt-get update
apt-get install -y python3-venv python3-pip xvfb x11vnc fluxbox wget ca-certificates
if ! command -v google-chrome >/dev/null; then   # the regular Chrome build: the products refuse a headless browser
  wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
  apt-get install -y /tmp/chrome.deb
fi

sudo -u "$RUN_AS" bash -c "cd '$REPO' && python3 -m venv .venv && .venv/bin/pip install -q -e '.[browser,office]' && .venv/bin/playwright install-deps chromium >/dev/null 2>&1 || true"

# The virtual screen, and a viewer bound to localhost only: reach it through an SSH or SSM tunnel, never a public port.
cat > /usr/local/bin/cueval-screen <<'S'
#!/usr/bin/env bash
export DISPLAY=:99
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1440x900x24 >/dev/null 2>&1 &)
sleep 1
pgrep -x fluxbox >/dev/null || (fluxbox >/dev/null 2>&1 &)
pgrep -x x11vnc >/dev/null || (x11vnc -display :99 -localhost -forever -shared -nopw -quiet >/dev/null 2>&1 &)
echo "screen :99 is up; viewer on localhost:5900 (tunnel to it). Run: export DISPLAY=:99"
S
chmod +x /usr/local/bin/cueval-screen
echo "done. Next: cueval-screen, then docs/compare-runbook.md"
