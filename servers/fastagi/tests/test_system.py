# -*- coding: utf-8 -*-
"""
系统测试脚本 - 测试电话聊天机器人系统的各个模块
"""

import os
import sys
import time
import json

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from core.config import Config
from utils.logger import get_logger
from clients.asr_client import ASRClient
from clients.llm_client import LLMClient
from clients.tts_client import TTSClient
from core.phone_chatbot import PhoneChatbot
from handlers.asterisk_handler import AsteriskHandler

def test_config():
    """测试配置模块"""
    print("=== 测试配置模块 ===")
    print(f"ASR配置: {Config.get_asr_config()}")
    print(f"LLM配置: {Config.get_llm_config()}")
    print(f"TTS配置: {Config.get_tts_config()}")
    print("配置模块测试通过\n")

def test_logger():
    """测试日志模块"""
    print("=== 测试日志模块 ===")
    logger = get_logger("TestLogger")
    logger.info("这是一条信息日志")
    logger.warning("这是一条警告日志")
    logger.error("这是一条错误日志")
    print("日志模块测试通过\n")

def test_asr_client():
    """测试ASR客户端"""
    print("=== 测试ASR客户端 ===")
    asr_client = ASRClient()
    
    # 测试连接
    connection_ok = asr_client.test_connection()
    print(f"ASR服务连接状态: {connection_ok}")
    
    # 测试音频文件验证
    test_audio_path = "/tmp/test_audio.wav"
    if os.path.exists(test_audio_path):
        is_valid = asr_client._validate_audio_file(test_audio_path)
        print(f"测试音频文件验证: {is_valid}")
        
        # 测试简单识别
        print("测试ASR识别...")
        success = asr_client.test_simple_recognition(test_audio_path)
        print(f"ASR识别测试结果: {success}")
    else:
        print("测试音频文件不存在，跳过验证和识别测试")
    
    print("ASR客户端测试完成\n")

def test_llm_client():
    """测试LLM客户端"""
    print("=== 测试LLM客户端 ===")
    llm_client = LLMClient()
    
    # 测试连接
    connection_ok = llm_client.test_connection()
    print(f"LLM服务连接状态: {connection_ok}")
    
    # 测试简单聊天
    print("测试LLM聊天...")
    success = llm_client.test_simple_chat("你好，这是一个测试")
    print(f"LLM聊天测试结果: {success}")
    
    # 测试会话管理
    conversation_id = "test_conversation_123"
    
    # 测试创建会话
    success, session_id = llm_client.create_session()
    if success:
        print(f"创建会话成功: {session_id}")
        
        # 测试发送消息
        success, result = llm_client.chat("你好", conversation_id, "test_request_123")
        print(f"发送消息测试: {success}")
        if success:
            print(f"AI回复: {result}")
        
        # 测试重置会话
        reset_success = llm_client.reset_conversation(conversation_id)
        print(f"重置会话测试: {reset_success}")
    else:
        print(f"创建会话失败: {session_id}")
    
    print("LLM客户端测试完成\n")

def test_tts_client():
    """测试TTS客户端"""
    print("=== 测试TTS客户端 ===")
    tts_client = TTSClient()
    
    # 测试连接
    connection_ok = tts_client.test_connection()
    print(f"TTS服务连接状态: {connection_ok}")
    
    # 测试简单TTS合成
    test_text = "你好，这是一个TTS测试。"
    test_output = "/tmp/test_tts_output.wav"
    
    print("测试TTS合成...")
    success = tts_client.test_simple_synthesis(test_text, test_output)
    print(f"TTS合成测试结果: {success}")
    
    # 测试音频文件验证
    if os.path.exists(test_output):
        is_valid = tts_client._validate_audio_file(test_output)
        print(f"测试TTS音频文件验证: {is_valid}")
    else:
        print("测试TTS音频文件不存在，跳过验证测试")
    
    print("TTS客户端测试完成\n")

def test_phone_chatbot():
    """测试电话聊天机器人主模块"""
    print("=== 测试电话聊天机器人主模块 ===")
    chatbot = PhoneChatbot()
    
    # 测试服务连接
    service_status = chatbot.test_all_services()
    print(f"服务状态: {service_status}")
    
    # 测试系统状态
    system_status = chatbot.get_system_status()
    print(f"系统状态: {json.dumps(system_status, indent=2, ensure_ascii=False)}")
    
    # 测试文件清理
    chatbot.cleanup_old_files(1)  # 清理1小时前的文件
    print("文件清理测试完成")
    
    print("电话聊天机器人主模块测试完成\n")

def test_asterisk_handler():
    """测试Asterisk处理器"""
    print("=== 测试Asterisk处理器 ===")
    handler = AsteriskHandler()
    
    # 测试系统状态
    status = handler.get_system_status()
    print(f"Asterisk处理器状态: {json.dumps(status, indent=2, ensure_ascii=False)}")
    
    # 测试服务连接
    service_status = handler.test_services()
    print(f"服务连接状态: {service_status}")
    
    print("Asterisk处理器测试完成\n")

def test_integration():
    """测试集成功能"""
    print("=== 测试集成功能 ===")
    
    # 创建测试音频文件（模拟）
    test_input = "/tmp/test_input.wav"
    test_output = "/tmp/test_output.wav"
    
    # 创建一个简单的测试WAV文件
    try:
        import wave
        import struct
        
        # 创建1秒的静音WAV文件
        sample_rate = 16000
        duration = 1
        frames = sample_rate * duration
        
        with wave.open(test_input, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            
            # 写入静音数据
            for i in range(frames):
                wav_file.writeframes(struct.pack('<h', 0))
        
        print(f"创建测试音频文件: {test_input}")
        
        # 测试Asterisk处理器
        handler = AsteriskHandler()
        
        # 注意：这里只是测试接口，实际需要运行的服务
        print("集成测试需要运行ASR、LLM、TTS服务才能完整测试")
        
    except Exception as e:
        print(f"集成测试失败: {str(e)}")
    
    print("集成功能测试完成\n")

def main():
    """主测试函数"""
    print("开始电话聊天机器人系统测试\n")
    
    try:
        # 测试各个模块
        test_config()
        test_logger()
        test_asr_client()
        test_llm_client()
        test_tts_client()
        test_phone_chatbot()
        test_asterisk_handler()
        test_integration()
        
        print("所有测试完成！")
        
    except Exception as e:
        print(f"测试过程中出现错误: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main() 