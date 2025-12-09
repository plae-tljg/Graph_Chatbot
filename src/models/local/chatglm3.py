#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ChatGLM模型实现
"""

import os
import torch
import torch_musa
from transformers import AutoTokenizer, AutoModel
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 设置 PyTorch 内存分配策略
os.environ['PYTORCH_MUSA_ALLOC_CONF'] = 'max_split_size_mb:128'
torch_musa.set_per_process_memory_fraction(0.8)  # 限制使用 80% 的 GPU 内存

class SimpleQAGLM3:
    def __init__(self, model_name="THUDM/chatglm3-6b", device="musa"):
        """
        初始化问答系统
        Args:
            model_name: 模型名称，默认使用chatglm3-6b
            device: 运行设备，默认使用MUSA
        """
        logger.info(f"正在加载模型 {model_name}...")
        self.device = device if torch_musa.is_available() else "cpu"
        
        # 清理 GPU 缓存
        if torch_musa.is_available():
            torch_musa.empty_cache()
        
        # 使用AutoModel而不是AutoModelForCausalLM
        self.model = AutoModel.from_pretrained(
            model_name,
            trust_remote_code=True,
            device_map="auto",
            torch_dtype=torch.float16  # 使用 float16 减少内存使用
        ).eval()
        
        # 初始化对话历史
        self.history = []
        
        # 按照官方文档的方式加载模型和tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True
        )
        
        logger.info("模型加载完成！")

    def ask(self, question: str, system_prompt: str = "", max_length: int = 2048):
        """
        单次提问并获取回答，不保存历史记录
        Args:
            question: 问题文本
            system_prompt: 系统提示词
            max_length: 最大生成长度
        Returns:
            模型的回答
        """
        try:
            # 在每次提问前清理 GPU 缓存
            if torch_musa.is_available():
                torch_musa.empty_cache()
                
            # 构建完整的提示词
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": question})
                
            # 使用单次对话模式
            response, _ = self.model.chat(
                self.tokenizer,
                question,
                history=messages,  # 传入当前对话的消息
                max_length=max_length,
                temperature=0.1,  # 降低温度，使输出更确定
                top_p=0.3  # 降低采样范围，使输出更集中
            )
            
            # 在回答后清理 GPU 缓存
            if torch_musa.is_available():
                torch_musa.empty_cache()
                
            return response
        
        except Exception as e:
            logger.error(f"生成回答时发生错误: {str(e)}")
            # 发生错误时进行额外的清理
            if torch_musa.is_available():
                torch_musa.empty_cache()
            return f"抱歉，处理您的问题时出现错误: {str(e)}"

    def chat(self, question: str, system_prompt: str = "", max_length: int = 2048):
        """
        带历史记录的对话
        Args:
            question: 问题文本
            system_prompt: 系统提示词
            max_length: 最大生成长度
        Returns:
            模型的回答和更新后的历史记录
        """
        try:
            # 在每次提问前清理 GPU 缓存
            if torch_musa.is_available():
                torch_musa.empty_cache()
                
            # 如果是第一次对话，初始化历史记录
            if not self.history and system_prompt:
                self.history = [{"role": "system", "content": system_prompt}]
            elif not self.history:
                self.history = []
                
            # 添加用户问题到历史记录
            self.history.append({"role": "user", "content": question})
                
            # 使用历史记录进行对话
            response, self.history = self.model.chat(
                self.tokenizer,
                question,
                history=self.history,  # 使用完整的历史记录
                max_length=max_length,
                temperature=0.1,  # 降低温度，使输出更确定
                top_p=0.3  # 降低采样范围，使输出更集中
            )
            
            # 在回答后清理 GPU 缓存
            if torch_musa.is_available():
                torch_musa.empty_cache()
                
            return response, self.history
        
        except Exception as e:
            logger.error(f"生成回答时发生错误: {str(e)}")
            # 发生错误时进行额外的清理
            if torch_musa.is_available():
                torch_musa.empty_cache()
            return f"抱歉，处理您的问题时出现错误: {str(e)}", self.history
    
    def clear_history(self):
        """
        清除对话历史
        """
        self.history = []
        logger.info("对话历史已清除")

def main():
    # 创建问答系统实例
    qa_system = SimpleQAGLM3()
    
    system_prompt = """你是一个严格的分类助手。你的任务是将使用者查询分类为以下4个类
        别之一。

**分类规则**
1. 产品咨询（最高优先级）
 - 关键字：产品、商品、功能、价格、咨询
 - 规则：只要包含"产品"或"咨询"，必须归类为产品咨询

2. 查询联系方式
 - 关键字：电话、联系、联系方式、客服
 - 规则：仅在查询明确要求联系方式时使用

3. 服务查询组
 - 关键字：技术支持、订单、账户、服务
 - 规则：仅当查询明确涉及服务类型时使用

4. 无关上述
 - 规则：以上类别都不符合时使用

**输出格式**
- 必须使用JSON格式
- 例如：{"type": "产品咨询"}
- 不要添加任何解释或额外文字

**重要规则**
1. 严格按关键字匹配
2. 不考虑查询中的其他字词影响
3. 不进行推断，只看关键字
    """
    print("欢迎使用 ChatGLM3-6B 分类系统！")
    print("输入 'quit' 退出，输入 'clear' 清除对话历史。")
    
    # 预设测试问题
    test_questions = [
        "我想要了解产品信息",
        "我想知道技术支持的联络方式",
        "请问订单服务的地址在哪里",
        "我想了解账户管理的服务安排"
    ]
    
    # 测试模式 - 使用单次对话模式
    for question in test_questions:
        print(f"\n测试问题: {question}")
        print("\n正在思考...")
        answer = qa_system.ask(question)  # 使用单次对话模式
        print(f"\n回答: {answer}")
        print("-" * 50)
    
    # 交互模式 - 使用带历史记录的对话模式
    while True:
        question = input("\n请输入您的问题: ")
        if question.lower() == 'quit':
            break
        elif question.lower() == 'clear':
            qa_system.clear_history()
            print("对话历史已清除")
            continue
            
        print("\n正在思考...")
        answer, _ = qa_system.chat(question)  # 使用带历史记录的对话模式
        print(f"\n回答: {answer}")

if __name__ == "__main__":
    main()