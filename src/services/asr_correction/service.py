"""ASR校正服务主模块"""
from __future__ import annotations

from typing import List, Tuple, Optional, Dict
from src.utils.logger import get_logger
from src.asr.phonetics import PhoneticTrie, get_initial_final_for_word
from src.asr.utils import load_words
from .english_corrector import EnglishAbbreviationCorrector
from .correction_applier import CorrectionApplier


class ASRCorrectionService:
    """ASR校正服务类，提供文本校正功能"""
    
    def __init__(self, min_score: float = 0.7, match_tone: bool = False, enabled: bool = True):
        """
        初始化ASR校正服务
        
        Args:
            min_score: 最小匹配分数阈值（0.0-1.0），默认0.7
            match_tone: 是否匹配声调，默认False
            enabled: 是否启用ASR校正，默认True
        """
        self.logger = get_logger(__name__)
        self.min_score = min_score
        self.match_tone = match_tone
        self.enabled = enabled
        self._trie: Optional[PhoneticTrie] = None
        self._words_dict: Optional[Dict[str, List[str]]] = None
        self._valid_words_set: set = set()
        self._correct_words_set: set = set()
        self._english_corrector: Optional[EnglishAbbreviationCorrector] = None
        self._correction_applier: Optional[CorrectionApplier] = None
        
        if self.enabled:
            try:
                self._initialize()
            except Exception as e:
                self.logger.error("ASR校正服务初始化失败: %s", e, exc_info=True)
                self.enabled = False
    
    def _initialize(self):
        """初始化字典树和各个组件"""
        if self._trie is not None:
            return
        
        self.logger.debug("正在加载词汇字典...")
        self._words_dict = load_words()
        
        # 构建所有有效词的集合（用于验证）
        # 只包含正确的词，不包括误识别形式
        self._valid_words_set = set()
        self._correct_words_set = set()  # 只包含正确词（不包括误识别形式）
        for cat_name, cat in self._words_dict.items():
            if isinstance(cat, list):
                self._valid_words_set.update(cat)
                self._correct_words_set.update(cat)
            elif isinstance(cat, dict):
                # 对于英语缩写词，只添加正确的形式（key），不添加误识别形式（value中的列表）
                self._valid_words_set.update(cat.keys())
                self._correct_words_set.update(cat.keys())
                # 误识别形式只添加到_valid_words_set用于验证，但不用于原始文本检查
                for v in cat.values():
                    if isinstance(v, list):
                        self._valid_words_set.update(v)
        
        total_words = sum(len(v) for v in self._words_dict.values())
        self.logger.debug("已加载 %d 个类别，共 %d 个词汇", len(self._words_dict), total_words)
        self.logger.debug("有效词集合大小: %d", len(self._valid_words_set))
        
        self.logger.debug("正在构建语音相似性字典树...")
        self._trie = PhoneticTrie()
        self._trie.add_words(self._words_dict, get_initial_final_for_word)
        self.logger.debug("字典树构建完成")
        
        # 初始化各个组件
        self._english_corrector = EnglishAbbreviationCorrector(self._words_dict, self.logger)
        self._correction_applier = CorrectionApplier(
            self._valid_words_set, 
            self._correct_words_set, 
            self.logger
        )
    
    def correct_text(self, asr_text: str) -> Tuple[str, List[str]]:
        """
        校正ASR文本
        
        Args:
            asr_text: ASR转录的原始文本
            
        Returns:
            Tuple[str, List[str]]: (校正后的文本, 候选建议列表)
        """
        if not self.enabled or not asr_text:
            return asr_text, []
        
        try:
            # 改进1: 首先检查原始文本是否是正确词（不包括误识别形式）
            # 只检查正确词集合，这样"I-V"和"i飞"不会被跳过，因为它们只是误识别形式
            if asr_text.strip() in self._correct_words_set:
                self.logger.debug("原始文本是正确词，跳过校正: '%s'", asr_text)
                return asr_text, [asr_text]
            
            # 首先尝试英语缩写词校正
            english_correction, english_suggestions = self._english_corrector.correct(asr_text)
            if english_correction != asr_text:
                self.logger.debug("英语缩写词校正: '%s' -> '%s'", asr_text, english_correction)
                return english_correction, english_suggestions
            
            # 获取ASR文本的拼音序列
            asr_pinyin = get_initial_final_for_word(asr_text)
            if not asr_pinyin:
                self.logger.debug("无法获取ASR文本的拼音: '%s'，可能是英语缩写词", asr_text)
                # 如果无法获取拼音，可能是英语缩写词，返回候选建议
                if english_suggestions:
                    self.logger.debug("提供英语缩写词候选建议: %s", english_suggestions)
                return asr_text, english_suggestions
            
            # 在字典树中搜索匹配（提高最小分数阈值以减少错误匹配）
            # 对于短文本（<=4个字符），使用更高的阈值
            min_score_threshold = self.min_score
            if len(asr_text) <= 4:
                min_score_threshold = max(self.min_score, 0.85)  # 短文本需要更高的相似度
                self.logger.debug("短文本 '%s' (长度=%d)，使用更高的匹配阈值: %.2f", 
                                asr_text, len(asr_text), min_score_threshold)
            
            matches = self._trie.search(asr_pinyin, min_score_threshold, self.match_tone)
            if not matches:
                self.logger.debug("未找到匹配的校正: '%s' (阈值=%.2f)", asr_text, min_score_threshold)
                # 返回候选建议（英语缩写词 + 拼音匹配的候选项）
                suggestions = english_suggestions.copy() if english_suggestions else []
                return asr_text, suggestions
            
            self.logger.debug("找到 %d 个匹配，最高分: %.3f", len(matches), matches[0][3])
            
            # 应用校正：使用最高分的匹配替换对应位置
            corrected_text = self._correction_applier.apply_corrections(asr_text, matches)
            
            if corrected_text != asr_text:
                self.logger.debug("ASR校正: '%s' -> '%s'", asr_text, corrected_text)
            
            # 生成候选建议列表（包括校正结果和其他高分的候选项，以及英语缩写词建议）
            suggestions = [corrected_text]
            # 添加其他高分的候选项
            for match in matches[1:6]:
                if match[0] != corrected_text and match[0] not in suggestions:
                    suggestions.append(match[0])
            # 添加英语缩写词建议（如果存在且不在列表中）
            for eng_sugg in english_suggestions:
                if eng_sugg not in suggestions:
                    suggestions.append(eng_sugg)
            
            return corrected_text, suggestions
            
        except Exception as e:
            self.logger.error("ASR校正过程中发生错误: %s", e, exc_info=True)
            return asr_text, []
    
    def set_enabled(self, enabled: bool):
        """设置是否启用ASR校正"""
        self.enabled = enabled
        if enabled and self._trie is None:
            try:
                self._initialize()
            except Exception as e:
                self.logger.error("启用ASR校正失败: %s", e, exc_info=True)
                self.enabled = False
    
    def set_min_score(self, min_score: float):
        """设置最小匹配分数阈值"""
        if 0.0 <= min_score <= 1.0:
            self.min_score = min_score
        else:
            self.logger.warning("无效的最小分数: %.2f，应在0.0-1.0之间", min_score)


