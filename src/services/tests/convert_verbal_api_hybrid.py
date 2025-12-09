"""
书面中文转口语普通话转换器 - 混合版本（规则+LLM API）
先使用规则转换，然后将规则转换结果作为示例提供给LLM进行优化
主要用于数字转中文等TTS优化
基于 llama.cpp server: https://github.com/ggml-org/llama.cpp/tree/master/tools/server
"""

import requests
from typing import List
from src.services.verbal_conversion.rule_converter import VerbalConverter


class VerbalConverterAPIHybrid:
    """普通话书面语转口语转换器（混合：规则+LLM API，主要用于数字转中文等TTS优化）"""
    
    def __init__(self, api_url: str = "http://0.0.0.0:8080"):
        """
        初始化转换器
        
        Args:
            api_url: llama-server的API地址，默认 http://0.0.0.0:8080
        """
        self.api_url = api_url.rstrip('/')
        self.completion_endpoint = f"{self.api_url}/completion"
        self.chat_endpoint = f"{self.api_url}/chat/completions"
        
        # 初始化规则转换器
        self.rule_converter = VerbalConverter()
        self.numeric_examples = [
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
    
    def convert(self, text: str, use_chat_format: bool = True, use_rule_first: bool = True) -> str:
        """
        转换文本，主要用于数字转中文等TTS优化
        
        Args:
            text: 输入的书面中文文本
            use_chat_format: 是否使用chat格式（推荐），否则使用completion格式
            use_rule_first: 是否先使用规则转换，然后让LLM优化（默认True）
                          如果False，则直接使用LLM，但会在prompt中提供规则转换作为参考
        
        Returns:
            转换后的文本（主要处理数字转中文）
        """
        if use_rule_first:
            return self._convert_with_rule_first(text, use_chat_format)
        else:
            return self._convert_with_rule_reference(text, use_chat_format)
    
    def _convert_with_rule_first(self, text: str, use_chat_format: bool) -> str:
        """先使用规则转换，然后让LLM优化"""
        # 第一步：使用规则转换
        rule_result = self.rule_converter.convert(text)
        
        # 第二步：构建prompt，告诉LLM这是规则转换的结果，请优化
        if use_chat_format:
            return self._optimize_with_chat(text, rule_result)
        else:
            return self._optimize_with_completion(text, rule_result)
    
    def _convert_with_rule_reference(self, text: str, use_chat_format: bool) -> str:
        """直接使用LLM，但在prompt中提供规则转换作为参考"""
        # 先做规则转换作为参考
        rule_result = self.rule_converter.convert(text)
        
        # 构建prompt，包含规则转换结果作为参考
        prompt = self._compose_prompt(
            original=text,
            rule_result=rule_result,
            base_instruction="请将以下文本转换为适合TTS（语音合成）的格式，主要处理数字转中文，保持原意不变。",
            mode="reference",
        )
        
        if use_chat_format:
            return self._call_chat_api(prompt)
        else:
            return self._call_completion_api(prompt)
    
    def _optimize_with_chat(self, original: str, rule_result: str) -> str:
        """使用chat API优化规则转换结果"""
        prompt = self._compose_prompt(
            original=original,
            rule_result=rule_result,
            base_instruction="我已经使用规则将以下文本转换为适合TTS的格式，但可能不够自然。请帮我优化这个转换结果。",
            mode="optimize",
        )
        
        return self._call_chat_api(prompt)
    
    def _optimize_with_completion(self, original: str, rule_result: str) -> str:
        """使用completion API优化规则转换结果"""
        prompt = self._compose_prompt(
            original=original,
            rule_result=rule_result,
            base_instruction="我已经使用规则将以下文本转换为适合TTS的格式，但可能不够自然。请帮我优化这个转换结果。",
            mode="optimize",
        )
        
        return self._call_completion_api(prompt)
    
    def _call_chat_api(self, prompt: str) -> str:
        """调用chat API"""
        payload = {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "stream": False
        }
        
        try:
            response = requests.post(
                self.chat_endpoint,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            result = response.json()
            
            # 提取回复内容
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0].get("message", {}).get("content", "")
                return content.strip()
            else:
                raise ValueError(f"API返回格式异常: {result}")
                
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"API请求失败: {e}") from e
    
    def _call_completion_api(self, prompt: str) -> str:
        """调用completion API"""
        payload = {
            "prompt": prompt,
            "temperature": 0.7,
            "n_predict": 512,
            "stop": ["\n\n", "原文：", "规则转换结果"]
        }
        
        try:
            response = requests.post(
                self.completion_endpoint,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            result = response.json()
            
            # 提取回复内容
            if "content" in result:
                content = result["content"]
                # 移除prompt部分，只保留生成的回复
                if prompt in content:
                    content = content.replace(prompt, "").strip()
                return content.strip()
            else:
                raise ValueError(f"API返回格式异常: {result}")
                
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"API请求失败: {e}") from e
    
    def _compose_prompt(self, original: str, rule_result: str, base_instruction: str, mode: str) -> str:
        """根据不同模式构造带有数字指引与示例的提示词"""
        numeric_guidelines = (
            "数字与符号处理要求：\n"
            "1. 四位年份或学年逐位读出（2025→二零二五），并将\"2025/26\"改为\"二零二五至二零二六\"。\n"
            "2. 纯粹表示数量、金额、时间的阿拉伯数字可转为中文读法（20→二十，350→三百五十）。\n"
            "3. 任何包含英文字母、缩写或符号的代码、课程编号、折扣码、电话分机、网址、电邮、文件路径必须百分百原样保留（大小写与数字不可改）。\n"
            "4. URL、email、域名、含斜线/点号/at符号的片段一律不要翻译或插入空格，只在上下文需要时于两侧加空格。\n"
            "5. 如文本已是符合普通话口语或由使用者自订的专有名词，保持原样，绝不擅自改动。\n"
        )
        example_text = "\n".join(
            [f"- 原文：{src}\n  转换：{tgt}" for src, tgt in self.numeric_examples]
        )
        tail = (
            "请在综合以上规则与示例后输出最终转换结果，不要添加解释。"
            if mode == "optimize"
            else "请在综合规则转换结果与以下要求后，输出最终转换结果，不要添加解释。"
        )
        prompt = (
            f"{base_instruction}\n\n"
            f"{numeric_guidelines}\n"
            f"示例：\n{example_text}\n\n"
            f"原文：{original}\n"
            f"规则转换结果：{rule_result}\n\n"
            f"{tail}"
        )
        return prompt
    
    def convert_rule_only(self, text: str) -> str:
        """
        仅使用规则转换（不调用LLM）
        
        Args:
            text: 输入的书面中文文本
        
        Returns:
            规则转换后的文本（主要处理数字转中文）
        """
        return self.rule_converter.convert(text)
    
    def batch_convert(self, texts: List[str], use_chat_format: bool = True, use_rule_first: bool = True) -> List[str]:
        """
        批量转换
        
        Args:
            texts: 输入的文本列表
            use_chat_format: 是否使用chat格式
            use_rule_first: 是否先使用规则转换
        
        Returns:
            转换后的文本列表
        """
        return [self.convert(text, use_chat_format, use_rule_first) for text in texts]
    
    def test_connection(self) -> bool:
        """
        测试API连接
        
        Returns:
            连接是否成功
        """
        try:
            # 尝试发送一个简单的请求
            test_text = "你好"
            self.convert(test_text)
            return True
        except Exception as e:
            print(f"连接测试失败: {e}")
            return False


