#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用层接口：LLM适配器
定义LLM服务的访问接口
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import json, re
from src.utils.training_data_logger import TrainingDataLogger

class LLMAdapter(ABC):
    """LLM适配器接口"""
    
    def __init__(self, training_mode: bool = False, training_logger: Optional[TrainingDataLogger] = None):
        self.training_mode = training_mode
        self.training_logger = training_logger if training_mode else None
    
    @abstractmethod
    def query(self, 
              query: str, 
              grammar: str, 
              system_prompt: str = "",
              api_url: Optional[str] = None,
              force_provider: Optional[str] = None,
              **kwargs) -> Dict[str, Any]:
        """查询LLM服务
        
        Args:
            query: 查询内容
            grammar: 语法规则
            api_url: API地址
            force_provider: 强制使用的提供者
            **kwargs: 其他参数
            
        Returns:
            Dict[str, Any]: 查询结果
        """
        pass
        
    @staticmethod
    def extract_json_from_content(content: str, debug: bool = False) -> Any:
        """从LLM响应内容中提取JSON数据，并返回第一个值
        
        Args:
            content: LLM返回的原始内容
            debug: 是否打印调试信息
            
        Returns:
            Any: 提取的JSON数据的第一个值或原始内容
        """
        if debug:
            print(f"开始提取JSON内容: {content[:100]}...")
            
        # 首先尝试直接解析整个内容
        try:
            json_obj = json.loads(content)
            if debug:
                print(f"成功解析完整JSON: {json_obj}")
            # 返回第一个值
            if isinstance(json_obj, dict) and len(json_obj) > 0:
                first_key = next(iter(json_obj))
                first_value = json_obj[first_key]
                if debug:
                    print(f"提取第一个值: {first_key}={first_value}")
                return first_value
            return json_obj
        except json.JSONDecodeError:
            if debug:
                print(f"直接解析失败，尝试提取JSON部分...")
        
        # 尝试提取代码块中的内容
        if '```json' in content:
            pattern = r'```json\s*(.*?)\s*```'
            json_match = re.search(pattern, content, re.DOTALL)
            if json_match:
                try:
                    json_text = json_match.group(1).strip()
                    if debug:
                        print(f"从json代码块中提取: {json_text[:100]}...")
                    json_obj = json.loads(json_text)
                    # 返回第一个值
                    if isinstance(json_obj, dict) and len(json_obj) > 0:
                        first_key = next(iter(json_obj))
                        first_value = json_obj[first_key]
                        if debug:
                            print(f"提取第一个值: {first_key}={first_value}")
                        return first_value
                    return json_obj
                except json.JSONDecodeError:
                    pass
                    
        elif '```' in content:
            pattern = r'```\s*(.*?)\s*```'
            code_match = re.search(pattern, content, re.DOTALL)
            if code_match:
                try:
                    code_text = code_match.group(1).strip()
                    if debug:
                        print(f"从代码块中提取: {code_text[:100]}...")
                    json_obj = json.loads(code_text)
                    # 返回第一个值
                    if isinstance(json_obj, dict) and len(json_obj) > 0:
                        first_key = next(iter(json_obj))
                        first_value = json_obj[first_key]
                        if debug:
                            print(f"提取第一个值: {first_key}={first_value}")
                        return first_value
                    return json_obj
                except json.JSONDecodeError:
                    pass
        
        # 尝试查找并提取第一个JSON对象
        try:
            # 尝试找到JSON对象的起止位置
            start_idx = content.find('{')
            end_idx = content.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
                # 提取可能的JSON部分
                json_text = content[start_idx:end_idx+1]
                if debug:
                    print(f"提取JSON部分: {json_text[:100]}...")
                
                try:
                    json_obj = json.loads(json_text)
                    # 返回第一个值
                    if isinstance(json_obj, dict) and len(json_obj) > 0:
                        first_key = next(iter(json_obj))
                        first_value = json_obj[first_key]
                        if debug:
                            print(f"提取第一个值: {first_key}={first_value}")
                        return first_value
                    return json_obj
                except json.JSONDecodeError:
                    # 如果无法解析完整JSON，尝试提取第一个键值对
                    pattern = r'"([^"]+)"\s*:\s*(".*?"|[0-9]+|true|false|null|\{.*?\}|\[.*?\])'
                    match = re.search(pattern, json_text)
                    if match:
                        try:
                            # 直接提取值
                            key = match.group(1)
                            value = match.group(2)
                            
                            # 对于字符串值，需要去掉引号
                            if value.startswith('"') and value.endswith('"'):
                                value = value[1:-1]
                            # 对于数字、布尔值等，需要正确解析
                            elif value.lower() == 'true':
                                value = True
                            elif value.lower() == 'false':
                                value = False
                            elif value.lower() == 'null':
                                value = None
                            elif value.isdigit():
                                value = int(value)
                            
                            if debug:
                                print(f"提取键值对，返回值: {key}={value}")
                            return value
                        except Exception as e:
                            if debug:
                                print(f"解析键值对失败: {str(e)}")
        except Exception as e:
            if debug:
                print(f"JSON提取过程出错: {str(e)}")
        
        # 如果所有方法都失败，返回原始内容
        if debug:
            print("所有提取方法失败，返回原始内容")
        return content

    def _log_training_data(self, system_prompt: str, user_prompt: str, assistant_response: str) -> None:
        """记录训练数据
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户输入
            assistant_response: AI助手响应
        """
        if self.training_mode and self.training_logger:
            self.training_logger.save_conversation(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                assistant_response=assistant_response
            )
    
    @abstractmethod
    def unload_model(self) -> None:
        """卸载模型"""
        pass


