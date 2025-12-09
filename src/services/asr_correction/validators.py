"""验证逻辑模块"""
from __future__ import annotations

from typing import Tuple, Optional
from src.asr.phonetics.fallback import calculate_string_similarity


class MatchValidator:
    """匹配验证器"""
    
    def __init__(self, valid_words_set: set, logger=None):
        """
        初始化验证器
        
        Args:
            valid_words_set: 有效词集合
            logger: 日志记录器
        """
        self.valid_words_set = valid_words_set
        self.logger = logger
    
    def validate_word_in_dict(self, word: str) -> bool:
        """验证词是否在字典中"""
        if word not in self.valid_words_set:
            if self.logger:
                self.logger.debug("跳过匹配 '%s'：不在字典中", word)
            return False
        return True
    
    def validate_pinyin_length(
        self, 
        matched_pinyin_length: int, 
        word_pinyin_length: int, 
        word: str
    ) -> bool:
        """验证拼音长度是否匹配"""
        if abs(matched_pinyin_length - word_pinyin_length) > 1:
            if self.logger:
                self.logger.debug("跳过匹配 '%s'：拼音长度不匹配 (匹配长度=%d, 词长度=%d)", 
                                word, matched_pinyin_length, word_pinyin_length)
            return False
        return True
    
    def validate_char_length(
        self, 
        expected_char_len: int, 
        actual_char_len: int, 
        word: str,
        char_start: int,
        char_end: int,
        pinyin_start: int,
        pinyin_end: int,
        original_segment: str
    ) -> bool:
        """验证字符长度是否匹配"""
        if abs(expected_char_len - actual_char_len) > 1:
            if self.logger:
                self.logger.warning("跳过位置映射错误: 词 '%s' 长度 %d, 但映射位置 %d-%d 长度为 %d, 拼音位置 %d-%d, 原始文本片段='%s'",
                                  word, expected_char_len, char_start, char_end, actual_char_len, pinyin_start, pinyin_end, original_segment)
            return False
        return True
    
    def validate_char_similarity(
        self, 
        original_segment: str, 
        word: str, 
        score: float
    ) -> Tuple[bool, float]:
        """
        验证字符相似度
        
        Returns:
            Tuple[bool, float]: (是否通过验证, 字符相似度)
        """
        if not original_segment or not word:
            return True, 1.0
        
        # 如果原始片段和词完全相同，直接通过
        if original_segment == word:
            return True, 1.0
        
        # 计算字符相似度（使用编辑距离）
        char_similarity = calculate_string_similarity(original_segment, word)
        
        # 改进：对于高拼音分数的匹配，大幅降低字符相似度要求
        # 因为ASR错误可能导致字符完全不同但拼音相似（如"有子民"和"邱子文"、"珠尊"和"知專"）
        # 对于拼音分数=1.0的完美匹配，完全信任拼音相似度，忽略字符相似度
        if score >= 1.0:
            # 完美拼音匹配，只要长度匹配就接受（ASR错误时字符可能完全不同）
            len_diff = abs(len(original_segment) - len(word))
            if len_diff <= 2:  # 允许2个字符的长度差异
                return True, char_similarity
            # 如果长度差异太大，仍然拒绝
            if self.logger:
                self.logger.warning("跳过可疑匹配: 原始片段='%s' 与词 '%s' 长度差异过大 (长度差=%d, 拼音分数=%.3f)",
                                  original_segment, word, len_diff, score)
            return False, char_similarity
        
        # 对于高拼音分数（>=0.9但<1.0），大幅降低字符相似度要求
        # 从0.3降低到0.1，因为ASR错误时字符可能完全不同
        min_char_similarity = 0.1 if score >= 0.9 else 0.5
        
        # 如果字符相似度太低，拒绝
        if char_similarity < min_char_similarity:
            if self.logger:
                self.logger.warning("跳过可疑匹配: 原始片段='%s' 与词 '%s' 字符相似度太低 (%.3f, 要求>=%.2f, 拼音分数=%.3f)",
                                  original_segment, word, char_similarity, min_char_similarity, score)
            return False, char_similarity
        
        # 如果长度差异超过2个字符，且字符相似度不够高，拒绝
        len_diff = abs(len(original_segment) - len(word))
        min_similarity_for_len_diff = 0.5 if score >= 0.9 else 0.7
        if len_diff > 2 and char_similarity < min_similarity_for_len_diff:
            if self.logger:
                self.logger.warning("跳过可疑匹配: 原始片段='%s' 与词 '%s' 差异过大 (长度差=%d, 相似度=%.3f, 拼音分数=%.3f)",
                                  original_segment, word, len_diff, char_similarity, score)
            return False, char_similarity
        
        return True, char_similarity

