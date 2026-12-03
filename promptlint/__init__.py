# -*- coding: utf-8 -*-
"""promptlint —— 提示词规范检查器。

纯标准库实现，不联网、不调用任何模型，只做「这份提示词过不过规范」
的判定。内置 ruleset 面向电影分镜 / 图生视频，可用 --rules 换成自己
领域的词表（UI 生成、商品图、漫画分镜、3D 渲染都行）。

最小用法：

    from promptlint import check_story, check_text, render, grade
    issues = check_story({"assets": [...], "shots": [...], "video": {...}})
    print(render(issues))
    print(grade(issues))        # ok / warn / bad

    print(render(check_text("赛璐璐平涂，缓慢推镜")))

命令行：

    python -m promptlint check story.json
    python -m promptlint check-text prompt.txt
"""
__version__ = '1.1.0'

from .engine import (  # noqa: F401
    Issue, check_asset, check_shots, check_video, check_story, check_text,
    grade, stats, repair_prompt, han_count, strip_negative,
)
from .report import render, render_json, render_summary  # noqa: F401
from . import rules  # noqa: F401
