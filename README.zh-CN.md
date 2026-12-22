<p align="center"><img src="docs/images/zh/banner.svg" alt="CRAB COMPANY：面向个人的外包公司。你来决策，它来执行。" width="100%"></p>

<p align="center">
  <a href="README.md">English</a> · <b>简体中文</b>
  &nbsp;｜&nbsp;
  <a href="#安装">安装</a> · <a href="#支持的-ai">支持的 AI</a> · <a href="#功能">功能</a> · <a href="#接入你的-skill">接入 skill</a> · <a href="#安全边界">安全边界</a> · <a href="#架构">架构</a>
</p>

<p align="center">
  <a href="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml"><img src="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml/badge.svg" alt="自动测试"></a>
  <a href="#支持的-ai"><img src="https://img.shields.io/badge/支持-Claude_%7C_ChatGPT_%7C_Gemini_%7C_任何_AI-d97757" alt="支持 Claude、ChatGPT、Gemini 和其他 AI"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9 及以上">
  <img src="https://img.shields.io/badge/依赖-0-0f8a5f" alt="没有第三方依赖">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-4a1fd6" alt="MIT 许可证"></a>
</p>

<h1 align="center">把手上的所有项目，外包给一家 AI 公司</h1>

<p align="center">
在做的游戏、写到一半的脚本、每周一期的视频、下个月的搬家计划，<br>
螃蟹公司可以同时承接：可行性调研、立项、分工、执行、验收、跟进进度。<br>
<b>你是甲方，只负责提需求、做决定和验收成果。</b>
</p>

<p align="center"><b>任何 AI 都能运行这家公司。</b>用你常用的那一家打开，其他几家就是可以调用的外包。</p>

<p align="center"><img src="docs/images/zh/demo.webp" alt="看板演示：答复两件待办并补充一句说明，浏览项目卡片，查看项目进度、人事和插件，最后切换到深色" width="92%"></p>

|  | 步骤 | 示例 |
|---|---|---|
| **01** | 提出需求 | 「我想做一个三分钟一局的跑酷小游戏」 |
| **02** | 确认立项 | 公司先调研有没有同类作品、缺少哪些资源、由谁判断成果，再以选择题的形式请你决定 |
| **03** | 验收成果 | 负责人拆分任务、分派、检查，看板上只留下需要你决定的事项 |

## 适合谁

- ✅ 同时进行多个互不相关的项目，难以掌握每个项目的进展
- ✅ 开着许多 AI 对话，需要自己在它们之间传递信息
- ✅ 同时订阅了几家 AI，希望它们分工合作，而不是各做各的
- ✅ 每周额度经常用不完或不够用，希望按优先级自动分配
- ✅ 愿意让 AI 完成执行工作，但付款、发布和个人信息必须由自己决定
- ❌ 只有一个项目，一个对话就能完成。这种情况直接使用你的 AI 更合适

## 安装

