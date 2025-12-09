#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM适配器工厂
用于创建不同类型的LLM适配器实例
"""

from typing import Dict, Type, Optional
from src.domain.interfaces.llm_adapter import LLMAdapter
from src.utils.training_data_logger import TrainingDataLogger
import logging

logger = logging.getLogger(__name__)

class LLMAdapterFactory:
    """LLM适配器工厂类"""
    
    # 延迟导入映射：provider -> (module_path, class_name)
    _adapter_imports: Dict[str, tuple] = {
        'ali': ('src.models.llm.ali_llm_adapter', 'AliLLMAdapter'),
        'local': ('src.models.llm.local_llm_adapter', 'LocalLLMAdapter'),
        'chatglm3': ('src.models.llm.chatglm3_adapter', 'ChatGLM3Adapter'),
        'chatglm2': ('src.models.llm.chatglm2_adapter', 'ChatGLM2Adapter')
    }
    
    # 缓存已导入的适配器类
    _adapters: Dict[str, Type[LLMAdapter]] = {}
    
    # 存储已创建的适配器实例
    _instances: Dict[str, Optional[LLMAdapter]] = {
        'ali': None,
        'local': None,
        'chatglm3': None,
        'chatglm2': None
    }
    
    @classmethod
    def _get_adapter_class(cls, provider: str) -> Type[LLMAdapter]:
        """获取适配器类（延迟导入）
        
        Args:
            provider: 提供者名称
            
        Returns:
            Type[LLMAdapter]: 适配器类
            
        Raises:
            ValueError: 当提供者不存在时抛出
        """
        provider = provider.lower()
        
        # 如果已经导入过，直接返回
        if provider in cls._adapters:
            return cls._adapters[provider]
        
        # 检查是否支持该提供者
        if provider not in cls._adapter_imports:
            raise ValueError(f"不支持的LLM提供者: {provider}")
        
        # 延迟导入适配器类
        module_path, class_name = cls._adapter_imports[provider]
        try:
            module = __import__(module_path, fromlist=[class_name])
            adapter_class = getattr(module, class_name)
            cls._adapters[provider] = adapter_class
            logger.debug(f"已延迟导入适配器: {provider} -> {class_name}")
            return adapter_class
        except ImportError as e:
            logger.error(f"导入适配器失败 {provider}: {str(e)}", exc_info=True)
            raise ValueError(f"无法导入适配器 {provider}: {str(e)}")
    
    @classmethod
    def create_adapter(cls, provider: str, training_mode: bool = False, lazy_load: bool = True) -> LLMAdapter:
        """创建LLM适配器实例
        
        Args:
            provider: 提供者名称，如 'ali' 或 'local'
            training_mode: 是否启用训练模式
            lazy_load: 是否延迟加载模型，默认为True
            
        Returns:
            LLMAdapter: LLM适配器实例
            
        Raises:
            ValueError: 当提供者不存在时抛出
        """
        provider = provider.lower()
        adapter_class = cls._get_adapter_class(provider)
            
        # 如果已经有实例且不是延迟加载，直接返回
        if cls._instances[provider] is not None and not lazy_load:
            return cls._instances[provider]
            
        # 创建训练数据记录器（如果需要）
        training_logger = TrainingDataLogger() if training_mode else None
            
        # 创建新实例
        instance = adapter_class(training_mode=training_mode, training_logger=training_logger, lazy_load=lazy_load)
        cls._instances[provider] = instance
        return instance
    
    @classmethod
    def register_adapter(cls, provider: str, adapter_class: Type[LLMAdapter], module_path: Optional[str] = None, class_name: Optional[str] = None) -> None:
        """注册新的LLM适配器
        
        Args:
            provider: 提供者名称
            adapter_class: 适配器类
            module_path: 模块路径（可选，用于延迟导入）
            class_name: 类名（可选，用于延迟导入）
        """
        provider = provider.lower()
        cls._adapters[provider] = adapter_class
        cls._instances[provider] = None
        # 如果提供了模块路径和类名，也更新导入映射
        if module_path and class_name:
            cls._adapter_imports[provider] = (module_path, class_name)

    @classmethod
    def get_llm_adapter(cls, provider: str, training_mode: bool = False, lazy_load: bool = True) -> LLMAdapter:
        """获取LLM适配器实例
        
        Args:
            provider: 提供者名称
            training_mode: 是否启用训练模式
            lazy_load: 是否延迟加载模型，默认为True
            
        Returns:
            LLMAdapter: LLM适配器实例
            
        Raises:
            ValueError: 当提供者不存在时抛出
        """
        return cls.create_adapter(provider, training_mode, lazy_load)
    
    @classmethod
    def unload_model(cls, provider: str) -> None:
        """卸载指定提供者的模型
        
        Args:
            provider: 提供者名称
        """
        provider = provider.lower()
        if provider in cls._instances and cls._instances[provider] is not None:
            try:
                cls._instances[provider].unload_model()
                cls._instances[provider] = None
                logger.info(f"已卸载 {provider} 模型")
            except Exception as e:
                logger.error(f"卸载 {provider} 模型失败: {str(e)}", exc_info=True)
    
    @classmethod
    def unload_all_models(cls) -> None:
        """卸载所有模型"""
        for provider in cls._instances:
            cls.unload_model(provider)

if __name__ == "__main__":
    factory = LLMAdapterFactory()
    print(factory.create_adapter("ali"))
    print(factory.create_adapter("local"))