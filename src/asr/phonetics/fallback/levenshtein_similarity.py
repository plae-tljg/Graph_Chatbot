"""使用编辑距离（Levenshtein距离）计算字符级相似度，作为韵母相似度的后备方案"""
from __future__ import annotations


def calculate_string_similarity(s1: str, s2: str) -> float:
    """使用编辑距离（Levenshtein距离）计算字符串相似度"""
    if not s1 or not s2:
        return 0.0

    if len(s1) == len(s2) == 0:
        return 1.0

    if len(s1) <= 2 and len(s2) <= 2:
        common_chars = sum(1 for c in s1 if c in s2)
        return common_chars / max(len(s1), len(s2))

    def levenshtein(a: str, b: str) -> int:
        if len(a) < len(b):
            return levenshtein(b, a)
        if len(b) == 0:
            return len(a)

        previous_row = list(range(len(b) + 1))
        for i, c1 in enumerate(a):
            current_row = [i + 1]
            for j, c2 in enumerate(b):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        return previous_row[-1]

    distance = levenshtein(s1, s2)
    max_len = max(len(s1), len(s2))
    return max(0.0, 1.0 - distance / max_len)

