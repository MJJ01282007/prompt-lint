# -*- coding: utf-8 -*-
"""终端报告渲染：纯文本表格，不依赖第三方库。"""
import json
import sys

LEVEL_MARK = {'bad': '×', 'warn': '!', 'info': '·'}
LEVEL_COLOR = {'bad': '\033[31m', 'warn': '\033[33m', 'info': '\033[36m'}
RESET = '\033[0m'
BOLD = '\033[1m'
DIM = '\033[2m'


def _w(s):
    """粗略计算显示宽度：CJK 字符按 2 列算。"""
    n = 0
    for ch in s:
        n += 2 if ('\u4e00' <= ch <= '\u9fff' or 'Ａ' <= ch <= 'ｚ'
                   or ch in '，。；：（）【】「」！？、') else 1
    return n


def _pad(s, width):
    return s + ' ' * max(0, width - _w(s))


def use_color(stream=None):
    stream = stream or sys.stdout
    try:
        return stream.isatty()
    except Exception:
        return False


def render_table(headers, rows, color=False):
    widths = [_w(h) for h in headers]
    for r in rows:
        for i, c in enumerate(r):
            widths[i] = max(widths[i], _w(str(c)))
    sep = '+' + '+'.join('-' * (w + 2) for w in widths) + '+'
    out = [sep, '|' + '|'.join(' ' + _pad(str(h), widths[i]) + ' ' for i, h in enumerate(headers)) + '|', sep]
    for r in rows:
        out.append('|' + '|'.join(' ' + _pad(str(c), widths[i]) + ' ' for i, c in enumerate(r)) + '|')
    out.append(sep)
    return '\n'.join(out)


def render(issues, color=False, source=''):
    """把 Issue 列表渲染成人看的报告。"""
    s = {'bad': 0, 'warn': 0, 'info': 0}
    for i in issues:
        s[i.level] = s.get(i.level, 0) + 1

    lines = []
    if source:
        lines.append(('%s检查：%s%s' % (BOLD, source, RESET)) if color else ('检查：' + source))
        lines.append('')

    if not issues:
        msg = '✓ 全部通过，没有发现问题'
        lines.append(('\033[32m' + msg + RESET) if color else msg)
        return '\n'.join(lines)

    level_name = {'bad': '错误', 'warn': '警告', 'info': '提示'}
    for lvl in ('bad', 'warn', 'info'):
        group = [i for i in issues if i.level == lvl]
        if not group:
            continue
        head = '%s %s（%d）' % (LEVEL_MARK[lvl], level_name[lvl], len(group))
        if color:
            head = LEVEL_COLOR[lvl] + head + RESET
        lines.append(head)
        for i in group:
            where = ('[%s] ' % i.where) if i.where else ''
            line = '  %s%s: %s' % (where, i.code, i.msg)
            if color:
                line = LEVEL_COLOR[lvl] + line + RESET
            lines.append(line)
            if i.hint:
                hint = '      → ' + i.hint
                lines.append((DIM + hint + RESET) if color else hint)
        lines.append('')

    total = '共 %d 项：错误 %d / 警告 %d / 提示 %d' % (
        len(issues), s.get('bad', 0), s.get('warn', 0), s.get('info', 0))
    lines.append((BOLD + total + RESET) if color else total)
    return '\n'.join(lines)


def render_json(issues, grade, source=''):
    return json.dumps({
        'source': source,
        'grade': grade,
        'count': len(issues),
        'issues': [i.as_dict() for i in issues],
    }, ensure_ascii=False, indent=2)


def render_summary(rows, color=False):
    """多文件批量的汇总表。rows: [(name, grade, bad, warn, chars)]"""
    out = []
    if not rows:
        return '没有可检查的文件'
    table_rows = []
    for name, g, bad, warn, chars in rows:
        mark = {'ok': '✓', 'warn': '!', 'bad': '×'}[g]
        table_rows.append([name, mark + ' ' + g, bad, warn, chars])
    out.append(render_table(['文件', '结论', '错误', '警告', '字符'], table_rows, color))
    bad_files = sum(1 for r in rows if r[1] == 'bad')
    warn_files = sum(1 for r in rows if r[1] == 'warn')
    out.append('')
    out.append('共 %d 个文件：%d 个不通过，%d 个有警告，%d 个通过'
               % (len(rows), bad_files, warn_files, len(rows) - bad_files - warn_files))
    return '\n'.join(out)
