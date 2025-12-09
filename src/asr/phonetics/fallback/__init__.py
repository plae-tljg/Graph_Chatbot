"""语音相似度后备策略模块"""

from .levenshtein_similarity import calculate_string_similarity

__all__ = ["calculate_string_similarity"]
