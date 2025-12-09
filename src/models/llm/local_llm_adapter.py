#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地LLM适配器实现
"""

import json, re, requests, time
from typing import Dict, Any, Optional, List
from src.domain.interfaces.llm_adapter import LLMAdapter
from src.utils.load_config import get_local_llm_settings

def local_query_llm(query: str, 
                   api_url: str = "http://192.168.8.116:8080/v1/chat/completions", 
                   system_prompt: str = "", 
                   grammar: Optional[str] = None,
                   debug: bool = False, 
                   max_retries: int = 3, 
                   retry_delay: int = 3,
                   max_tokens: int = 2048,
                   temperature: float = 0.7) -> Dict[str, Any]:
    """
    向LLM服务发送请求，支持自动重试
    
    参数:
        query (str): 用户查询
        api_url (str): API地址
        system_prompt (str): 系统提示词
        grammar (str, optional): 语法规则
        debug (bool): 是否启用调试模式，默认为False
        max_retries (int): 最大重试次数，默认为3
        retry_delay (int): 重试延迟秒数，默认为3
        max_tokens (int): 最大生成token数，默认为2048
        temperature (float): 温度参数，默认为0.7
        
    返回:
        dict: LLM响应内容
    """
    # 准备消息列表
    messages: List[Dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": query})
    
    # 构造请求负载
    # 重要：确保 stream 设置为 False，避免流式响应导致上下文累积
    payload = {
        "model": "llama",  # 模型名称，可以是任意字符串
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,  # 必须设置为 False，确保每次请求都是独立的，不累积上下文
        # 添加采样参数，与 llama.cpp 浏览器界面保持一致
        "top_k": 40,
        "top_p": 0.95,
        "min_p": 0.05,
        "repeat_penalty": 1.0,
        "presence_penalty": 0.0,
        "frequency_penalty": 0.0
    }
    
    # 注意：llama.cpp 服务器可能会在同一个 slot 中累积上下文
    # 如果发现上下文累积问题，可能需要：
    # 1. 使用不同的 slot_id（如果服务器支持）
    # 2. 或者在服务器端配置 keep_alive 为 0
    # 3. 或者确保每次请求都发送完整的 messages（包含 system + user），不依赖历史
    
    # Grammar功能已禁用，不再添加到payload中
    # 保持接口兼容性，但不实际使用grammar
    if debug:
        print(f"[DEBUG-LOCAL-LLM] Grammar: disabled (feature removed)")
    
    # 调试输出：打印实际使用的参数
    if debug:
        print(f"[DEBUG-LOCAL-LLM] Temperature: {temperature}")
        print(f"[DEBUG-LOCAL-LLM] Max tokens: {max_tokens}")
        print(f"[DEBUG-LOCAL-LLM] Top-k: {payload.get('top_k')}")
        print(f"[DEBUG-LOCAL-LLM] Top-p: {payload.get('top_p')}")
        print(f"[DEBUG-LOCAL-LLM] Min-p: {payload.get('min_p')}")
        print(f"[DEBUG-LOCAL-LLM] Repeat penalty: {payload.get('repeat_penalty')}")
        print(f"[DEBUG-LOCAL-LLM] Has Grammar: {bool(grammar and grammar.strip())}")
        print(f"[DEBUG-LOCAL-LLM] Stream: {payload.get('stream', 'not set')}")
        print(f"[DEBUG-LOCAL-LLM] Payload keys: {list(payload.keys())}")
        print(f"[DEBUG-LOCAL-LLM] Messages count: {len(messages)}")
        print(f"[DEBUG-LOCAL-LLM] System prompt present: {bool(system_prompt)}")
        print(f"[DEBUG-LOCAL-LLM] User query: {query[:100]}...")
    
    # 重试计数器
    retry_count = 0
    
    while retry_count <= max_retries:
        try:
            # 发送POST请求
            response = requests.post(
                api_url,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=30
            )
            
            # 检查响应状态
            if response.status_code != 200:
                print(f"API请求失败，状态码：{response.status_code}")
                print(f"响应内容: {response.text}")
                raise requests.exceptions.RequestException(f"HTTP错误: {response.status_code}")
                
            # 解析响应数据
            data = response.json()
            if debug:
                print(f"LLM返回结果: {json.dumps(data, ensure_ascii=False, indent=2)}")
            
            # 从响应中提取内容
            # llama.cpp 的 v1/chat/completions 接口返回格式与 OpenAI 兼容
            content = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            if debug:
                print(f"[DEBUG-LOCAL-LLM] 生成内容: {content}")
                print(f"[DEBUG-LOCAL-LLM] 内容长度: {len(content)}")
            
            # 使用LLMAdapter的extract_json_from_content方法提取JSON
            extracted = LLMAdapter.extract_json_from_content(content, debug=debug)
            if debug:
                print(f"[DEBUG-LOCAL-LLM] 提取结果: {extracted}")
                print(f"[DEBUG-LOCAL-LLM] 提取结果类型: {type(extracted)}")
            
            # 返回提取的字符串值（保持与原有代码兼容）
            # 注意：extract_json_from_content 返回的是 JSON 的第一个值（字符串）
            return extracted
            
        except (requests.exceptions.RequestException, ValueError) as e:
            retry_count += 1
            if retry_count <= max_retries:
                wait_time = retry_delay * retry_count  # 逐渐增加等待时间
                print(f"请求失败: {str(e)}. 正在重试 ({retry_count}/{max_retries})，等待 {wait_time} 秒...")
                time.sleep(wait_time)
            else:
                print(f"已达到最大重试次数 ({max_retries})，请求失败: {str(e)}")
                print("返回默认值")
                return {"response": "無關上述"}
        except Exception as e:
            print(f"未预期的异常: {str(e)}")
            retry_count += 1
            if retry_count <= max_retries:
                wait_time = retry_delay * retry_count
                print(f"发生异常: {str(e)}. 正在重试 ({retry_count}/{max_retries})，等待 {wait_time} 秒...")
                time.sleep(wait_time)
            else:
                print(f"已达到最大重试次数 ({max_retries})，请求失败: {str(e)}")
                print("返回默认值")
                return {"response": "無關上述"}
    
    return {"response": "無關上述"}

class LocalLLMAdapter(LLMAdapter):
    """本地LLM适配器实现"""
    
    def __init__(self, 
                 training_mode: bool = False, 
                 training_logger: Optional[Any] = None,
                 lazy_load: bool = True):
        """
        初始化本地LLM适配器
        
        Args:
            training_mode: 是否为训练模式
            training_logger: 训练日志记录器
            lazy_load: 是否延迟加载模型（对于本地LLM来说这个参数没有实际作用）
        """
        super().__init__(training_mode=training_mode, training_logger=training_logger)
        self.lazy_load = lazy_load
        # 从配置文件读取 API URL
        try:
            settings = get_local_llm_settings()
            self.default_api_url = settings.get('api_url', 'http://localhost:8080/v1/chat/completions')
        except Exception as e:
            # 如果读取配置失败，使用默认值
            self.default_api_url = 'http://localhost:8080/v1/chat/completions'
    
    def query(self, 
              query: str, 
              grammar: Optional[str] = None, 
              system_prompt: str = "",
              api_url: Optional[str] = None,
              force_provider: Optional[str] = None,
              **kwargs) -> Dict[str, Any]:
        """查询本地LLM服务
        
        Args:
            query: 查询内容
            grammar: 语法规则（可选）
            system_prompt: 系统提示词
            api_url: API地址（可选，如果不提供则使用配置文件中的值）
            force_provider: 强制使用的提供者（可选）
            **kwargs: 其他参数，包括：
                - debug: 是否启用调试模式
                - max_retries: 最大重试次数
                - retry_delay: 重试延迟秒数
                - max_tokens: 最大生成token数
                - temperature: 温度参数
            
        Returns:
            Dict[str, Any]: 查询结果
            
        Raises:
            ValueError: 当api_url未提供且配置文件中也没有时抛出
        """
        # 如果没有提供 api_url，使用配置文件中的默认值
        if not api_url:
            api_url = self.default_api_url
        if not api_url:
            raise ValueError("本地LLM适配器需要提供api_url参数或配置文件中需要设置api_url")
            
        return local_query_llm(
            query=query,
            api_url=api_url,
            system_prompt=system_prompt,
            grammar=grammar,
            debug=kwargs.get('debug', False),
            max_retries=kwargs.get('max_retries', 3),
            retry_delay=kwargs.get('retry_delay', 3),
            max_tokens=kwargs.get('max_tokens', 2048),
            temperature=kwargs.get('temperature', 0.7)
        )

    def unload_model(self) -> None:
        """卸载模型
        
        由于本地LLM是基于API的服务，不需要管理本地模型资源，
        此方法仅用于保持接口一致性。
        """
        pass