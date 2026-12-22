<p align="center"><img src="docs/images/zh/banner.svg" alt="CRAB COMPANY：给一个人用的外包公司。你点头，它干活。" width="100%"></p>

<p align="center">
  <b>简体中文</b> · <a href="README.en.md">English</a>
  &nbsp;｜&nbsp;
  <a href="#装上">装上</a> · <a href="#公司里有什么">有什么</a> · <a href="#把你的-skill-装进公司">装 skill</a> · <a href="#它不会做的事">安全</a> · <a href="#怎么搭的">怎么搭的</a>
</p>

<p align="center">
  <a href="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml"><img src="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml/badge.svg" alt="自动测试"></a>
  <img src="https://img.shields.io/badge/Claude_Code-skill-d97757" alt="Claude Code skill">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9 以上">
  <img src="https://img.shields.io/badge/依赖-0-0f8a5f" alt="没有第三方依赖">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-4a1fd6" alt="MIT 许可证"></a>
</p>

<h1 align="center">把手上的一堆项目，全包出去</h1>

<p align="center">
想做的游戏、写到一半的脚本、每周一期的视频、下个月要搬的家。<br>
螃蟹公司同时接下它们：查可行性、立项、派人、动手做、互相检查、催进度。<br>
<b>你是甲方，只管说要什么、拍板、验收。</b>
</p>

<p align="center"><img src="docs/images/zh/demo.webp" alt="看板演示：答复两件待办并提交，看项目进度、人事和插件，最后切到深色" width="92%"></p>

|  | 步骤 | 比如 |
|---|---|---|
| **01** | 说想要什么 | 「我想做一个三分钟一局的跑酷小游戏」 |
| **02** | 拍板 | 公司先查有没有人做过、缺什么、谁来判对错，再出一道选择题问你做不做 |
| **03** | 去忙别的 | 负责人拆任务、派活、验收，看板上只留下非你不可的那几件 |

## 适合你，如果

- ✅ 手上同时有好几个不相干的项目，常常忘了哪个做到哪
- ✅ 开了一堆 Claude Code 对话，自己成了那个来回传话的人
- ✅ 每周额度总有剩，或者总是不够，想让它按轻重自己分
- ✅ 愿意放手让 AI 做，但付款、发布、个人信息必须自己说了算
- ❌ 只有一个项目、一个对话就够用。那直接用 Claude Code 就好

## 装上

