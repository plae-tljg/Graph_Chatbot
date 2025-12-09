# -*- coding: utf-8 -*-
"""
简单TTS测试脚本
"""

import os
import sys

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from clients.tts_client import TTSClient

def test_tts_simple():
    """简单TTS测试"""
    print("=== 简单TTS测试 ===")
    
    # 创建TTS客户端
    tts_client = TTSClient()
    
    # 测试文本
    test_text = "你好，这是一个TTS测试。欢迎使用电话聊天机器人系统！"
    output_path = "test_tts_output.wav"
    
    print(f"测试文本: {test_text}")
    print(f"输出文件: {output_path}")
    
    # 执行TTS合成
    success = tts_client.test_simple_synthesis(test_text, output_path)
    
    if success:
        print("✅ TTS测试成功！")
        print(f"音频文件已保存到: {output_path}")
    else:
        print("❌ TTS测试失败！")
    
    return success

def test_tts_with_request_id():
    """带请求ID的TTS测试"""
    print("\n=== 带请求ID的TTS测试 ===")
    
    # 创建TTS客户端
    tts_client = TTSClient()
    
    # 测试文本
    test_text = "这是第二个TTS测试，包含请求ID。"
    output_path = "test_tts_with_id.wav"
    request_id = "test_request_123"
    
    print(f"测试文本: {test_text}")
    print(f"输出文件: {output_path}")
    print(f"请求ID: {request_id}")
    
    # 执行TTS合成
    success, result = tts_client.synthesize_speech(test_text, output_path, request_id)
    
    if success:
        print("✅ TTS测试成功！")
        print(f"音频文件已保存到: {result}")
    else:
        print("❌ TTS测试失败！")
        print(f"错误信息: {result}")
    
    return success

def main():
    """主函数"""
    print("TTS简单测试脚本")
    print("=" * 50)
    
    try:
        # 测试1: 简单TTS合成
        success1 = test_tts_simple()
        
        # 测试2: 带请求ID的TTS合成
        success2 = test_tts_with_request_id()
        
        # 总结
        print("\n" + "=" * 50)
        print("测试总结:")
        print(f"简单TTS测试: {'✅ 成功' if success1 else '❌ 失败'}")
        print(f"带ID TTS测试: {'✅ 成功' if success2 else '❌ 失败'}")
        
        if success1 and success2:
            print("🎉 所有测试通过！")
        else:
            print("⚠️  部分测试失败，请检查TTS服务配置")
            
    except Exception as e:
        print(f"测试过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 