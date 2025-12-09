"""统一管理项目路径"""
from __future__ import annotations

import sys
from pathlib import Path

# 获取项目根目录（src 的父目录，现在 asr 在 src/asr 下）
ROOT = Path(__file__).resolve().parent.parent.parent.parent
SRC = ROOT / "src"
DATA = ROOT / "data"

# 将项目根目录添加到 Python 路径（如果还没有）
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# 常用数据路径
PHONETICS_CONFIG = DATA / "phonetics" / "putonghua_phonetics.json"
WORDS_DICT = DATA / "words.json"

__all__ = ["ROOT", "SRC", "DATA", "PHONETICS_CONFIG", "WORDS_DICT"]

