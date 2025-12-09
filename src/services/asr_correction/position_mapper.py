"""拼音位置到字符位置的映射模块"""
from __future__ import annotations

from typing import List, Tuple, Optional


class PositionMapper:
    """位置映射器，用于将拼音位置转换为字符位置"""
    
    def __init__(self, logger=None):
        """
        初始化位置映射器
        
        Args:
            logger: 日志记录器
        """
        self.logger = logger
    
    def pinyin_to_char_pos(
        self, 
        text: str, 
        pinyin_seq: List[Tuple[str, str, str]], 
        pinyin_start: int, 
        pinyin_end: int
    ) -> Tuple[Optional[int], Optional[int]]:
        """
        将拼音位置转换为字符位置
        
        改进：更智能地处理混合文本（中英文）
        
        Args:
            text: 原始文本
            pinyin_seq: 文本的拼音序列
            pinyin_start: 拼音起始位置（拼音序列索引）
            pinyin_end: 拼音结束位置（拼音序列索引）
            
        Returns:
            Tuple[Optional[int], Optional[int]]: (字符起始位置, 字符结束位置)
        """
        if not pinyin_seq or pinyin_start < 0 or pinyin_end > len(pinyin_seq):
            return None, None
        
        # 改进：对于纯中文文本，每个字符对应一个拼音音节
        # 对于混合文本，需要跳过非中文字符来映射
        
        # 如果拼音序列长度等于文本长度，直接映射（纯中文）
        if len(pinyin_seq) == len(text):
            char_start = min(pinyin_start, len(text))
            char_end = min(pinyin_end, len(text))
            return char_start, char_end
        
        # 如果长度不匹配，可能是混合文本（中英文）
        # 需要找到对应中文字符的位置
        if len(pinyin_seq) != len(text):
            # 计算中文字符的数量（用于映射）
            chinese_chars = [i for i, c in enumerate(text) if '\u4e00' <= c <= '\u9fff']
            
            if len(chinese_chars) == len(pinyin_seq):
                # 中文字符数量等于拼音数量，使用中文字符位置映射
                if pinyin_start < len(chinese_chars) and pinyin_end <= len(chinese_chars):
                    char_start = chinese_chars[pinyin_start] if pinyin_start < len(chinese_chars) else len(text)
                    char_end = chinese_chars[pinyin_end - 1] + 1 if pinyin_end > 0 and pinyin_end <= len(chinese_chars) else len(text)
                    return char_start, char_end
            
            # 如果无法精确映射，使用简化映射并警告
            if self.logger:
                self.logger.warning("拼音序列长度 (%d) 与文本长度 (%d) 不匹配，位置映射可能不准确。文本: '%s', 拼音位置: %d-%d",
                                  len(pinyin_seq), len(text), text, pinyin_start, pinyin_end)
        
        # 简化实现：假设每个字符对应一个拼音音节
        char_start = min(pinyin_start, len(text))
        char_end = min(pinyin_end, len(text))
        
        return char_start, char_end

