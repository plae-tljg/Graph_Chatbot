"""基于声母韵母相似度的字典树，实现普通话ASR匹配"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

from ..methods.similarity import calculate_final_similarity, calculate_initial_similarity, get_similar_finals

Syllable = Tuple[str, str, str]


@dataclass
class PhoneticTrieNode:
    children: Dict[Tuple[str, str], "PhoneticTrieNode"] = field(default_factory=dict)
    words: List[str] = field(default_factory=list)

    def add_word(self, word: str, pinyin_seq: Sequence[Syllable], index: int = 0) -> None:
        if index >= len(pinyin_seq):
            self.words.append(word)
            return

        initial, final, _ = pinyin_seq[index]
        similar_finals = [final] + get_similar_finals(final)
        seen = set()
        for similar_final in similar_finals:
            if similar_final in seen:
                continue
            seen.add(similar_final)
            key = (initial, similar_final)
            child = self.children.setdefault(key, PhoneticTrieNode())
            child.add_word(word, pinyin_seq, index + 1)


class PhoneticTrie:
    def __init__(self, initial_threshold: float = 0.5, final_threshold: float = 0.5):
        self.root = PhoneticTrieNode()
        self.initial_threshold = initial_threshold
        self.final_threshold = final_threshold

    def add_words(self, words_dict: Dict[str, List[str]], pinyin_getter) -> None:
        for words in words_dict.values():
            for word in words:
                pinyin_seq = pinyin_getter(word)
                if pinyin_seq:
                    self.root.add_word(word, pinyin_seq)

    def search(self, asr_pinyin: Sequence[Syllable], min_score: float = 0.7, match_tone: bool = False) -> List[Tuple[str, int, int, float]]:
        results: List[Tuple[str, int, int, float]] = []
        for start_pos in range(len(asr_pinyin)):
            self._dfs_search(
                node=self.root,
                asr_pinyin=asr_pinyin,
                current_pos=start_pos,
                current_path=[],
                start_pos=start_pos,
                results=results,
                min_score=min_score,
                match_tone=match_tone,
            )

        unique_results: Dict[Tuple[str, int, int], Tuple[str, int, int, float]] = {}
        for word, start, end, score in results:
            key = (word, start, end)
            if key not in unique_results or score > unique_results[key][3]:
                unique_results[key] = (word, start, end, score)

        return sorted(unique_results.values(), key=lambda x: (-x[3], x[1]))

    def _dfs_search(
        self,
        node: PhoneticTrieNode,
        asr_pinyin: Sequence[Syllable],
        current_pos: int,
        current_path: List[Syllable],
        start_pos: int,
        results: List[Tuple[str, int, int, float]],
        min_score: float,
        match_tone: bool,
    ) -> None:
        if node.words and current_path:
            score = self._calculate_match_score(current_path, asr_pinyin[start_pos:current_pos], match_tone)
            if score >= min_score:
                for word in node.words:
                    results.append((word, start_pos, current_pos, score))

        if current_pos >= len(asr_pinyin):
            return

        current_initial, current_final, current_tone = asr_pinyin[current_pos]

        for (node_initial, node_final), child in node.children.items():
            initial_sim = calculate_initial_similarity(node_initial, current_initial)
            if initial_sim < self.initial_threshold:
                continue

            final_sim = calculate_final_similarity(current_final, node_final)
            if final_sim < self.final_threshold:
                continue

            new_path = current_path + [(node_initial, node_final, current_tone)]
            self._dfs_search(
                node=child,
                asr_pinyin=asr_pinyin,
                current_pos=current_pos + 1,
                current_path=new_path,
                start_pos=start_pos,
                results=results,
                min_score=min_score,
                match_tone=match_tone,
            )

    def _calculate_match_score(self, pattern_seq: Sequence[Syllable], asr_seq: Sequence[Syllable], match_tone: bool) -> float:
        if len(pattern_seq) != len(asr_seq):
            return 0.0

        total_score = 0.0
        for (p_initial, p_final, p_tone), (a_initial, a_final, a_tone) in zip(pattern_seq, asr_seq):
            initial_score = calculate_initial_similarity(p_initial, a_initial)
            final_score = calculate_final_similarity(p_final, a_final)
            tone_score = 1.0 if not match_tone or p_tone == a_tone else 0.5
            syllable_score = (initial_score * 0.6 + final_score * 0.4) * tone_score
            total_score += syllable_score

        return total_score / len(pattern_seq) if pattern_seq else 0.0
