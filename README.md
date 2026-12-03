# prompt-lint · 提示词规范检查器

用一份可配置的规则表，批量检查提示词里那些会让生成结果跑偏的写法——风格词冲突、正负面混淆、景别缺失、时长对不上、指代不清——输出带定位和修改建议的表格，也能直接生成「修好的版本」。

纯标准库、一条命令跑、不联网、不调用任何模型：它只判断「这份提示词能不能过你那套规范」。

内置的是一套电影分镜 / 图生视频规则（ruleset），你可以用同样的 JSON 结构写自己领域的规则：UI 生成、商品图、漫画分镜、3D 渲染都行——判定逻辑不变，换的是词表、阈值和输出措辞。

```
× 错误（7）
  [林默] R7: 缺下装
      → 补裤/裙的款式与颜色
  [林默] R8: 出现面部细节 ['嘴唇', '鼻梁']
      → 删掉具体五官描写，只保留"脸型/眼型/眉毛"这类风格化层级
  [老城区巷口] R13: 场景里出现人物指代 ['他', '人影']
      → 把人物从场景贴图里去掉，人放进单独的角色层

! 警告（9）
  …

共 16 项：错误 7 / 警告 9 / 提示 0
```

---

## 一、为什么会有这个东西

批量出图 / 出片时，最耗时间的不是写提示词，是**反复返工**：

- 角色卡漏写鞋，模型每次给的脚都不一样；
- 场景里顺手写了「他站在那里」，出图就多一个模糊人影，空镜头废掉；
- 道具写了「手持」，生成的手指永远不对；
- 负面词里写了「3D、写实」，正面描述又写了「厚涂、写实」，一张图两个风格打架；
- 分段连着三段都是中景，剪出来像静止画面；
- 视频参数写了 8 秒，而模型只支持 5 / 10 秒。

这些都不是审美问题，是**能写进规则的硬约束**。人眼一天审 200 条一定会漏，机器一条都不会漏。这个工具把那套规范固化成可执行检查，接在「模型输出 → 人工确认」之间，一次拦掉大部分废稿。

