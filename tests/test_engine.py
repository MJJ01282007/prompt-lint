# -*- coding: utf-8 -*-
"""单元测试：python -m unittest discover -s tests -v"""
import contextlib
import io
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from promptlint import engine, rules, report  # noqa: E402

TEXTS, LIMITS = rules.load_texts()


def load(name):
    with io.open(os.path.join(ROOT, 'examples', name), encoding='utf-8') as f:
        return json.load(f)


class TestAsset(unittest.TestCase):
    def test_good_assets_pass(self):
        data = load('story-good.json')
        for a in data['assets']:
            issues = engine.check_asset(a, texts=TEXTS, limits=LIMITS)
            self.assertEqual(issues, [], '%s 应无问题，实际 %r' % (a['name'], issues))

    def test_missing_fields(self):
        issues = engine.check_asset({'type': 'char'}, texts=TEXTS, limits=LIMITS)
        codes = [i.code for i in issues]
        self.assertIn('R5', codes)

    def test_negative_words_not_flagged(self):
        """negative 里写 3D/写实 是正确用法，不能算错。"""
        a = dict(load('story-good.json')['assets'][0])
        a['negative'] = '3D, 写实, 照片'
        issues = engine.check_asset(a, texts=TEXTS, limits=LIMITS)
        self.assertFalse([i for i in issues if i.code == 'R9'],
                         'negative 中的风格词不应触发 R9')

    def test_face_detail_flagged(self):
        a = dict(load('story-good.json')['assets'][0])
        a['desc_zh'] = a['desc_zh'] + '，嘴唇偏薄，鼻梁挺直'
        issues = engine.check_asset(a, texts=TEXTS, limits=LIMITS)
        self.assertTrue([i for i in issues if i.code == 'R8'])

    def test_scene_with_human_flagged(self):
        s = dict(load('story-good.json')['assets'][1])
        s['desc_zh'] = '雨夜巷口，他站在那里'
        issues = engine.check_asset(s, texts=TEXTS, limits=LIMITS)
        self.assertTrue([i for i in issues if i.code == 'R13'])

    def test_prop_with_hand_flagged(self):
        p = dict(load('story-good.json')['assets'][2])
        p['desc_zh'] = '手持的黑色长柄伞，金属伞骨'
        issues = engine.check_asset(p, texts=TEXTS, limits=LIMITS)
        self.assertTrue([i for i in issues if i.code == 'R16'])


class TestShots(unittest.TestCase):
    def test_invalid_size(self):
        issues = engine.check_shots([{'shot_size': '中距离构图', 'dur': 3}], texts=TEXTS, limits=LIMITS)
        self.assertTrue([i for i in issues if i.code == 'R18'])

    def test_repeat_size_warn(self):
        shots = [{'shot_size': '中景', 'dur': 3}, {'shot_size': '中景', 'dur': 3}]
        issues = engine.check_shots(shots, texts=TEXTS, limits=LIMITS)
        self.assertTrue([i for i in issues if i.code == 'R18' and i.level == 'warn'])

    def test_duration_sum(self):
        shots = [{'shot_size': '远景', 'dur': 3}, {'shot_size': '近景', 'dur': 3}]
        issues = engine.check_shots(shots, total_sec=20, texts=TEXTS, limits=LIMITS)
        self.assertTrue([i for i in issues if i.code == 'R19'])

    def test_empty(self):
        self.assertEqual(engine.grade(engine.check_shots([], texts=TEXTS, limits=LIMITS)), 'bad')


class TestVideo(unittest.TestCase):
    def test_ok(self):
        v = {'text': '人物静止，缓慢推镜', 'move': '缓慢推镜', 'duration': 5}
        self.assertEqual(engine.check_video(v, texts=TEXTS, limits=LIMITS), [])

    def test_bad_duration(self):
        v = {'text': '缓慢推镜', 'move': '推镜', 'duration': 8}
        codes = [i.code for i in engine.check_video(v, texts=TEXTS, limits=LIMITS)]
        self.assertIn('R20', codes)

    def test_overlay_word(self):
        v = {'text': '画面加文字水印，缓慢推镜', 'move': '推镜', 'duration': 5}
        codes = [i.code for i in engine.check_video(v, texts=TEXTS, limits=LIMITS)]
        self.assertIn('X1', codes)

    def test_negative_clause_ignored(self):
        """「不要出现文字水印」不应触发 X1。"""
        v = {'text': '缓慢推镜，不要出现文字水印', 'move': '推镜', 'duration': 5}
        codes = [i.code for i in engine.check_video(v, texts=TEXTS, limits=LIMITS)]
        self.assertNotIn('X1', codes)


