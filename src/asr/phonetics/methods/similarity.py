"""普通话声母、韵母相似度计算"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from ...utils import PHONETIC_CONFIG
from ..fallback import calculate_string_similarity

# 从配置中提取数据
PUTONGHUA_INITIALS: List[str] = PHONETIC_CONFIG.get("initials", [])
PUTONGHUA_FINALS: List[str] = PHONETIC_CONFIG.get("finals", [])

_INITIAL_SIMILARITY_DEFAULT: float = PHONETIC_CONFIG.get("initial_similarity", {}).get("default", 0.0)
_INITIAL_SIMILARITY_RAW: Dict[str, Dict[str, float]] = PHONETIC_CONFIG.get("initial_similarity", {}).get("pairs", {})

_FINAL_SIMILARITY_DEFAULT: float = PHONETIC_CONFIG.get("final_similarity", {}).get("default", 0.0)
_FINAL_SIMILARITY_RAW: Dict[str, Dict[str, float]] = PHONETIC_CONFIG.get("final_similarity", {}).get("pairs", {})


def _build_similarity_map(raw_pairs: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, float]]:
    """将配置中的相似度对整理为对称映射"""
    similarity_map: Dict[str, Dict[str, float]] = defaultdict(dict)
    for src, targets in raw_pairs.items():
        for target, score in targets.items():
            similarity_map[src][target] = score
            similarity_map[target][src] = score
    return {key: dict(value.items()) for key, value in similarity_map.items()}


_INITIAL_SIMILARITY_MAP = _build_similarity_map(_INITIAL_SIMILARITY_RAW)
_FINAL_SIMILARITY_MAP = _build_similarity_map(_FINAL_SIMILARITY_RAW)


def calculate_initial_similarity(initial1: str, initial2: str) -> float:
    """计算两个声母之间的相似度"""
    if initial1 == initial2:
        return 1.0
    return _INITIAL_SIMILARITY_MAP.get(initial1, {}).get(initial2, _INITIAL_SIMILARITY_DEFAULT)


def calculate_final_similarity(final1: str, final2: str) -> float:
    """计算两个普通话韵母之间的相似度"""
    if final1 == final2:
        return 1.0
    score = _FINAL_SIMILARITY_MAP.get(final1, {}).get(final2)
    if score is not None:
        return score
    # 使用字符级相似度作为后备方案，并与默认值取较大者
    fallback = calculate_string_similarity(final1, final2)
    return max(_FINAL_SIMILARITY_DEFAULT, fallback)


def get_similar_finals(final: str) -> List[str]:
    """根据韵母获取所有相似韵母列表"""
    return sorted(_FINAL_SIMILARITY_MAP.get(final, {}).keys())