# 全局单例实例（延迟初始化）
_global_correction_service: Optional[ASRCorrectionService] = None


def get_asr_correction_service(
    min_score: float = 0.7, 
    match_tone: bool = False, 
    enabled: bool = True
) -> ASRCorrectionService:
    """
    获取全局ASR校正服务实例（单例模式）
    
    Args:
        min_score: 最小匹配分数阈值
        match_tone: 是否匹配声调
        enabled: 是否启用
        
    Returns:
        ASRCorrectionService: ASR校正服务实例
    """
    global _global_correction_service
    
    if _global_correction_service is None:
        _global_correction_service = ASRCorrectionService(
            min_score=min_score,
            match_tone=match_tone,
            enabled=enabled
        )
    
    return _global_correction_service


def correct_asr_text(text: str, min_score: float = 0.7, match_tone: bool = False) -> Tuple[str, List[str]]:
    """
    便捷函数：校正ASR文本
    
    Args:
        text: ASR转录文本
        min_score: 最小匹配分数
        match_tone: 是否匹配声调
        
    Returns:
        Tuple[str, List[str]]: (校正后的文本, 候选建议列表)
    """
    service = get_asr_correction_service(min_score=min_score, match_tone=match_tone)
    return service.correct_text(text)


def __main__():
    """测试ASR校正服务，包括已知的错误案例"""
    import sys
    import json
    from pathlib import Path
    
    print("=" * 80)
    print("ASR校正服务测试")
    print("=" * 80)
    
    # 初始化服务
    service = ASRCorrectionService(min_score=0.7, match_tone=False, enabled=True)
    
    # 从JSON文件加载测试用例
    test_cases_file = Path(__file__).parent.parent.parent.parent / "data" / "test" / "asr" / "test_cases.json"
    if not test_cases_file.exists():
        print("❌ 错误: 测试用例文件不存在: %s" % test_cases_file)
        print("请确保 data/test/asr/test_cases.json 文件存在")
        return 1
    
    print("从文件加载测试用例: %s" % test_cases_file)
    with open(test_cases_file, "r", encoding="utf-8") as f:
        test_data = json.load(f)
        test_cases = test_data.get("test_cases", [])
    
    if not test_cases:
        print("❌ 警告: 测试用例文件为空")
        return 1
    
    print("加载了 %d 个测试用例\n" % len(test_cases))
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        print("\n%s" % ("=" * 80))
        print("测试 %d: %s" % (i, test_case['name']))
        print("描述: %s" % test_case.get('description', ''))
        print("输入: '%s'" % test_case['input'])
        print("-" * 80)
        
        try:
            corrected, suggestions = service.correct_text(test_case['input'])
            
            print("校正后: '%s'" % corrected)
            print("候选建议: %s" % suggestions[:5])  # 只显示前5个
            
            # 检查不应该出现的结果
            test_passed = True
            if 'expected_not' in test_case:
                for not_expected in test_case['expected_not']:
                    if not_expected in corrected:
                        print("❌ 失败: 校正结果包含不应该出现的词 '%s'" % not_expected)
                        test_passed = False
                        failed += 1
                        break
            
            # 检查期望的结果
            if test_passed and 'expected' in test_case:
                if test_case['expected'] not in corrected:
                    print("❌ 失败: 校正结果不包含期望的词 '%s'" % test_case['expected'])
                    test_passed = False
                    failed += 1
                else:
                    print("✅ 通过: 校正结果包含期望的词 '%s'" % test_case['expected'])
            
            if test_passed:
                if 'expected_not' in test_case:
                    print("✅ 通过: 校正结果不包含不应该出现的词")
                passed += 1
                
        except Exception as e:
            print("❌ 测试异常: %s" % e)
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n%s" % ("=" * 80))
    print("测试总结")
    print("=" * 80)
    print("通过: %d/%d" % (passed, len(test_cases)))
    print("失败: %d/%d" % (failed, len(test_cases)))
    
    if failed > 0:
        print("\n⚠️  有测试失败，请检查ASR校正逻辑")
        return 1
    else:
        print("\n✅ 所有测试通过！")
        return 0


if __name__ == "__main__":
    import sys
    sys.exit(__main__())

