<p align="center"><img src="docs/images/icon.webp" alt="" width="96"></p>

# 螃蟹公司 crab-company

**简体中文** · [English](README.en.md)

**给一个人用的外包公司。** 你是甲方：说想要什么，定方向，最后验收。中间执行的事都归它：调研、立项、排计划、分工、动手做、互相检查、催进度。它能同时接很多个项目，每个项目都有自己的负责人。

<p align="center">
  <img src="docs/images/home-light.webp" alt="看板总览，浅色" width="49%">
  <img src="docs/images/home-dark.webp" alt="看板总览，深色" width="49%">
</p>

这是一个 [Claude Code](https://claude.com/claude-code) skill，只用 Python 标准库，数据全在你自己电脑上。

## 你和公司怎么分工

| 你 | 公司 |
|---|---|
| 说想要什么 | 先查有没有人做过、资源够不够，能做才立项 |
| 在选项里挑一个 | 拆任务、派人、动手做，做的人不能给自己验收 |
| 看成品，点「通过」或「要改」 | 带着你写的原因重做；一件活默认最多试三次，不行就上报 |
| 付款、登录、填身份信息，对外发布时点头 | 停在那一步等你，先去做别的项目 |
| 定每周最多用多少额度 | 在这个数以内，分给各个项目 |

## 一个项目从头到尾

1. **登记。** 你说清三件事：是什么、要什么结果、放哪个文件夹。
2. **查可行性。** 有没有人做过、缺口在哪；资源够不够；做得对不对由谁来判；什么情况就该停。没有缺口就不做，缺东西就出一道选择题问你。
3. **立项。** 定一个总负责人。小项目由负责人自己做，大一点加几个员工，再大就分团队。
4. **动手。** 打开「自动跑」，做完一件会自己想下一步，直到要你定，或者额度到线。
5. **收尾。** 做完就归档。碰到开工前写好的停止条件，公司会解散这个项目并告诉你，文件一个不删，你随时可以挽留。

## 同时管很多个项目

- **一个看板看全部。** 哪件等你、哪个停着没动、哪个有严重问题，打开就知道。常看的项目可以置顶，一直留在侧边栏里。
- **一个项目卡住，不耽误别的。** 等你点头的时候，公司去做其他项目。
- **额度按项目分。** 每个项目有权重，离自己该得的份额最远的先做。
- **已有的项目不用搬家。** 登记一下文件夹就行，看板会看它最近哪天动过。想连每一步进度也看到，照 [sources.md](skill/crab-company/references/sources.md) 接一下。
- **也能派活给 ChatGPT 和 Gemini。** 标了「内容不外传」的项目不会发给它们。

<p align="center"><img src="docs/images/flow.webp" alt="项目详情页，每一步做到哪" width="80%"></p>

## 装上

要有 [Claude Code](https://claude.com/claude-code) 和 Python 3.9 以上，macOS 或 Linux。Windows 用不了。

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

然后在 Claude Code 里输入 `/crab-company`。第一次会带你把现有的项目登记进来，几分钟就能看到自己的看板。

想先看看长什么样，不装也行：

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --open
```

里面是编出来的示例公司，关掉就没了。

## 平时怎么用

| 你说 | 它做 |
|---|---|
| 「今天有什么要我处理的」 | 挑最急的几件，每件给选项 |
| 「我想做一个……」 | 先查有没有人做过、资源够不够、谁来判对错，再问你做不做 |
| 「打开看板」 | 打开桌面上的看板 app（macOS），或者在浏览器里打开 |
| 「停线调到 60%」 | 马上生效 |
| 「这个项目别做了」 | 停工归档，文件一个不删，随时能挽留 |

<p align="center">
  <img src="docs/images/projects.webp" alt="项目页，按要不要你管分组" width="49%">
  <img src="docs/images/people.webp" alt="人事页，能展开的树" width="49%">
</p>

## 它不会做的事
- **付款、密码、验证码、银行卡、证件号永远你本人填。**
- **填个人信息一次一问，用完作废。** 说过「以后都帮我填」也只算那一次。
- **对外的事当场点头**：发布、发消息、永久删除、开账号，都要你在执行的那个对话里同意。
- **自动运行默认关着**，总开关和每个项目的开关都打开才会自己跑。

这些大多是写给 AI 的规矩，由它自己守。另外有一道守卫脚本兜底：AI 往网页或 App 里打银行卡号、证件号会被拦下，打手机号和邮箱要先有你这一次的授权，直接改账本文件也会被拦。

守卫的边界要说清楚：
- 默认只在用了这个 skill 的对话里生效。要管到所有对话，照 [setup.md](skill/crab-company/references/setup.md) 加一条设置。
- 它靠认格式和认命令，**认不出姓名和地址，换个写法就可能绕过去，不是安全沙箱**。

## 怎么搭的

```mermaid
flowchart LR
  U(("你")) <--> B["看板"]
  U <--> P["合伙人"]
  P --> D["部门"] --> L["项目负责人"] --> S["团队、员工"]
  D -.->|验收| S
  B & P & D & L & S -->|只能经过| C["co.py"] --> F[("账本<br/>~/.crab-company/")]
```

层级是职责，不是每层都开一个对话。部门叫到才来，员工是用完就散的子代理，所以不会白白占着额度。看板、权限、谁来定、现在能跑几件，都由 `co.py` 算，不靠 AI 记。

```
skill/crab-company/
├── SKILL.md          角色、铁律、命令速查
├── references/       各岗位的规矩：立项、权限、自动运行、登录、第一次用……
└── scripts/
    ├── co.py         唯一能写账本的工具
    ├── board.py      画看板    app.py  看板的本机服务，只听 127.0.0.1
    ├── guard.py      守卫钩子
    ├── sources/      从别的工具读进度，可以自己加
    └── mac/          macOS 看板窗口
```

已经用 [Mishu](https://github.com/T0nyN1/Mishu-skill) 管目标的，看板能直接读到进度。别的工具照 [sources.md](skill/crab-company/references/sources.md) 写十来行就能接上。

## 和同类比
让 AI 开公司的开源项目有不少，功能最全的是 [Paperclip](https://github.com/paperclipai/paperclip)。两者的出发点不一样：

| | Paperclip | 螃蟹公司 |
|---|---|---|
| 帮你做什么 | 开一家公司，AI 当员工 | 当甲方，把手上的一堆项目包出去 |
| 围着什么转 | 公司的目标 | 每个项目自己的目标 |
| 开一个项目 | 建好就能用 | 先查可行性，过了才立项 |
| 怎么跑 | 单独的平台，能多人用，能接很多种 AI，按花费设预算 | 一个 skill，不用另开服务，按订阅的每周额度设停线 |

想要完整的平台，或者要和别人一起用，选 Paperclip。

## 现在的限制
- 看板和规矩只有中文。
- 自动运行靠 Claude 桌面 App 的定时任务，App 开着、电脑醒着才跑；用量也要桌面 App 才能自动查。
- 看板 app 要 macOS 和 Xcode 命令行工具，没有就用浏览器开。
- Gemini 没有接命令行，要你同意它操作电脑，或者自己把简报贴过去。

## 改它

```bash
python3 tests/run.py
```
```bash
python3 skill/crab-company/scripts/app.py --demo
```

`--demo` 用的是你账本的临时副本，随便点。

## 许可证
[MIT](LICENSE) © 2026 Yi Ni
