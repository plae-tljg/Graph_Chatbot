"""英语缩写词校正模块"""
from __future__ import annotations

import re
from typing import List, Tuple, Dict, Any, Optional


class EnglishAbbreviationCorrector:
    """英语缩写词校正器"""
    
    def __init__(self, words_dict: Optional[Dict[str, Any]] = None, logger=None):
        """
        初始化英语缩写词校正器
        
        Args:
            words_dict: 词汇字典
            logger: 日志记录器
        """
        self.words_dict = words_dict
        self.logger = logger
    
    def correct(self, asr_text: str) -> Tuple[str, List[str]]:
        """
        校正英语缩写词（如ABC被识别为A-B-C、A-B等）
        
        Args:
            asr_text: ASR转录的原始文本
            
        Returns:
            Tuple[str, List[str]]: (校正后的文本, 候选建议列表)
        """
        if not self.words_dict:
            return asr_text, []
        
        # 处理英语缩写词字典（格式：{"ABC": ["A-B-C", "A-B", ...], ...}）
        english_abbrevs = self.words_dict.get("英語縮寫", {})
        if not english_abbrevs or not isinstance(english_abbrevs, dict):
            return asr_text, []
        
        # 检查是否包含英语缩写词的误识别
        asr_lower = asr_text.lower().strip()
        asr_original = asr_text.strip()
        suggestions = []
        
        # 直接完全匹配
        for correct_form, misrecognitions in english_abbrevs.items():
            if not isinstance(misrecognitions, list):
                continue
            for misrec in misrecognitions:
                misrec_lower = misrec.lower().strip()
                # 完全匹配
                if asr_lower == misrec_lower:
                    if self.logger:
                        self.logger.debug("英语缩写词完全匹配: '%s' -> '%s'", asr_text, correct_form)
                    return correct_form, [correct_form]
                # 部分匹配（作为候选建议）
                elif misrec_lower in asr_lower or asr_lower in misrec_lower:
                    if correct_form not in suggestions:
                        suggestions.append(correct_form)
        
        # 部分匹配：检查文本中是否包含误识别形式，进行替换
        corrected_text = asr_original
        for correct_form, misrecognitions in english_abbrevs.items():
            if not isinstance(misrecognitions, list):
                continue
            for misrec in misrecognitions:
                # 对于包含中文字符的误识别（如"i飞"），需要特殊处理
                # 因为中文字符在正则表达式中需要精确匹配
                if any('\u4e00' <= char <= '\u9fff' for char in misrec):
                    # 包含中文字符，使用精确匹配
                    if misrec in corrected_text:
                        corrected_text = corrected_text.replace(misrec, correct_form)
                        if correct_form not in suggestions:
                            suggestions.append(correct_form)
                        if self.logger:
                            self.logger.debug("英语缩写词中文混合匹配: '%s' -> '%s'", misrec, correct_form)
                else:
                    # 纯英文，使用不区分大小写的正则匹配
                    pattern = re.compile(re.escape(misrec), re.IGNORECASE)
                    if pattern.search(corrected_text):
                        corrected_text = pattern.sub(correct_form, corrected_text)
                        if correct_form not in suggestions:
                            suggestions.append(correct_form)
                        if self.logger:
                            self.logger.debug("英语缩写词匹配: '%s' -> '%s'", misrec, correct_form)
        
        # 去重并返回
        suggestions = list(dict.fromkeys(suggestions))  # 保持顺序的去重
        if corrected_text != asr_original and self.logger:
            self.logger.debug("英语缩写词校正: '%s' -> '%s'", asr_original, corrected_text)
        return corrected_text, suggestions

