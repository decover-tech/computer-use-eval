#!/usr/bin/env bash
# One-time setup of an Ubuntu 22.04/24.04 EC2 instance for cueval campaigns. Run from the repo root.
# Not run against a real instance yet: expect to fix package names on first use.
set -euo pipefail

sudo apt-get update
sudo apt-get install -y python3-venv python3-pip nodejs npm xvfb x11vnc fluxbox

python3 -m venv .venv
.venv/bin/pip install -e ".[office,browser,dev]"
.venv/bin/playwright install --with-deps chromium

sudo npm install -g @openai/codex   # pin the version in systems/codex.yaml build_version

echo "Done. Next: deploy/ec2/vnc-login.sh <system-id> for each browser product, then deploy/ec2/campaign.sh."
