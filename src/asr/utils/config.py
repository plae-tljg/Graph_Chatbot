"""配置加载模块（包含语音配置和词汇字典配置）"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from .paths import PHONETICS_CONFIG, WORDS_DICT

# ============================================================================
# 语音配置加载
# ============================================================================


def load_phonetic_config(path: Path | None = None) -> Dict:
    """加载普通话声母、韵母及相似度配置"""
    config_path = path or PHONETICS_CONFIG
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


# 加载配置（模块级）
PHONETIC_CONFIG = load_phonetic_config()

# ============================================================================
# 词汇字典配置加载
# ============================================================================


def load_words(file_path: Path | None = None) -> Dict[str, List[str]]:
    """加载词汇字典"""
    path = file_path or WORDS_DICT
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

