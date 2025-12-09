#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云LLM适配器实现
"""

import json, re, os, time
from openai import OpenAI
from src.utils.load_config import get_ali_llm_settings
from typing import Dict, Any, Optional
from src.domain.interfaces.llm_adapter import LLMAdapter

# 默认阿里云API配置

def query_llm(query, api_url=None, grammar=None, system_prompt=None, debug=False, max_retries=3, retry_delay=3):
    """
    向阿里云LLM服务发送请求，支持自动重试
    
    参数:
        query (str): 用户查询
        api_url (str): 不使用，为了保持兼容性
        grammar (str): 用于指导模型输出结构的语法规则
        debug (bool): 是否启用调试模式，默认为False
        max_retries (int): 最大重试次数，默认为3
        retry_delay (int): 重试延迟秒数，默认为3
        system_prompt (str): 系统提示，如果提供则优先使用，忽略grammar
        
    返回:
        dict: LLM响应内容
    """
    # 获取配置，可以从环境变量或配置文件覆盖默认值
    settings = get_ali_llm_settings()
    api_url = settings["api_url"]
    app_id = settings["app_id"]
    api_key = settings["api_key"]
    model = settings["model"]
    
    # 构建消息列表
    messages = []
    
    # 确定系统提示内容
    if not system_prompt:
        system_prompt = 'You are a helpful assistant.'
    
    # 添加系统消息
    messages.append({'role': 'system', 'content': system_prompt})
    messages.append({'role': 'user', 'content': query})
    
    if debug:
        print(f"模型: {model}")
        print(f"消息: {json.dumps(messages, ensure_ascii=False, indent=2)[:500]}...")

    print("-"*100)
    print(f"系统提示: {system_prompt}")
    print(f"用户查询: {query}")
    print("-"*100)
    
    # 重试计数器
    retry_count = 0
    
    while retry_count <= max_retries:
        try:
            # 创建OpenAI客户端
            client = OpenAI(
                api_key=api_key,
                base_url=api_url
            )
            
            # 发送请求
            completion_params = {
                "model": model,
                "messages": messages
            }
            
            try:
                start_time = time.time()
                completion = client.chat.completions.create(**completion_params)
                end_time = time.time()
                print(f"[DEBUG-ALI] 请求耗时: {end_time - start_time:.2f} 秒")
            except Exception as e:
                # 如果指定response_format失败，可能是因为模型不支持这个参数
                raise e
            
            # print(f"[DEBUG-ALI] 原始响应: {completion.model_dump_json}...")
            # 解析响应
            if debug:
                print(f"原始响应: {completion.model_dump_json()[:500]}...")
            
            # 获取响应内容
            content = completion.choices[0].message.content
            print(f"[DEBUG-ALI] 生成内容: {content[:300]}...")
            extracted_content = LLMAdapter.extract_json_from_content(content, debug=debug)
            print(f"[DEBUG-ALI] 提取内容: {extracted_content[:300]}...")
            return extracted_content
            
        except Exception as e:
            print(f"[DEBUG-ALI] 请求失败: {str(e)}")
            retry_count += 1
            if retry_count <= max_retries:
                wait_time = retry_delay * retry_count  # 逐渐增加等待时间
                print(f"[DEBUG-ALI] 正在重试 ({retry_count}/{max_retries})，等待 {wait_time} 秒...")
                time.sleep(wait_time)
            else:
                print(f"[DEBUG-ALI] 已达到最大重试次数 ({max_retries})，请求失败: {str(e)}")
                print("[DEBUG-ALI] 返回默认值")
                return "無關上述"
    
    # 这里应该永远不会执行到，因为在循环中已经处理了所有情况
    return "無關上述"

class AliLLMAdapter(LLMAdapter):
    """阿里云LLM适配器实现"""
    
    def query(self, 
              query: str, 
              grammar: str, 
              system_prompt: str = "",
              api_url: Optional[str] = None,
              force_provider: Optional[str] = None,
              **kwargs) -> Dict[str, Any]:
        """查询阿里云LLM服务
        
        Args:
            query: 查询内容
            grammar: 语法规则
            api_url: API地址（可选）
            force_provider: 强制使用的提供者（可选）
            **kwargs: 其他参数
            
        Returns:
            Dict[str, Any]: 查询结果
        """
        return query_llm(
            query=query,
            grammar=grammar,
            system_prompt=system_prompt,
            api_url=api_url,
            debug=kwargs.get('debug', False),
            max_retries=kwargs.get('max_retries', 3),
            retry_delay=kwargs.get('retry_delay', 3)
        )
        
    def unload_model(self) -> None:
        """卸载模型
        
        由于阿里云LLM是基于API的服务，不需要管理本地模型资源，
        此方法仅用于保持接口一致性。
        """
        pass

# 简单测试函数
if __name__ == "__main__":
    test_query = "请用简短的一句话介绍自己"
    test_grammar = """root ::= "{" ws "\\"response\\"" ws ":" ws string ws "}"
string ::= "\\"" ([^\\"] | "\\\\\\"")* "\\""
ws ::= [ \\t\\n]*"""
    
    print("测试形式化语法规则:")
    result = query_llm(test_query, grammar=test_grammar, debug=True)
    print(f"测试结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
    
    print("\n测试普通提示:")
    test_grammar2 = "请用JSON格式回复，例如：{\"response\": \"你的回答\"}"
    result2 = query_llm(test_query, grammar=test_grammar2, debug=True)
    print(f"测试结果: {json.dumps(result2, ensure_ascii=False, indent=2)}")

