# -*- coding: utf-8 -*-
"""
简单LLM测试脚本
"""

import os
import sys

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from clients.llm_client import LLMClient

def test_llm_simple():
    """简单LLM测试"""
    print("=== 简单LLM测试 ===")
    
    # 创建LLM客户端
    llm_client = LLMClient()
    
    # 测试消息
    test_message = "你好，我想查询课程信息"
    
    print(f"测试消息: {test_message}")
    
    # 执行LLM聊天
    success = llm_client.test_simple_chat(test_message)
    
    if success:
        print("✅ LLM测试成功！")
    else:
        print("❌ LLM测试失败！")
    
    return success

def test_llm_with_request_id():
    """带请求ID的LLM测试"""
    print("\n=== 带请求ID的LLM测试 ===")
    
    # 创建LLM客户端
    llm_client = LLMClient()
    
    # 测试消息
    test_message = "我想了解计算机科学课程"
    conversation_id = "test_llm_conversation_123"
    request_id = "test_llm_request_456"
    
    print(f"测试消息: {test_message}")
    print(f"对话ID: {conversation_id}")
    print(f"请求ID: {request_id}")
    
    # 执行LLM聊天
    success, result = llm_client.chat(test_message, conversation_id, request_id)
    
    if success:
        print("✅ LLM测试成功！")
        print(f"AI回复: {result}")
    else:
        print("❌ LLM测试失败！")
        print(f"错误信息: {result}")
    
    return success

def test_session_management():
    """测试会话管理"""
    print("\n=== 会话管理测试 ===")
    
    # 创建LLM客户端
    llm_client = LLMClient()
    
    # 测试创建会话
    print("1. 测试创建会话...")
    success, session_id = llm_client.create_session()
    if success:
        print(f"✅ 创建会话成功: {session_id}")
        
        # 测试发送消息
        print("2. 测试发送消息...")
        success, result = llm_client.chat("你好", session_id, "test_request_789")
        if success:
            print(f"✅ 发送消息成功")
            print(f"AI回复: {result}")
        else:
            print(f"❌ 发送消息失败: {result}")
        
        # 测试获取会话信息
        print("3. 测试获取会话信息...")
        session_info = llm_client.get_session_info(session_id)
        if session_info:
            print(f"✅ 获取会话信息成功")
            print(f"会话信息: {session_info}")
        else:
            print("❌ 获取会话信息失败")
        
        # 测试重置会话
        print("4. 测试重置会话...")
        reset_success = llm_client.reset_conversation(session_id)
        if reset_success:
            print("✅ 重置会话成功")
        else:
            print("❌ 重置会话失败")
        
        # 测试删除会话
        print("5. 测试删除会话...")
        delete_success = llm_client.delete_conversation(session_id)
        if delete_success:
            print("✅ 删除会话成功")
        else:
            print("❌ 删除会话失败")
    else:
        print(f"❌ 创建会话失败: {session_id}")
        return False
    
    return True

def test_conversation_list():
    """测试获取对话列表"""
    print("\n=== 对话列表测试 ===")
    
    # 创建LLM客户端
    llm_client = LLMClient()
    
    # 获取对话列表
    conversations = llm_client.list_conversations()
    
    if conversations:
        print(f"✅ 获取对话列表成功，共 {len(conversations)} 个对话")
        for i, conv in enumerate(conversations[:3], 1):  # 只显示前3个
            print(f"  对话 {i}: {conv.get('id', 'Unknown')} - {conv.get('title', 'No title')}")
    else:
        print("📝 当前没有对话")
    
    return True

def main():
    """主函数"""
    print("LLM简单测试脚本")
    print("=" * 50)
    
    try:
        # 测试1: 简单LLM聊天
        success1 = test_llm_simple()
        
        # 测试2: 带请求ID的LLM聊天
        success2 = test_llm_with_request_id()
        
        # 测试3: 会话管理
        success3 = test_session_management()
        
        # 测试4: 对话列表
        success4 = test_conversation_list()
        
        # 总结
        print("\n" + "=" * 50)
        print("测试总结:")
        print(f"简单LLM测试: {'✅ 成功' if success1 else '❌ 失败'}")
        print(f"带ID LLM测试: {'✅ 成功' if success2 else '❌ 失败'}")
        print(f"会话管理测试: {'✅ 成功' if success3 else '❌ 失败'}")
        print(f"对话列表测试: {'✅ 成功' if success4 else '❌ 失败'}")
        
        if success1 and success2 and success3 and success4:
            print("🎉 所有测试通过！")
        else:
            print("⚠️  部分测试失败，请检查LLM服务配置")
            
    except Exception as e:
        print(f"测试过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 