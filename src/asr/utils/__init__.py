"""通用工具模块（包含路径管理和配置加载）"""

from .config import load_phonetic_config, load_words, PHONETIC_CONFIG
from .paths import ROOT, SRC, DATA, PHONETICS_CONFIG, WORDS_DICT

__all__ = [
    "ROOT",
    "SRC",
    "DATA",
    "PHONETICS_CONFIG",
    "WORDS_DICT",
    "load_phonetic_config",
    "PHONETIC_CONFIG",
    "load_words",
]

