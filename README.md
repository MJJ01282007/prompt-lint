# prompt-lint · 分镜 / 提示词规则体检器

把「写提示词的规矩」变成机器判定：喂一份资产表、分镜表或视频参数进来，直接告诉你哪几条不合格、为什么、怎么改；`--fix` 还能输出一段可以直接丢回模型的修复提示词。

纯标准库、单文件跑、不联网、不调用任何模型——它只判断「这份东西能不能过规范」。

```
× 错误（7）
  [林默] R7: 缺下装描写
      → 补裤/裙的款式与颜色
  [林默] R8: 出现面部细节词 ['嘴唇', '鼻梁']，容易把二维脸推成三维
      → 删掉具体五官描写，只保留"脸型/眼型/眉毛"这类风格化层级
  [老城区巷口] R13: 场景里出现人物指代 ['他', '人影']（空镜头不允许）
      → 把人物从场景贴图里去掉，人放进单独的角色层
```

---

## 一、为什么会有这个东西

做 AI 短剧 / 漫画批量出图时，最耗时间的不是写提示词，是**反复返工**：

- 角色卡漏写鞋，模型每次给的脚都不一样；
- 场景里顺手写了「他站在那里」，出图就多一个模糊人影，空镜头废掉；
- 道具写了「手持」，生成的手指永远不对；
- 负面词里写了「3D、写实」，正面描述又写了「厚涂、写实」，一张图两个风格打架；
- 分镜连着三镜都是中景，剪出来像静止画面；
- 视频参数写了 8 秒，而模型只支持 5 / 10 秒。

这些都不是审美问题，是**能写进规则的硬约束**。人眼一天审 200 条一定会漏，机器一条都不会漏。这个工具就是把那套规范固化成可执行检查，接在「模型输出 → 人工确认」之间，一次拦掉大部分废稿。

## 二、安装与运行

不需要安装，Python 3.9+ 即可：

```bash
git clone https://github.com/MJJ01282007/prompt-lint.git
cd prompt-lint

python -m promptlint check examples/story-bad.json
python -m promptlint check examples/story-good.json
```

也可以直接跑入口文件：

```bash
python prompt_lint.py check examples/story-bad.json
```

Windows 下没有 Python 环境时，把 `python` 换成 `py` 即可。

## 三、输入格式

`check` 接受一个 JSON 对象，里面可以只放其中任意一部分，缺的部分自动跳过：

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

- `assets`：资产表（角色 / 场景 / 道具 / 特效），逐条检查。
- `shots` + `total_sec`：分镜表与场次总时长。
- `video`：单条视频生成参数。

字段名兼容 `desc_zh` 与 `desc` 两种写法；`type` 缺省按 `char` 处理。

## 四、规则一览

| 编号 | 级别 | 对象 | 判定 |
|---|---|---|---|
| R2 | warn | 资产 | 名称汉字数 < 4，不利于一致性 |
| R2 | warn | video | 含「奔跑 / 打斗 / 大幅转身 / 跳跃」等高幅动作，5 秒内易崩 |
| R3 | warn | 资产 | `aliases` 用了中文逗号（`，` `、`），应为英文逗号 |
| R5 | bad | 资产 | `name` 或 `desc_zh` 为空 |
| R6 | warn | 资产 | 描述超过建议字数上限（角色 200 / 场景 140 / 道具 140） |
| R7 | bad | 角色 | 缺上装、下装、鞋履三件套之一 |
| R8 | bad | 角色 | 出现「嘴唇 / 鼻梁 / 鼻孔 / 牙齿 / 口鼻」等面部细节词，会把二维脸推成 3D |
| R9 | bad | 资产 | 出现「3D / 写实 / 照片 / 真人 / CG / 渲染 / 厚涂 / 油画 / 超写实」等风格污染词 |
| R11 | warn | 角色 | 疑似纯黑发色，主角缺少辨识度 |
| R12 | warn | 资产 | `negative` 为空 |
| R13 | bad | 场景 | 出现人物指代（他 / 她 / 人群 / 人影…），空镜头不允许 |
| R14 | bad | 场景 | 缺时间或光影描写 |
| R15 | warn | 场景 | 空间类型不明显（无「室/厅/街/楼…」且描述过短） |
| R16 | bad | 道具 | 出现人体 / 持有动作（手部、手持、握着、戴着…） |
| R17 | warn | 道具 | 缺材质或状态描写 |
| R18 | bad | 分镜 | 景别不在白名单（大远景 / 远景 / 全景 / 中景 / 近景 / 特写 / 大特写） |
| R18 | warn | 分镜 | 与上一镜景别重复 |
| R19 | warn | 分镜 | 镜头时长合计与场次偏差超过 max(2s, 10%)；或 `dur` 不是数字 |
| R20 | bad | video | 运镜不在白名单；或时长不是 5 / 10 秒 |
| X1 | warn | video | 提示词里出现「文字 / 字幕 / 水印 / logo」 |

