# -*- coding: utf-8 -*-
"""
FastAGI主处理模块 - 整合ASR、LLM、TTS服务
用于处理Asterisk的FastAGI请求，实现图导航系统的语音交互
"""

import os
import sys
import time
import uuid
import shutil
from typing import Dict, Any, Optional, Tuple

# 添加src目录到Python路径，确保在任意环境中能正确导入
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.config import Config
from utils.logger import get_logger
from clients.asr_client import ASRClient
from clients.llm_client import LLMClient
from clients.tts_client import TTSClient

class PhoneChatbot:
    """FastAGI主处理器 - 整合ASR、LLM、TTS服务，处理Asterisk请求"""
    
    def __init__(self):
        self.logger = get_logger("PhoneChatbot")
        self.asr_client = ASRClient()
        self.llm_client = LLMClient()
        self.tts_client = TTSClient()
        
        # 确保临时目录存在
        self._ensure_temp_dir()
        
        # 对话会话管理
        self.sessions: Dict[str, Dict[str, Any]] = {}
    
    def _ensure_temp_dir(self):
        """确保临时目录存在"""
        if not os.path.exists(Config.TEMP_DIR):
            os.makedirs(Config.TEMP_DIR)
            self.logger.info(f"Created temp directory: {Config.TEMP_DIR}")
    
    def _generate_request_id(self) -> str:
        """生成请求ID"""
        return str(uuid.uuid4())
    
    def _cleanup_temp_files(self, *file_paths):
        """清理临时文件"""
        for file_path in file_paths:
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    self.logger.debug(f"Cleaned up temp file: {file_path}")
                except Exception as e:
                    self.logger.warning(f"Failed to cleanup temp file {file_path}: {str(e)}")
    
    def process_audio_request(self, input_audio_path: str, conversation_id: Optional[str] = None) -> Tuple[bool, Dict[str, Any], str]:
        """
        处理音频请求的完整流程
        
        Args:
            input_audio_path: 输入音频文件路径
            conversation_id: 对话ID（可选，用于维护对话历史）
            
        Returns:
            Tuple[bool, Dict[str, Any], str]: (是否成功, 结果字典, 错误信息)
            结果字典包含:
            - output_audio: 输出音频文件路径（如果TTS被调用）
            - reconfirm_state: 确认状态 (bool)
            - node_id: 节点ID (int)
            - action: 操作类型 ('tts', 'node_audio', 'redirect')
            - redirect_endpoint: 重定向端点（如果action为'redirect'）
        """
        request_id = self._generate_request_id()
        start_time = time.time()
        
        # 临时文件路径
        temp_asr_result = None
        temp_tts_audio = None
        
        try:
            self.logger.info(f"[RequestID: {request_id}] Starting audio request processing")
            self.logger.info(f"[RequestID: {request_id}] Input audio: {input_audio_path}")
            self.logger.info(f"[RequestID: {request_id}] Conversation ID: {conversation_id}")
            
            # 步骤1: 语音识别 (ASR)
            self.logger.info(f"[RequestID: {request_id}] Step 1: Speech Recognition")
            asr_success, asr_result = self.asr_client.recognize_speech(input_audio_path, request_id)
            
            if not asr_success:
                error_msg = f"ASR failed: {asr_result}"
                self.logger.error(f"[RequestID: {request_id}] {error_msg}")
                return False, {}, error_msg
            
            # 检查识别结果是否为空
            if not asr_result or not asr_result.strip():
                error_msg = "ASR returned empty result"
                self.logger.warning(f"[RequestID: {request_id}] {error_msg}")
                return False, {}, error_msg
            
            self.logger.info(f"[RequestID: {request_id}] ASR result: '{asr_result}'")
            
            # 步骤2: 大语言模型处理 (LLM)
            self.logger.info(f"[RequestID: {request_id}] Step 2: Language Model Processing")
            llm_success, llm_response = self.llm_client.chat(asr_result, conversation_id or "default", request_id)
            
            if not llm_success:
                error_msg = f"LLM failed: {llm_response}"
                self.logger.error(f"[RequestID: {request_id}] {error_msg}")
                return False, {}, error_msg
            
            # 检查返回的是字典还是字符串（向后兼容）
            if isinstance(llm_response, str):
                # 旧格式，需要TTS
                llm_message = llm_response
                node_id = None
                node_type = ''
                awaiting_contact_confirmation = False
                contact_redirect_ready = False
                contact_phone = None
                node_info = {}
            else:
                # 新格式，包含完整信息
                llm_message = llm_response.get('message', '')
                node_id = llm_response.get('node_id', None)
                node_info = llm_response.get('node_info', {}) or {}
                node_type = llm_response.get('node_type', node_info.get('node_type', ''))
                awaiting_contact_confirmation = llm_response.get('awaiting_contact_confirmation', False)
                contact_redirect_ready = llm_response.get('contact_redirect_ready', False)
                contact_phone = llm_response.get('contact_phone')
            
            self.logger.info(f"[RequestID: {request_id}] LLM response: '{llm_message}'")
            self.logger.info(
                f"[RequestID: {request_id}] Node ID: {node_id}, node_type: {node_type}, "
                f"awaiting_contact_confirmation={awaiting_contact_confirmation}, "
                f"contact_redirect_ready={contact_redirect_ready}, contact_phone={contact_phone}"
            )
            
            # 提取会话和对话ID（用于反馈记录）
            llm_conversation_id = llm_response.get('conversation_id') if isinstance(llm_response, dict) else None
            llm_session_id = llm_response.get('session_id') if isinstance(llm_response, dict) else None
            
            # 根据 await/contact flags 决定处理流程
            result = {
                'node_id': node_id,
                'node_type': node_type,
                'node_info': node_info,
                'awaiting_contact_confirmation': awaiting_contact_confirmation,
                'contact_redirect_ready': contact_redirect_ready,
                'contact_phone': contact_phone,
                'llm_message': llm_message,
                'conversation_id': llm_conversation_id,  # 新增：LLM返回的conversation_id（用于反馈记录）
                'session_id': llm_session_id  # 新增：LLM返回的session_id（用于反馈记录）
            }
            
            # 标记是否已处理重定向
            redirect_handled = False
            
            if contact_redirect_ready:
                # 根据factcheck文档：当contact_redirect_ready=True时，应该执行重定向
                # 前提条件：contact_phone必须非空（根据factcheck文档要求）
                contact_phone_str = str(contact_phone).strip() if contact_phone else ''
                
                # 验证contact_phone非空（根据factcheck文档）
                if not contact_phone_str:
                    self.logger.error(
                        f"[RequestID: {request_id}] contact_redirect_ready=True but contact_phone is empty. "
                        f"According to factcheck, this is an error. Rejecting redirect."
                    )
                    # 如果电话号码为空，拒绝重定向，改为播放节点音频
                    contact_redirect_ready = False
                    result['contact_redirect_ready'] = False
                else:
                    # contact_phone非空，可以执行重定向
                    # 暂时统一转接到後台 6003（忽略实际号码）
                    fallback_endpoint = '6003'
                    self.logger.info(
                        f"[RequestID: {request_id}] Contact redirect ready. Original phone: {contact_phone_str}, "
                        f"temporarily using fallback endpoint {fallback_endpoint}"
                    )
                    result['action'] = 'redirect'
                    # result['redirect_endpoint'] = contact_phone_str   # uncomment it if for real contact phone
                    result['redirect_endpoint'] = fallback_endpoint
                    
                    # 获取节点ID用于播放节点名称音频
                    # 优先使用pending_redirect_node_id（之前保存的节点），如果没有则使用当前node_id
                    redirect_node_id = None
                    if conversation_id and conversation_id in self.sessions:
                        redirect_node_id = self.sessions[conversation_id].get('pending_redirect_node_id')
                        if redirect_node_id:
                            # 清除保存的节点ID，因为已经使用
                            del self.sessions[conversation_id]['pending_redirect_node_id']
                            self.logger.info(
                                f"[RequestID: {request_id}] Using pending_redirect_node_id from local session: {redirect_node_id} "
                                f"(LLM returned node_id: {node_id})"
                            )
                    
                    # 如果没有pending_redirect_node_id，使用当前node_id作为后备
                    if redirect_node_id is None:
                        redirect_node_id = node_id
                        self.logger.info(
                            f"[RequestID: {request_id}] Using current node_id as redirect_node_id: {redirect_node_id}"
                        )
                    
                    # 设置节点ID，用于播放节点名称音频
                    result['redirect_node_id'] = redirect_node_id
                    # 构建完整路径（包含扩展名）
                    audio_filename = 'node_thanks.wav'
                    result['audio_file'] = os.path.join(Config.AUDIO_SOUNDS_DIR, audio_filename)
                    
                    # 重定向已设置，标记已处理，避免继续执行后续逻辑
                    redirect_handled = True
                # else分支：contact_phone为空，已重置contact_redirect_ready为False，继续执行
                # redirect_handled保持为False（已在上面初始化）
            else:
                # contact_redirect_ready原本就是False
                redirect_handled = False
            
            # 如果已经处理了重定向，跳过后续的节点音频和TTS处理
            if not redirect_handled:
                # 如果contact_redirect_ready被重置为False，或者原本就是False，继续处理节点音频
                if node_id is not None:
                    # 正常节点或正在确认的联络节点，播放节点音频
                    node_id_str = f"{node_id:03d}"
                    node_audio_filename = f"node{node_id_str}.wav"
                    play_reconfirm = awaiting_contact_confirmation and node_type == 'contact_request'
                    self.logger.info(
                        f"[RequestID: {request_id}] Playing node audio: {node_audio_filename}, "
                        f"play_reconfirm={play_reconfirm}"
                    )
                    # 如果正在等待联络确认，保存节点ID到本地会话，以便重定向时使用
                    if play_reconfirm and conversation_id:
                        if conversation_id not in self.sessions:
                            self.sessions[conversation_id] = {
                                "created_at": time.time(),
                                "requests": []
                            }
                        self.sessions[conversation_id]['pending_redirect_node_id'] = node_id
                        self.logger.info(
                            f"[RequestID: {request_id}] Saved pending_redirect_node_id={node_id} to local session "
                            f"for future redirect"
                        )
                    result['action'] = 'node_audio'
                    # 构建完整路径（包含扩展名）
                    result['node_audio_file'] = os.path.join(Config.AUDIO_SOUNDS_DIR, node_audio_filename)
                    result['play_reconfirm'] = play_reconfirm
                    if play_reconfirm:
                        reconfirm_filename = 'node_reconfirm.wav'
                        result['reconfirm_audio_file'] = os.path.join(Config.AUDIO_SOUNDS_DIR, reconfirm_filename)
                else:
                    # 如果没有节点ID，使用TTS作为后备方案
                    self.logger.info(f"[RequestID: {request_id}] No node ID, using TTS as fallback")
                    temp_tts_audio = os.path.join(Config.TEMP_DIR, f"tts_output_{request_id}.gsm")
                    tts_success, tts_result = self.tts_client.synthesize_speech(
                        llm_message, temp_tts_audio, request_id
                    )
                    
                    if not tts_success:
                        error_msg = f"TTS failed: {tts_result}"
                        self.logger.error(f"[RequestID: {request_id}] {error_msg}")
                        return False, {}, error_msg
                    
                    result['action'] = 'tts'
                    result['output_audio'] = temp_tts_audio
            
            # 处理完成
            total_duration = time.time() - start_time
            self.logger.info(f"[RequestID: {request_id}] Request processing completed in {total_duration:.3f}s")
            
            # 更新会话信息
            if conversation_id:
                self._update_session(conversation_id, request_id, asr_result, llm_message)
            
            return True, result, ""
            
        except Exception as e:
            error_msg = f"Unexpected error in request processing: {str(e)}"
            self.logger.error(f"[RequestID: {request_id}] {error_msg}")
            return False, {}, error_msg
        
        finally:
            # 清理临时文件（除了最终输出文件）
            self._cleanup_temp_files(temp_asr_result)
    
    def _update_session(self, conversation_id: str, request_id: str, 
                       user_input: str, bot_response: str):
        """更新会话信息"""
        if conversation_id not in self.sessions:
            self.sessions[conversation_id] = {
                "created_at": time.time(),
                "requests": []
            }
        
        self.sessions[conversation_id]["requests"].append({
            "request_id": request_id,
            "timestamp": time.time(),
            "user_input": user_input,
            "bot_response": bot_response
        })
        
        # 限制会话历史长度
        if len(self.sessions[conversation_id]["requests"]) > 50:
            self.sessions[conversation_id]["requests"] = \
                self.sessions[conversation_id]["requests"][-50:]
    
    def get_session_info(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """获取会话信息"""
        return self.sessions.get(conversation_id)
    
    def clear_session(self, conversation_id: str):
        """清除会话"""
        if conversation_id in self.sessions:
            del self.sessions[conversation_id]
            self.llm_client.clear_conversation_history(conversation_id)
            self.logger.info(f"Cleared session: {conversation_id}")
    
    def test_all_services(self) -> Dict[str, bool]:
        """测试所有服务连接"""
        results = {
            "asr": self.asr_client.test_connection(),
            "llm": self.llm_client.test_connection(),
            "tts": self.tts_client.test_connection()
        }
        
        self.logger.info(f"Service connection test results: {results}")
        return results
    
    def cleanup_old_files(self, max_age_hours: int = 24):
        """清理旧文件"""
        try:
            current_time = time.time()
            max_age_seconds = max_age_hours * 3600
            
            cleaned_count = 0
            for filename in os.listdir(Config.TEMP_DIR):
                file_path = os.path.join(Config.TEMP_DIR, filename)
                if os.path.isfile(file_path):
                    file_age = current_time - os.path.getmtime(file_path)
                    if file_age > max_age_seconds:
                        os.remove(file_path)
                        cleaned_count += 1
            
            if cleaned_count > 0:
                self.logger.info(f"Cleaned up {cleaned_count} old files from temp directory")
                
        except Exception as e:
            self.logger.error(f"Error during cleanup: {str(e)}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        service_status = self.test_all_services()
        
        # 统计会话信息
        active_sessions = len(self.sessions)
        total_requests = sum(len(session["requests"]) for session in self.sessions.values())
        
        # 检查临时目录
        temp_files = len([f for f in os.listdir(Config.TEMP_DIR) if os.path.isfile(os.path.join(Config.TEMP_DIR, f))])
        
        return {
            "services": service_status,
            "sessions": {
                "active": active_sessions,
                "total_requests": total_requests
            },
            "storage": {
                "temp_files": temp_files,
                "temp_dir": Config.TEMP_DIR
            },
            "config": {
                "asr_url": Config.ASR_SERVER_URL,
                "llm_url": Config.LLM_SERVER_URL,
                "tts_url": Config.TTS_SERVER_URL
            }
        } 