要有 [Claude Code](https://claude.com/claude-code) 和 Python 3.9 以上，macOS 或 Linux。

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

然后在 Claude Code 里输入 `/crab-company`。第一次会带你把现有的项目登记进来，看板马上就有东西看。

**不装也能先逛逛。** 下面这条打开一家编出来的示例公司，随便点，关掉就没了：

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --open
```

## 公司里有什么

<table>
<tr>
<td width="33%" valign="top"><b>🦀 一位合伙人</b><br>替你管所有部门和项目。你只跟它说话，它去找对的人。</td>
<td width="33%" valign="top"><b>🔍 先调研再立项</b><br>没有缺口就不做。什么情况该停，开工前写好，之后不改。</td>
<td width="33%" valign="top"><b>👥 规模自己定</b><br>小项目负责人一个人做，大了再招员工、分团队，做完就散。</td>
</tr>
<tr>
<td valign="top"><b>🔁 自己接着做</b><br>有额度、有活就往下走。一个项目在等你，别的照常推进。</td>
<td valign="top"><b>📊 额度按项目分</b><br>你定停线，比如每周最多用 80%。停线以内按每个项目的权重分，剩下的留给你。</td>
<td valign="top"><b>🧾 做的人不验收</b><br>每件活另派人检查，写明跑了什么、看到什么。三次不过就上报。</td>
</tr>
<tr>
<td valign="top"><b>🧩 skill 当插件</b><br>挂到一个部门，部门里的项目全照它做，新立的也自动带上。</td>
<td valign="top"><b>🤝 不止 Claude</b><br>活也能派给 ChatGPT（Codex）和 Gemini。标了不外传的项目不会发出去。</td>
<td valign="top"><b>🌏 中文和英文</b><br>看板、规矩、命令一起切。加别的语言就是多一份对照表。</td>
</tr>
</table>

### 一个看板，看到所有项目

哪件等你、哪个停着没动、哪个有严重问题，打开就知道。每个项目点进去，都有自己的进度、人事和记录。

<p align="center">
  <img src="docs/images/zh/projects.webp" alt="项目页，按要不要你管分组" width="49%">
  <img src="docs/images/zh/people.webp" alt="人事页，能展开的树，深色" width="49%">
</p>
<p align="center"><img src="docs/images/zh/flow.webp" alt="项目详情页，每一步做到哪" width="92%"></p>

### 把你的 skill 装进公司

你平时攒的 skill，挂上去就成了公司的做法。比如把写证明的 skill 挂在数学部，以后数学部立的每个项目都照它来，不用每次交代。

- **三个地方能挂**：全公司、部门、单个项目。离项目最近的说了算，所以某个项目可以单独不用。
- **随时换、随时停。** 换一个，旧的挂在哪，新的就接到哪。停用了也记得原来挂在哪。
- **派活时自动写进简报。** Claude 会先加载它，ChatGPT 会先读那份文件。
- 在看板上点，或者直接说「数学部以后都用这个 skill」。

<p align="center"><img src="docs/images/zh/skills.webp" alt="插件页：每个 skill 挂在哪、几个项目带着它" width="92%"></p>

## 平时怎么用

| 你说 | 它做 |
|---|---|
| 「今天有什么要我处理的」 | 挑最急的几件，每件给选项 |
| 「我想做一个……」 | 先调研，再问你做不做 |
| 「打开看板」 | 打开桌面上的看板 app（macOS），或者在浏览器里打开 |
| 「停线调到 60%」 | 马上生效 |
| 「游戏部以后都用这个 skill」 | 挂上，现有的和以后的项目都带着它 |
| 「这个项目别做了」 | 停工归档，文件一个不删，随时能挽留 |

已有的项目不用搬家，登记一下文件夹就行。已经在别的工具里记进度的，照 [sources.md](skill/crab-company/references/zh/sources.md) 写十来行就能接到看板上，[Mishu](https://github.com/T0nyN1/Mishu-skill) 自带就能接。

## 它不会做的事

- **付款、密码、验证码、银行卡、证件号，永远你本人填。**
- **填个人信息一次一问，用完作废。** 说过「以后都帮我填」也只算那一次。
- **对外的事当场点头**：发布、发消息、永久删除、开账号，都要你在执行的那个对话里同意。
- **自动运行默认关着**，总开关和项目自己的开关都打开才会自己跑。
- **数据只在你电脑上。** 账本是一个文件夹 `~/.crab-company/`，看板只听本机。派活给 ChatGPT 或 Gemini 时，那件活的内容会发给对应的那一家。

这些大多是写给 AI 的规矩，由它自己守。另外有一道守卫脚本兜底：AI 往网页或 App 里打银行卡号、证件号会被拦下，打手机号和邮箱要先有你这一次的授权，直接改账本文件也会被拦。

> [!IMPORTANT]
> 守卫靠认格式和认命令，**认不出姓名和地址，换个写法就可能绕过去，不是安全沙箱**。它默认只在用了这个 skill 的对话里生效，要管到所有对话，照 [setup.md](skill/crab-company/references/zh/setup.md) 加一条设置。

## 怎么搭的

```mermaid
flowchart LR
  U(("你")) <--> B["看板"]
  U <--> P["合伙人"]
  P --> D["部门"] --> L["项目负责人"] --> S["团队、员工"]
  D -.->|验收| S
  K[["你的 skill"]] -.->|挂上| D
  B & P & D & L & S -->|只能经过| C["co.py"] --> F[("账本<br/>~/.crab-company/")]
```

层级是职责，不是每层都开一个对话。部门叫到才来，员工是用完就散的子代理，不会白白占着额度。权限、谁来定、现在能跑几件，都由 `co.py` 算，不靠 AI 记。只用 Python 标准库，没有要装的包。

```
skill/crab-company/
├── SKILL.md          入口：读账本，按你的语言打印手册
├── references/       各岗位的规矩，zh/ 和 en/ 各一套
└── scripts/
    ├── co.py         唯一能写账本的工具
    ├── board.py      画看板    app.py  看板的本机服务，只听 127.0.0.1
    ├── lang.py       中英切换  lang.en.json  英文对照表
    ├── guard.py      守卫钩子
    ├── sources/      从别的工具读进度，可以自己加
    └── mac/          macOS 看板窗口
```

## 现在的限制

- 在 macOS 上做的、试的。Linux 只跑过自动测试，看板在浏览器里开。Windows 用不了。
- 自动运行靠 Claude 桌面 App 的定时任务，App 开着、电脑醒着才跑；用量也要桌面 App 才能自动查。
- 看板 app 要 macOS 和 Xcode 命令行工具，没有就用浏览器开。
- Gemini 没有接命令行，要你同意它操作电脑，或者自己把简报贴过去。
- 从邮件和 Slack 收线索的「情报组」（Duet）写好了规矩，还没有实际接通过。

## 改它

跑测试（90 项，几秒钟）：

```bash
python3 tests/run.py
```

用你账本的临时副本打开看板，随便点：

```bash
python3 skill/crab-company/scripts/app.py --demo
```

想加一种语言：抄一份 `lang.en.json` 改右边，再照 `references/en/` 翻一套规矩。

## 许可证

[MIT](LICENSE) © 2026 Yi Ni
