# 在别家 AI 里跑这家公司

账本只有一本，今天用 ChatGPT、明天用 Claude 打开，看到的是同一家公司。几家 AI 一起用，有两种用法：

- **请外包**：一件活交给别家做，项目还归自己（`co.py run`，见 `workers.md`）。
- **整组交出去**：一整个部门、项目组或组归另一家 AI 负责，两边同时上班，见下一节。

规矩也只有一套，里面的工具名写的是 Claude 的叫法。你不是 Claude，照下表换。表里写「请用户」的，就是你这边没有这个工具：说清要点哪里，不装作做了。

| 规矩里写的 | ChatGPT（Codex） | Gemini（Antigravity） | 别的 AI |
|---|---|---|---|
| 子代理、Agent 工具 | `spawn_agent` | `invoke_subagent` | 有就用；没有就自己做，验收换一个新对话。子代理不能再派子代理的：负责人自己依次做，验收请上面照它给的原话再叫一个，上面只叫人，不看内容 |
| 打开这个 skill | `$crab-company` | `/crab-company` | 说「用 crab-company」 |
| `start_session` 开新对话 | 桌面 App 里是 `create_thread`；命令行里请用户开，提示词在待办里点「复制提示词」 | 请用户，同左 | 请用户，同左 |
| `SendMessage` 给别的对话发话 | `send_message_to_thread`；命令行 `codex queue` | 请用户转 | 请用户转 |
| `set_session_title` 改标题 | 请用户改 | 请用户改 | 请用户改 |
| `list_sessions` 列旧对话 | 没有，用户给编号，用 `chat past` 逐个登记 | 同左 | 同左 |
| `list_events`、`search_session_transcripts` 翻记录 | `~/.codex/sessions/` 里文件名带对话编号的那份 | 没有，请旧对话自己写交接 | 没有，请旧对话自己写交接 |
| `delete_session` 删对话 | 用户自己删 | 用户自己删 | 用户自己删 |
| `get_usage` 查额度 | `co.py usage --check`，脚本自己查 | `/usage`，或装了命令行跑 `agy usage` | 它自己的额度页 |
| 定时任务 | 桌面 App 的定时任务，选本机文件夹 | `/automation`，建好是暂停的，请用户打开 | 没有就不开自动运行 |

- 对话编号：ChatGPT 的在账本里写成 `codex:编号`，用的时候去掉前面的 `codex:`。Gemini 不一定给得出编号，给不出就不绑岗位，用 `project.md` 和记忆接着做。
- 每家只能给自己家的对话发消息。旧对话在别家，就到那一家去交接；`chat next` 会提醒。
- 额度各算各的，停线是同一条。主人到停线就只派外包；外包到停线就不派给它。

## 整组交给另一家
每个部门、项目组、组都能定归哪家，手下的跟着它；没定的跟合伙人。

1. 用户说了「某项目用 ChatGPT 做」，就 `co.py give <岗位…> --as <上级> --to codex --quote "原话"`。看板上项目页、人事页的「谁来做」也能点。私密的项目不跟着走；有活做到一半的，做完再交。
2. 看板会多一条待办，用户点「去 ChatGPT 开」，那边的对话一上岗就能管。用户直接在那边打开这个 skill 说要接哪一摊，也一样：`bind --id <岗位> --quote "原话"`。
3. 归谁，活就由谁做、谁验、算谁的额度。每家只动归自己的，脚本会拦。
4. **两边发不了消息，话走账本**：上级用 `project tell` 交办（部门也用这条），对方随便跑一条公司的命令就会看到；下级用 `route` 上报。
5. **各值各的班**：每家各有一把值班锁，可以同时值。对方没人值班时，合伙人这边值班会替它叫，照 `next` 打印的在后台跑 `co.py call <项目>`：把那一家的命令行叫起来当负责人，办完打印最后几行。它只能写项目文件夹和 `CrabProjects`，要额外批准的一律不成。能这样叫的是 ChatGPT 和 Claude；Gemini 要用户在那边开着对话。
6. 收回来：再 `give` 一次，`--to` 写合伙人那家。合伙人自己换一家：在那边开对话，`bind --id partner --replace --quote "原话"`。

## 先放行
第一次用，下面几样会弹出来问，或者直接失败。先跟用户讲清为什么要，用户点头再改设置，不用跳过审批的参数。

- **写账本**：ChatGPT 默认只能写当前打开的文件夹，`CrabProjects` 在外面就写不了，`co.py` 会说「写不了」。两个办法选一个：直接在 `CrabProjects` 所在的文件夹里开对话；或者在 `~/.codex/config.toml` 里加：
  ```toml
  [sandbox_workspace_write]
  writable_roots = ["/完整路径/CrabProjects"]
  ```
- **联网**：查额度、请外包要联网，弹出来时选允许这一次。
- **外包的登录**：各家命令行都要用户自己登录过一次。报错里写着登录过期，就挂一条「只能你本人做」。

## 守卫
在 Claude 里，守卫跟着 skill 自动生效。别家没有这个机制，不装就全靠你守规矩，**这一点要告诉用户**。用户点头后装：

ChatGPT，写进 `~/.codex/hooks.json`。写完要用户在 `/hooks` 里看过并信任，不信任不会生效；以后更新了也要重新信任：
```json
{"hooks": {"PreToolUse": [{"matcher": "Bash|apply_patch|mcp__.*", "hooks": [{"type": "command", "timeout": 10,
  "command": "CO_HOST=codex python3 ~/.agents/skills/crab-company/scripts/guard.py"}]}]}}
```
Gemini，写进 `~/.gemini/config/hooks.json`：
```json
{"hooks": {"PreToolUse": [{"matcher": "run_command|write_file|edit_file|browser_.*|mcp_.*", "hooks": [{"type": "command", "timeout": 10,
  "command": "CO_HOST=gemini python3 ~/.gemini/config/skills/crab-company/scripts/guard.py"}]}]}}
```
- 文件里已经有别的钩子，就加一条，别动原来的。
- 这两家的钩子出错时会放行，有些工具也不经过钩子。它是护栏，不是沙箱。

## 私密的项目
`--private` 的项目，只在标记它的那家 AI 里做：换一家当主人，任务、简报、记忆都不给看。但项目的名字和目标写在账本里，谁跑公司谁就看得到。连名字都不想让某一家知道的，就别用那一家打开公司。

## 这份清单里没有的 AI
能读 skill 文件夹、能在本机跑 `python3`，就能当主人：`./install.sh agents` 会装到通用的 `~/.agents/skills`。脚本认不出是谁，会写「这个 AI」。额度查不到，所以只在用户在场时一件一件做，不开自动运行。
