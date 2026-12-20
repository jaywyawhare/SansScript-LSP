#!/usr/bin/env bash
set -euo pipefail
HOME_DIR="${1:-${SANSSCRIPT_HOME:-$(dirname "$0")/../../SansScript}}"
SRC="$HOME_DIR/editors/vscode"
DST="$(cd "$(dirname "$0")/../vscode-extension" && pwd)"
[ -f "$SRC/syntaxes/sansscript.tmLanguage.json" ] || { echo "no SansScript checkout at $HOME_DIR" >&2; exit 1; }
mkdir -p "$DST/syntaxes"
cp "$SRC/syntaxes/sansscript.tmLanguage.json" "$DST/syntaxes/"
cp "$SRC/language-configuration.json" "$SRC/icon.png" "$SRC/file-icon.png" "$DST/"
echo "synced grammar, language configuration and icons from $SRC"