上面这些例子本身属于**内置影视 ruleset** 的语义；同一套引擎换一份词表，就能检查「UI 提示词里暗黑和浅色主题混写」「图标没写尺寸和格式」「动效时长不在设计规范内」这类问题——见 [写自己的 ruleset](#五写自己的-ruleset)。

## 二、安装与运行

不需要安装，Python 3.9+ 即可：

```bash
git clone https://github.com/MJJ01282007/prompt-lint.git
cd prompt-lint

python -m promptlint check examples/story-bad.json     # 结构化检查
python -m promptlint check examples/story-good.json
echo "赛璐璐平涂，画面加文字水印" | python -m promptlint check-text   # 纯文本模式
```

也可以直接跑入口文件：

```bash
python prompt_lint.py check examples/story-bad.json
```

Windows 下没有 Python 环境时，把 `python` 换成 `py` 即可。

## 三、两种输入模式

### 3.1 结构化模式：`check`

接受一个 JSON 对象，里面可以只放其中任意一部分，缺的部分自动跳过：

```json
{
  "assets": [
    {
      "id": "C01",
      "type": "char | scene | prop | fx",
      "name": "林默·夜行装",
      "aliases": "林默,小默",
      "desc_zh": "成年男性……米白色宽松针织开衫作上装，深灰直筒长裤作下装，黑色低帮皮鞋……",
      "negative": "3D, 写实, 多余手指",
      "style_lock": "2D 国漫赛璐璐",
      "episodes": [1, 2, 3]
    }
  ],
  "shots": [
    { "no": 1, "shot_size": "远景", "dur": 3, "desc": "雨夜巷口全貌" }
  ],
  "total_sec": 15,
  "video": { "text": "雨夜巷口，人物静止", "move": "缓慢推镜", "duration": 5 }
}
```

- `assets`：资产表，`type` 决定跑哪一组必填项（角色 / 场景 / 道具 / 特效）。
- `shots` + `total_sec`：分段表与总时长。`shots` 在内置影视 ruleset 里叫「分镜表」，`shot_size` 是景别；换领域后它可以是版式、页序、镜头层级，判定只看值在不在 `shot_size` 白名单里。
- `video`：单条生成参数（运镜、时长、叠加元素）。

字段名兼容 `desc_zh` 与 `desc` 两种写法；`type` 缺省按 `char` 处理。

### 3.2 纯文本模式：`check-text`

手上只有一句提示词、没有 JSON 结构时用这个——**不检查任何结构，只对一段文字跑词表规则**，输出命中的规则编号和建议。这是最容易被非影视用户用上的入口。

```bash
# 从 stdin 读
echo "写实照片质感，画面右上角加文字水印，人物奔跑" | python -m promptlint check-text

# 从文件读（可以一次给多个）
python -m promptlint check-text prompt.txt
python -m promptlint check-text a.txt b.txt --json
```

```
检查：stdin

× 错误（1）
  R9: 出现写实/三维类词 ['写实', '照片']
      → 换成风格化描述，例如 "赛璐璐上色、平涂阴影"

! 警告（2）
  X1: 提示词里出现文字/水印类词 ['文字', '水印']
      → 正片提示词里不要出现这些词，字幕后期加
  R2: 含高幅度动作 ['奔跑']，短片段容易崩
      → 拆成两段，或用"缓慢"类副词降速

共 3 项：错误 1 / 警告 2 / 提示 0
```

退出码 1（有 `bad`），可以直接当 CI 门禁用；只想看不拦就把 `|| true` 加上。

会跑的规则：R9 风格冲突词、R21 互斥词对、R8 细节过深词、R13 人物指代、R16 人身 / 持有动作、X1 叠加元素、R2 高幅度动作、R6 字数上限（`text` 阈值）。「不要出现文字水印」这类否定分句会先被剥掉，不会误报。

## 四、规则一览

内置影视 ruleset 的规则编号是**稳定契约**：R2/R3/R5–R9/R11–R20/X1 的语义不会再改（老配置里可能已经引用了 `R9`），新增能力只加新编号。

| 编号 | 级别 | 对象 | 判定 |
|---|---|---|---|
| R2 | warn | 资产 / 文本 | 名称汉字数 < `name_min_han`；或含「奔跑 / 打斗 / 大幅转身 / 跳跃」等高幅动作 |
| R3 | warn | 资产 | `aliases` 用了中文逗号（`，` `、`），应为英文逗号 |
| R5 | bad | 资产 | `name` 或 `desc_zh` 为空 |
| R6 | warn | 资产 / 文本 | 描述超过建议字数上限（角色 200 / 场景 140 / 道具 140 / 纯文本 800） |
| R7 | bad | 角色 | 缺 `upper` / `lower` / `shoe` 三组必填项之一（内置语义为上衣、下装、鞋履） |
| R8 | bad | 角色 / 文本 | 出现 `bad_face` 里的细节词（内置语义为五官细节） |
| R9 | bad | 资产 / 文本 | 出现 `bad_style` 里的风格冲突词 |
| R11 | warn | 角色 | 出现 `hair_black` 里的词且没有「渐变」（置空 `hair_black` 可关闭） |
| R12 | warn | 资产 | `negative` 为空 |
| R13 | bad | 场景 / 文本 | 出现 `human_in_scene` 里的人物指代 |
| R14 | bad | 场景 | 缺 `time_word`（内置语义为时间 / 光影） |
| R15 | warn | 场景 | 缺 `space_word` 且描述过短（内置语义为空间类型） |
| R16 | bad | 道具 / 文本 | 出现 `hand_in_prop`（内置语义为人体 / 持有动作） |
| R17 | warn | 道具 | 缺 `material` 或 `state` |
| R18 | bad | 分段 | `shot_size` 不在白名单（内置：大远景 / 远景 / 全景 / 中景 / 近景 / 特写 / 大特写） |
| R18 | warn | 分段 | 与上一段 `shot_size` 重复 |
| R19 | warn | 分段 | 时长合计与总时长偏差超过 max(`dur_min_abs`, `dur_tolerance`)；或 `dur` 不是数字 |
| R20 | bad | video | `move` 不在 `move_white` 白名单；或 `duration` 不在 `dur_allowed` |
| X1 | warn | video / 文本 | 提示词里出现 `overlay_word`（内置语义为文字 / 字幕 / 水印 / logo） |
| R21 | bad | 资产 / 文本 | `conflict_pairs` 里的一对词同时出现（默认不启用） |

两个容易踩的坑，已经处理好了：

- `negative` 字段**不参与** R9 的正向词检查——负面词里本来就该写「3D、写实」，那是正确用法。
- `video.text` / `check-text` 里「不要出现文字水印」这种否定分句会先被剥掉再检查，不会误报 X1。

## 五、写自己的 ruleset

一个 ruleset 就是一份 JSON，**只写想改的键，没写的保持默认**；值是数组 / 对象时整体替换而不是追加——想加词就把默认词一起抄进去，然后在后面加自己的。

```bash
python -m promptlint check --rules examples/rules-ui.json examples/ui-bad.json
python -m promptlint check-text --rules examples/rules-ui.json prompt.txt
python -m promptlint rules --rules examples/rules-ui.json   # 看合并后的最终规则
```

### 5.1 词表字段

| 键 | 作用 | 命中规则 |
|---|---|---|
| `bad_style` | 与目标风格冲突的写法 | R9 |
| `bad_face` | 细节层级过深的词 | R8 |
| `human_in_scene` | 不该出现在纯场景里的人物指代 | R13 |
| `hand_in_prop` | 不该出现在独立物件里的人体 / 持有动作 | R16 |
| `upper` / `lower` / `shoe` | 角色资产的三个必填组 | R7 |
| `time_word` | 场景的时间 / 光影锚点 | R14 |
| `space_word` | 场景的空间类型锚点 | R15 |
| `material` / `state` | 道具的材质 / 状态锚点 | R17 |
| `shot_size` | 分段白名单（景别、版式、页序都行） | R18 |
| `move_white` | 运镜 / 动效白名单 | R20 |
| `risky_action` | 高幅度动作 / 高干扰效果 | R2 |
| `overlay_word` | 不该写进画面提示词的叠加元素 | X1 |
| `hair_black` | 纯黑发色词，内置影视专用，置 `[]` 即关闭 | R11 |
| `conflict_pairs` | 互斥词对，两侧同现即冲突，如 `[["拟物","扁平"]]` | R21 |
| `labels` | 输出里的**概念名与建议措辞**，逐字段合并 | — |

> `shot_size`（景别）、`move_white`（运镜）、`time_word`（时间/光影）这些**是影视 ruleset 的概念**，不是引擎的内置假设。换领域就是把它们换成你那行的词：版式、动效、明暗主题、断点……

### 5.2 阈值字段（`LIMITS`）

| 键 | 默认 | 作用 |
|---|---|---|
| `char` / `scene` / `prop` / `fx` | 200 / 140 / 140 / 140 | 各类资产描述字数上限（R6） |
| `text` | 800 | 纯文本模式单段字数上限（R6） |
| `name_min_han` | 4 | 资产名最少汉字数（R2） |
| `dur_allowed` | `[5, 10]` | 允许的片段时长列表（R20） |
| `dur_tolerance` | 0.1 | 分段合计与总时长的相对容差（R19） |
| `dur_min_abs` | 2 | 相对容差的绝对下限，秒（R19） |

### 5.3 措辞字段（`labels`）

判定逻辑固定，但输出文案里出现的「上装」「景别」「运镜」属于影视 ruleset。`labels` 让你把这些概念名和修改建议换成本领域的说法，**逐字段合并**（只写 `name` 或只写 `hint` 都行）：

```json
"labels": {
  "lower": {"name": "配色", "hint": "补主色与中性色，例如 \"主色靛蓝 + 中性灰\""},
  "shot":  {"name": "版式"}
}
```

可用的键：`upper` `lower` `shoe` `face` `style` `negative` `scene_human` `time` `space` `hand` `material` `state` `shot` `move` `overlay` `risky`。

### 5.4 一个非影视的例子：UI 提示词检查

`examples/rules-ui.json` 把整套词表换成 UI / 设计系统的措辞，用来审「扁平设计系统」的生成提示词：

| 内置概念 | UI ruleset 里变成 |
|---|---|
| 上装 / 下装 / 鞋履（R7） | 布局结构 / 配色 / 圆角间距 |
| 面部细节（R8） | 拟物细节（高光渐变、内阴影、金属反光） |
| 场景人物指代（R13） | 背景里的真人 / 头像 |
| 道具持有动作（R16） | 静态素材里写悬停 / 点击态 |
| 景别（R18） | 版式（首屏 / 弹窗 / 抽屉 / 卡片） |
| 运镜（R20） | 动效（淡入 / 滑入 / 缩放） |
| 时间 / 光影（R14） | 明暗主题（浅色 / 深色 / 对比度） |
| `conflict_pairs` | `暗黑 ↔ 浅色`、`拟物 ↔ 扁平`、`3D ↔ 扁平` |

```json
{
  "bad_style": ["拟物", "新拟态", "玻璃拟", "3d", "写实", "浮雕", "材质贴图"],
  "bad_face": ["高光渐变", "内阴影", "投影细节", "金属反光"],
  "human_in_scene": ["真人", "人像", "头像", "模特"],
  "hand_in_prop": ["悬停", "hover", "点击态", "拖拽"],
  "upper": ["栅格", "网格", "flex", "横向排列", "两栏", "卡片列表"],
  "lower": ["主色", "辅色", "品牌色", "中性色", "配色", "色板"],
  "shoe": ["圆角", "间距", "留白", "阴影", "描边"],
  "shot_size": ["全屏", "首屏", "弹窗", "抽屉", "卡片", "侧栏"],
  "move_white": ["淡入", "淡出", "滑入", "缩放", "静止", "位移"],
  "conflict_pairs": [["暗黑", "浅色"], ["拟物", "扁平"], ["3d", "扁平"]],
  "hair_black": [],
  "name_min_han": 2,
  "dur_allowed": [0.2, 0.3, 0.5],
  "labels": {"lower": {"name": "配色", "hint": "补主色与中性色"}}
}
```

真实输出（`examples/ui-bad.json`，节选）：

```
× 错误（8）
  [登录页] R7: 缺配色
      → 补主色与中性色，例如 "主色靛蓝 + 中性灰"
  [登录页] R8: 出现拟物细节词 ['高光渐变', '内阴影']
      → 删掉高光渐变/内阴影这类细节，改成扁平色块 + 描边
  [登录页] R9: 出现与扁平设计冲突的风格词 ['拟物', '写实', '材质贴图']
      → 换成扁平设计系统的说法，或放进负面提示
  [登录页] R21: 风格冲突：'暗黑' 与 '浅色' 同时出现
      → 二选一，混写会让模型在两种风格之间摇摆
  [段3] R18: 版式不合规：'海报'
      → 只用：全屏 / 首屏 / 弹窗 / 抽屉 / 卡片 / 侧栏 / 页签
```

## 六、真实输出

### 6.1 单文件检查

```
$ python -m promptlint check examples/story-bad.json

检查：story-bad.json

× 错误（7）
  [林默] R7: 缺下装
      → 补裤/裙的款式与颜色
  [林默] R7: 缺鞋履
      → 补鞋型，避免生成时脚部随机发挥
  [林默] R8: 出现面部细节 ['嘴唇', '鼻梁']
      → 删掉具体五官描写，只保留"脸型/眼型/眉毛"这类风格化层级
  [林默] R9: 出现写实/三维类词 ['写实', '厚涂']
      → 换成风格化描述，例如 "赛璐璐上色、平涂阴影"
  [老城区巷口] R13: 场景里出现人物指代 ['他', '人影']
      → 把人物从场景贴图里去掉，人放进单独的角色层
  [旧雨伞] R16: 道具里出现人体或持有动作 ['手持']
      → 道具图只画物件本身，不要出现手和佩戴动作
  [video] R20: 时长 8 不在允许值 [5, 10]
      → 生成片段统一取 5 / 10

! 警告（9）
  …

共 16 项：错误 7 / 警告 9 / 提示 0
```

### 6.2 多文件汇总

```
$ python -m promptlint check examples/story-bad.json examples/story-good.json

+-----------------+-------+------+------+------+
| 文件            | 结论  | 错误 | 警告 | 字符 |
+-----------------+-------+------+------+------+
| story-bad.json  | × bad | 7    | 9    | 766  |
| story-good.json | ✓ ok  | 0    | 0    | 973  |
+-----------------+-------+------+------+------+

共 2 个文件：1 个不通过，0 个有警告，1 个通过
```

### 6.3 机器可读

```bash
python -m promptlint check story.json --json
python -m promptlint check-text prompt.txt --json
```

```json
{
  "source": "story-bad.json",
  "grade": "bad",
  "count": 16,
  "issues": [
    {
      "level": "warn",
      "code": "R2",
      "where": "林默",
      "msg": "名称仅 2 个汉字（规范要求 ≥4）",
      "hint": "名字太短不利于角色一致性，建议补足到 4 字以上"
    }
  ]
}
```

### 6.4 修复提示词：接回模型自动重试

```bash
python -m promptlint check story.json --fix > fix.txt
```

输出形如：

```
你上一次的输出没有通过机器检查，请逐条修正后重新输出**完整** JSON；不要只输出改动部分，不要解释原因。

不通过项：
- [warn] R2（林默）: 名称仅 2 个汉字（规范要求 ≥4）；建议：名字太短不利于角色一致性，建议补足到 4 字以上
- [bad] R7（林默）: 缺下装；建议：补裤/裙的款式与颜色
…

上一次的输出：
{ ... }
```

把它原样拼到下一次请求里，就能形成「生成 → 体检 → 带错误清单重试」的闭环：

```python
import json
from promptlint import check_story, grade, repair_prompt

raw = call_your_llm(prompt)          # 你自己的生成逻辑
data = json.loads(raw)
issues = check_story(data)
if grade(issues) != 'ok':
    raw = call_your_llm(prompt + repair_prompt(issues, raw))
```

## 七、退出码

| 码 | 含义 |
|---|---|
| 0 | 全部通过（有 warn 也算 0，除非加了 `--strict`） |
| 1 | 至少一个文件出现 `bad`，或 `--strict` 下有 warn |
| 2 | 文件不存在 / JSON 解析失败 / 读不到输入 |

`check` 与 `check-text` 都是同一套退出码，可以直接挂到 CI 或 pre-commit 上：

```bash
python -m promptlint check assets.json --strict || exit 1
echo "$PROMPT" | python -m promptlint check-text --strict || exit 1
```

## 八、作为库调用

```python
from promptlint import (
    check_asset, check_shots, check_video, check_story, check_text,
    render, grade, rules,
)

issues = check_asset({"type": "char", "name": "林默", "desc_zh": "……"})
print(render(issues))
print(grade(issues))     # 'ok' / 'warn' / 'bad'

# 纯文本模式
print(render(check_text("赛璐璐平涂，画面加文字水印")))

# 自带 ruleset
texts, limits = rules.load_texts("examples/rules-ui.json")
issues = check_story(data, texts, limits)
```

`check_story(data)` 是资产 / 分段 / 视频三者合一；返回的是 `Issue` 对象列表，每个带 `level / code / where / msg / hint`，`as_dict()` 可直接序列化。

## 九、自测

```bash
python -m unittest discover -s tests -v     # 31 个用例
```

覆盖：负面词不误报、否定分句剥离、四类资产的必填项、景别白名单与重复、时长合计容差、视频时长与运镜、JSON 输出结构、表格 CJK 宽度对齐、纯文本模式、非影视 ruleset（`examples/rules-ui.json` + `ui-good.json` / `ui-bad.json`）、`check-text` 的 CLI 入口。

CI：`ci/test.yml` 是一份现成的 GitHub Actions 配置（Python 3.9 / 3.10 / 3.11 / 3.12 矩阵跑单测与三条 smoke 命令），想启用就 `mkdir -p .github/workflows && cp ci/test.yml .github/workflows/` 后提交即可。

## 十、局限

- 判定是**关键词匹配**，不理解语义。「厚涂」出现在负面词里没问题，但跨句的复杂表达会漏（否定分句剥离只处理同一分句内）。
- 内置默认值面向「2D 国漫 / 赛璐璐优先」的产线；换写实向风格要先改 `bad_style`，否则会一直报 R9。
- R11（纯黑发色）是影视 ruleset 的专用检查，其它领域用 `"hair_black": []` 关掉。
- 规则编号语义固定，`labels` 只改输出措辞，不改判定。
- 不做图像检查，只检查文本；分段时长是简单求和，不对转场余量建模。

---

MIT License · Copyright (c) 2026 MJJ01282007

## 相关项目

同系列的独立小工具，每个都能单独用：

| 项目 | 干什么 |
| --- | --- |
| [prompt-qa](https://github.com/MJJ01282007/prompt-qa) | 提示词可执行性检查：矛盾、说明性文字、重复词、超长句 |
| [prompt-studio](https://github.com/MJJ01282007/prompt-studio) | 把长文本拆成结构化提示词（Flask + PWA + 安卓壳） |

本项目的定位：提示词规则体检：风格冲突、要素缺失、否定堆叠、占位符。
