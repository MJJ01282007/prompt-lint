# -*- coding: utf-8 -*-
"""命令行入口。

    python -m promptlint check       story.json          # 结构化检查
    python -m promptlint check       a.json b.json --json
    python -m promptlint check       story.json --fix > fix.txt
    python -m promptlint check-text  prompt.txt           # 纯文本模式
    python -m promptlint check-text  < prompt.txt
    python -m promptlint rules                            # 打印生效规则
"""
import argparse
import io
import json
import os
import sys

from . import engine, report, rules


def _read_json(path):
    with io.open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _read_text(path):
    """读文本：'-' 或空表示 stdin；文件一律按 UTF-8 解。"""
    if path and path != '-':
        with io.open(path, 'r', encoding='utf-8') as f:
            return f.read()
    stream = getattr(sys.stdin, 'buffer', None)
    data = stream.read() if stream is not None else sys.stdin.read().encode('utf-8')
    return data.decode('utf-8', 'replace')


def _color(args):
    if args.no_color:
        return False
    return report.use_color()


def _check_one(path, texts, limits, args):
    data = _read_json(path)
    issues = engine.check_story(data, texts, limits)
    g = engine.grade(issues)
    if args.fix:
        raw = json.dumps(data, ensure_ascii=False, indent=2)
        sys.stdout.write(engine.repair_prompt(issues, raw) + '\n')
        return g, issues
    if args.json:
        sys.stdout.write(report.render_json(issues, g, os.path.basename(path)) + '\n')
    else:
        sys.stdout.write(report.render(issues, _color(args), os.path.basename(path)) + '\n')
    return g, issues


def cmd_check(args):
    texts, limits = rules.load_texts(args.rules)
    if not args.files:
        sys.stderr.write('至少给一个 JSON 文件；只检查一段文字请用 check-text\n')
        return 2
    rows = []
    worst = 0
    for path in args.files:
        if not os.path.exists(path):
            sys.stderr.write('找不到文件：%s\n' % path)
            worst = 2
            continue
        try:
            g, issues = _check_one(path, texts, limits, args)
        except json.JSONDecodeError as e:
            sys.stderr.write('%s 不是合法 JSON：%s\n' % (path, e))
            worst = 2
            continue
        s = engine.stats(issues)
        try:
            chars = len(json.dumps(_read_json(path), ensure_ascii=False))
        except Exception:
            chars = 0
        rows.append((os.path.basename(path), g, s.get('bad', 0), s.get('warn', 0), chars))
        if g == 'bad':
            worst = max(worst, 1)
        if not args.fix and not args.json:
            sys.stdout.write('\n')

    if len(rows) > 1 and not args.fix and not args.json:
        sys.stdout.write(report.render_summary(rows, _color(args)) + '\n')
    if args.strict and any(r[1] != 'ok' for r in rows):
        worst = max(worst, 1)
    return worst


def cmd_check_text(args):
    """纯文本模式：不检查 JSON 结构，只对一段文字跑词表规则。"""
    texts, limits = rules.load_texts(args.rules)
    sources = args.files or ['-']
    worst = 0
    multiple = len(sources) > 1
    for src in sources:
        label = 'stdin' if src == '-' else os.path.basename(src)
        try:
            raw = _read_text(src)
        except OSError as e:
            sys.stderr.write('读不到输入 %s：%s\n' % (src, e))
            worst = 2
            continue
        issues = engine.check_text(raw, texts, limits)
        g = engine.grade(issues)
        if args.json:
            sys.stdout.write(report.render_json(issues, g, label) + '\n')
        else:
            sys.stdout.write(report.render(issues, _color(args), label) + '\n')
            if multiple:
                sys.stdout.write('\n')
        if g == 'bad' or (args.strict and issues):
            worst = max(worst, 1)
    return worst


def cmd_rules(args):
    texts, limits = rules.load_texts(args.rules)
    lines = ['# 词表', '']
    for k in sorted(texts):
        v = texts[k]
        if k == 'conflict_pairs':
            body = '；'.join('%s ↔ %s' % tuple(p) for p in engine._pairs(texts)) or '（空）'
            lines.append('- %s（%d）：%s' % (k, len(v), body))
        else:
            lines.append('- %s（%d）：%s' % (k, len(v), '、'.join(str(x) for x in v)))
        if k in rules.KEY_HELP:
            lines.append('    %s' % rules.KEY_HELP[k])
    lines.append('')
    lines.append('# 阈值')
    for k in sorted(limits):
        lines.append('- %s = %s' % (k, limits[k]))
        if k in rules.LIMIT_HELP:
            lines.append('    %s' % rules.LIMIT_HELP[k])
    sys.stdout.write('\n'.join(lines) + '\n')
    return 0


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--rules', metavar='JSON', help='用 JSON 覆盖默认 ruleset（只写要改的键）')
    common.add_argument('--no-color', action='store_true', help='关闭彩色输出')

    p = argparse.ArgumentParser(
        prog='promptlint', parents=[common],
        description='提示词规范检查器：用一份可配置的规则表（ruleset）批量检查提示词里'
                    '会让生成结果跑偏的写法，输出带定位和修改建议的清单，或直接给出修好的版本。'
                    '内置 ruleset 面向电影分镜 / 图生视频；--rules 可换成任何领域的词表。'
                    '只有一段文字时用 check-text（纯文本模式）。')
    sub = p.add_subparsers(dest='cmd')

    c = sub.add_parser('check', parents=[common],
                       help='结构化检查一个或多个 JSON（资产表 / 分段表 / 视频参数）')
    c.add_argument('files', nargs='*')
    c.add_argument('--json', action='store_true', help='输出机器可读 JSON')
    c.add_argument('--fix', action='store_true', help='输出可直接喂回模型的修复提示词')
    c.add_argument('--strict', action='store_true', help='有警告也返回非 0（默认只有错误才返回 1）')
    c.set_defaults(func=cmd_check)

    t = sub.add_parser('check-text', parents=[common],
                       help='纯文本模式：不检查 JSON 结构，只对一段文字跑词表规则（stdin 或文件）')
    t.add_argument('files', nargs='*', help='文本文件；不写或写 - 则读 stdin')
    t.add_argument('--json', action='store_true', help='输出机器可读 JSON')
    t.add_argument('--strict', action='store_true', help='有警告也返回非 0')
    t.set_defaults(func=cmd_check_text)

    r = sub.add_parser('rules', parents=[common], help='打印当前生效的词表、阈值与字段说明')
    r.set_defaults(func=cmd_rules)

    return p


def main(argv=None):
    p = build_parser()
    args = p.parse_args(argv)
    if not getattr(args, 'func', None):
        p.print_help()
        return 0
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
