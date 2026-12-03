# -*- coding: utf-8 -*-
"""检查引擎：把「提示词写作规范」变成机器判定。

输入都是普通 dict / list，不依赖任何框架：
    assets : [{"type": "char|scene|prop|fx", "name": "...", "desc_zh": "...", ...}, ...]
    shots  : [{"shot_size": "中景", "dur": 3}, ...]
    video  : {"text": "...", "move": "...", "duration": 10}
输出统一是 Issue 列表，可直接打印、存 JSON、或拼成修复提示词。
"""
import re

HAN = re.compile(r'[\u4e00-\u9fa5]')


class Issue(object):
    """一条检查结果。level: bad / warn / info"""

    __slots__ = ('level', 'code', 'msg', 'where', 'hint')

    def __init__(self, level, code, msg, where='', hint=''):
        self.level = level
        self.code = code
        self.msg = msg
        self.where = where
        self.hint = hint

    def as_dict(self):
        return {
            'level': self.level, 'code': self.code, 'where': self.where,
            'msg': self.msg, 'hint': self.hint,
        }

    def __repr__(self):
        return '<%s %s %s>' % (self.level, self.code, self.msg)


def han_count(s):
    return len(HAN.findall(s or ''))


def _hit(text, words):
    t = (text or '').lower()
    return [w for w in words if w and w.lower() in t]


def _pairs(texts):
    """把 conflict_pairs 归一成 [(a, b), ...]，跳过写错的条目。"""
    out = []
    for item in texts.get('conflict_pairs') or []:
        try:
            a, b = item
        except (TypeError, ValueError):
            continue
        if a and b:
            out.append((a, b))
    return out


def _lab(texts, key, field, default):
    """取 ruleset 里的概念名 / 建议措辞，没配就用内置默认值。"""
    d = (texts.get('labels') or {}).get(key) or {}
    if isinstance(d, dict) and d.get(field):
        return d[field]
    return default


def strip_negative(t):
    """去掉「禁止/不要/避免…」这类否定分句。

    负面词往往写在提示词里（"不要出现文字水印"），直接做正向匹配会误报，
    所以先整句删掉再检查。
    """
    return re.sub(r'[^。；，,\n]*(?:禁止|不要|避免|切勿|严禁|别出现)[^。；，,\n]*[。；，,]?', '', t or '')