需要一个能在本机运行命令的 AI（见[支持的 AI](#支持的-ai)）和 Python 3.9 及以上版本，支持 macOS 和 Linux。

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

安装脚本会检测电脑上有哪几家 AI，并为每一家装好。也可以自行指定，例如 `./crab-company/install.sh codex`。首次使用时，公司会引导你登记现有项目，完成后即可在看板上查看。

除了 `/crab-company`，常用流程各有一条直达命令（在 Codex 中把 `/` 换成 `$`）：

| 命令 | 用途 |
|---|---|
| `/crab-today` | 查看今天需要你处理的事项 |
| `/crab-new` | 建立新项目 |
| `/crab-tell` | 把一件事交给某个项目组 |
| `/crab-close` | 项目收尾：归档、放弃或移出公司 |
| `/crab-shift` | 立即运行一轮自动任务 |

更新代码后，重新运行一次安装脚本即可获得新增的命令。

**无需安装也可以体验。** 下面的命令会打开一家虚构的示例公司，可以任意操作，关闭后数据自动清除：

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --open
```

## 支持的 AI

| 你使用的 AI | 打开方式 | 验证情况 |
|---|---|---|
| Claude（Claude Code） | `/crab-company` | 开发所用的环境，支持最完整 |
| ChatGPT（Codex） | `$crab-company` | 已在命令行中完整运行：建立公司、分派任务、独立验收 |
| Gemini（Antigravity） | `/crab-company` | 依据官方文档适配，尚未实际运行 |
| 其他 AI | 「使用 crab-company」 | 通用接法：能读取 `~/.agents/skills` 中的 skill、能在本机运行 Python 即可，尚未逐一验证 |

- **由谁运行，谁就是主人。** 任务默认交给主人的子代理完成，另外几家作为外包，承接适合它们的任务。
- **整个部门或项目组可以交给另一家 AI。** 例如软件部由 ChatGPT 负责，其余由 Claude 负责。两边同时工作，各自执行、验收并使用自己的额度，进度和汇报集中在同一个看板。
- **随时更换。** 所有 AI 共用一份账本。今天用 ChatGPT 打开，明天用 Claude 打开，看到的是同一家公司、同样的进度。
- **额度分别计算。** 主人用到停线后停工，已允许外包的任务由其他 AI 接着完成。

各家的工具差异、首次使用需要允许的权限和守卫的安装方法，见 [hosts.md](skill/crab-company/references/zh/hosts.md)。

## 功能

<table>
<tr>
<td width="33%" valign="top"><b>🦀 合伙人统一对接</b><br>合伙人管理所有部门和项目。你只需要和它沟通，由它安排负责人。合伙人和部门只负责人事、看板与汇报，项目内的执行、测试和验收均由项目组完成。</td>
<td width="33%" valign="top"><b>🔍 先调研，后立项</b><br>已有成熟方案、没有改进空间的不立项。终止条件在开始前写明，之后不再更改。</td>
<td width="33%" valign="top"><b>👥 团队规模自适应</b><br>小项目由负责人独立完成，大项目再招聘员工、划分团队，结束后解散。</td>
</tr>
<tr>
<td valign="top"><b>🔁 自动推进</b><br>有额度、有任务就持续进行。某个项目等待你确认时，其他项目不受影响。</td>
<td valign="top"><b>📊 额度按项目分配</b><br>由你设定停线，例如每周最多使用 80%。停线以内按项目权重分配，其余额度留给你。</td>
<td valign="top"><b>🧾 执行与验收分离</b><br>每项任务由另一个 AI 检查，并记录检查内容和结果。默认三次未通过即上报。</td>
</tr>
<tr>
<td valign="top"><b>🧩 skill 即插件</b><br>把 skill 挂到部门，部门内的项目都会遵循，新项目自动继承。</td>
<td valign="top"><b>🤝 多家 AI 协作</b><br>Claude、ChatGPT、Gemini 都可以运行公司，也可以承接单项任务，或负责整个部门、项目组。标记为私密的项目不会外发。</td>
<td valign="top"><b>🌏 中英双语</b><br>看板、规则和命令同步切换。新增语言只需补充一份对照表和一套规则。</td>
</tr>
<tr>
<td valign="top"><b>🖼 一眼认出每个项目</b><br>自动采用项目文件夹里已有的图标和封面，也可以自行指定图片、表情或颜色。</td>
<td valign="top"><b>✍️ 待办即时答复</b><br>每件待办都可以点选选项或直接写下答复，「去完成」会带你到处理它的对话或网页。</td>
<td valign="top"><b>🗂 随时调整归属</b><br>项目可以更换部门，团队、对话和任务随之转移，并自动采用新部门的 skill。</td>
</tr>
</table>

### 一个看板，掌握所有项目

哪些事项等待你处理、哪些项目停滞、哪些存在严重问题，都可以在看板上直接看到。每个项目都有自己的图标和封面，以及独立的进度、人事和历史记录。

<p align="center"><img src="docs/images/zh/projects.webp" alt="项目页：每个项目一张带封面和图标的卡片，按是否需要你处理分组" width="92%"></p>
<p align="center">
  <img src="docs/images/zh/asks.webp" alt="待办页：每件待办都有选项、输入框和「去完成」按钮" width="49%">
  <img src="docs/images/zh/people.webp" alt="人事页，可展开的组织树，深色" width="49%">
</p>
<p align="center"><img src="docs/images/zh/flow.webp" alt="项目详情页，显示每一步的状态" width="92%"></p>

### 接入你的 skill

你已有的 skill 可以成为公司的工作规范。例如把写证明的 skill 挂到数学部，数学部之后的每个项目都会遵循它，无需重复说明。

- **三级挂载**：全公司、部门、单个项目。以离项目最近的设置为准，单个项目可以单独停用。
- **随时替换和停用**：替换时，新 skill 自动接到原来的位置；停用后，原来的位置仍会保留。
- **自动写入任务简报**：无论由哪家 AI 执行，动手之前都会先读取对应的 skill。
- 可以在看板上操作，也可以直接告诉合伙人「数学部以后都使用这个 skill」。

<p align="center"><img src="docs/images/zh/skills.webp" alt="插件页：每个 skill 挂在哪里、有多少项目在使用" width="92%"></p>

## 使用示例

| 你说 | 公司会 |
|---|---|
| 「今天有什么需要我处理的？」 | 列出最紧急的几件，并给出选项 |
| 「我想做一个……」 | 先调研，再请你决定是否立项 |
| 「打开看板」 | 打开看板应用（macOS），或在浏览器中打开 |
| 「把停线调到 60%」 | 立即生效 |
| 「游戏部以后都使用这个 skill」 | 应用到游戏部现有和未来的所有项目 |
| 「把这几个项目转到内容部」 | 团队、对话和任务一并转移，之后按内容部的规则执行 |
| 「用这张图作为项目封面」 | 更新看板，原图保持不变 |
| 「停止这个项目」 | 停工后由你决定：源码打包归档、放弃并把文件夹移到废纸篓，或移出公司、文件保持原样 |

现有项目不需要移动位置，登记所在文件夹即可。已有的对话也可以纳入管理：在用的继续使用，已按小组分工的项目整组进驻，旧对话转为顾问，自动写好交接并经过检查后，提醒你删除以释放空间。标题统一为「项目·岗位」，便于查找。如果进度已经记录在其他工具中，可以参考 [sources.md](skill/crab-company/references/zh/sources.md)，用十几行 Python 接入看板。[Mishu](https://github.com/T0nyN1/Mishu-skill) 已内置支持。

## 安全边界

- **付款、密码、验证码、银行卡和证件号，始终由你本人填写。**
- **个人信息每次填写前都需要授权，使用一次后失效。** 即使说过「以后都帮我填」，也只对当次有效。
- **对外操作需要当场确认**：发布、发送消息、永久删除、注册账号，都需要你在执行操作的对话中同意。
- **自动运行默认关闭**，总开关和项目开关同时打开后才会启用。
- **数据保存在本机。** 账本位于 `CrabProjects/company/`，看板服务只监听本机地址。你与 AI 的对话会发送给运行公司的那家服务商；任务外包给另一家时，该任务的内容也会发送给对方。

以上大多是写给 AI 的规则，依靠 AI 遵守。守卫脚本提供额外保护：拦截 AI 在网页和应用中输入银行卡号、证件号；输入手机号和邮箱前必须取得当次授权；禁止直接修改账本文件。

> [!IMPORTANT]
> 守卫通过匹配格式和命令工作，**无法识别姓名和地址，也可能被绕过，不能替代安全沙箱**。在 Claude 中，它默认只在使用本 skill 的对话中生效，如需覆盖所有对话，请按照 [setup.md](skill/crab-company/references/zh/setup.md) 添加一项设置。**在其他 AI 中，守卫需要手动安装**，方法见 [hosts.md](skill/crab-company/references/zh/hosts.md)。

## 架构

<p align="center"><img src="docs/images/zh/architecture.svg" alt="架构图：你和合伙人对话，合伙人管理部门，部门下有项目负责人和员工，skill 挂在部门上；所有记录经 co.py 写入账本，再显示到看板" width="100%"></p>

层级代表职责，并非每一层都对应一个常驻对话。部门在需要时启动，员工是完成任务后即结束的子代理，不会持续占用额度。权限、决策归属和可并行的任务数量均由 `co.py` 计算，不依赖 AI 的记忆。项目只使用 Python 标准库。

```
skill/crab-today、crab-new、crab-tell、crab-close、crab-shift    直达命令，内容取自下方的规则
skill/crab-company/
├── SKILL.md            入口：读取账本，按所选语言输出手册
├── references/         各岗位的规则，zh/ 和 en/ 各一套
└── scripts/
    ├── co.py           账本的唯一写入口
    ├── ai.py           各家 AI 的差异：识别、额度、外包命令
    ├── board.py        生成看板页面
    ├── looks.py        项目的图标和封面：查找、缩小、默认样式
    ├── wrapup.py       项目结束后的收尾：打包源码、移到废纸篓、解压恢复
    ├── app.py          看板的本机服务，只监听 127.0.0.1
    ├── guard.py        守卫脚本
    ├── lang.py         语言切换
    ├── lang.en.json    英文对照表
    ├── sources/        从其他工具读取进度，可自行扩展
    └── mac/            macOS 看板窗口
```

你的数据与代码分开存放，集中在一个可见的文件夹中，默认位于主目录，首次使用时可以指定其他位置：

```
CrabProjects/
├── company/            账本、看板、公告板、公司与部门的记忆
└── projects/<编号>/    每个项目的说明与人员、记忆、交接文件
    └── work/           项目本体，也可以保留在原来的位置
```

备份时复制整个文件夹即可。需要更换位置时，移动文件夹后运行 `co.py init --at <新位置>`。

## 已知限制

- 在 macOS 上开发和试用；Linux 目前只通过了自动测试，看板需在浏览器中打开；不支持 Windows。
- 各家 AI 的支持程度不同：Claude 最完整；ChatGPT 已验证主要流程，守卫的实际拦截尚未验证；Gemini 尚未实际运行。开启新对话、修改标题等操作，在部分 AI 中需要由你完成。
- 自动运行依赖 AI 桌面应用的定时任务，需要保持应用打开、电脑处于唤醒状态，目前只在 Claude 中试用过。
- 用量可以自动查询的有 Claude（桌面应用）和 ChatGPT，其他 AI 需要由你告知。
- 看板应用需要 macOS 和 Xcode 命令行工具，不满足条件时可使用浏览器。
- 外包需要对应 AI 的命令行工具，并由你登录一次。调用 ChatGPT 已经过实际验证，调用 Claude 和 Gemini 尚未验证。没有安装 Gemini 命令行工具时，需要授权 AI 操作电脑，或手动粘贴任务简报。
- 将整个项目组交给另一家 AI：由 ChatGPT 负责已在示例公司中完整验证，包括接收任务、执行和独立验收；由 Claude 或 Gemini 负责尚未验证。Gemini 不能从后台启动，需要保持它的对话打开。
- 「情报组」用于通过 Duet 从邮件和 Slack 收集线索，目前规则已完成，尚未经过实际接入验证。

## 参与开发

运行全部测试，约需二十秒：

```bash
python3 tests/run.py
```

使用账本的临时副本打开看板，操作不会影响真实数据：

```bash
python3 skill/crab-company/scripts/app.py --demo
```

新增语言：复制 `lang.en.json` 并翻译其中的译文，再参照 `references/en/` 翻译一套规则。

## 许可证

[MIT](LICENSE) © 2026 Yi Ni
