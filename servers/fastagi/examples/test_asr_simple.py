# -*- coding: utf-8 -*-
"""
简单ASR测试脚本
"""

import os
import sys

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from clients.asr_client import ASRClient

def test_asr_simple():
    """简单ASR测试"""
    print("=== 简单ASR测试 ===")
    
    # 创建ASR客户端
    asr_client = ASRClient()
    
    # 测试音频文件路径
    test_audio_path = "/tmp/test_audio.wav"
    
    if not os.path.exists(test_audio_path):
        print(f"测试音频文件不存在: {test_audio_path}")
        print("请创建一个测试音频文件后再运行此测试")
        return False
    
    print(f"测试音频文件: {test_audio_path}")
    
    # 执行ASR识别
    success = asr_client.test_simple_recognition(test_audio_path)
    
    if success:
        print("✅ ASR测试成功！")
    else:
        print("❌ ASR测试失败！")
    
    return success

def test_asr_with_request_id():
    """带请求ID的ASR测试"""
    print("\n=== 带请求ID的ASR测试 ===")
    
    # 创建ASR客户端
    asr_client = ASRClient()
    
    # 测试音频文件路径
    test_audio_path = "/tmp/test_audio.wav"
    request_id = "test_asr_request_123"
    
    if not os.path.exists(test_audio_path):
        print(f"测试音频文件不存在: {test_audio_path}")
        print("请创建一个测试音频文件后再运行此测试")
        return False
    
    print(f"测试音频文件: {test_audio_path}")
    print(f"请求ID: {request_id}")
    
    # 执行ASR识别
    success, result = asr_client.recognize_speech(test_audio_path, request_id)
    
    if success:
        print("✅ ASR测试成功！")
        print(f"识别结果: {result}")
    else:
        print("❌ ASR测试失败！")
        print(f"错误信息: {result}")
    
    return success

def create_test_audio():
    """创建测试音频文件"""
    print("=== 创建测试音频文件 ===")
    
    test_audio_path = "/tmp/test_audio.wav"
    
    try:
        import wave
        import struct
        
        # 创建1秒的静音WAV文件
        sample_rate = 16000
        duration = 1
        frames = sample_rate * duration
        
        with wave.open(test_audio_path, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            
            # 写入静音数据
            for i in range(frames):
                wav_file.writeframes(struct.pack('<h', 0))
        
        print(f"✅ 测试音频文件已创建: {test_audio_path}")
        print(f"   采样率: {sample_rate}Hz")
        print(f"   时长: {duration}秒")
        print(f"   声道: 1")
        return True
        
    except Exception as e:
        print(f"❌ 创建测试音频文件失败: {str(e)}")
        return False

def main():
    """主函数"""
    print("ASR简单测试脚本")
    print("=" * 50)
    
    try:
        # 检查并创建测试音频文件
        if not os.path.exists("/tmp/test_audio.wav"):
            print("测试音频文件不存在，正在创建...")
            if not create_test_audio():
                print("无法创建测试音频文件，退出测试")
                return
        
        # 测试1: 简单ASR识别
        success1 = test_asr_simple()
        
        # 测试2: 带请求ID的ASR识别
        success2 = test_asr_with_request_id()
        
        # 总结
        print("\n" + "=" * 50)
        print("测试总结:")
        print(f"简单ASR测试: {'✅ 成功' if success1 else '❌ 失败'}")
        print(f"带ID ASR测试: {'✅ 成功' if success2 else '❌ 失败'}")
        
        if success1 and success2:
            print("🎉 所有测试通过！")
        else:
            print("⚠️  部分测试失败，请检查ASR服务配置")
            
    except Exception as e:
        print(f"测试过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 