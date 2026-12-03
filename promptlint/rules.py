# -*- coding: utf-8 -*-
"""规则词表与阈值 —— 也就是一个 ruleset 的全部可配置内容。

内置的是一套**电影分镜 / 图生视频**规则（风格词冲突、四类资产、
景别白名单、运镜白名单、片段时长）。它不是硬编码的世界观：所有词表
都只是 JSON 里的一组字符串，用 `--rules my_rules.json` 传一份同结构
的文件就能整体换掉，做 UI 生成、商品图、漫画分镜、3D 渲染都行。

覆盖规则：**只写想改的键，未写的保持默认**；值是 list/dict 时整体
替换而不是追加（想加词就把默认词一起抄进去）。`conflict_pairs` 默认
为空，所以不改配置时不会有任何 R21 结果。
"""
import json

# ---------------------------------------------------------------- 词表
# 与目标风格冲突的写法：出现在正向描述里就判 R9。
# 内置值面向「2D 国漫 / 赛璐璐优先」的产线，换成写实向风格时请覆盖。
BAD_STYLE = [
    '3d', '写实', '照片', '真人', 'cg', '渲染', '厚涂', '油画',
    '超写实', 'photoreal', 'render',
]
# 细节层级过深的词：二维角色卡里出现，很容易把脸推成 3D
BAD_FACE = ['口鼻', '嘴唇', '鼻梁', '鼻孔', '牙齿']
# 不该出现在「无人物画面」里的指代（空镜头 / 纯场景）
HUMAN_IN_SCENE = ['他', '她', '它', '人们', '路人', '人群', '人影']
# 不该出现在「独立物件资产」里的人身 / 持有动作
HAND_IN_PROP = ['手部', '手持', '手指', '握着', '穿戴', '戴着']

# 角色资产的三件套：上装 / 下装 / 鞋履（缺一项判 R7）
UPPER = [
    '上衣', '上装', '外套', '衬衫', '毛衣', '大衣', 'T恤', '衬衣',
    '卫衣', '西装', '风衣', '背心', '马甲', '长袍', '短袖',
]
LOWER = ['裤', '裙', '下装', '短裤', '牛仔裤', '西裤', '长裙']
SHOE = ['鞋', '靴', '拖', '履']

# 场景需要时间 / 光影锚点（缺了判 R14）
TIME_WORD = [
    '白天', '夜晚', '夜', '清晨', '晨', '黄昏', '傍晚', '午',
    '日光', '月光', '灯光', '光', '影', '霓虹', '烛',
]
# 场景需要空间类型锚点（缺了且描述过短判 R15）
SPACE_WORD = [
    '室', '厅', '房', '街', '道', '林', '山', '楼', '场', '仓',
    '店', '院', '车内', '电梯', '天台', '桥', '巷',
]
# 道具需要材质锚点（缺了判 R17）
MATERIAL = [
    '金属', '木', '石', '瓷', '皮革', '布', '丝', '棉', '麻', '纸',
    '玻璃', '塑', '钢', '铁', '铜', '银', '金', '玉', '骨', '毛', '皮', '胶',
]
# 道具需要新旧 / 磨损状态锚点（缺了判 R17）
STATE = [
    '锈', '破', '裂', '碎', '湿', '干', '亮', '暗', '沾', '滴',
    '卷', '熔', '腐', '新', '旧', '凝', '发', '燃', '磨', '污', '缺', '残',
]

# 景别白名单（R18）；R18 也用它判断相邻段是否重复
SHOT_SIZE = ['大远景', '远景', '全景', '中景', '近景', '特写', '大特写']
# 运镜白名单：AI 视频里这些描述稳定性较高（R20）
MOVE_WHITE = [
    '推镜', '推近', '拉镜', '拉开', '摇镜', '横摇', '竖摇', '移镜',
    '横移', '升降', '跟随', '环绕', '手持', '变焦', '拉焦', '推焦', '静止',
]
# 高幅度动作：短片段里容易崩（R2）
RISKY_ACTION = ['奔跑', '打斗', '大幅转身', '跳跃']
# 不该写进画面提示词的叠加元素（X1）
OVERLAY_WORD = ['文字', '字幕', '水印', 'logo']

# 主角发色缺少辨识度的写法（R11）；换领域时置空即可关掉
HAIR_BLACK = ['纯黑', '纯黑发', '黑发']

# 风格冲突对（R21）：同一段描述里两侧同时出现即判冲突。
# 形如 [["暗黑", "浅色"], ["拟物", "扁平"]]，同一条里匹配到任一侧即成立。
# 默认空 —— 内置影视 ruleset 不启用，老配置的行为完全不变。
CONFLICT_PAIRS = []

# ---------------------------------------------------------------- 阈值
LIMITS = {
    'char': 200,     # 角色卡描述建议上限（字）
    'scene': 140,    # 场景
    'prop': 140,     # 道具
    'fx': 140,       # 特效
    'text': 800,     # 纯文本模式（check-text）单段建议上限
    'name_min_han': 4,   # 资产名最少汉字数
    'dur_allowed': [5, 10],   # 视频片段允许的秒数
    'dur_tolerance': 0.1,     # 场次时长允许的相对偏差
    'dur_min_abs': 2,         # 允许的绝对偏差下限（秒）
}

DEFAULT_TYPE = 'char'

