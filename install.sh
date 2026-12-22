#!/usr/bin/env bash
# 把 skill 链接到各家 AI 找 skill 的文件夹。不建账本、不改任何 AI 的设置。
# 不写参数：电脑上有哪家就装哪家。也可以自己点名：./install.sh claude codex gemini agents
# Links the skill into the folder each AI reads. With no arguments it covers every AI found on this computer.
set -euo pipefail
NAME=crab-company
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null || { echo "✗ 需要 Python 3.9 以上 / Python 3.9+ is required"; exit 1; }
ALL="$(cd "$(dirname "$0")" && pwd)/skill"  # crab-company 本体，和 crab-close 这样直接进一个流程的命令
has() { command -v "$1" >/dev/null 2>&1; }
if [ $# -eq 0 ]; then
  if [ -d "$HOME/.claude" ] || has claude; then set -- "$@" claude; fi
  if [ -d "$HOME/.codex" ] || has codex; then set -- "$@" codex; fi
  if [ -d "$HOME/.gemini" ] || has agy; then set -- "$@" gemini; fi
  [ $# -gt 0 ] || set -- agents
fi
done_=""
for who in "$@"; do
  case "$who" in
    claude) dir="$HOME/.claude/skills"; how="Claude Code: /$NAME" ;;
    codex|chatgpt) dir="$HOME/.agents/skills"; how="ChatGPT (Codex): \$$NAME" ;;
    gemini) dir="$HOME/.gemini/config/skills"; how="Gemini (Antigravity): /$NAME" ;;
    agents) dir="$HOME/.agents/skills"; how="其他支持 skill 的 AI / other AIs that support skills" ;;
    *) echo "✗ 不认识 / unknown: $who (claude, codex, gemini, agents)"; exit 1 ;;
  esac
  mkdir -p "$dir"
  for src in "$ALL"/*/; do
    src="${src%/}"; dest="$dir/$(basename "$src")"
    if [ -e "$dest" ] && [ ! -L "$dest" ]; then
      echo "✗ $dest 已存在且不是链接，请先移走 / exists and is not a symlink; move it away first"; exit 1
    fi
    if [ -L "$dest" ] && [ "$(readlink "$dest")" != "$src" ]; then
      echo "原来的链接指向 / was linked to: $(readlink "$dest")"
    fi
    ln -sfn "$src" "$dest"
    echo "✅ $dest"
  done
  done_="$done_   $how"$'\n'
done
echo "安装完成，这样打开 / Installed. Open it with:"
printf '%s' "$done_"
