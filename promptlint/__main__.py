# -*- coding: utf-8 -*-
"""命令行入口。

    python -m promptlint check  story.json
    python -m promptlint check  a.json b.json --json
    python -m promptlint check  story.json --fix > fix.txt
    python -m promptlint rules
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
        sys.stderr.write('至少给一个 JSON 文件\n')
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


def cmd_rules(args):
    texts, limits = rules.load_texts(args.rules)
    lines = ['# 词表', '']
    for k in sorted(texts):
        v = texts[k]
        lines.append('- %s（%d）：%s' % (k, len(v), '、'.join(str(x) for x in v)))
    lines.append('')
    lines.append('# 阈值')
    for k in sorted(limits):
        lines.append('- %s = %s' % (k, limits[k]))
    sys.stdout.write('\n'.join(lines) + '\n')
    return 0


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--rules', metavar='JSON', help='用 JSON 覆盖默认词表与阈值（只写要改的键）')
    common.add_argument('--no-color', action='store_true', help='关闭彩色输出')

    p = argparse.ArgumentParser(
        prog='promptlint', parents=[common],
        description='分镜/提示词规则体检：把写作规范变成机器判定，输出问题清单或修复提示词。')
    sub = p.add_subparsers(dest='cmd')

    c = sub.add_parser('check', parents=[common], help='检查一个或多个 JSON（资产表 / 分镜表 / 视频参数）')
    c.add_argument('files', nargs='*')
    c.add_argument('--json', action='store_true', help='输出机器可读 JSON')
    c.add_argument('--fix', action='store_true', help='输出可直接喂回模型的修复提示词')
    c.add_argument('--strict', action='store_true', help='有警告也返回非 0（默认只有错误才返回 1）')
    c.set_defaults(func=cmd_check)

    r = sub.add_parser('rules', parents=[common], help='打印当前生效的词表与阈值')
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
