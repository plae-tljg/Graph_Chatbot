#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ChatGLM2模型实现
"""

import os
import torch
import torch_musa
from transformers import AutoTokenizer, AutoModel
import logging
import gc

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 禁用 Flash Attention 警告
os.environ['PYTORCH_MUSA_DISABLE_FLASH_ATTENTION'] = '1'

class SimpleQAGLM2:
    _instance = None
    _model = None
    _tokenizer = None
    
    def __new__(cls, *args, **kwargs):
        """单例模式，确保只加载一个模型实例"""
        if cls._instance is None:
            cls._instance = super(SimpleQAGLM2, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, model_name="THUDM/chatglm2-6b", device="musa"):
        """
        初始化问答系统
        Args:
            model_name: 模型名称，默认使用chatglm2-6b
            device: 运行设备，默认使用MUSA
        """
        if self._initialized:
            return
            
        logger.info(f"正在加载模型 {model_name}...")
        self.device = device if torch_musa.is_available() else "cpu"
        
        try:
            # 如果已经有模型实例，先清理
            if SimpleQAGLM2._model is not None:
                del SimpleQAGLM2._model
                del SimpleQAGLM2._tokenizer
                if torch_musa.is_available():
                    torch_musa.empty_cache()
                gc.collect()
            
            # 按照官方文档的方式加载模型和tokenizer
            SimpleQAGLM2._tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                trust_remote_code=True
            )
            
            # 先加载到 CPU
            logger.info("正在加载模型到 CPU...")
            SimpleQAGLM2._model = AutoModel.from_pretrained(
                model_name,
                trust_remote_code=True,
                device_map="musa"  # 先加载到 CPU
            ).eval()
            
            # 如果指定了 GPU 且可用，则转移到 GPU
            if self.device == "musa" and torch_musa.is_available():
                logger.info("正在将模型转移到 GPU...")
                SimpleQAGLM2._model = SimpleQAGLM2._model.to("musa")
                logger.info("模型已成功转移到 GPU")
            
            # 设置模型属性
            self.model = SimpleQAGLM2._model
            self.tokenizer = SimpleQAGLM2._tokenizer
            
            # 初始化对话历史
            self.history = []
            
            logger.info("模型加载完成！")
            self._initialized = True
            
        except Exception as e:
            logger.error(f"模型加载失败: {str(e)}", exc_info=True)
            # 清理资源
            if SimpleQAGLM2._model is not None:
                del SimpleQAGLM2._model
                del SimpleQAGLM2._tokenizer
                if torch_musa.is_available():
                    torch_musa.empty_cache()
                gc.collect()
            raise RuntimeError(f"模型加载失败: {str(e)}")

    def _chat(self, question: str, system_prompt: str = "", history=None, max_length: int = 2048):
        """
        内部聊天方法，处理模型返回值
        Args:
            question: 问题文本
            system_prompt: 系统提示词
            history: 历史记录
            max_length: 最大生成长度
        """
        try:
            # 确保 history 是列表
            history = history or []
            
            # 如果有系统提示词且历史记录为空，添加系统提示
            if system_prompt and not history:
                history = [{"role": "system", "content": system_prompt}]
            
            # 调用模型的 chat 方法
            response, new_history = self.model.chat(
                self.tokenizer,
                question,
                history=history,
                max_length=max_length,
                temperature=0.7,
                top_p=0.9
            )
            
            # 更新历史记录
            self.history = new_history
            
            # 确保返回字符串类型
            if not isinstance(response, str):
                response = str(response)
                
            return response
            
        except Exception as e:
            logger.error(f"模型对话时发生错误: {str(e)}", exc_info=True)
            raise

    def ask(self, question: str, system_prompt: str = "", max_length: int = 2048):
        """
        提问并获取回答（不带历史记录）
        Args:
            question: 问题文本
            system_prompt: 系统提示词
            max_length: 最大生成长度
        Returns:
            模型的回答
        """
        try:
            # 准备历史记录
            history = []
            if system_prompt:
                history = [{"role": "system", "content": system_prompt}]
                
            # 直接对话，不使用历史记录
            response, _ = self.model.chat(
                self.tokenizer,
                question,
                history=history,
                max_length=max_length,
                temperature=0.7,
                top_p=0.9
            )
            return response
        
        except Exception as e:
            logger.error(f"生成回答时发生错误: {str(e)}", exc_info=True)
            return f"抱歉，处理您的问题时出现错误: {str(e)}"

    def ask_with_history(self, question: str, system_prompt: str = "", max_length: int = 2048):
        """
        提问并获取回答（带历史记录）
        Args:
            question: 问题文本
            system_prompt: 系统提示词
            max_length: 最大生成长度
        Returns:
            模型的回答
        """
        try:
            # 如果是第一次对话且有系统提示词，初始化历史记录
            if not self.history and system_prompt:
                self.history = [{"role": "system", "content": system_prompt}]
                
            # 使用历史记录进行对话
            response, self.history = self.model.chat(
                self.tokenizer,
                question,
                history=self.history,
                max_length=max_length,
                temperature=0.7,
                top_p=0.9
            )
            return response
        
        except Exception as e:
            logger.error(f"生成回答时发生错误: {str(e)}", exc_info=True)
            return f"抱歉，处理您的问题时出现错误: {str(e)}"
    
    def clear_history(self):
        """
        清除对话历史
        """
        self.history = []
        logger.info("对话历史已清除")
        
    def __del__(self):
        """清理资源"""
        try:
            if torch_musa.is_available():
                torch_musa.empty_cache()
            gc.collect()
        except:
            pass


if __name__ == "__main__":
    pass