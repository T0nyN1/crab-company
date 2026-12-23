# 第一次用

一次问一件，能推出来的不问。十分钟内让用户看到自己的看板，别的以后再说。

## 1. 建账本
- 一句话讲清这是什么：公司管人和项目，用户只管点头，账本只存在这台电脑上。
- 公司的东西都放在 `CrabProjects` 文件夹里，默认建在用户主目录。问一句放这还是放别处，选了别处就加 `--at <那个文件夹>`，别选会同步到云端的。
- 问怎么称呼：`co.py init --lang zh --name "称呼"`。不想说就不写 `--name`。建完跑一次 `co.py manual`，里面是平时要守的规矩。
- 想先看看长什么样：`python3 <skill 目录>/scripts/app.py --sample`（后台跑），打开它给的网址，是编出来的示例公司。

## 2. 把现有的项目登记进来
1. 问项目都放在哪几个文件夹。`co.py find <文件夹>` 列出里面有什么、最近哪天动过。它只看文件夹名和日期，不读内容。
2. 按名字分成几类，给用户一份草稿：建哪几个部门、每个项目归哪、是什么状态（`idea` 想法、`active` 进行中、`live` 已上线、`paused` 暂停、`done` 做完）。拿不准的写「不确定」，请用户改。
3. 用户点头后再写进账本：
   - 部门：`co.py hire --as partner --id game --name 游戏部 --level dept --kind role --brief "管什么"`。编号用 `game`、`software`、`research`、`media`、`life`、`tools` 的自带图标，别的编号用名字第一个字当图标。
   - 项目：`co.py project add --as game --id cat --name 名字 --goal "一句话目标" --dir ~/projects/cat --state active`。涉及钱、简历、学业、病历、家人的加 `--private`，内容就不会发给外部 AI；漏了可以用 `project set` 补。
   - 已经有文件夹的项目**原地不动**，`--dir` 指过去。新项目没有文件夹的，用 `--here`，本体就建在 `CrabProjects/projects/<编号>/work/`。
4. 登记了就默认自动往下做。问一句哪些先不用，`project set <项目> --as <部门> --auto off --quote "原话"`。一两个部门、三五个项目就能开始，不用一次登记完。
5. `co.py skill find` 看这台电脑上装着哪些 skill。有明显对得上某个部门的，问一句要不要挂上（`skills.md`）。
6. 这些项目已经开过对话的，问一句要不要一起接进来：在用的接着用；本来就分好组的整组进驻；旧的当顾问，交接写完、验过以后再请用户删（`chats.md`「接管用户已有的对话」）。

## 3. 看看板
`co.py sync` 再 `co.py app`。告诉用户：点选项先攒着，点「提交」才算数；深浅色、语言、停线、自动运行都在设置里。

到这里就能用了。下面几样**用户问到，或者用了几天以后再提**，每样先说清会改什么，点头再做。

## 定时值班（默认关着）
项目本来就自动往下做：负责人的对话开着时一轮接一轮，停下后听着看板。下面这一层是对话都停着的时候，也定时醒来接着做。
1. 停线先跟用户对一下：公司最多用到每周额度的百分之几，默认 80，剩下的留给用户自己用。
2. 建一个本机定时任务，每 2 小时一次，工作目录选用户放项目的文件夹，内容：
   > 先跑 `python3 ~/.claude/skills/crab-company/scripts/co.py context`。写着「自动运行：关」就马上结束，什么都不做。开着才调用 crab-company skill，照 `references/zh/autopilot.md`「值班一轮」做完就结束。退出码 5 直接结束，不找别的事做。对外发布、付款、登录、填个人信息、永久删除都不做，挂看板。
3. 请用户打开这个任务的设置，选好权限模式，不然没人在旁边时会停在询问上。
4. 先问用户哪些项目暂时不用自动做，在项目页关掉「自动跑」；再请用户到设置里打开「自动运行」。
5. 头三轮每轮看一次记录，额度、验收和待办都对就不用再看。

定时任务只在 AI 的桌面 App 开着、电脑醒着时跑。上面的路径换成你读到这个 skill 的文件夹。

## 守卫管到所有对话
ChatGPT、Gemini 的装法看 `hosts.md`「守卫」。Claude 里默认只有加载了这个 skill 的对话有守卫（拦付款、证件号、直接改账本）。要管到全部，在 `~/.claude/settings.json` 的 `hooks.PreToolUse` 里**加一条**，别动已有的：
```json
{"matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash|mcp__Claude_Browser__.*|mcp__claude-in-chrome__.*|mcp__computer-use__.*|mcp__Claude_Code_iOS_Simulator__.*",
 "hooks": [{"type": "command", "timeout": 10, "command": "g=~/.claude/skills/crab-company/scripts/guard.py; [ ! -f $g ] || python3 $g"}]}
```
- 每次操作多花约 40 毫秒。要关就删掉这一条。
- 命令里先看脚本在不在，这一步别去掉：找不到文件时 python 的退出码也是 2，正好等于「拦下」，会卡住所有对话。

## 外包、情报组、换一家 AI
请别家 AI 干活：`workers.md`。公司换到 ChatGPT、Gemini 或别的 AI 里跑，或者把一整个部门、项目交给它：装到那一家（`./install.sh`），账本还是同一本，见 `hosts.md`。从邮件、Slack 收线索：`duet.md`。都不是必须的。

## 换电脑、备份、搬家、不用了
- 公司的东西都在 `CrabProjects` 里：`company/` 是账本、看板和公司的记忆，`projects/<编号>/` 是每个项目的说明、记忆和交接。位置记在 `~/.config/crab-company/home`。
- 备份：整个文件夹拷走。放在别处的项目本体不在里面，要另外备份。里面有用户的项目和待办，别提交到公开仓库。
- 搬家、换电脑：先把整个文件夹挪过去，再 `co.py init --at <放它的文件夹>`，账本里写着的旧位置会一起改。
- 以前的版本放在 `~/.crab-company`：不搬也照常用。要搬就 `co.py init --at ~`，会抄一份过去，旧的不动。别处的账本用 `--from <账本文件夹>` 抄进来，只能抄进还没有账本的地方。
- 看板 app 也放在 `CrabProjects` 里，常用就拖到程序坞。
- 不用了：删掉 `~/.claude/skills/crab-company` 这个链接、看板 app、上面加的钩子和定时任务。`CrabProjects` 由用户自己决定删不删。