if __name__ == "__main__":
    # 示例使用
    # 确保llama-server正在运行: llama-server -m /path/to/model.gguf -c 4096 -ngl 35 --host 0.0.0.0 --port 8080
    
    converter = VerbalConverterAPIHybrid(api_url="http://0.0.0.0:8080")
    
    # 测试连接
    print("=== 测试API连接 ===\n")
    if converter.test_connection():
        print("✓ API连接成功\n")
    else:
        print("✗ API连接失败，请检查llama-server是否正在运行\n")
        exit(1)
    
    # 测试用例
    test_cases = [
        "公司2025/26年度开始推出在线课程。",
        "总共有20个名额，去年是15个。",
        "折扣码是ABC25，网址是www.example.com。",
        "请拨400-123-4567或发邮件到info@example.com。",
    ]
    
    print("=== 文本转换测试（混合：规则+LLM优化，数字转中文等TTS优化）===\n")
    for text in test_cases:
        try:
            # 先显示规则转换结果
            rule_result = converter.convert_rule_only(text)
            print(f"原文：{text}")
            print(f"规则转换：{rule_result}")
            
            # 然后显示LLM优化后的结果
            hybrid_result = converter.convert(text, use_rule_first=True)
            print(f"LLM优化：{hybrid_result}\n")
        except Exception as e:
            print(f"原文：{text}")
            print(f"错误：{e}\n")
