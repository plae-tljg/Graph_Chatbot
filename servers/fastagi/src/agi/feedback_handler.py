# -*- coding: utf-8 -*-
"""
反馈处理模块
处理用户反馈记录请求
"""

import requests
from typing import Optional
from utils.logger import get_logger
from utils.config import Config
from .agi_protocol import AGIProtocol


class FeedbackHandler:
    """反馈处理器"""
    
    def __init__(self, agi_protocol: AGIProtocol):
        self.agi = agi_protocol
        self.logger = get_logger("FeedbackHandler")
    
    def handle_feedback_request(self, client_socket, params: list):
        """
        处理反馈记录请求
        
        Args:
            client_socket: 客户端 socket
            params: 参数列表 [session_id, conversation_id, feedback_type, node_id, dtmf_input]
        """
        try:
            # 解析参数
            session_id = params[0] if len(params) > 0 and params[0] else ''
            conversation_id = params[1] if len(params) > 1 and params[1] else ''
            feedback_type = params[2] if len(params) > 2 and params[2] else ''
            node_id = params[3] if len(params) > 3 and params[3] else ''
            dtmf_input = params[4] if len(params) > 4 and params[4] else '*'
            
            # 验证必需参数
            if not session_id:
                self.logger.warning("Feedback request missing session_id, skipping")
                self.agi.send_response(client_socket, "200 result=0")
                return
            
            if not feedback_type:
                self.logger.warning("Feedback request missing feedback_type, skipping")
                self.agi.send_response(client_socket, "200 result=0")
                return
            
            self.logger.info(
                f"Recording feedback: session_id={session_id}, conversation_id={conversation_id}, "
                f"feedback_type={feedback_type}, node_id={node_id}, dtmf_input={dtmf_input}"
            )
            
            # 发送 AGI 响应（必须先发送，确保拨号计划继续执行）
            self.agi.send_response(client_socket, "200 result=0")
            
            # 记录反馈到 LLM 服务器（异步，不阻塞）
            try:
                success = self._record_feedback_to_api(
                    session_id=session_id,
                    conversation_id=conversation_id,
                    feedback_type=feedback_type,
                    node_id=node_id,
                    dtmf_input=dtmf_input
                )
                
                if success:
                    self.logger.info("Feedback recorded successfully")
                else:
                    self.logger.warning("Failed to record feedback, but continuing")
            except Exception as api_error:
                # 即使 API 调用失败，也不影响通话流程
                self.logger.error(f"Error recording feedback to API: {str(api_error)}, but continuing")
            
        except Exception as e:
            self.logger.error(f"Error handling feedback: {str(e)}")
            # 即使出错，也返回成功，确保拨号计划继续执行
            try:
                self.agi.send_response(client_socket, "200 result=0")
            except:
                pass
        finally:
            try:
                client_socket.close()
            except:
                pass
    
    def _record_feedback_to_api(self, session_id: str, conversation_id: str, 
                                feedback_type: str, node_id: str, dtmf_input: str) -> bool:
        """
        记录反馈到 LLM 服务器 API
        
        Args:
            session_id: 会话 ID
            conversation_id: 对话 ID
            feedback_type: 反馈类型
            node_id: 节点 ID
            dtmf_input: DTMF 输入
            
        Returns:
            bool: 是否成功
        """
        try:
            # 获取 LLM 服务器地址
            llm_url = Config.LLM_SERVER_URL
            api_base_url = llm_url.rsplit('/api', 1)[0] if '/api' in llm_url else llm_url
            
            feedback_url = f"{api_base_url}/api/admin/feedback"
            
            payload = {
                "session_id": session_id,
                "feedback_type": feedback_type,
                "dtmf_input": dtmf_input,
                "conversation_log_id": int(conversation_id) if conversation_id and conversation_id.isdigit() else None,
                "current_node_id": int(node_id) if node_id and node_id.isdigit() else None
            }
            
            # 移除 None 值
            payload = {k: v for k, v in payload.items() if v is not None}
            
            response = requests.post(feedback_url, json=payload, timeout=5)
            
            if response.status_code == 201:
                self.logger.info(f"Feedback recorded: {response.json()}")
                return True
            else:
                self.logger.warning(f"Failed to record feedback: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error recording feedback to API: {str(e)}")
            return False