关键实现细节：`negative` 字段**不参与** R9 的正向词检查——负面词里本来就该写「3D、写实」，那是正确用法。同理，`video.text` 里「不要出现文字水印」这种否定分句会先被剥掉再检查，不会误报 X1。

## 五、真实输出

### 5.1 单文件检查

```
$ python -m promptlint check examples/story-bad.json

检查：story-bad.json

× 错误（7）
  [林默] R7: 缺下装描写
      → 补裤/裙的款式与颜色
  [林默] R7: 缺鞋履描写
      → 补鞋型，避免生成时脚部随机发挥
  [林默] R8: 出现面部细节词 ['嘴唇', '鼻梁']，容易把二维脸推成三维
      → 删掉具体五官描写，只保留"脸型/眼型/眉毛"这类风格化层级
  [林默] R9: 出现写实/三维类词 ['写实', '厚涂']
      → 换成风格化描述，例如 "赛璐璐上色、平涂阴影"
  [老城区巷口] R13: 场景里出现人物指代 ['他', '人影']（空镜头不允许）
      → 把人物从场景贴图里去掉，人放进单独的角色层
  [旧雨伞] R16: 道具里出现人体或持有动作 ['手持']
      → 道具图只画物件本身，不要出现手和佩戴动作
  [video] R20: 时长 8 不在允许值 [5, 10]
      → 生成片段统一取 5 秒或 10 秒

! 警告（9）
  …

共 16 项：错误 7 / 警告 9 / 提示 0
```

### 5.2 多文件汇总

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

### 5.3 机器可读

```bash
python -m promptlint check story.json --json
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

### 5.4 修复提示词：接回模型自动重试

```bash
python -m promptlint check story.json --fix > fix.txt
```

输出形如：

```
你上一次的输出没有通过机器检查，请逐条修正后重新输出**完整** JSON；不要只输出改动部分，不要解释原因。

不通过项：
- [warn] R2（林默）: 名称仅 2 个汉字（规范要求 ≥4）；建议：名字太短不利于角色一致性，建议补足到 4 字以上
- [bad] R7（林默）: 缺下装描写；建议：补裤/裙的款式与颜色
…

上一次的输出：
{ ... }
```

把它原样拼到下一次请求里，就能形成「生成 → 体检 → 带错误清单重试」的闭环：

```python
import subprocess, json
from promptlint import check_story, grade, repair_prompt

raw = call_your_llm(prompt)          # 你自己的生成逻辑
data = json.loads(raw)
issues = check_story(data)
if grade(issues) != 'ok':
    raw = call_your_llm(prompt + repair_prompt(issues, raw))
```

## 六、退出码

| 码 | 含义 |
|---|---|
| 0 | 全部通过（有 warn 也算 0，除非加了 `--strict`） |
| 1 | 至少一个文件出现 `bad`，或 `--strict` 下有 warn |
| 2 | 文件不存在 / JSON 解析失败 |

可以直接挂到 CI 或 pre-commit 上：

```bash
python -m promptlint check assets.json --strict || exit 1
```

## 七、自定义规则

不想改代码：传一份 JSON 覆盖想改的键，其余保持默认。

```bash
python -m promptlint check story.json --rules examples/custom-rules.json
```

```json
{
  "bad_style": ["3d", "写实", "照片", "赛博", "蒸汽朋克"],
  "char": 60,
  "scene": 50,
  "dur_allowed": [4, 8],
  "name_min_han": 2
}
```

看当前生效的全部词表和阈值：

```bash
python -m promptlint rules
```

## 八、作为库调用

```python
from promptlint import check_asset, check_shots, check_video, render, grade

issues = check_asset({"type": "char", "name": "林默", "desc_zh": "……"})
print(render(issues))
print(grade(issues))     # 'ok' / 'warn' / 'bad'
```

`check_story(data)` 是三者合一；返回的是 `Issue` 对象列表，每个带 `level / code / where / msg / hint`，`as_dict()` 可直接序列化。

## 九、自测

```bash
python -m unittest discover -s tests -v
```

22 个用例，覆盖：负面词不误报、否定分句剥离、四类资产的必填项、景别白名单与重复、时长合计容差、视频时长与运镜、JSON 输出结构、表格 CJK 宽度对齐。

## 十、局限

- 规则族**面向 2D 国漫 / 赛璐璐优先**的产线，换风格（比如写实向）需要改 `bad_style` 词表，否则会一直报 R9。
- 词表是关键词匹配，不理解语义：「厚涂」出现在负面词里没问题，但「不要厚涂」这种写法靠否定分句剥离，跨句复杂表达会漏。
- 不做图像检查，只检查文本。
- 分镜时长校验是整数求和，不对镜头间转场余量建模。

---

MIT License · Copyright (c) 2026 MJJ01282007
