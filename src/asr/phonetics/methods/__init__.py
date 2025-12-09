"""语音处理方法模块"""

from .similarity import (
    calculate_final_similarity,
    calculate_initial_similarity,
    get_similar_finals,
    PUTONGHUA_INITIALS,
    PUTONGHUA_FINALS,
)
from .utils import get_initial_final_for_word, split_initial_final

__all__ = [
    "calculate_initial_similarity",
    "calculate_final_similarity",
    "get_similar_finals",
    "get_initial_final_for_word",
    "split_initial_final",
    "PUTONGHUA_INITIALS",
    "PUTONGHUA_FINALS",
]

