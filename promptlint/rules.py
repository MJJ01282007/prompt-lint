# -*- coding: utf-8 -*-
"""规则词表与阈值。

所有词表都放在这里，方便按自己的项目改；也可以不改代码，
用 `--rules my_rules.json` 传一份 JSON 覆盖其中任意一项
（只写想覆盖的键，其余保持默认）。
"""
import json

# ---------------------------------------------------------------- 词表
# 会诱导模型走向 3D / 写实渲染的词
BAD_STYLE = [
    '3d', '写实', '照片', '真人', 'cg', '渲染', '厚涂', '油画',
    '超写实', 'photoreal', 'render',
]
# 面部细节词：在 2D 角色卡里出现，很容易把脸推成 3D
BAD_FACE = ['口鼻', '嘴唇', '鼻梁', '鼻孔', '牙齿']
# 场景里不该出现的人物指代（空镜头）
HUMAN_IN_SCENE = ['他', '她', '它', '人们', '路人', '人群', '人影']
# 道具里不该出现的人体 / 持有动作
HAND_IN_PROP = ['手部', '手持', '手指', '握着', '穿戴', '戴着']

UPPER = [
    '上衣', '上装', '外套', '衬衫', '毛衣', '大衣', 'T恤', '衬衣',
    '卫衣', '西装', '风衣', '背心', '马甲', '长袍', '短袖',
]
LOWER = ['裤', '裙', '下装', '短裤', '牛仔裤', '西裤', '长裙']
SHOE = ['鞋', '靴', '拖', '履']

TIME_WORD = [
    '白天', '夜晚', '夜', '清晨', '晨', '黄昏', '傍晚', '午',
    '日光', '月光', '灯光', '光', '影', '霓虹', '烛',
]
SPACE_WORD = [
    '室', '厅', '房', '街', '道', '林', '山', '楼', '场', '仓',
    '店', '院', '车内', '电梯', '天台', '桥', '巷',
]
MATERIAL = [
    '金属', '木', '石', '瓷', '皮革', '布', '丝', '棉', '麻', '纸',
    '玻璃', '塑', '钢', '铁', '铜', '银', '金', '玉', '骨', '毛', '皮', '胶',
]
STATE = [
    '锈', '破', '裂', '碎', '湿', '干', '亮', '暗', '沾', '滴',
    '卷', '熔', '腐', '新', '旧', '凝', '发', '燃', '磨', '污', '缺', '残',
]

SHOT_SIZE = ['大远景', '远景', '全景', '中景', '近景', '特写', '大特写']
# 运镜白名单：AI 视频里这些描述稳定性较高
MOVE_WHITE = [
    '推镜', '推近', '拉镜', '拉开', '摇镜', '横摇', '竖摇', '移镜',
    '横移', '升降', '跟随', '环绕', '手持', '变焦', '拉焦', '推焦', '静止',
]
# 高幅度动作：5 秒片段里容易崩
RISKY_ACTION = ['奔跑', '打斗', '大幅转身', '跳跃']
# 提示词里不该出现的叠加元素
OVERLAY_WORD = ['文字', '字幕', '水印', 'logo']

# ---------------------------------------------------------------- 阈值
LIMITS = {
    'char': 200,     # 角色卡描述建议上限（字）
    'scene': 140,    # 场景
    'prop': 140,     # 道具
    'fx': 140,       # 特效
    'name_min_han': 4,   # 资产名最少汉字数
    'dur_allowed': [5, 10],   # 视频片段允许的秒数
    'dur_tolerance': 0.1,     # 场次时长允许的相对偏差
    'dur_min_abs': 2,         # 允许的绝对偏差下限（秒）
}

DEFAULT_TYPE = 'char'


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
    }
    limits = dict(LIMITS)
    if not override_path:
        return texts, limits
    with open(override_path, 'r', encoding='utf-8') as f:
        raw = json.load(f)
    texts = _merge(texts, {k: v for k, v in raw.items() if k in texts})
    limits = _merge(limits, {k: v for k, v in raw.items() if k in limits})
    return texts, limits
