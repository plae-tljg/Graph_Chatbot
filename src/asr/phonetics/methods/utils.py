"""普通话拼音处理工具"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import List, Tuple

from pypinyin import pinyin, Style

from .similarity import PUTONGHUA_INITIALS


def split_initial_final(syllable: str) -> Tuple[str, str, str]:
    """将普通话拼音音节分解为声母、韵母和声调"""
    # 提取声调（1-4）
    tone_match = re.search(r"([1-4])", syllable)
    tone = tone_match.group(1) if tone_match else ""

    syllable_no_tone = re.sub(r"[1-4]", "", syllable)

    for initial in sorted(PUTONGHUA_INITIALS, key=lambda x: len(x), reverse=True):
        if not initial:
            continue
        if syllable_no_tone.startswith(initial):
            final = syllable_no_tone[len(initial):]
            return initial, final, tone

    return "", syllable_no_tone, tone


@lru_cache(maxsize=2048)
def get_initial_final_for_word(word: str) -> List[Tuple[str, str, str]]:
    """获取词汇的声母、韵母和声调列表"""
    # 使用pypinyin获取带声调的拼音
    pinyin_result = pinyin(word, style=Style.TONE3, heteronym=False)
    if not pinyin_result:
        return []

    result: List[Tuple[str, str, str]] = []
    for pinyin_list in pinyin_result:
        if pinyin_list:
            syllable = pinyin_list[0]
            result.append(split_initial_final(syllable))
    return result
