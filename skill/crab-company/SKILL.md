---
name: crab-company
description: 给一个人用的 AI 外包公司，同时接很多个项目，包揽执行：跨项目管立项、人事、派活、验收、用量分配、自动运行和总看板。An AI outsourcing company for one person that runs many projects at once. Use when the user invokes /crab-company, or talks about 合伙人、螃蟹公司、总看板、所有项目的进度、立项或解散项目、可行性调研、招人、组织架构、自动运行、值班、用量怎么分、停线、给部门或项目挂 skill、派给别家 AI、今天要我处理什么; the partner, the company board, progress across all projects, starting or closing a project, feasibility, hiring, auto-run, shifts, sharing quota, the stop line, attaching skills to a department, handing work to another AI, what needs my decision today. 只管一个项目内部的活时不用它。Not for work inside a single project.
argument-hint: "[今天|看板|立项|交办|收尾|值班|插件|设置] [today|board|new|tell|close|shift|skills|settings]"
allowed-tools: Bash(python3 ~/.claude/skills/crab-company/scripts/co.py *)
hooks:
  PreToolUse:
    - matcher: "Edit|Write|MultiEdit|NotebookEdit|Bash|mcp__Claude_Browser__.*|mcp__claude-in-chrome__.*|mcp__computer-use__.*|mcp__Claude_Code_iOS_Simulator__.*"
      hooks:
        - type: command
          command: "g=~/.claude/skills/crab-company/scripts/guard.py; [ ! -f $g ] || python3 $g"
---

# 螃蟹公司 / Crab Company

!`python3 ~/.claude/skills/crab-company/scripts/co.py context 2>&1 || true`

这次的参数 / Arguments: $ARGUMENTS

---

!`python3 ~/.claude/skills/crab-company/scripts/co.py manual 2>&1 || true`

---

- 上面还是两行 `co.py context`、`co.py manual` 的命令原文，没有变成内容：你这家 AI 不会替你跑它。自己依次跑这两条，再往下做，路径用你读到这份 SKILL.md 的文件夹：
  `python3 <这个文件夹>/scripts/co.py context`，然后 `python3 <这个文件夹>/scripts/co.py manual`
- 写着「还没有账本」，就是第一次用：照它说的那份 `setup.md` 带用户建公司。
- 没有打印出手册，就先读 `references/zh/manual.md` 再做事，里面的铁律必须守。规矩里的工具名和你这边对不上，再读 `references/zh/hosts.md`，里面有对照表。
- 用账本里选的语言跟用户说话 / Talk to the user in the ledger's language (`co.py config lang zh|en`).
- If the two lines above still show the raw commands `co.py context` and `co.py manual` instead of their output, your AI does not run them for you. Run both yourself, in that order, using the folder this SKILL.md is in: `python3 <this folder>/scripts/co.py context`, then `python3 <this folder>/scripts/co.py manual`.
- If it says "No ledger yet", this is the first run: follow the `setup.md` it names.
- If no manual was printed, read `references/en/manual.md` before doing anything. Its hard rules always apply. If the tool names in it do not match yours, also read `references/en/hosts.md`, which has a table of them.
