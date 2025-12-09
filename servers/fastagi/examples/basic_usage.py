# -*- coding: utf-8 -*-
"""
基本使用示例 - 电话聊天机器人系统
"""

import os
import sys

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from core.phone_chatbot import PhoneChatbot
from handlers.asterisk_handler import AsteriskHandler
from utils.logger import get_logger

def example_basic_chatbot():
    """基本聊天机器人使用示例"""
    print("=== 基本聊天机器人使用示例 ===")
    
    # 创建聊天机器人实例
    chatbot = PhoneChatbot()
    
    # 测试服务连接
    print("测试服务连接...")
    service_status = chatbot.test_all_services()
    print(f"服务状态: {service_status}")
    
    # 获取系统状态
    print("获取系统状态...")
    status = chatbot.get_system_status()
    print(f"系统状态: {status}")
    
    print("基本示例完成\n")

def example_audio_processing():
    """音频处理示例"""
    print("=== 音频处理示例 ===")
    
    # 创建处理器
    handler = AsteriskHandler()
    
    # 示例音频文件路径（需要实际存在的文件）
    input_audio = "/tmp/example_input.wav"
    output_audio = "/tmp/example_output.wav"
    conversation_id = "example_conversation_123"
    
    # 检查输入文件是否存在
    if os.path.exists(input_audio):
        print(f"处理音频文件: {input_audio}")
        
        # 处理音频
        success, error_msg = handler.handle_audio_file(
            input_audio, output_audio, conversation_id
        )
        
        if success:
            print(f"处理成功！输出文件: {output_audio}")
        else:
            print(f"处理失败: {error_msg}")
    else:
        print(f"示例音频文件不存在: {input_audio}")
        print("请创建一个测试音频文件后再运行此示例")
    
    print("音频处理示例完成\n")

def example_session_management():
    """会话管理示例"""
    print("=== 会话管理示例 ===")
    
    chatbot = PhoneChatbot()
    
    # 创建会话
    conversation_id = "test_session_123"
    
    # 模拟处理多个请求
    for i in range(3):
        print(f"处理第 {i+1} 个请求...")
        
        # 这里应该处理实际的音频文件
        # 为了演示，我们只是获取会话信息
        session_info = chatbot.get_session_info(conversation_id)
        print(f"会话信息: {session_info}")
    
    # 清除会话
    print("清除会话...")
    chatbot.clear_session(conversation_id)
    
    print("会话管理示例完成\n")

def example_system_monitoring():
    """系统监控示例"""
    print("=== 系统监控示例 ===")
    
    handler = AsteriskHandler()
    
    # 获取系统状态
    status = handler.get_system_status()
    print("系统状态:")
    print(f"  活跃会话: {status['sessions']['active']}")
    print(f"  总请求数: {status['sessions']['total_requests']}")
    print(f"  临时文件: {status['storage']['temp_files']}")
    print(f"  服务状态: {status['services']}")
    
    # 测试服务连接
    service_status = handler.test_services()
    print(f"服务连接状态: {service_status}")
    
    # 清理旧文件
    print("清理旧文件...")
    handler.cleanup_old_files(24)  # 清理24小时前的文件
    
    print("系统监控示例完成\n")

def main():
    """主函数"""
    print("电话聊天机器人系统 - 基本使用示例")
    print("=" * 50)
    
    try:
        # 运行各个示例
        example_basic_chatbot()
        example_audio_processing()
        example_session_management()
        example_system_monitoring()
        
        print("所有示例运行完成！")
        
    except Exception as e:
        print(f"运行示例时出错: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 