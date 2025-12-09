"""校正应用模块"""
from __future__ import annotations

from typing import List, Tuple, Dict
from src.asr.phonetics import get_initial_final_for_word
from .position_mapper import PositionMapper
from .validators import MatchValidator
from src.asr.phonetics.fallback import calculate_string_similarity


class CorrectionApplier:
    """校正应用器"""
    
    def __init__(self, valid_words_set: set, correct_words_set: set = None, logger=None):
        """
        初始化校正应用器
        
        Args:
            valid_words_set: 有效词集合
            correct_words_set: 正确词集合（用于检查原始片段是否已经是正确词）
            logger: 日志记录器
        """
        self.validator = MatchValidator(valid_words_set, logger)
        self.position_mapper = PositionMapper(logger)
        self.correct_words_set = correct_words_set or valid_words_set
        self.logger = logger
        self.logger = logger
    
    def apply_corrections(
        self, 
        original_text: str, 
        matches: List[Tuple[str, int, int, float]]
    ) -> str:
        """
        应用校正到文本
        
        使用基于拼音位置的智能替换策略：
        1. 将拼音位置映射到字符位置
        2. 按分数和位置优先级选择最佳匹配
        3. 从后往前替换以避免位置偏移
        4. 添加严格验证，防止错误替换
        
        Args:
            original_text: 原始文本
            matches: 匹配结果列表，每个元素为 (word, pinyin_start, pinyin_end, score)
            
        Returns:
            str: 校正后的文本
        """
        if not matches:
            return original_text
        
        # 获取原始文本的拼音序列，用于位置映射
        original_pinyin = get_initial_final_for_word(original_text)
        if not original_pinyin:
            return original_text
        
        if self.logger:
            self.logger.debug("开始应用校正: 原始文本='%s', 拼音长度=%d, 匹配数=%d", 
                            original_text, len(original_pinyin), len(matches))
        
        # 按位置分组，每个位置只保留最高分的匹配
        # 如果有多个相同分数的匹配，优先选择与原始文本字符相似度更高的（通常简体优先）
        best_matches: Dict[Tuple[int, int], Tuple[str, float, float]] = {}  # (word, score, char_similarity)
        for word, pinyin_start, pinyin_end, score in matches:
            # 验证：只处理字典中存在的词
            if not self.validator.validate_word_in_dict(word):
                continue
            
            # 验证：匹配的拼音长度应该与词的拼音长度相近
            word_pinyin = get_initial_final_for_word(word)
            if word_pinyin:
                matched_pinyin_length = pinyin_end - pinyin_start
                word_pinyin_length = len(word_pinyin)
                if not self.validator.validate_pinyin_length(matched_pinyin_length, word_pinyin_length, word):
                    continue
            
            # 计算字符相似度（用于选择最佳匹配）
            # 先进行位置映射以获取准确的原始文本片段
            char_start, char_end = self.position_mapper.pinyin_to_char_pos(
                original_text, original_pinyin, pinyin_start, pinyin_end
            )
            if char_start is not None and char_end is not None:
                original_segment = original_text[char_start:char_end]
                char_sim = calculate_string_similarity(original_segment, word) if original_segment and word else 0.0
            else:
                # 如果位置映射失败，使用粗略估计
                estimated_segment = original_text[min(pinyin_start, len(original_text)):min(pinyin_end, len(original_text))]
                char_sim = calculate_string_similarity(estimated_segment, word) if estimated_segment and word else 0.0
            
            key = (pinyin_start, pinyin_end)
            if key not in best_matches:
                best_matches[key] = (word, score, char_sim)
                if self.logger:
                    self.logger.debug("选择匹配: '%s' 位置 %d-%d 分数 %.3f 字符相似度 %.3f", 
                                    word, pinyin_start, pinyin_end, score, char_sim)
            elif score > best_matches[key][1]:
                # 分数更高，直接替换
                best_matches[key] = (word, score, char_sim)
                if self.logger:
                    self.logger.debug("选择匹配: '%s' 位置 %d-%d 分数 %.3f 字符相似度 %.3f (替换分数 %.3f 的匹配)", 
                                    word, pinyin_start, pinyin_end, score, char_sim, best_matches[key][1])
            elif score == best_matches[key][1] and char_sim > best_matches[key][2]:
                # 分数相同，但字符相似度更高（优先选择简体）
                best_matches[key] = (word, score, char_sim)
                if self.logger:
                    self.logger.debug("选择匹配: '%s' 位置 %d-%d 分数 %.3f 字符相似度 %.3f (替换字符相似度 %.3f 的匹配)", 
                                    word, pinyin_start, pinyin_end, score, char_sim, best_matches[key][2])
        
        # 将拼音位置转换为字符位置
        char_replacements: List[Tuple[int, int, str, float]] = []
        for (pinyin_start, pinyin_end), (word, score, _) in best_matches.items():
            char_start, char_end = self.position_mapper.pinyin_to_char_pos(
                original_text, original_pinyin, pinyin_start, pinyin_end
            )
            if char_start is not None and char_end is not None:
                # 验证：检查映射后的字符位置是否合理
                expected_char_len = len(word)
                actual_char_len = char_end - char_start
                
                if not self.validator.validate_char_length(
                    expected_char_len, actual_char_len, word, char_start, char_end, 
                    pinyin_start, pinyin_end, original_text[char_start:char_end]
                ):
                    continue
                
                # 验证字符相似度
                original_segment = original_text[char_start:char_end]
                is_valid, char_similarity = self.validator.validate_char_similarity(
                    original_segment, word, score
                )
                if not is_valid:
                    continue
                
                # 如果原始片段和词完全相同，直接使用
                if original_segment == word:
                    char_replacements.append((char_start, char_end, word, score))
                    continue
                
                # 尝试修正：如果长度不匹配但差异在1个字符内，调整结束位置
                if expected_char_len != actual_char_len and char_start + expected_char_len <= len(original_text):
                    char_end = char_start + expected_char_len
                    if self.logger:
                        self.logger.debug("修正位置映射: %d-%d", char_start, char_end)
                
                char_replacements.append((char_start, char_end, word, score))
        
        if not char_replacements:
            return original_text
        
        # 检查重叠的替换，只保留最高分的
        filtered_replacements = self._filter_overlapping_replacements(char_replacements)
        
        # 按字符起始位置排序，从后往前替换（避免位置偏移问题）
        filtered_replacements.sort(key=lambda x: x[0], reverse=True)
        
        # 应用替换
        return self._apply_replacements(original_text, filtered_replacements)
    
    def _filter_overlapping_replacements(
        self, 
        char_replacements: List[Tuple[int, int, str, float]]
    ) -> List[Tuple[int, int, str, float]]:
        """过滤重叠的替换，优先保留分数更高的，分数相同时优先保留更长的匹配"""
        filtered_replacements: List[Tuple[int, int, str, float]] = []
        # 按起始位置、分数（降序）、长度（降序）排序，确保更长的匹配优先处理
        char_replacements.sort(key=lambda x: (x[0], -x[3], -(x[1] - x[0])))
        
        for char_start, char_end, word, score in char_replacements:
            overlap = False
            for i, (prev_start, prev_end, prev_word, prev_score) in enumerate(filtered_replacements):
                # 检查重叠
                if not (char_end <= prev_start or char_start >= prev_end):
                    # 有重叠，优先保留分数更高的
                    if score > prev_score:
                        filtered_replacements.remove((prev_start, prev_end, prev_word, prev_score))
                        if self.logger:
                            self.logger.debug("移除重叠替换 '%s' (分数 %.3f)，保留 '%s' (分数 %.3f)", 
                                            prev_word, prev_score, word, score)
                        break
                    elif score == prev_score:
                        # 分数相同，优先保留更长的匹配
                        current_len = char_end - char_start
                        prev_len = prev_end - prev_start
                        if current_len > prev_len:
                            filtered_replacements.remove((prev_start, prev_end, prev_word, prev_score))
                            if self.logger:
                                self.logger.debug("移除重叠替换 '%s' (分数 %.3f, 长度 %d)，保留 '%s' (分数 %.3f, 长度 %d)", 
                                                prev_word, prev_score, prev_len, word, score, current_len)
                            break
                        else:
                            overlap = True
                            if self.logger:
                                self.logger.debug("跳过重叠替换 '%s' (分数 %.3f, 长度 %d)，保留 '%s' (分数 %.3f, 长度 %d)", 
                                                word, score, current_len, prev_word, prev_score, prev_len)
                            break
                    else:
                        overlap = True
                        if self.logger:
                            self.logger.debug("跳过重叠替换 '%s' (分数 %.3f)，保留 '%s' (分数 %.3f)", 
                                            word, score, prev_word, prev_score)
                        break
            
            if not overlap:
                filtered_replacements.append((char_start, char_end, word, score))
        
        return filtered_replacements
    
    def _apply_replacements(
        self, 
        original_text: str, 
        filtered_replacements: List[Tuple[int, int, str, float]]
    ) -> str:
        """应用替换到文本"""
        corrected_text = original_text
        for char_start, char_end, word, score in filtered_replacements:
            original_segment = corrected_text[char_start:char_end]
            
            if self.logger:
                self.logger.debug("尝试替换: 位置 %d-%d, 原始片段: '%s' -> 替换为: '%s', 分数: %.3f",
                                char_start, char_end, original_segment, word, score)
            
            # 验证：确保要替换的词在字典中
            if not self.validator.validate_word_in_dict(word):
                continue
            
            # 验证字符相似度
            if original_segment and word:
                if original_segment == word:
                    if self.logger:
                        self.logger.debug("跳过相同替换: '%s' == '%s'", original_segment, word)
                    continue
                
                # 改进：如果原始片段已经是字典中的正确词，不应该替换
                if original_segment.strip() in self.correct_words_set:
                    if self.logger:
                        self.logger.debug("跳过替换: 原始片段 '%s' 已经是字典中的正确词", original_segment)
                    continue
                
                is_valid, char_similarity = self.validator.validate_char_similarity(
                    original_segment, word, score
                )
                if not is_valid:
                    continue
            
            if original_segment != word:
                corrected_text = (
                    corrected_text[:char_start] + 
                    word + 
                    corrected_text[char_end:]
                )
                if self.logger:
                    self.logger.debug("已替换: '%s' -> '%s'", original_segment, word)
        
        # 最终验证：如果校正后的文本长度与原始文本差异过大，可能是错误校正
        if abs(len(corrected_text) - len(original_text)) > len(original_text) * 0.5:
            if self.logger:
                self.logger.warning("校正后文本长度异常: 原始='%s' (长度=%d), 校正后='%s' (长度=%d), 返回原始文本",
                                  original_text, len(original_text), corrected_text, len(corrected_text))
            return original_text
        
        return corrected_text

