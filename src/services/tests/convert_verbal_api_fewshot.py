"""
书面中文转口语普通话转换器 - 使用llama-server API（Few-shot版本）
在prompt中包含多个示例，帮助LLM更好地理解转换规则
主要用于数字转中文等TTS优化
基于 llama.cpp server: https://github.com/ggml-org/llama.cpp/tree/master/tools/server
"""

import requests
from typing import List


class VerbalConverterAPIFewShot:
    """普通话书面语转口语转换器（使用LLM API，Few-shot学习，主要用于数字转中文等TTS优化）"""
    
    def __init__(self, api_url: str = "http://0.0.0.0:8080"):
        """
        初始化转换器
        
        Args:
            api_url: llama-server的API地址，默认 http://0.0.0.0:8080
        """
        self.api_url = api_url.rstrip('/')
        self.completion_endpoint = f"{self.api_url}/completion"
        self.chat_endpoint = f"{self.api_url}/chat/completions"
        
        # Few-shot示例对（数字转中文等TTS优化）
        self.examples = [
            ("公司2025/26年度开始推出在线课程。", "公司二零二五至二零二六年度开始推出在线课程。"),
            ("总共有20个名额，去年是15个。", "总共有二十个名额，去年是十五个。"),
            ("折扣码是ABC25，网址是www.example.com。", "折扣码是 ABC25，网址是 www.example.com。"),
            ("登录网站www.example.com/login，输入CODE123或A1B2。", "登录网站 www.example.com/login，输入 CODE123 或 A1B2。"),
            ("请拨400-123-4567或发邮件到info@example.com。", "请拨 400-123-4567 或发邮件到 info@example.com。"),
        ]
    
    def convert(self, text: str, use_chat_format: bool = True, num_examples: int = 5) -> str:
        """
        转换文本，主要用于数字转中文等TTS优化
        
        Args:
            text: 输入的书面中文文本
            use_chat_format: 是否使用chat格式（推荐），否则使用completion格式
            num_examples: 在prompt中包含的示例数量（默认5个）
        
        Returns:
            转换后的文本（主要处理数字转中文）
        """
        if use_chat_format:
            return self._convert_with_chat(text, num_examples)
        else:
            return self._convert_with_completion(text, num_examples)
    
    def _build_prompt(self, text: str, num_examples: int) -> str:
        """构建包含示例的prompt"""
        # 选择示例（可以随机选择或选择最相似的）
        selected_examples = self.examples[:num_examples]
        
        prompt = "请将以下文本转换为适合TTS（语音合成）的格式，主要处理数字转中文，保持原意不变。以下是转换示例：\n\n"
        
        # 添加示例
        for written, spoken in selected_examples:
            prompt += f"原文：{written}\n转换：{spoken}\n\n"
        
        # 添加要转换的文本
        prompt += f"现在请转换以下文本：\n原文：{text}\n转换："
        
        return prompt
    
    def _convert_with_chat(self, text: str, num_examples: int) -> str:
        """使用chat/completions端点进行转换"""
        prompt = self._build_prompt(text, num_examples)
        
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
    
    def _convert_with_completion(self, text: str, num_examples: int) -> str:
        """使用completion端点进行转换"""
        prompt = self._build_prompt(text, num_examples)
        
        payload = {
            "prompt": prompt,
            "temperature": 0.7,
            "n_predict": 512,
            "stop": ["\n\n", "原文：", "现在请转换"]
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
    
    def add_example(self, written: str, spoken: str):
        """添加新的示例对"""
        self.examples.append((written, spoken))
    
    def batch_convert(self, texts: List[str], use_chat_format: bool = True, num_examples: int = 5) -> List[str]:
        """
        批量转换
        
        Args:
            texts: 输入的文本列表
            use_chat_format: 是否使用chat格式
            num_examples: 在prompt中包含的示例数量
        
        Returns:
            转换后的文本列表
        """
        return [self.convert(text, use_chat_format, num_examples) for text in texts]
    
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
    
    converter = VerbalConverterAPIFewShot(api_url="http://0.0.0.0:8080")
    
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
    
    print("=== 文本转换测试（使用LLM API，Few-shot，数字转中文等TTS优化）===\n")
    for text in test_cases:
        try:
            converted = converter.convert(text, num_examples=5)
            print(f"原文：{text}")
            print(f"转换：{converted}\n")
        except Exception as e:
            print(f"原文：{text}")
            print(f"错误：{e}\n")
