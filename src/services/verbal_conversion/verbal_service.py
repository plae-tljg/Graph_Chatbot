"""
普通话口语化服务
"""

from dataclasses import dataclass, asdict
from typing import Optional, Dict, List, Any
import json

from src.utils.load_config import get_verbal_converter_config, get_llm_provider
from src.models.llm.llm_factory import LLMAdapterFactory
from .rule_converter import VerbalConverter


@dataclass
class VerbalResult:
    source_text: str
    rule_text: str
    final_text: str
    strategy: str
    llm_text: Optional[str] = None
    llm_used: bool = False
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Optional[str]]:
        return asdict(self)


class VerbalService:
    """封装规则 + LLM 的文本转换流程（主要用于数字转中文等TTS优化）"""

    _NUMERIC_GUIDELINES = (
        "数字与符号处理要求：\n"
        "1. 四位年份或学年逐位读出（2025→二零二五），并将\"2025/26\"改为\"二零二五至二零二六\"。\n"
        "2. 纯粹表示数量、金额、时间的阿拉伯数字可转为中文读法（20→二十，350→三百五十）。\n"
        "3. 任何包含英文字母、缩写或符号的代码、课程编号、折扣码、电话分机、网址、电邮、文件路径必须百分百原样保留（大小写与数字不可改）。\n"
        "4. URL、email、域名、含斜线/点号/at符号的片段一律不要翻译或插入空格，只在上下文需要时于两侧加空格。\n"
        "5. 如文本已是符合普通话口语或由使用者自订的专有名词，保持原样，绝不擅自改动。\n"
    )

    _GUIDELINE_EXAMPLES = [
        (
            "公司2025/26年度开始推出在线课程。",
            "公司二零二五至二零二六年度开始推出在线课程。",
        ),
        (
            "总共有20个名额，去年是15个。",
            "总共有二十个名额，去年是十五个。",
        ),
        (
            "折扣码是ABC25，网址是www.example.com。",
            "折扣码是 ABC25，网址是 www.example.com。",
        ),
        (
            "登录网站www.example.com/login，输入CODE123或A1B2。",
            "登录网站 www.example.com/login，输入 CODE123 或 A1B2。",
        ),
        (
            "请拨400-123-4567或发邮件到info@example.com。",
            "请拨 400-123-4567 或发邮件到 info@example.com。",
        ),
    ]

    def __init__(self,
                 config: Optional[Dict[str, Any]] = None,
                 rule_converter: Optional[VerbalConverter] = None,
                 llm_adapter=None):
        self.config = config or get_verbal_converter_config()
        self.rule_converter = rule_converter or VerbalConverter()
        self.default_strategy = self.config.get('strategy', 'rule_first')
        self.system_prompt = self.config.get('system_prompt', '')
        self.enable_llm = self.config.get('enable_llm', True)
        self.llm_provider = self.config.get('llm_provider') or get_llm_provider()

        if llm_adapter is not None:
            self.llm_adapter = llm_adapter
        else:
            try:
                self.llm_adapter = (
                    LLMAdapterFactory.get_llm_adapter(self.llm_provider, lazy_load=True)
                    if (self.enable_llm and self.llm_provider)
                    else None
                )
            except Exception:
                self.llm_adapter = None

    def convert(self,
                text: str,
                strategy: Optional[str] = None,
                use_llm: Optional[bool] = None) -> VerbalResult:
        """将书面中文转为普通话口语（主要用于数字转中文等TTS优化）"""
        cleaned = (text or '').strip()
        if not cleaned:
            raise ValueError("text 不能为空")

        # 规则转换主要用于数字和符号处理
        rule_text = self.rule_converter.convert(cleaned)
        final_text = rule_text
        llm_text = None
        llm_used = False
        error = None

        strategy = (strategy or self.default_strategy or 'llm_first').lower()
        allow_llm = self.llm_adapter is not None if use_llm is None else (use_llm and self.llm_adapter is not None)

        # 对于普通话，主要依赖LLM进行数字转换和优化
        if allow_llm and self.llm_adapter:
            try:
                llm_text = self._query_llm(cleaned, rule_text, strategy)
                if llm_text:
                    final_text = llm_text
                    llm_used = True
            except Exception as exc:
                error = str(exc)
                # LLM 失败时保留规则结果
                llm_text = None
                llm_used = False
        else:
            # 如果没有LLM，使用规则转换结果（主要是数字转换）
            final_text = rule_text

        return VerbalResult(
            source_text=cleaned,
            rule_text=rule_text,
            llm_text=llm_text,
            final_text=final_text,
            strategy=strategy,
            llm_used=llm_used,
            error=error
        )

    def convert_batch(self,
                      texts: List[str],
                      strategy: Optional[str] = None,
                      use_llm: Optional[bool] = None) -> List[VerbalResult]:
        return [self.convert(text, strategy=strategy, use_llm=use_llm) for text in texts]

    def _query_llm(self, original: str, rule_text: str, strategy: str) -> Optional[str]:
        if not self.llm_adapter:
            return None

        # 注意：rule_text 和 strategy 参数保留以保持接口一致性，但当前实现中未使用
        # 因为普通话主要依赖LLM直接处理，不需要规则转换的中间结果
        _ = rule_text, strategy  # 标记为未使用

        guideline_block = self._build_guideline_block()
        example_block = self._build_example_block()

        # 对于普通话，主要任务是数字转中文和TTS优化
        prompt = (
            "请将以下文本转换为适合TTS（语音合成）的格式，主要处理数字转中文，保持原意不变。\n\n"
            f"{guideline_block}\n"
            f"{example_block}\n"
            f"原文：{original}\n\n"
            "请直接输出转换后的文本，不要添加任何解释。"
        )

        response = self.llm_adapter.query(
            query=prompt,
            grammar=None,
            system_prompt=self.system_prompt or ""
        )

        if response is None:
            return None
        if isinstance(response, str):
            return response.strip()
        if isinstance(response, dict):
            # 尝试常见键
            for key in ('response', 'result', 'text'):
                if key in response and isinstance(response[key], str):
                    return response[key].strip()
            return json.dumps(response, ensure_ascii=False)
        return str(response).strip()

    def _build_guideline_block(self) -> str:
        return self._NUMERIC_GUIDELINES

    def _build_example_block(self) -> str:
        example_lines = "\n".join(
            f"- 原文：{src}\n  转换：{dst}" for src, dst in self._GUIDELINE_EXAMPLES
        )
        return f"示例：\n{example_lines}\n"

