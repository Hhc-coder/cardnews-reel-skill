#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
home="${CARDNEWS_HOME:-$HOME/.cardnews-reel}"
dest="${CODEX_HOME:-$HOME/.codex}/skills/cardnews-reel"
src="$PWD/skills/cardnews-reel"
mkdir -p "$home" "$(dirname "$dest")"
if [ -e "$dest" ] || [ -L "$dest" ]; then
  if [ "$dest" -ef "$src" ]; then dest="$src"
  elif [ -L "$dest" ] || [ ! -f "$dest/.managed-cardnews" ]; then
    echo "Existing skill left untouched. Move it aside before installing." >&2
    exit 1
  fi
fi
python3 -c 'import sys; assert sys.version_info >= (3,10), "Requires Python 3.10+"'
python3 -m venv "$home/venv"
py="$home/venv/bin/python"
"$py" -m pip install 'playwright>=1.49,<2' 'Pillow>=10' 'imageio-ffmpeg>=0.5'
"$py" -m playwright install chromium
if [ "$dest" != "$src" ]; then
  mkdir -p "$dest/scripts" "$dest/agents" "$dest/references"
  for f in SKILL.md agents/openai.yaml references/workflow.md scripts/cards.py scripts/studio.py scripts/instagram.py scripts/collector.py; do
    cp "$src/$f" "$dest/$f"
  done
  touch "$dest/.managed-cardnews"
fi
mkdir -p "$home/extension"
cp extension/manifest.json extension/content.js extension/worker.js "$home/extension/"
"$py" - "$home" <<'PYKEY'
import secrets, sys
from pathlib import Path
root = Path(sys.argv[1])
key = root / "extension.key"
if not key.exists():
    key.write_text(secrets.token_hex(32))
(root / "extension/local.js").write_text("const REEL_KEY = " + repr(key.read_text().strip()) + ";")
PYKEY
echo "In chrome://extensions enable Developer mode and Load unpacked: $home/extension"
cat > "$home/reel" <<EOF
#!/bin/sh
export CARDNEWS_HOME="$home"
exec "$py" "$dest/scripts/studio.py" "\$@"
EOF
chmod 700 "$home/reel"
"$home/reel" doctor
echo "Ready. Run $home/reel login to connect your accounts."
if [ "${1:-}" = "--login" ]; then "$home/reel" login; fi
