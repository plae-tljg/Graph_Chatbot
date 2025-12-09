#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ChatGLM2适配器实现
"""

from typing import Dict, Any, Optional
from src.domain.interfaces.llm_adapter import LLMAdapter
from src.models.local.chatglm2 import SimpleQAGLM2
import logging
import torch
import torch_musa
import gc
import time
from threading import Lock

logger = logging.getLogger(__name__)

class ChatGLM2Adapter(LLMAdapter):
    """ChatGLM2适配器实现"""

    _instance = None
    _lock = Lock()
    _model = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        """实现单例模式"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(ChatGLM2Adapter, cls).__new__(cls)
        return cls._instance

    def __init__(self, training_mode: bool = False, training_logger = None, lazy_load: bool = True, debug: bool = False):
        """
        初始化 ChatGLM2 适配器

        参数:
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
            self._model = None

            if not lazy_load:
                self._initialize_model(debug)
            self._initialized = True

    def _initialize_model(self, debug: bool = False):
        """初始化模型"""
        if self._initialized:
            return

        try:
            logger.info("正在初始化 ChatGLM2 模型...")
            # 清理 GPU 缓存
            if torch_musa.is_available():
                torch_musa.empty_cache()
                gc.collect()

            self._model = SimpleQAGLM2()
            self._initialized = True
            logger.info("ChatGLM2 模型初始化成功")
        except Exception as e:
            logger.error(f"ChatGLM2 模型初始化失败: {str(e)}", exc_info=True)
            self._cleanup()
            raise

    def _cleanup(self):
        """清理模型资源"""
        try:
            if self._model is not None:
                del self._model
                self._model = None
            if torch_musa.is_available():
                torch_musa.empty_cache()
            gc.collect()
        except Exception as e:
            logger.error(f"清理模型资源失败: {str(e)}", exc_info=True)

    def query(self,
              query: str,
              grammar: str = "",
              system_prompt: str = "",
              debug: bool = False,
              **kwargs) -> Dict[str, Any]:
        """
        查询模型

        参数:
            query: 查询文本
            grammar: 语法规则（ChatGLM2暂不支持）
            system_prompt: 系统提示词
            debug: 是否启用调试模式
            **kwargs: 其他参数，包括：
                - max_length: 最大生成长度，默认2048
                - max_retries: 最大重试次数，默认3
                - retry_delay: 重试延迟秒数，默认3

        返回:
            Dict[str, Any]: 查询结果
        """
        retry_count = 0
        max_retries = kwargs.get('max_retries', 3)
        retry_delay = kwargs.get('retry_delay', 3)

        while retry_count < max_retries:
            try:
                # 延迟加载模型
                if not self._initialized:
                    self._initialize_model()

                if debug:
                    print(f"[DEBUG-CHATGLM2] 系统提示: {system_prompt}")
                    print(f"[DEBUG-CHATGLM2] 查询内容: {query}")

                max_length = kwargs.get('max_length', 2048)
                response = self._model.ask(
                    query,
                    system_prompt=system_prompt,
                    max_length=max_length
                )
                response = LLMAdapter.extract_json_from_content(response, debug=debug)

                if debug:
                    print(f"[DEBUG-CHATGLM2] 响应内容: {response}")

                # 查询成功后清理内存
                self._clear_memory()
                return response

            except Exception as e:
                retry_count += 1
                logger.error(f"ChatGLM2查询失败 (尝试 {retry_count}/{max_retries}): {str(e)}")

                if retry_count < max_retries:
                    # 清理内存并重试
                    self._clear_memory()
                    time.sleep(retry_delay * retry_count)
                    # 重新初始化模型
                    try:
                        if self._model is not None:
                            del self._model
                            self._model = None
                        self._initialize_model()
                    except Exception as init_error:
                        logger.error(f"重新初始化模型失败: {str(init_error)}")
                else:
                    logger.error(f"ChatGLM2查询失败，已重试{max_retries}次")
                    return "无关上述"

    def query_with_history(self,
                          query: str,
                          history: list = None,
                          grammar: str = "",
                          system_prompt: str = "",
                          debug: bool = False,
                          **kwargs) -> tuple[str, list]:
        """
        带历史记录的查询

        参数:
            query: 查询文本
            history: 历史记录
            grammar: 语法规则（ChatGLM2暂不支持）
            system_prompt: 系统提示词
            debug: 是否启用调试模式
            **kwargs: 其他参数，包括：
                - max_length: 最大生成长度，默认2048

        返回:
            tuple[str, list]: (模型响应, 更新后的历史记录)
        """
        try:
            # 延迟加载模型
            if not self._initialized:
                self._initialize_model()

            if debug:
                print(f"[DEBUG-CHATGLM2] 系统提示: {system_prompt}")
                print(f"[DEBUG-CHATGLM2] 查询内容: {query}")
                print(f"[DEBUG-CHATGLM2] 历史记录: {history}")

            max_length = kwargs.get('max_length', 2048)
            response = self._model.ask_with_history(
                query,
                system_prompt=system_prompt,
                max_length=max_length
            )

            if debug:
                print(f"[DEBUG-CHATGLM2] 响应内容: {response}")

            # 查询成功后清理内存
            self._clear_memory()
            return response, self._model.history

        except Exception as e:
            logger.error(f"带历史记录的查询失败: {str(e)}", exc_info=True)
            self._clear_memory()
            return f"抱歉，处理您的问题时出现错误: {str(e)}", history or []

    def unload_model(self):
        """卸载模型"""
        self._cleanup()
        self._initialized = False
        logger.info("ChatGLM2 模型已卸载")

    def __del__(self):
        """析构函数"""
        self._cleanup()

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

    def clear_history(self):
        """清除对话历史"""
        try:
            if self._model:
                self._model.clear_history()
            self._clear_memory()
            logger.info("对话历史已清除")
        except Exception as e:
            logger.error(f"清除对话历史失败: {str(e)}")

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

if __name__ == "__main__":
    import logging

    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    def test_classification_query():
        """测试分类查询功能"""
        print("\n=== 测试分类查询 ===")
        adapter = ChatGLM2Adapter(lazy_load=False)
        try:
            # 系统提示词
            # 注意：这是一个通用模板，您需要根据实际的业务场景修改分类规则
            system_prompt = """你是一个严格的分类助手。你的任务是将用户查询分类为以下类别之一。

