---
name: crab-shift
description: "螃蟹公司 · 值班一轮：照额度派活，把能自动做的做一轮。用户自己打这条命令才用。Crab Company, run one shift: hand out work within the quota and run one automatic round. Only when the user types this command."
disable-model-invocation: true
allowed-tools: Bash(python3 ~/.claude/skills/crab-company/scripts/co.py *)
hooks:
  PreToolUse:
    - matcher: "Edit|Write|MultiEdit|NotebookEdit|Bash|mcp__Claude_Browser__.*|mcp__claude-in-chrome__.*|mcp__computer-use__.*|mcp__Claude_Code_iOS_Simulator__.*"
      hooks:
        - type: command
          command: "g=~/.claude/skills/crab-company/scripts/guard.py; [ ! -f $g ] || python3 $g"
---

# 值班一轮 / Run one shift

!`python3 ~/.claude/skills/crab-company/scripts/co.py flow shift 2>&1 || true`

用户写的 / What the user typed: $ARGUMENTS

---

- 照上面最后一节一步步办。用户没写清是哪个项目、要什么，就问一句。用账本里选的语言说话。
- 上面还是一行命令原文，没有变成内容：自己跑 `python3 <这个文件夹>/../crab-company/scripts/co.py flow shift`，再照着办。
- Follow the last section above step by step. If the user did not say which project or what they want, ask once. Talk to the user in the ledger's language.
- If the line above still shows the raw command instead of its output, run `python3 <this folder>/../crab-company/scripts/co.py flow shift` yourself, then follow it.