class TestStory(unittest.TestCase):
    def test_bad_story(self):
        data = load('story-bad.json')
        issues = engine.check_story(data, TEXTS, LIMITS)
        self.assertEqual(engine.grade(issues), 'bad')
        self.assertGreater(len(issues), 10)

    def test_good_story(self):
        data = load('story-good.json')
        issues = engine.check_story(data, TEXTS, LIMITS)
        self.assertEqual(engine.grade(issues), 'ok', repr([i.as_dict() for i in issues]))

    def test_stats(self):
        issues = engine.check_story(load('story-bad.json'), TEXTS, LIMITS)
        s = engine.stats(issues)
        self.assertEqual(s['bad'] + s['warn'], len(issues))

    def test_repair_prompt_contains_items(self):
        issues = engine.check_story(load('story-bad.json'), TEXTS, LIMITS)
        txt = engine.repair_prompt(issues, '{}')
        self.assertIn('R7', txt)
        self.assertIn('上一次的输出', txt)

    def test_rules_override(self):
        texts, limits = rules.load_texts(os.path.join(ROOT, 'examples', 'custom-rules.json'))
        self.assertEqual(limits['char'], 60)
        self.assertIn('赛博', texts['bad_style'])


class TestReport(unittest.TestCase):
    def test_render_empty(self):
        self.assertIn('通过', report.render([], False))

    def test_json_roundtrip(self):
        issues = engine.check_story(load('story-bad.json'), TEXTS, LIMITS)
        payload = json.loads(report.render_json(issues, engine.grade(issues), 'x.json'))
        self.assertEqual(payload['count'], len(issues))
        self.assertEqual(payload['grade'], 'bad')
        self.assertTrue(all('code' in i for i in payload['issues']))

    def test_table_width_cjk(self):
        t = report.render_table(['项', '值'], [['中文', 'ok']])
        self.assertIn('中文', t)
        widths = set(report._w(l) for l in t.split('\n'))
        self.assertEqual(len(widths), 1, '每行显示宽度应一致')

class TestTextMode(unittest.TestCase):
    """纯文本模式（check-text）：不检查结构，只跑词表。"""

    def test_hits(self):
        issues = engine.check_text('写实照片质感，画面右上角加文字水印，人物奔跑', TEXTS, LIMITS)
        codes = [i.code for i in issues]
        for code in ('R9', 'X1', 'R2'):
            self.assertIn(code, codes)

    def test_clean_text_passes(self):
        self.assertEqual(engine.check_text('赛璐璐平涂，暖侧光，缓慢推镜', TEXTS, LIMITS), [])

    def test_negative_clause_ignored(self):
        issues = engine.check_text('赛璐璐平涂，不要出现文字水印', TEXTS, LIMITS)
        self.assertFalse([i for i in issues if i.code == 'X1'])

    def test_length_limit(self):
        texts, limits = rules.load_texts()
        limits = dict(limits)
        limits['text'] = 5
        issues = engine.check_text('赛璐璐平涂平涂平涂', texts, limits)
        self.assertTrue([i for i in issues if i.code == 'R6'])


class TestUiRuleset(unittest.TestCase):
    """非影视 ruleset：同一套 check 函数，换成 UI 领域的词表与措辞。"""

    def setUp(self):
        self.texts, self.limits = rules.load_texts(
            os.path.join(ROOT, 'examples', 'rules-ui.json'))

    def test_ruleset_loaded(self):
        self.assertEqual(self.limits['char'], 120)
        self.assertIn('拟物', self.texts['bad_style'])
        self.assertEqual(self.texts['labels']['lower']['name'], '配色')

    def test_ui_good_passes(self):
        issues = engine.check_story(load('ui-good.json'), self.texts, self.limits)
        self.assertEqual(issues, [], repr([i.as_dict() for i in issues]))

    def test_ui_bad_flags_conflict(self):
        issues = engine.check_story(load('ui-bad.json'), self.texts, self.limits)
        codes = [i.code for i in issues]
        self.assertIn('R21', codes)
        self.assertIn('R7', codes)
        self.assertEqual(engine.grade(issues), 'bad')


class TestCli(unittest.TestCase):
    def test_check_text_reads_stdin(self):
        from promptlint import __main__ as cli
        old_stdin = sys.stdin
        sys.stdin = io.StringIO('写实照片质感，人物奔跑')
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = cli.main(['check-text'])
        finally:
            sys.stdin = old_stdin
        self.assertEqual(code, 1)
        self.assertIn('R9', buf.getvalue())

    def test_check_text_file(self):
        from promptlint import __main__ as cli
        path = os.path.join(HERE, 'tmp_note.txt')
        with io.open(path, 'w', encoding='utf-8') as f:
            f.write('雨夜巷口，人物静止，缓慢推镜')
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(['check-text', path])
        finally:
            os.remove(path)
        self.assertEqual(code, 0)
        self.assertIn('通过', buf.getvalue())


if __name__ == '__main__':
    unittest.main()