# ---------------------------------------------------------------- 措辞
# 规则编号与判定逻辑是固定的，但「上装」「景别」「运镜」这些**概念名**
# 属于内置影视 ruleset。换领域时用 labels 改掉它们，输出就读得懂了：
#   "labels": {"lower": {"name": "配色", "hint": "补主色和中性色"}}
# 只写想改的字段，其余保持默认。
LABELS = {
    'upper': {'name': '上装', 'hint': '写清楚颜色 + 版型，例如 "米白色宽松针织开衫"'},
    'lower': {'name': '下装', 'hint': '补裤/裙的款式与颜色'},
    'shoe': {'name': '鞋履', 'hint': '补鞋型，避免生成时脚部随机发挥'},
    'face': {'name': '面部细节', 'hint': '删掉具体五官描写，只保留"脸型/眼型/眉毛"这类风格化层级'},
    'style': {'name': '写实/三维类词', 'hint': '换成风格化描述，例如 "赛璐璐上色、平涂阴影"'},
    'negative': {'name': 'negative', 'hint': '补 3–5 个负面词，例如 "3D, 写实, 多余手指"'},
    'scene_human': {'name': '人物指代', 'hint': '把人物从场景贴图里去掉，人放进单独的角色层'},
    'time': {'name': '时间/光影', 'hint': '补一句光照条件，例如 "正午顶光，硬阴影"'},
    'space': {'name': '空间类型', 'hint': '说明这是室内/街道/山林等哪类空间'},
    'hand': {'name': '人体或持有动作', 'hint': '道具图只画物件本身，不要出现手和佩戴动作'},
    'material': {'name': '材质', 'hint': '补材质，例如 "哑光黄铜"，否则质感会飘'},
    'state': {'name': '状态', 'hint': '补状态，例如 "边缘有磨损"'},
    'shot': {'name': '景别', 'hint': '只用白名单里的值'},
    'move': {'name': '运镜', 'hint': '从白名单里选一个'},
    'overlay': {'name': '文字/水印类词', 'hint': '正片提示词里不要出现这些词，字幕后期加'},
    'risky': {'name': '高幅度动作', 'hint': '拆成两段，或用"缓慢"类副词降速'},
    'group_char': {'name': '角色'},
}

# ---------------------------------------------------------------- 说明
# 给 `promptlint rules` 和 README 用的字段释义；纯文档，不参与判定。
KEY_HELP = {
    'bad_style': '风格冲突词：正向描述里出现即判 R9',
    'bad_face': '细节过深的词：角色描述里出现即判 R8',
    'human_in_scene': '人物指代：场景/文本里出现即判 R13',
    'hand_in_prop': '人身/持有动作：道具或文本里出现即判 R16',
    'upper': '角色必填组 1（内置影视 ruleset = 上装），缺则 R7',
    'lower': '角色必填组 2（内置影视 ruleset = 下装），缺则 R7',
    'shoe': '角色必填组 3（内置影视 ruleset = 鞋履），缺则 R7',
    'time_word': '场景必填组（内置影视 ruleset = 时间/光影），缺则 R14',
    'space_word': '场景空间类型词（内置影视 ruleset = 室/街/山…），缺则 R15',
    'material': '道具材质词，缺则 R17',
    'state': '道具状态词，缺则 R17',
    'shot_size': '分段/版式白名单，不在表内即 R18',
    'move_white': '运镜/动效白名单，不在表内即 R20',
    'risky_action': '高幅度动作词，出现即 R2',
    'overlay_word': '不该出现的叠加元素，出现即 X1',
    'hair_black': '纯黑发色词，出现即 R11（置空则关闭）',
    'conflict_pairs': '互斥词对，两侧同现即 R21（默认空）',
    'labels': '规则输出里的概念名与建议措辞，换领域时改这里',
}

LIMIT_HELP = {
    'char': '角色卡描述字数上限（R6）',
    'scene': '场景描述字数上限（R6）',
    'prop': '道具描述字数上限（R6）',
    'fx': '特效描述字数上限（R6）',
    'text': '纯文本模式单段字数上限（R6）',
    'name_min_han': '资产名最少汉字数（R2）',
    'dur_allowed': '片段允许的时长列表（R20）',
    'dur_tolerance': '分段合计与场次的相对容差（R19）',
    'dur_min_abs': '分段合计与场次的绝对容差下限，秒（R19）',
}


def _merge(base, over):
    """浅合并；值是 list/dict 时整体替换而不是追加。"""
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = v
    return out


def load_texts(override_path=None):
    """返回 (texts, limits)。override_path 是 JSON 文件时可以只写想改的键。"""
    texts = {
        'bad_style': BAD_STYLE, 'bad_face': BAD_FACE,
        'human_in_scene': HUMAN_IN_SCENE, 'hand_in_prop': HAND_IN_PROP,
        'upper': UPPER, 'lower': LOWER, 'shoe': SHOE,
        'time_word': TIME_WORD, 'space_word': SPACE_WORD,
        'material': MATERIAL, 'state': STATE,
        'shot_size': SHOT_SIZE, 'move_white': MOVE_WHITE,
        'risky_action': RISKY_ACTION, 'overlay_word': OVERLAY_WORD,
        'hair_black': HAIR_BLACK,
        'conflict_pairs': CONFLICT_PAIRS,
        'labels': {k: dict(v) for k, v in LABELS.items()},
    }
    limits = dict(LIMITS)
    if not override_path:
        return texts, limits
    with open(override_path, 'r', encoding='utf-8') as f:
        raw = json.load(f)
    texts = _merge(texts, {k: v for k, v in raw.items() if k in texts})
    # labels 逐字段合并：先回到默认值，再叠加用户写的字段
    labels = {k: dict(v) for k, v in LABELS.items()}
    for k, v in (raw.get('labels') or {}).items():
        if isinstance(v, dict):
            merged = dict(labels.get(k) or {})
            merged.update(v)
            labels[k] = merged
        else:
            labels[k] = v
    texts['labels'] = labels
    limits = _merge(limits, {k: v for k, v in raw.items() if k in limits})
    return texts, limits