def check_asset(a, atype=None, texts=None, limits=None):
    """检查一个资产（角色 / 场景 / 道具 / 特效）。"""
    texts = texts or {}
    limits = limits or {}
    t = atype or a.get('type') or 'char'
    out = []
    name = (a.get('name') or '').strip()
    desc = a.get('desc_zh') or a.get('desc') or ''
    aliases = a.get('aliases') or ''
    neg = a.get('negative') or ''
    style_lock = a.get('style_lock') or ''
    where = name or ('%s#%s' % (t, a.get('id', '?')))

    def add(level, code, msg, hint=''):
        out.append(Issue(level, code, msg, where, hint))

    # ---- 通用字段
    if not name or not desc.strip():
        add('bad', 'R5', '缺少 name 或 desc_zh', '补一个可读的名字和一句中文描述')
    need_han = limits.get('name_min_han', 4)
    if han_count(name) < need_han:
        add('warn', 'R2', '名称仅 %d 个汉字（规范要求 ≥%d）' % (han_count(name), need_han),
            '名字太短不利于角色一致性，建议补足到 %d 字以上' % need_han)
    if '，' in aliases or '、' in aliases:
        add('warn', 'R3', 'aliases 里用了中文逗号', '别名列表统一用英文逗号分隔')
    if not neg:
        add('warn', 'R12', 'negative 为空，缺少负面词',
            _lab(texts, 'negative', 'hint',
                 '补 3–5 个负面词，例如 "3D, 写实, 多余手指"'))

    # 注意：negative 里本来就该出现「3D/写实」这类词，不能参与正向词检查
    joined = ' '.join(str(x) for x in [name, desc, aliases, style_lock])
    bad_style = _hit(joined, texts.get('bad_style', []))

    if t == 'char':
        if not (_hit(desc, texts.get('upper', [])) or _hit(desc, ['服装', '衣着', '身穿'])):
            add('bad', 'R7', '缺%s' % _lab(texts, 'upper', 'name', '上装'),
                _lab(texts, 'upper', 'hint', '写清楚颜色 + 版型，例如 "米白色宽松针织开衫"'))
        if not _hit(desc, texts.get('lower', [])):
            add('bad', 'R7', '缺%s' % _lab(texts, 'lower', 'name', '下装'),
                _lab(texts, 'lower', 'hint', '补裤/裙的款式与颜色'))
        if not _hit(desc, texts.get('shoe', [])):
            add('bad', 'R7', '缺%s' % _lab(texts, 'shoe', 'name', '鞋履'),
                _lab(texts, 'shoe', 'hint', '补鞋型，避免生成时脚部随机发挥'))
        face = _hit(desc, texts.get('bad_face', []))
        if face:
            add('bad', 'R8', '出现%s %s' % (_lab(texts, 'face', 'name', '面部细节词'), face),
                _lab(texts, 'face', 'hint',
                     '删掉具体五官描写，只保留"脸型/眼型/眉毛"这类风格化层级'))
        hair = _hit(desc, texts.get('hair_black', []))
        if hair and '渐变' not in desc:
            add('warn', 'R11', '疑似纯黑发色，主角缺少辨识度', '改成有色差的发色，例如 "墨蓝黑渐变"')

    elif t == 'scene':
        human = _hit(desc, texts.get('human_in_scene', []))
        if human:
            add('bad', 'R13', '场景里出现%s %s' % (_lab(texts, 'scene_human', 'name', '人物指代'), human),
                _lab(texts, 'scene_human', 'hint', '把人物从场景贴图里去掉，人放进单独的角色层'))
        if not _hit(desc, texts.get('time_word', [])):
            add('bad', 'R14', '缺%s描写' % _lab(texts, 'time', 'name', '时间或光影'),
                _lab(texts, 'time', 'hint', '补一句光照条件，例如 "正午顶光，硬阴影"'))
        if not _hit(desc, texts.get('space_word', [])) and len(desc) < 30:
            add('warn', 'R15', '%s不明显' % _lab(texts, 'space', 'name', '空间类型'),
                _lab(texts, 'space', 'hint', '说明这是室内/街道/山林等哪类空间'))

    elif t == 'prop':
        hand = _hit(desc, texts.get('hand_in_prop', []))
        if hand:
            add('bad', 'R16', '道具里出现%s %s' % (_lab(texts, 'hand', 'name', '人体或持有动作'), hand),
                _lab(texts, 'hand', 'hint', '道具图只画物件本身，不要出现手和佩戴动作'))
        if not _hit(desc, texts.get('material', [])):
            add('warn', 'R17', '缺%s描写' % _lab(texts, 'material', 'name', '材质'),
                _lab(texts, 'material', 'hint', '补材质，例如 "哑光黄铜"，否则质感会飘'))
        if not _hit(desc, texts.get('state', [])):
            add('warn', 'R17', '缺%s描写' % _lab(texts, 'state', 'name', '状态'),
                _lab(texts, 'state', 'hint', '补状态，例如 "边缘有磨损"'))

    if bad_style:
        add('bad', 'R9', '出现%s %s' % (_lab(texts, 'style', 'name', '写实/三维类词'), bad_style),
            _lab(texts, 'style', 'hint', '换成风格化描述，例如 "赛璐璐上色、平涂阴影"'))

    for a, b in _pairs(texts):
        if _hit(joined, [a]) and _hit(joined, [b]):
            add('bad', 'R21', '风格冲突：%r 与 %r 同时出现' % (a, b),
                '二选一，混写会让模型在两种风格之间摇摆')

    limit = limits.get(t, 200)
    if len(desc) > limit:
        add('warn', 'R6', '描述 %d 字，超过建议上限 %d' % (len(desc), limit),
            '过长会稀释权重，建议压到 %d 字以内' % limit)

    return out