# 测试代码
if __name__ == "__main__":
    print("测试LLM适配器的JSON提取功能")
    
    # 测试用例1: 完整JSON
    test1 = '{"entity": "产品咨询"}'
    result1 = LLMAdapter.extract_json_from_content(test1, debug=True)
    print(f"测试1结果: {result1}\n")
    
    # 测试用例2: 包含在文本中的JSON
    test2 = '模型返回了以下结果：{"entity": "产品咨询"}，请处理'
    result2 = LLMAdapter.extract_json_from_content(test2, debug=True)
    print(f"测试2结果: {result2}\n")
    
    # 测试用例3: JSON嵌入在代码块中
    test3 = '''模型返回:
```json
{"entity": "产品咨询"}
```
以上为结果'''
    result3 = LLMAdapter.extract_json_from_content(test3, debug=True)
    print(f"测试3结果: {result3}\n")
    
    # 测试用例4: 多个JSON对象，应该返回第一个
    test4 = '{"entity": "产品咨询"} 和 {"result": "success"}'
    result4 = LLMAdapter.extract_json_from_content(test4, debug=True)
    print(f"测试4结果: {result4}\n")
    
    # 测试用例5: 不完整的JSON格式
    test5 = '{ "entity": "产品咨询", result:'
    result5 = LLMAdapter.extract_json_from_content(test5, debug=True)
    print(f"测试5结果: {result5}\n")
    
    # 测试用例6: 非JSON格式
    test6 = '这不是JSON格式的内容'
    result6 = LLMAdapter.extract_json_from_content(test6, debug=True)
    print(f"测试6结果: {result6}\n")
    
    # 测试用例7: 带有不同键的JSON
    test7 = '{"result": "产品咨询"}'
    result7 = LLMAdapter.extract_json_from_content(test7, debug=True)
    print(f"测试7结果: {result7}\n")
    
    # 测试用例8: 多个键的JSON
    test8 = '{"entity": "产品咨询", "confidence": 0.9}'
    result8 = LLMAdapter.extract_json_from_content(test8, debug=True)
    print(f"测试8结果: {result8}\n") 