<p align="center"><img src="docs/images/zh/banner.svg" alt="CRAB COMPANY：面向个人的外包公司。你来决策，它来执行。" width="100%"></p>

<p align="center">
  <a href="README.md">English</a> · <b>简体中文</b>
  &nbsp;｜&nbsp;
  <a href="#安装">安装</a> · <a href="#功能">功能</a> · <a href="#接入你的-skill">接入 skill</a> · <a href="#安全边界">安全边界</a> · <a href="#架构">架构</a>
</p>

<p align="center">
  <a href="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml"><img src="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml/badge.svg" alt="自动测试"></a>
  <img src="https://img.shields.io/badge/Claude_Code-skill-d97757" alt="Claude Code skill">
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

<p align="center"><img src="docs/images/zh/demo.webp" alt="看板演示：答复两件待办并提交，查看项目进度、人事和插件，最后切换到深色" width="92%"></p>

|  | 步骤 | 示例 |
|---|---|---|
| **01** | 提出需求 | 「我想做一个三分钟一局的跑酷小游戏」 |
| **02** | 确认立项 | 公司先调研有没有同类作品、缺少哪些资源、由谁判断成果，再以选择题的形式请你决定 |
| **03** | 验收成果 | 负责人拆分任务、分派、检查，看板上只留下需要你决定的事项 |

## 适合谁

- ✅ 同时进行多个互不相关的项目，难以掌握每个项目的进展
- ✅ 开着许多 Claude Code 对话，需要自己在它们之间传递信息
- ✅ 每周额度经常用不完或不够用，希望按优先级自动分配
- ✅ 愿意让 AI 完成执行工作，但付款、发布和个人信息必须由自己决定
- ❌ 只有一个项目，一个对话就能完成。这种情况直接使用 Claude Code 更合适

## 安装

需要 [Claude Code](https://claude.com/claude-code) 和 Python 3.9 及以上版本，支持 macOS 和 Linux。

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

安装后在 Claude Code 中输入 `/crab-company`。首次使用时，它会引导你登记现有项目，完成后即可在看板上查看。

**无需安装也可以体验。** 下面的命令会打开一家虚构的示例公司，可以任意操作，关闭后数据自动清除：

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --open
```

## 功能

<table>
<tr>
<td width="33%" valign="top"><b>🦀 合伙人统一对接</b><br>合伙人管理所有部门和项目。你只需要和它沟通，由它安排负责人。</td>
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
<td valign="top"><b>🤝 支持多家 AI</b><br>任务也可以分派给 ChatGPT（Codex）和 Gemini。标记为私密的项目不会外发。</td>
<td valign="top"><b>🌏 中英双语</b><br>看板、规则和命令同步切换。新增语言只需补充一份对照表和一套规则。</td>
</tr>
</table>

### 一个看板，掌握所有项目

哪些事项等待你处理、哪些项目停滞、哪些存在严重问题，都可以在看板上直接看到。每个项目都有独立的进度、人事和历史记录。

<p align="center">
  <img src="docs/images/zh/projects.webp" alt="项目页，按是否需要你处理分组" width="49%">
  <img src="docs/images/zh/people.webp" alt="人事页，可展开的组织树，深色" width="49%">
</p>
<p align="center"><img src="docs/images/zh/flow.webp" alt="项目详情页，显示每一步的状态" width="92%"></p>

### 接入你的 skill

你已有的 skill 可以成为公司的工作规范。例如把写证明的 skill 挂到数学部，数学部之后的每个项目都会遵循它，无需重复说明。

- **三级挂载**：全公司、部门、单个项目。以离项目最近的设置为准，单个项目可以单独停用。
- **随时替换和停用**：替换时，新 skill 自动接到原来的位置；停用后，原来的位置仍会保留。
- **自动写入任务简报**：Claude 会先加载 skill，ChatGPT 会先阅读对应文件。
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
| 「停止这个项目」 | 停止并归档，不删除任何文件，之后可以恢复 |

现有项目不需要移动位置，登记所在文件夹即可。已有的对话也可以纳入管理：在用的继续使用，已按小组分工的项目整组进驻，旧对话转为顾问，自动写好交接并经过检查后，提醒你删除以释放空间。标题统一为「项目·岗位」，便于查找。如果进度已经记录在其他工具中，可以参考 [sources.md](skill/crab-company/references/zh/sources.md)，用十几行 Python 接入看板。[Mishu](https://github.com/T0nyN1/Mishu-skill) 已内置支持。

## 安全边界

- **付款、密码、验证码、银行卡和证件号，始终由你本人填写。**
- **个人信息每次填写前都需要授权，使用一次后失效。** 即使说过「以后都帮我填」，也只对当次有效。
- **对外操作需要当场确认**：发布、发送消息、永久删除、注册账号，都需要你在执行操作的对话中同意。
- **自动运行默认关闭**，总开关和项目开关同时打开后才会启用。
- **数据保存在本机。** 账本位于 `CrabProjects/company/`，看板服务只监听本机地址。任务分派给 ChatGPT 或 Gemini 时，该任务的内容会发送给对应的服务商。

以上大多是写给 AI 的规则，依靠 AI 遵守。守卫脚本提供额外保护：拦截 AI 在网页和应用中输入银行卡号、证件号；输入手机号和邮箱前必须取得当次授权；禁止直接修改账本文件。

> [!IMPORTANT]
> 守卫通过匹配格式和命令工作，**无法识别姓名和地址，也可能被绕过，不能替代安全沙箱**。它默认只在使用本 skill 的对话中生效。如需覆盖所有对话，请按照 [setup.md](skill/crab-company/references/zh/setup.md) 添加一项设置。

## 架构

<p align="center"><img src="docs/images/zh/architecture.svg" alt="架构图：你和合伙人对话，合伙人管理部门，部门下有项目负责人和员工，skill 挂在部门上；所有记录经 co.py 写入账本，再显示到看板" width="100%"></p>

层级代表职责，并非每一层都对应一个常驻对话。部门在需要时启动，员工是完成任务后即结束的子代理，不会持续占用额度。权限、决策归属和可并行的任务数量均由 `co.py` 计算，不依赖 AI 的记忆。项目只使用 Python 标准库。

```
skill/crab-company/
├── SKILL.md            入口：读取账本，按所选语言输出手册
├── references/         各岗位的规则，zh/ 和 en/ 各一套
└── scripts/
    ├── co.py           账本的唯一写入口
    ├── board.py        生成看板页面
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
- 自动运行依赖 Claude 桌面应用的定时任务，需要保持应用打开、电脑处于唤醒状态。自动查询用量同样需要桌面应用。
- 看板应用需要 macOS 和 Xcode 命令行工具，不满足条件时可使用浏览器。
- Gemini 暂不支持命令行调用，需要授权 AI 操作电脑，或手动粘贴任务简报。
- 「情报组」用于通过 Duet 从邮件和 Slack 收集线索，目前规则已完成，尚未经过实际接入验证。

## 参与开发

运行全部 90 项测试，约需几秒：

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
