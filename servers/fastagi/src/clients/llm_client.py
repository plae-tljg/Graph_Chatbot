# -*- coding: utf-8 -*-
"""
LLM客户端模块 - 大语言模型服务调用
"""

import os
import sys
import time
import json
import requests
from typing import Dict, Any, Optional, Tuple, List
from pathlib import Path

# 添加src目录到Python路径，确保在任意环境中能正确导入
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.config import Config
from utils.logger import get_logger

class LLMClient:
    """大语言模型客户端"""
    
    def __init__(self):
        self.config = Config.get_llm_config()
        self.logger = get_logger("LLMClient")
        self.session = requests.Session()
        self.session.timeout = self.config["timeout"]
        
        # 设置请求头
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        
        # 会话管理（内存缓存）
        self._conversation_sessions = {}
        
        # 会话映射文件路径（持久化存储）
        temp_dir = Path(Config.TEMP_DIR)
        temp_dir.mkdir(parents=True, exist_ok=True)
        self._session_map_file = temp_dir / 'llm_session_map.json'
        self.logger.info(f"会话映射文件路径: {self._session_map_file}")
        
        # 加载持久化的会话映射
        self._load_session_map()
    
    def _load_session_map(self):
        """从文件加载会话映射"""
        if not self._session_map_file.exists():
            self.logger.info(f"会话映射文件不存在: {self._session_map_file}，将创建新映射")
            return
        
        try:
            with open(self._session_map_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self._conversation_sessions = data.get('conversation_sessions', {})
                self.logger.info(f"从文件加载会话映射: {self._session_map_file}")
                self.logger.info(f"加载了 {len(self._conversation_sessions)} 个会话映射")
                # 只在调试模式下打印所有映射（避免日志过长）
                if self.logger.level <= 10:  # DEBUG level
                    if self._conversation_sessions:
                        for conv_id, session_id in list(self._conversation_sessions.items())[:10]:  # 只显示前10个
                            self.logger.debug(f"  - {conv_id} -> {session_id}")
                        if len(self._conversation_sessions) > 10:
                            self.logger.debug(f"  ... 还有 {len(self._conversation_sessions) - 10} 个会话映射")
        except Exception as e:
            self.logger.warning(f"加载会话映射失败: {e}")
            self._conversation_sessions = {}
    
    def _save_session_map(self):
        """保存会话映射到文件"""
        try:
            data = {
                'conversation_sessions': self._conversation_sessions,
                'updated_at': time.time()
            }
            with open(self._session_map_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.logger.info(f"保存会话映射到文件: {self._session_map_file}")
            self.logger.info(f"保存了 {len(self._conversation_sessions)} 个会话映射")
            # 只在调试模式下打印所有映射（避免日志过长）
            if self.logger.level <= 10:  # DEBUG level
                if self._conversation_sessions:
                    # 只显示新增或修改的映射（这里简化处理，只显示最后几个）
                    for conv_id, session_id in list(self._conversation_sessions.items())[-5:]:  # 只显示最后5个
                        self.logger.debug(f"  - {conv_id} -> {session_id}")
        except Exception as e:
            self.logger.warning(f"保存会话映射失败: {e}")
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict:
        """
        发送HTTP请求
        
        Args:
            method: HTTP方法 (GET, POST, PUT, DELETE)
            endpoint: API端点
            data: 请求数据
            
        Returns:
            API响应数据，包含 status_code 字段
        """
        url = f"{self.config['url'].rstrip('/')}{endpoint}"
        
        try:
            if method.upper() == 'GET':
                response = self.session.get(url)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=data)
            elif method.upper() == 'PUT':
                response = self.session.put(url, json=data)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url)
            else:
                raise ValueError(f"不支持的HTTP方法: {method}")
            
            result = response.json()
            result['status_code'] = response.status_code
            response.raise_for_status()
            return result
            
        except requests.exceptions.HTTPError as e:
            # HTTP 错误，返回错误信息
            try:
                error_data = response.json()
                error_data['status_code'] = response.status_code
                # 记录详细的错误信息
                if response.status_code == 404:
                    self.logger.debug(f"HTTP 404 error for {method} {endpoint}: {error_data}")
                return error_data
            except:
                error_data = {'error': str(e), 'status_code': response.status_code}
                if response.status_code == 404:
                    self.logger.debug(f"HTTP 404 error for {method} {endpoint}: {error_data}")
                return error_data
        except requests.exceptions.RequestException as e:
            self.logger.error(f"请求失败: {e}")
            return {'error': str(e), 'status_code': 0}
    
    def create_session(self) -> Tuple[bool, str]:
        """
        创建新会话
        
        Returns:
            Tuple[bool, str]: (是否成功, 会话ID或错误信息)
        """
        try:
            response = self._make_request('POST', '/api/sessions/new')
            
            if response.get('success'):
                session_id = response.get('session_id')
                self.logger.info(f"创建新会话: {session_id}")
                return True, session_id
            else:
                error_msg = response.get('error', '创建会话失败')
                self.logger.error(f"创建会话失败: {error_msg}")
                return False, error_msg
                
        except Exception as e:
            error_msg = f"创建会话异常: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
    
    def chat(self, message: str, conversation_id: str, request_id: str) -> Tuple[bool, Dict[str, Any]]:
        """
        发送消息到LLM服务
        
        Args:
            message: 用户消息
            conversation_id: 对话ID（用作会话ID）
            request_id: 请求ID
            
        Returns:
            Tuple[bool, Dict]: (是否成功, 响应信息字典或错误信息字符串)
            成功时返回的字典包含:
            - message: AI回复文本
            - node_info: 节点信息 (dict)
            - awaiting_contact_confirmation: 是否在等待联络确认
            - contact_redirect_ready: 是否已确认并可直接转接
            - contact_phone: 需要转接的电话（如有）
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"[RequestID: {request_id}] Starting LLM chat for conversation: {conversation_id}")
            self.logger.info(f"[RequestID: {request_id}] User message: '{message}'")
            
            # 验证消息
            if not message or not message.strip():
                return False, "Empty message"
            
            # 使用 conversation_id 作为 session_id
            # 先从持久化缓存中获取 session_id（如果存在）
            session_id = self._conversation_sessions.get(conversation_id, conversation_id)
            
            self.logger.info(f"[RequestID: {request_id}] Conversation ID: {conversation_id}, Session ID: {session_id}")
            if conversation_id in self._conversation_sessions:
                self.logger.info(f"[RequestID: {request_id}] Using cached session mapping: {conversation_id} -> {session_id}")
            else:
                self.logger.info(f"[RequestID: {request_id}] No cached session mapping, using conversation_id as session_id")
            
            # 检查会话是否存在（使用 info 端点，不会触发 GPU 或创建历史）
            session_info_check = self._make_request('GET', f'/api/sessions/{session_id}/info')
            
            # 记录检查结果
            status_code = session_info_check.get('status_code', 0)
            has_current_node = bool(session_info_check.get('current_node'))
            self.logger.info(f"[RequestID: {request_id}] Session check result: status_code={status_code}, has_current_node={has_current_node}")
            
            # 如果会话不存在（404错误），创建新会话
            if status_code == 404 or (not has_current_node and 
                                     ('not found' in str(session_info_check.get('error', '')).lower() or 
                                      '404' in str(session_info_check.get('error', '')))):
                self.logger.warning(f"[RequestID: {request_id}] Session {session_id} not found (status_code={status_code}), creating new session")
                self.logger.warning(f"[RequestID: {request_id}] Session info check response: {session_info_check}")
                success, new_session_id = self.create_session()
                if success:
                    # 保存新会话ID到缓存和持久化存储
                    self._conversation_sessions[conversation_id] = new_session_id
                    self._save_session_map()
                    session_id = new_session_id
                    # 新会话创建后，需要重新获取会话信息
                    session_info_check = self._make_request('GET', f'/api/sessions/{session_id}/info')
                else:
                    return False, f"Failed to create session: {new_session_id}"
            else:
                # 会话存在，缓存会话ID（如果还没有缓存）
                if conversation_id not in self._conversation_sessions:
                    self._conversation_sessions[conversation_id] = session_id
                    self._save_session_map()
            
            # 发送消息到已存在的会话（这会触发 GPU 处理）
            response = self._make_request('POST', f'/api/sessions/{session_id}/chat', {
                'message': message
            })
            
            # 检查响应：即使HTTP状态码不是200，如果响应中包含success=true，也应该处理
            # 因为_make_request在HTTP错误时也会返回包含error_data的字典，可能包含有效数据
            # 优先检查success字段，如果存在且为true，说明响应有效
            if response.get('success') == True:
                ai_message = response.get('message', '')
                duration = time.time() - start_time
                
                self.logger.info(f"[RequestID: {request_id}] LLM chat completed in {duration:.3f}s")
                self.logger.info(f"[RequestID: {request_id}] AI response: '{ai_message}'")
                
                # 解析响应中的节点和联络信息
                node_info = response.get('node_info', {}) or {}
                node_id = node_info.get('id')
                node_type = node_info.get('node_type', '')
                awaiting_contact_confirmation = response.get('awaiting_contact_confirmation', False)
                contact_redirect_ready = response.get('contact_redirect_ready', False)
                contact_phone = response.get('contact_phone')
                
                # 提取会话和对话ID（用于反馈记录）
                conversation_id = response.get('conversation_id')  # 可能为None（如果日志被禁用）
                session_id = response.get('session_id', session_id)  # 用于确认和验证
                
                self.logger.info(
                    f"[RequestID: {request_id}] Node ID: {node_id}, "
                    f"node_type: {node_type}, awaiting_contact_confirmation={awaiting_contact_confirmation}, "
                    f"contact_redirect_ready={contact_redirect_ready}, contact_phone={contact_phone}, "
                    f"conversation_id={conversation_id}, session_id={session_id}"
                )
                
                # 返回完整的响应信息
                result = {
                    'message': ai_message,
                    'node_id': node_id,
                    'node_info': node_info,
                    'node_type': node_type,
                    'awaiting_contact_confirmation': awaiting_contact_confirmation,
                    'contact_redirect_ready': contact_redirect_ready,
                    'contact_phone': contact_phone,
                    'conversation_id': conversation_id,  # 新增：用于反馈记录
                    'session_id': session_id  # 新增：用于反馈记录
                }
                
                return True, result
            else:
                error_msg = response.get('error', 'LLM service error')
                self.logger.error(f"[RequestID: {request_id}] LLM service error: {error_msg}")
                return False, error_msg
                
        except Exception as e:
            error_msg = f"Unexpected error in LLM chat: {str(e)}"
            self.logger.error(f"[RequestID: {request_id}] {error_msg}")
            return False, error_msg
    
    def get_session_info(self, conversation_id: str) -> Dict[str, Any]:
        """
        获取会话信息
        
        Args:
            conversation_id: 对话ID
            
        Returns:
            Dict: 会话信息
        """
        try:
            session_id = self._conversation_sessions.get(conversation_id, conversation_id)
            return self._make_request('GET', f'/api/sessions/{session_id}/info')
        except Exception as e:
            self.logger.error(f"获取会话信息失败: {str(e)}")
            return {}
    
    def reset_conversation(self, conversation_id: str) -> bool:
        """
        重置对话
        
        Args:
            conversation_id: 对话ID
            
        Returns:
            bool: 是否成功
        """
        try:
            session_id = self._conversation_sessions.get(conversation_id, conversation_id)
            response = self._make_request('POST', f'/api/sessions/{session_id}/reset')
            
            if response.get('success'):
                self.logger.info(f"重置对话: {conversation_id}")
                return True
            else:
                self.logger.error(f"重置对话失败: {response.get('error', 'Unknown error')}")
                return False
                
        except Exception as e:
            self.logger.error(f"重置对话异常: {str(e)}")
            return False
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """
        删除对话
        
        Args:
            conversation_id: 对话ID
            
        Returns:
            bool: 是否成功
        """
        try:
            session_id = self._conversation_sessions.get(conversation_id, conversation_id)
            response = self._make_request('DELETE', f'/api/sessions/{session_id}')
            
            if response.get('success'):
                # 从本地会话管理中移除
                if conversation_id in self._conversation_sessions:
                    del self._conversation_sessions[conversation_id]
                
                self.logger.info(f"删除对话: {conversation_id}")
                return True
            else:
                self.logger.error(f"删除对话失败: {response.get('error', 'Unknown error')}")
                return False
                
        except Exception as e:
            self.logger.error(f"删除对话异常: {str(e)}")
            return False
    
    def list_conversations(self) -> List[Dict[str, Any]]:
        """
        获取所有对话列表
        
        Returns:
            List[Dict]: 对话列表
        """
        try:
            response = self._make_request('GET', '/api/sessions')
            
            if response.get('sessions'):
                return response['sessions']
            else:
                return []
                
        except Exception as e:
            self.logger.error(f"获取对话列表失败: {str(e)}")
            return []
    
    def test_connection(self) -> bool:
        """测试LLM服务器连接"""
        try:
            # 尝试获取会话列表来测试连接
            response = self._make_request('GET', '/api/sessions')
            return 'sessions' in response or 'error' not in response
        except Exception as e:
            self.logger.error(f"LLM server connection test failed: {str(e)}")
            return False
    
    def test_simple_chat(self, message: str = "你好") -> bool:
        """
        简单的LLM聊天测试
        
        Args:
            message: 测试消息
            
        Returns:
            bool: 是否成功
        """
        print("=== LLM聊天测试 ===")
        
        try:
            # 创建新会话
            success, session_id = self.create_session()
            if not success:
                print(f"❌ 创建会话失败: {session_id}")
                return False
            
            print(f"✅ 创建会话成功: {session_id}")
            
            # 发送测试消息
            response = self._make_request('POST', f'/api/sessions/{session_id}/chat', {
                'message': message
            })
            
            if response.get('success'):
                ai_message = response.get('message', '')
                print(f"✅ LLM响应成功")
                print(f"用户消息: {message}")
                print(f"AI回复: {ai_message}")
                
                # 显示节点信息
                node_info = response.get('node_info', {})
                if node_info:
                    print(f"当前节点: {node_info.get('name', 'Unknown')}")
                
                return True
            else:
                print(f"❌ LLM响应失败: {response.get('error', 'Unknown error')}")
                return False
                
        except Exception as e:
            print(f"❌ 测试失败: {str(e)}")
            return False


if __name__ == "__main__":
    print("LLM客户端测试")
    print("=" * 50)
    
    # 创建LLM客户端
    llm_client = LLMClient()
    
    try:
        # 测试1: 连接测试
        print("\n1. 测试LLM服务连接...")
        connection_ok = llm_client.test_connection()
        print(f"连接状态: {'✅ 成功' if connection_ok else '❌ 失败'}")
        
        # 测试2: 简单聊天测试
        print("\n2. 测试简单LLM聊天...")
        success = llm_client.test_simple_chat("你好，我想查询产品信息")
        print(f"简单聊天测试: {'✅ 成功' if success else '❌ 失败'}")
        
        # 测试3: 带请求ID的聊天测试
        print("\n3. 测试带请求ID的LLM聊天...")
        success, result = llm_client.chat("我想了解产品功能", "test_conversation_123", "test_request_456")
        print(f"带ID聊天测试: {'✅ 成功' if success else '❌ 失败'}")
        if success:
            if isinstance(result, dict):
                print(f"AI回复: {result.get('message', '')}")
                print(f"确认状态: {result.get('reconfirm_state', False)}")
                print(f"节点ID: {result.get('node_id', None)}")
            else:
                print(f"AI回复: {result}")
        else:
            print(f"错误信息: {result}")
        
        # 测试4: 会话管理测试
        print("\n4. 测试会话管理...")
        success, session_id = llm_client.create_session()
        if success:
            print(f"✅ 创建会话成功: {session_id}")
            
            # 发送消息
            success, result = llm_client.chat("你好", session_id, "test_request_789")
            if success:
                print(f"✅ 发送消息成功")
                if isinstance(result, dict):
                    print(f"AI回复: {result.get('message', '')}")
                    print(f"确认状态: {result.get('reconfirm_state', False)}")
                    print(f"节点ID: {result.get('node_id', None)}")
                else:
                    print(f"AI回复: {result}")
            else:
                print(f"❌ 发送消息失败: {result}")
            
            # 获取会话信息
            session_info = llm_client.get_session_info(session_id)
            if session_info:
                print(f"✅ 获取会话信息成功")
                print(f"会话信息: {session_info}")
            else:
                print("❌ 获取会话信息失败")
            
            # 重置会话
            reset_success = llm_client.reset_conversation(session_id)
            print(f"重置会话: {'✅ 成功' if reset_success else '❌ 失败'}")
            
            # 删除会话
            delete_success = llm_client.delete_conversation(session_id)
            print(f"删除会话: {'✅ 成功' if delete_success else '❌ 失败'}")
        else:
            print(f"❌ 创建会话失败: {session_id}")
        
        # 测试5: 对话列表测试
        print("\n5. 测试获取对话列表...")
        conversations = llm_client.list_conversations()
        if conversations:
            print(f"✅ 获取对话列表成功，共 {len(conversations)} 个对话")
            for i, conv in enumerate(conversations[:3], 1):  # 只显示前3个
                print(f"  对话 {i}: {conv.get('id', 'Unknown')} - {conv.get('title', 'No title')}")
        else:
            print("📝 当前没有对话")
        
        print("\n" + "=" * 50)
        print("🎉 LLM客户端测试完成！")
        
    except Exception as e:
        print(f"❌ 测试过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc() 