def check_shots(shots, total_sec=None, texts=None, limits=None):
    """检查分段表：版式/景别合法性、连续重复、时长合计。

    内置影视 ruleset 里这一列叫「景别」，其它领域可以把它当成版式、
    页序或镜头层级——判定只看 `shot_size` 是否在 `shot_size` 白名单里。
    """
    texts = texts or {}
    limits = limits or {}
    out = []
    if not isinstance(shots, list) or not shots:
        return [Issue('bad', 'R18', '没有分段', '分段表为空，先拆段')]
    allowed = texts.get('shot_size', [])
    shot_name = _lab(texts, 'shot', 'name', '景别/版式')
    prev = None
    tot = 0.0

    def add(level, code, msg, where, hint=''):
        out.append(Issue(level, code, msg, where, hint))

    for i, s in enumerate(shots, 1):
        if not isinstance(s, dict):
            add('bad', 'R18', '第%d段不是对象' % i, '段%d' % i,
                '每段应为 {shot_size, dur, ...}')
            continue
        ss = s.get('shot_size') or ''
        if not any(k in ss for k in allowed):
            add('bad', 'R18', '%s不合规：%r' % (shot_name, ss), '段%d' % i,
                '只用：' + ' / '.join(allowed))
        if prev is not None and ss == prev:
            add('warn', 'R18', '与上一段%s重复：%s' % (shot_name, ss), '段%d' % i,
                '相邻分段换一个%s，节奏才有变化' % shot_name)
        prev = ss
        try:
            tot += float(s.get('dur') or 0)
        except (TypeError, ValueError):
            add('warn', 'R19', 'dur 不是数字：%r' % (s.get('dur'),), '段%d' % i,
                '时长写成秒数，例如 3')
    if total_sec:
        try:
            total_sec = float(total_sec)
            tol = max(limits.get('dur_min_abs', 2), total_sec * limits.get('dur_tolerance', 0.1))
            if abs(tot - total_sec) > tol:
                add('warn', 'R19',
                    '分段时长合计 %.1fs，与场次 %.1fs 偏差 %.1fs（容差 %.1fs）'
                    % (tot, total_sec, abs(tot - total_sec), tol), '分段表',
                    '要么补分段，要么调整每段 dur')
        except (TypeError, ValueError):
            add('warn', 'R19', '场次时长不是数字：%r' % (total_sec,), '分段表')
    return out


def check_video(v, texts=None, limits=None):
    """检查单条视频生成参数。"""
    texts = texts or {}
    limits = limits or {}
    out = []
    if not isinstance(v, dict):
        return [Issue('bad', 'R20', 'video 不是对象', 'video', '应为 {text, move, duration}')]
    raw = (v.get('text') or '') + ' ' + (v.get('move') or '')
    txt = strip_negative(raw)

    if not _hit(txt, texts.get('move_white', [])):
        out.append(Issue('bad', 'R20',
                         '%s不在白名单内' % _lab(texts, 'move', 'name', '运镜'), 'video',
                         '从这些里选一个：' + ' / '.join(texts.get('move_white', [])[:8]) + ' …'))
    dur = v.get('duration')
    allowed = limits.get('dur_allowed', [5, 10])
    if dur not in allowed:
        out.append(Issue('bad', 'R20', '时长 %r 不在允许值 %s' % (dur, allowed), 'video',
                         '生成片段统一取 ' + ' / '.join(str(x) for x in allowed)))
    ov = _hit(txt, texts.get('overlay_word', []))
    if ov:
        out.append(Issue('warn', 'X1',
                         '提示词里出现%s %s' % (_lab(texts, 'overlay', 'name', '文字/水印类词'), ov),
                         'video',
                         _lab(texts, 'overlay', 'hint', '正片提示词里不要出现这些词，字幕后期加')))
    risky = _hit(txt, texts.get('risky_action', []))
    if risky:
        out.append(Issue('warn', 'R2',
                         '含%s %s，短片段容易崩' % (_lab(texts, 'risky', 'name', '高幅度动作'), risky),
                         'video',
                         _lab(texts, 'risky', 'hint', '拆成两段，或用"缓慢"类副词降速')))
    return out


def check_story(data, texts=None, limits=None):
    """一条龙检查：assets + shots + video 全部跑一遍。

    data 里可以有任意子集，缺哪个就跳过哪个。
    """
    texts = texts or {}
    limits = limits or {}
    issues = []
    assets = data.get('assets') or []
    if assets:
        for a in assets:
            if isinstance(a, dict):
                issues.extend(check_asset(a, None, texts, limits))
    shots = data.get('shots')
    if shots is not None:
        issues.extend(check_shots(shots, data.get('total_sec'), texts, limits))
    video = data.get('video')
    if video is not None:
        issues.extend(check_video(video, texts, limits))
    return issues


