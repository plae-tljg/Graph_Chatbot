# -*- coding: utf-8 -*-
"""
Asterisk处理器模块 - 与Asterisk服务器交互
处理FastAGI请求，调用图导航系统API
"""

import os
import sys
import time
import json
import subprocess
from typing import Dict, Any, Optional, Tuple

# 添加src目录到Python路径，确保在Asterisk环境中能正确导入
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.config import Config
from utils.logger import get_logger
from core.phone_chatbot import PhoneChatbot

class AsteriskHandler:
    """Asterisk处理器"""
    
    def __init__(self):
        self.logger = get_logger("AsteriskHandler")
        self.chatbot = PhoneChatbot()
        
        # 初始化Asterisk连接
        self._init_asterisk_connection()
    
    def _init_asterisk_connection(self):
        """初始化Asterisk连接"""
        try:
            # 这里可以添加Asterisk AMI连接初始化
            # 目前使用文件系统方式处理
            self.logger.info("Asterisk handler initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize Asterisk connection: {str(e)}")
    
    def handle_audio_file(self, input_audio_path: str, output_audio_path: str, 
                         conversation_id: Optional[str] = None) -> Tuple[bool, Dict[str, Any], str]:
        """
        处理音频文件并返回结果
        
        Args:
            input_audio_path: 输入音频文件路径
            output_audio_path: 输出音频文件路径（可能不会被使用，取决于action）
            conversation_id: 对话ID
            
        Returns:
            Tuple[bool, Dict[str, Any], str]: (是否成功, 结果字典, 错误信息)
            结果字典包含处理结果和控制信息
        """
        try:
            self.logger.info(f"Processing audio file: {input_audio_path}")
            self.logger.info(f"Output will be saved to: {output_audio_path}")
            
            # 调用聊天机器人处理音频
            success, result_dict, error_msg = self.chatbot.process_audio_request(
                input_audio_path, conversation_id
            )
            
            if not success:
                self.logger.error(f"Chatbot processing failed: {error_msg}")
                return False, {}, error_msg
            
            # 根据action类型处理结果
            action = result_dict.get('action', 'tts')
            
            if action == 'tts':
                # TTS模式：复制音频文件到输出路径
                result_audio_path = result_dict.get('output_audio')
                if result_audio_path and os.path.exists(result_audio_path):
                    try:
                        import shutil
                        shutil.copy2(result_audio_path, output_audio_path)
                        self.logger.info(f"TTS audio copied to: {output_audio_path}")
                        
                        # 清理临时文件
                        if os.path.exists(result_audio_path):
                            os.remove(result_audio_path)
                        
                        result_dict['output_audio'] = output_audio_path
                    except Exception as e:
                        error_msg = f"Failed to copy TTS result file: {str(e)}"
                        self.logger.error(error_msg)
                        return False, {}, error_msg
                else:
                    error_msg = "TTS output audio file not found"
                    self.logger.error(error_msg)
                    return False, {}, error_msg
            
            # 对于 node_audio 和 redirect 操作，不需要复制文件
            # 结果字典已经包含了所需的信息
            
            return True, result_dict, ""
                
        except Exception as e:
            error_msg = f"Unexpected error in audio handling: {str(e)}"
            self.logger.error(error_msg)
            return False, {}, error_msg
    
    def process_asterisk_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理来自Asterisk的请求
        
        Args:
            request_data: 请求数据，包含音频文件路径等信息
            
        Returns:
            Dict[str, Any]: 响应数据
        """
        try:
            # 解析请求数据
            input_audio_path = request_data.get("input_audio_path")
            output_audio_path = request_data.get("output_audio_path")
            conversation_id = request_data.get("conversation_id")
            
            if not input_audio_path or not output_audio_path:
                return {
                    "success": False,
                    "error": "Missing required parameters: input_audio_path or output_audio_path"
                }
            
            # 验证输入文件
            if not os.path.exists(input_audio_path):
                return {
                    "success": False,
                    "error": f"Input audio file not found: {input_audio_path}"
                }
            
            # 处理音频
            success, error_msg = self.handle_audio_file(
                input_audio_path, output_audio_path, conversation_id
            )
            
            if success:
                return {
                    "success": True,
                    "output_audio_path": output_audio_path,
                    "conversation_id": conversation_id
                }
            else:
                return {
                    "success": False,
                    "error": error_msg
                }
                
        except Exception as e:
            error_msg = f"Error processing Asterisk request: {str(e)}"
            self.logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        return self.chatbot.get_system_status()
    
    def test_services(self) -> Dict[str, bool]:
        """测试所有服务"""
        return self.chatbot.test_all_services()
    
    def cleanup_old_files(self, max_age_hours: int = 24):
        """清理旧文件"""
        self.chatbot.cleanup_old_files(max_age_hours)
    
    def clear_conversation(self, conversation_id: str):
        """清除对话"""
        self.chatbot.clear_session(conversation_id)

# 命令行接口
def main():
    """主函数 - 命令行接口"""
    if len(sys.argv) < 3:
        print("Usage: python asterisk_handler.py <input_audio_path> <output_audio_path> [conversation_id]")
        sys.exit(1)
    
    input_audio_path = sys.argv[1]
    output_audio_path = sys.argv[2]
    conversation_id = sys.argv[3] if len(sys.argv) > 3 else None
    
    # 确保输出目录存在
    output_dir = os.path.dirname(output_audio_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    handler = AsteriskHandler()
    
    # 处理音频文件
    success, result_dict, error_msg = handler.handle_audio_file(
        input_audio_path, output_audio_path, conversation_id
    )
    
    if success:
        result = {
            "success": True,
            "conversation_id": conversation_id,
            **result_dict  # 包含所有处理结果信息
        }
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(0)
    else:
        result = {
            "success": False,
            "error": error_msg
        }
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(1)

if __name__ == "__main__":
    main() 