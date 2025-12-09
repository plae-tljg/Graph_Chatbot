#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ChatGLM适配器实现
"""

from typing import Dict, Any, Optional
from src.domain.interfaces.llm_adapter import LLMAdapter
from src.models.local.chatglm3 import SimpleQAGLM3
import logging
import torch
import torch_musa
import gc
import time
from threading import Lock

logger = logging.getLogger(__name__)

class ChatGLM3Adapter(LLMAdapter):
    """ChatGLM适配器实现"""
    
    _instance = None
    _lock = Lock()
    _model = None
    _initialized = False
    
    def __new__(cls, *args, **kwargs):
        """实现单例模式"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(ChatGLM3Adapter, cls).__new__(cls)
        return cls._instance
    
    def __init__(self, training_mode: bool = False, training_logger = None, lazy_load: bool = True, debug: bool = False):
        """初始化ChatGLM适配器
        
        Args:
            training_mode: 是否启用训练模式
            training_logger: 训练数据记录器
            lazy_load: 是否延迟加载模型
            debug: 是否启用调试模式
        """
        if not self._initialized:
            # 调用父类初始化
            super().__init__(training_mode=training_mode, training_logger=training_logger)
            
            self.debug = debug
            self.max_retries = 3
            self.retry_delay = 3
            self._lazy_load = lazy_load
            
            if not lazy_load:
                self._initialize_model(debug)
            self._initialized = True
    
    def _clear_memory(self):
        """清理GPU内存"""
        try:
            if torch_musa.is_available():
                # 强制同步 CUDA 操作
                torch_musa.synchronize()
                # 清理缓存
                torch_musa.empty_cache()
                # 运行垃圾回收
                gc.collect()
                # 等待一小段时间确保内存释放
                time.sleep(0.1)
            logger.info("GPU内存已清理")
        except Exception as e:
            logger.error(f"清理GPU内存失败: {str(e)}")
    
    def _initialize_model(self, debug: bool=False):
        """初始化ChatGLM模型"""
        if self._model is not None:
            logger.info("模型已存在，跳过初始化")
            return
            
        retry_count = 0
        while retry_count < self.max_retries:
            try:
                # 在初始化前清理内存
                self._clear_memory()
                
                # 如果存在旧模型，先删除
                if hasattr(self, '_model') and self._model is not None:
                    del self._model
                    self._model = None
                    self._clear_memory()
                
                # 初始化新模型
                self._model = SimpleQAGLM3()
                logger.info("ChatGLM模型初始化成功")
                return
            except Exception as e:
                retry_count += 1
                logger.error(f"ChatGLM模型初始化失败 (尝试 {retry_count}/{self.max_retries}): {str(e)}")
                if retry_count < self.max_retries:
                    # 清理内存并等待更长时间
                    self._clear_memory()
                    wait_time = self.retry_delay * (2 ** retry_count)  # 指数退避
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                else:
                    raise RuntimeError(f"ChatGLM模型初始化失败，已重试{self.max_retries}次")
    
    def query(self, 
              query: str, 
              grammar: str = "", 
              system_prompt: str = "",
              debug: bool=False,
              **kwargs) -> Dict[str, Any]:
        """使用ChatGLM进行查询
        
        Args:
            query: 查询内容
            grammar: 语法规则（ChatGLM暂不支持）
            system_prompt: 系统提示词
            debug: 是否启用调试模式
            **kwargs: 其他参数，包括：
                - max_length: 最大生成长度，默认2048
                - max_retries: 最大重试次数，默认3
                - retry_delay: 重试延迟秒数，默认3
                
        Returns:
            Dict[str, Any]: 查询结果
        """
        retry_count = 0
        max_retries = kwargs.get('max_retries', self.max_retries)
        retry_delay = kwargs.get('retry_delay', self.retry_delay)
        
        while retry_count < max_retries:
            try:
                if self._model is None:
                    self._initialize_model(debug)
                
                if debug:
                    print(f"[DEBUG-CHATGLM] 系统提示: {system_prompt}")
                    print(f"[DEBUG-CHATGLM] 查询内容: {query}")
                
                max_length = kwargs.get('max_length', 2048)
                response = self._model.ask(
                    query, 
                    system_prompt=system_prompt,
                    max_length=max_length
                )
                response = LLMAdapter.extract_json_from_content(response, debug=debug)
                
                if debug:
                    print(f"[DEBUG-CHATGLM] 响应内容: {response}")
                
                # 查询成功后清理内存
                self._clear_memory()
                return response
                
            except Exception as e:
                retry_count += 1
                logger.error(f"ChatGLM查询失败 (尝试 {retry_count}/{max_retries}): {str(e)}")
                
                if retry_count < max_retries:
                    # 清理内存并重试
                    self._clear_memory()
                    time.sleep(retry_delay * retry_count)
                    # 重新初始化模型
                    try:
                        if self._model is not None:
                            del self._model
                            self._model = None
                        self._initialize_model(debug)
                    except Exception as init_error:
                        logger.error(f"重新初始化模型失败: {str(init_error)}")
                else:
                    logger.error(f"ChatGLM查询失败，已重试{max_retries}次")
                    return "無關上述"
    
    def clear_history(self):
        """清除对话历史"""
        try:
            if self._model:
                self._model.clear_history()
            self._clear_memory()
            logger.info("对话历史已清除")
        except Exception as e:
            logger.error(f"清除对话历史失败: {str(e)}")
    
    def unload_model(self) -> None:
        """卸载模型"""
        try:
            if self._model is not None:
                # 清除历史记录
                self._model.clear_history()
                # 删除模型实例
                del self._model
                self._model = None
            # 清理内存
            self._clear_memory()
            # 重置状态
            self._initialized = False
            logger.info("ChatGLM3 模型已卸载")
        except Exception as e:
            logger.error(f"卸载模型失败: {str(e)}", exc_info=True)
    
    @classmethod
    def reset_model(cls):
        """重置模型实例"""
        with cls._lock:
            if cls._model is not None:
                try:
                    cls._model.clear_history()
                    del cls._model
                except Exception as e:
                    logger.error(f"删除模型实例失败: {str(e)}")
            cls._model = None
            cls._initialized = False
            cls._instance = None
            logger.info("模型实例已重置") 