**分类规则**
1. 产品咨询
 - 关键词：产品、商品、功能、价格、规格、咨询、了解
 - 规则：查询产品信息、功能、价格等相关问题

2. 技术支持
 - 关键词：技术、故障、问题、帮助、使用、安装、错误
 - 规则：查询技术问题、故障排查、使用指导等

3. 订单服务
 - 关键词：订单、查询、退换货、物流、配送、退款
 - 规则：查询订单相关问题、退换货、物流等

4. 账户管理
 - 关键词：账户、密码、会员、登录、注册、信息
 - 规则：查询账户相关问题、密码重置、会员服务等

5. 无关上述
 - 规则：以上类别都不符合时使用

**输出格式**
- 必须使用JSON格式
- 例如：{"type": "产品咨询"}
- 不要添加任何解释或额外文字

**重要规则**
1. 严格按关键词匹配
2. 不考虑查询中的其他词汇影响
3. 不进行推断，只看关键词

注意：以上分类规则为通用模板，您需要根据实际业务场景调整关键词和规则。"""

            # 测试用例（通用客服系统示例）
            test_queries = [
                "我想了解产品的功能",
                "我的产品出现了故障",
                "我想查询订单状态"
            ]

            for query in test_queries:
                print(f"\n测试查询: {query}")
                response = adapter.query(
                    query=query,
                    system_prompt=system_prompt,
                    debug=True
                )
                print(f"分类响应: {response}")
                print("-" * 50)

        except Exception as e:
            print(f"分类查询测试失败: {str(e)}")

    def test_interactive_mode():
        """测试交互模式"""
        print("\n=== 测试交互模式 ===")
        adapter = ChatGLM2Adapter(lazy_load=False)
        try:
            # 系统提示词
            system_prompt = "你是一个专业的客服助手，负责回答用户的各种问题。"

            # 测试带历史记录的对话（通用客服系统示例）
            questions = [
                "你好，请介绍一下你自己",
                "你能帮我查询一下产品的价格吗？",
                "我还想了解技术支持的联系方式"
            ]

            history = []
            for i, question in enumerate(questions, 1):
                print(f"\n问题 {i}: {question}")
                response, history = adapter.query_with_history(
                    query=question,
                    history=history,
                    system_prompt=system_prompt,
                    debug=True
                )
                print(f"回答 {i}: {response}")
                print("-" * 50)

            # 清除历史记录
            adapter.clear_history()
            print("历史记录已清除")

        except Exception as e:
            print(f"交互模式测试失败: {str(e)}")

    def test_model_management():
        """测试模型管理功能"""
        print("\n=== 测试模型管理 ===")
        try:
            # 测试单例模式
            adapter1 = ChatGLM2Adapter()
            adapter2 = ChatGLM2Adapter()
            print(f"单例模式测试: {'通过' if adapter1 is adapter2 else '失败'}")

            # 测试模型卸载和重置
            adapter1.unload_model()
            print("模型已卸载")

            ChatGLM2Adapter.reset_model()
            print("模型已重置")

        except Exception as e:
            print(f"模型管理测试失败: {str(e)}")

    # 运行测试
    try:
        print("开始运行 ChatGLM2 适配器测试...")
        test_classification_query()
        test_interactive_mode()
        test_model_management()
    except Exception as e:
        print(f"测试过程中出现错误: {str(e)}")
    finally:
        # 确保清理资源
        ChatGLM2Adapter.reset_model()
        print("\n测试完成，资源已清理")
