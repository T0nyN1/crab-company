#!/usr/bin/env bash
# 把 skill 链接到 ~/.claude/skills。不建账本、不改你的 Claude 设置。
set -euo pipefail
NAME=crab-company
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null || { echo "✗ 需要 Python 3.9 以上 / Python 3.9+ is required"; exit 1; }
SRC="$(cd "$(dirname "$0")" && pwd)/skill/$NAME"
DEST="$HOME/.claude/skills/$NAME"
if [ -e "$DEST" ] && [ ! -L "$DEST" ]; then
  echo "✗ $DEST 已经有了，而且不是链接，先把它挪开 / exists and is not a symlink; move it away first"; exit 1
fi
if [ -L "$DEST" ] && [ "$(readlink "$DEST")" != "$SRC" ]; then
  echo "原来的链接指向 / was linked to: $(readlink "$DEST")"
fi
mkdir -p "$HOME/.claude/skills"
ln -sfn "$SRC" "$DEST"
echo "✅ 装好了 / Installed: $DEST -> $SRC"
echo "   打开 Claude Code，输入 /$NAME 开始 / Open Claude Code and type /$NAME"
