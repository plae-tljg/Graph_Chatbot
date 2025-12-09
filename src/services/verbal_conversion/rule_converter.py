"""
书面中文转口语普通话转换器 - 基于规则（主要用于数字和符号处理）
"""

import re
from typing import List


class VerbalConverter:
    """普通话书面语转口语转换器（基于规则，主要用于数字转中文等TTS优化）"""
    
    def __init__(self):
        # 数字转中文的映射（0-9）
        self.digit_map = {
            '0': '零', '1': '一', '2': '二', '3': '三', '4': '四',
            '5': '五', '6': '六', '7': '七', '8': '八', '9': '九'
        }
    
    def convert(self, text: str) -> str:
        """
        转换文本，主要处理数字转中文等TTS优化
        
        Args:
            text: 输入的书面中文文本
        
        Returns:
            转换后的文本（主要处理数字和符号）
        """
        result = text
        
        # 处理年份格式：2025/26 -> 二零二五至二零二六
        result = self._convert_year_range(result)
        
        # 处理四位年份：2025 -> 二零二五
        result = self._convert_year(result)
        
        # 处理简单数字（可选，因为LLM会处理更复杂的数字）
        # 这里只做基本处理，复杂数字转换交给LLM
        
        return result
    
    def _convert_year_range(self, text: str) -> str:
        """转换年份范围格式：2025/26 -> 二零二五至二零二六"""
        def replace_year_range(match):
            year1 = match.group(1)
            year2_short = match.group(2)
            # 假设年份范围是连续的，如2025/26表示2025-2026
            year2 = year1[:2] + year2_short  # 2025/26 -> 2026
            
            year1_chinese = self._number_to_chinese(year1)
            year2_chinese = self._number_to_chinese(year2)
            
            return f"{year1_chinese}至{year2_chinese}"
        
        # 匹配 2025/26 格式
        pattern = r'(\d{4})/(\d{2})'
        return re.sub(pattern, replace_year_range, text)
    
    def _convert_year(self, text: str) -> str:
        """转换四位年份：2025 -> 二零二五"""
        def replace_year(match):
            year = match.group(0)
            return self._number_to_chinese(year)
        
        # 匹配四位数字（年份），但不在URL、email等上下文中
        # 简单匹配：前后不是字母、数字、斜线、点号的四位数字
        pattern = r'(?<![a-zA-Z0-9/.])(\d{4})(?![a-zA-Z0-9/.])'
        return re.sub(pattern, replace_year, text)
    
    def _number_to_chinese(self, number_str: str) -> str:
        """将数字字符串转换为中文读法"""
        result = []
        for digit in number_str:
            if digit in self.digit_map:
                result.append(self.digit_map[digit])
            else:
                result.append(digit)
        return ''.join(result)
    
    def batch_convert(self, texts: List[str]) -> List[str]:
        """批量转换"""
        return [self.convert(text) for text in texts]
