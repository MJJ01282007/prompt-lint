# -*- coding: utf-8 -*-
"""promptlint —— 分镜 / 提示词规则体检器。

纯标准库实现，不联网、不调用任何模型，只做「规则能不能过」的判定。

最小用法：

    from promptlint import check_story, render, grade
    issues = check_story({"assets": [...], "shots": [...], "video": {...}})
    print(render(issues))
    print(grade(issues))        # ok / warn / bad

命令行：

    python -m promptlint check story.json
"""
__version__ = '1.0.0'

from .engine import (  # noqa: F401
    Issue, check_asset, check_shots, check_video, check_story,
    grade, stats, repair_prompt, han_count, strip_negative,
)
from .report import render, render_json, render_summary  # noqa: F401
from . import rules  # noqa: F401
