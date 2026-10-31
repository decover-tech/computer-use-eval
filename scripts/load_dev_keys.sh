# Source this file (". scripts/load_dev_keys.sh") to export the judge keys for
# the current shell only. Values are decoded from the backend's dev secrets and
# are never printed. Set DECOVER_BACKEND to point at another backend checkout.
_secrets="${DECOVER_BACKEND:-$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../../.." && pwd)/backend}/deployments/k8s/dev/secrets"
if [ ! -d "$_secrets" ]; then
  echo "load_dev_keys: no secrets directory at $_secrets" >&2
  return 1 2>/dev/null || exit 1
fi
eval "$(python3 -I - "$_secrets" <<'PY'
import base64, re, shlex, sys
from pathlib import Path

secrets = Path(sys.argv[1])
wanted = {
    "OPENAI_API_KEY": ("openai-secret.yaml", "openai-key"),
    "GEMINI_API_KEY": ("gemini-api-key.yaml", "gemini-api-key"),
    "ANTHROPIC_API_KEY": ("anthropic-secret.yaml", "anthropic-api-key"),
    "OPENROUTER_API_KEY": ("openrouter-secret.yaml", "openrouter-api-key"),
}
for env, (name, key) in wanted.items():
    path = secrets / name
    if not path.exists():
        print(f"echo 'load_dev_keys: {name} missing' >&2")
        continue
    text = path.read_text()
    match = re.search(rf"^\s*{re.escape(key)}:\s*['\"]?([^'\"\s]+)['\"]?\s*$", text, re.M)
    if not match:
        print(f"echo 'load_dev_keys: {key} not found in {name}' >&2")
        continue
    raw = match.group(1)
    plain = re.search(r"^stringData:", text[: match.start()], re.M) and not re.search(
        r"^data:", text[: match.start()], re.M
    )
    value = raw if plain else base64.b64decode(raw).decode().strip()
    print(f"export {env}={shlex.quote(value)}")
PY
)"
unset _secrets
