#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
训练数据记录工具
用于保存AI对话训练数据到JSONL文件
"""

import json
import os
from typing import List, Dict, Any
from src.utils.logger import get_logger

class TrainingDataLogger:
    """训练数据记录器类"""
    
    def __init__(self, output_dir: str = "data/training"):
        self.logger = get_logger(__name__)
        self.output_dir = output_dir
        self._ensure_output_dir()
        
    def _ensure_output_dir(self) -> None:
        """确保输出目录存在"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            self.logger.info(f"创建训练数据输出目录: {self.output_dir}")
    
    def save_conversation(self, 
                         system_prompt: str,
                         user_prompt: str,
                         assistant_response: str,
                         file_name: str = "training_data.jsonl") -> bool:
        """保存单条对话数据
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户输入
            assistant_response: AI助手响应
            file_name: 输出文件名
            
        Returns:
            bool: 是否保存成功
        """
        try:
            output_path = os.path.join(self.output_dir, file_name)
            
            # 构建对话数据
            conversation = {
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                    {"role": "assistant", "content": assistant_response}
                ]
            }
            
            # 追加写入JSONL文件
            with open(output_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(conversation, ensure_ascii=False) + '\n')
                
            self.logger.debug(f"保存训练数据成功: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"保存训练数据失败: {e}", exc_info=True)
            return False
    
    def save_batch_conversations(self,
                               conversations: List[Dict[str, Any]],
                               file_name: str = "training_data.jsonl") -> bool:
        """批量保存对话数据
        
        Args:
            conversations: 对话数据列表
            file_name: 输出文件名
            
        Returns:
            bool: 是否保存成功
        """
        try:
            output_path = os.path.join(self.output_dir, file_name)
            
            # 批量追加写入JSONL文件
            with open(output_path, 'a', encoding='utf-8') as f:
                for conversation in conversations:
                    f.write(json.dumps(conversation, ensure_ascii=False) + '\n')
                    
            self.logger.debug(f"批量保存训练数据成功: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"批量保存训练数据失败: {e}", exc_info=True)
            return False 