def check_text(text, texts=None, limits=None):
    """纯文本模式：只对一段文字跑词表规则，不检查任何 JSON 结构。

    这是给「手上只有一句提示词」的人准备的入口，用的还是同一套词表：
      - R9  风格冲突词
      - R21 互斥词对同现（需要 ruleset 里配 conflict_pairs）
      - R8  细节层级过深的词
      - R13 人物指代
      - R16 人身 / 持有动作
      - X1  文字 / 水印类叠加元素
      - R2  高幅度动作
      - R6  超过 `text` 字数上限

    「不要出现水印」这类否定分句同样先被剥掉，不会误报。
    """
    texts = texts or {}
    limits = limits or {}
    raw = text or ''
    txt = strip_negative(raw)
    out = []

    def add(level, code, msg, hint=''):
        out.append(Issue(level, code, msg, '', hint))

    style = _hit(txt, texts.get('bad_style', []))
    if style:
        add('bad', 'R9', '出现%s %s' % (_lab(texts, 'style', 'name', '风格冲突词'), style),
            _lab(texts, 'style', 'hint', '换成目标风格的说法，或把这类词放进负面提示'))
    for a, b in _pairs(texts):
        if _hit(txt, [a]) and _hit(txt, [b]):
            add('bad', 'R21', '风格冲突：%r 与 %r 同时出现' % (a, b),
                '二选一，混写会让模型在两种风格之间摇摆')
    face = _hit(txt, texts.get('bad_face', []))
    if face:
        add('bad', 'R8', '出现%s %s' % (_lab(texts, 'face', 'name', '细节层级过深的词'), face),
            _lab(texts, 'face', 'hint', '删掉具体微观细节，只保留风格化层级'))
    human = _hit(txt, texts.get('human_in_scene', []))
    if human:
        add('warn', 'R13', '出现%s %s' % (_lab(texts, 'scene_human', 'name', '人物指代'), human),
            '如果这里不该有人，删掉指代；否则确认人物是你要的主体')
    hand = _hit(txt, texts.get('hand_in_prop', []))
    if hand:
        add('warn', 'R16', '出现%s %s' % (_lab(texts, 'hand', 'name', '人身或持有动作'), hand),
            _lab(texts, 'hand', 'hint', '独立物件不要写手和佩戴动作，否则手指容易崩'))
    ov = _hit(txt, texts.get('overlay_word', []))
    if ov:
        add('warn', 'X1', '出现%s %s' % (_lab(texts, 'overlay', 'name', '文字/水印类词'), ov),
            _lab(texts, 'overlay', 'hint', '画面里不要写这些词，字幕水印后期加'))
    risky = _hit(txt, texts.get('risky_action', []))
    if risky:
        add('warn', 'R2', '含%s %s，短片段容易崩'
            % (_lab(texts, 'risky', 'name', '高幅度动作'), risky),
            _lab(texts, 'risky', 'hint', '拆成两段，或用"缓慢"类副词降速'))

    limit = limits.get('text', 800)
    if len(raw) > limit:
        add('warn', 'R6', '文本 %d 字，超过建议上限 %d' % (len(raw), limit),
            '过长会稀释权重，建议压到 %d 字以内' % limit)
    return out


def grade(issues):
    """汇总等级：有 bad → bad；只有 warn → warn；没有 → ok。"""
    if any(i.level == 'bad' for i in issues):
        return 'bad'
    if issues:
        return 'warn'
    return 'ok'


def stats(issues):
    s = {'bad': 0, 'warn': 0, 'info': 0}
    for i in issues:
        s[i.level] = s.get(i.level, 0) + 1
    return s


def repair_prompt(issues, raw, limit=6000):
    """把不通过项拼成一条"让模型自己改"的提示词。"""
    lines = '\n'.join(
        '- [%s] %s%s: %s%s' % (
            i.level, i.code, ('（%s）' % i.where) if i.where else '',
            i.msg, ('；建议：' + i.hint) if i.hint else '')
        for i in issues)
    body = raw if isinstance(raw, str) else json_dumps(raw)
    return (
        '你上一次的输出没有通过机器检查，请逐条修正后重新输出**完整** JSON；'
        '不要只输出改动部分，不要解释原因。\n\n'
        '不通过项：\n' + lines + '\n\n上一次的输出：\n' + body[:limit]
    )


def json_dumps(obj):
    import json
    return json.dumps(obj, ensure_ascii=False, indent=2)
