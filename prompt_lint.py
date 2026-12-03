# -*- coding: utf-8 -*-
"""兼容入口：python prompt_lint.py check xxx.json"""
import sys
from promptlint.__main__ import main

if __name__ == '__main__':
    sys.exit(main())
