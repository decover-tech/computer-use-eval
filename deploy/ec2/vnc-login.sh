#!/usr/bin/env bash
# Sign in to a browser-driven product once, on this instance, so the saved session comes from the
# same IP the runs use. You type the password and MFA code into the product's own page; cueval
# saves only the session (mode 600, ~/.cueval/auth/<system>.json).
#
#   on your laptop:  ssh -L 5900:localhost:5900 ubuntu@<instance>
#   then:            any VNC viewer -> localhost:5900
set -euo pipefail
sys="${1:?usage: vnc-login.sh <system-id>}"
export DISPLAY=:99

mkdir -p ~/.vnc
[ -f ~/.vnc/passwd ] || x11vnc -storepasswd ~/.vnc/passwd   # prompts once
Xvfb :99 -screen 0 1600x1000x24 &
xvfb=$!
trap 'kill $xvfb ${vnc:-} ${wm:-} 2>/dev/null || true' EXIT
sleep 1
fluxbox >/dev/null 2>&1 & wm=$!
x11vnc -display :99 -localhost -rfbauth ~/.vnc/passwd -forever -quiet & vnc=$!   # localhost only: reach it through the SSH tunnel

echo "Connect over the SSH tunnel (see the header of this script), sign in to $sys, and wait for 'saved login state'."
.venv/bin/cueval browser-login --system "$sys"
