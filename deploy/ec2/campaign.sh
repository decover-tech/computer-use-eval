#!/usr/bin/env bash
# Check auth, run a plan across every system under a virtual display, and collect the bundles.
#   deploy/ec2/campaign.sh --plan campaign.json --out campaign_out [--parallel] [--allow-draft] [--allow-unverified]
#
# Optional environment:
#   CUEVAL_SSM_OPENAI_PARAM  SSM parameter holding the Codex API key; used only if codex is not logged in
#   CUEVAL_S3_DEST           s3://bucket/prefix to sync the collected bundles to (private bucket, encryption on)
set -euo pipefail

if [ -n "${CUEVAL_SSM_OPENAI_PARAM:-}" ] && ! codex login status >/dev/null 2>&1; then
  aws ssm get-parameter --with-decryption --name "$CUEVAL_SSM_OPENAI_PARAM" --query Parameter.Value --output text | codex login --with-api-key
fi

out="campaign_out"
prev=""
for a in "$@"; do [ "$prev" = "--out" ] && out="$a"; prev="$a"; done

status=0
xvfb-run -a --server-args="-screen 0 1600x1000x24" .venv/bin/cueval campaign "$@" || status=$?

if [ -n "${CUEVAL_S3_DEST:-}" ] && [ -d "$out/collected" ]; then
  aws s3 sync "$out/collected" "$CUEVAL_S3_DEST" --sse AES256
  aws s3 cp "$out/campaign_results.json" "$CUEVAL_S3_DEST/campaign_results.json" --sse AES256
fi
exit $status
