"""普通话语音相关工具模块"""

from .methods import (
    calculate_final_similarity,
    calculate_initial_similarity,
    get_similar_finals,
    get_initial_final_for_word,
    split_initial_final,
    PUTONGHUA_INITIALS,
    PUTONGHUA_FINALS,
)
from .structure import PhoneticTrie


__all__ = [
    "PhoneticTrie",
    "get_initial_final_for_word",
    "split_initial_final",
    "calculate_initial_similarity",
    "calculate_final_similarity",
    "get_similar_finals",
    "PUTONGHUA_INITIALS",
    "PUTONGHUA_FINALS",
]

if __name__ == "__main__":
    print(get_initial_final_for_word("我想玩"))
    print(get_initial_final_for_word("我是逆蝶"))