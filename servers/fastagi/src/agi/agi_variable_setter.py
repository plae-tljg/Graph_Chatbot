# -*- coding: utf-8 -*-
"""
AGI 变量设置模块
根据处理结果设置相应的 AGI 变量供拨号计划使用
"""

import os
from typing import Dict, Any
from utils.logger import get_logger
from .agi_protocol import AGIProtocol


class AGIVariableSetter:
    """AGI 变量设置器"""
    
    def __init__(self, agi_protocol: AGIProtocol):
        self.agi = agi_protocol
        self.logger = get_logger("AGIVariableSetter")
    
    def set_feedback_variables(self, client_socket, result_dict: Dict[str, Any]):
        """
        设置反馈相关的 AGI 变量
        
        Args:
            client_socket: 客户端 socket
            result_dict: 处理结果字典
        """
        session_id = result_dict.get('session_id', '')
        conversation_id = result_dict.get('conversation_id', '')
        node_id = result_dict.get('node_id', '')
        
        if session_id:
            self.agi.send_command(client_socket, f"SET VARIABLE AGI_SESSION_ID \"{session_id}\"")
            self.agi.read_response(client_socket)
        if conversation_id:
            self.agi.send_command(client_socket, f"SET VARIABLE AGI_CONVERSATION_ID \"{conversation_id}\"")
            self.agi.read_response(client_socket)
        if node_id:
            self.agi.send_command(client_socket, f"SET VARIABLE AGI_NODE_ID \"{node_id}\"")
            self.agi.read_response(client_socket)
        
        self.logger.info(f"Set feedback variables: session_id={session_id}, conversation_id={conversation_id}, node_id={node_id}")
    
    def set_action_variables(self, client_socket, action: str, result_dict: Dict[str, Any]):
        """
        根据 action 类型设置相应的 AGI 变量
        
        Args:
            client_socket: 客户端 socket
            action: 动作类型 (tts, node_audio, redirect, error)
            result_dict: 处理结果字典
        """
        if action == 'tts':
            self._set_tts_variables(client_socket, result_dict)
        elif action == 'node_audio':
            self._set_node_audio_variables(client_socket, result_dict)
        elif action == 'redirect':
            self._set_redirect_variables(client_socket, result_dict)
        else:
            self._set_error_variables(client_socket, result_dict)
    
    def _set_tts_variables(self, client_socket, result_dict: Dict[str, Any]):
        """设置 TTS 模式的 AGI 变量"""
        output_file = result_dict.get('output_audio', '')
        if output_file and os.path.exists(output_file):
            output_file_path = output_file.replace('.wav', '')
            self.agi.send_command(client_socket, "SET VARIABLE AGI_ACTION \"tts\"")
            self.agi.read_response(client_socket)
            self.agi.send_command(client_socket, f"SET VARIABLE AGI_OUTPUT_FILE \"{output_file_path}\"")
            self.agi.read_response(client_socket)
            self.logger.info(f"TTS mode: output file={output_file_path} (original: {output_file})")
        else:
            self.logger.error(f"Output file not found: {output_file}")
            self._set_error_variables(client_socket, result_dict)
    
    def _set_node_audio_variables(self, client_socket, result_dict: Dict[str, Any]):
        """设置节点音频模式的 AGI 变量"""
        node_audio = result_dict.get('node_audio_file', '')
        if node_audio and os.path.exists(node_audio):
            play_reconfirm = result_dict.get('play_reconfirm', False)
            reconfirm_audio = result_dict.get('reconfirm_audio_file', '')
            
            node_audio_path = node_audio.replace('.wav', '')
            
            self.agi.send_command(client_socket, "SET VARIABLE AGI_ACTION \"node_audio\"")
            self.agi.read_response(client_socket)
            self.agi.send_command(client_socket, f"SET VARIABLE AGI_NODE_AUDIO \"{node_audio_path}\"")
            self.agi.read_response(client_socket)
            
            if play_reconfirm and reconfirm_audio and os.path.exists(reconfirm_audio):
                reconfirm_audio_path = reconfirm_audio.replace('.wav', '')
                self.agi.send_command(client_socket, "SET VARIABLE AGI_PLAY_RECONFIRM \"1\"")
                self.agi.read_response(client_socket)
                self.agi.send_command(client_socket, f"SET VARIABLE AGI_RECONFIRM_AUDIO \"{reconfirm_audio_path}\"")
                self.agi.read_response(client_socket)
            else:
                self.agi.send_command(client_socket, "SET VARIABLE AGI_PLAY_RECONFIRM \"0\"")
                self.agi.read_response(client_socket)
            
            self.logger.info(f"Node audio mode: node={node_audio_path} (original: {node_audio}), play_reconfirm={play_reconfirm}")
        else:
            self.logger.error(f"Node audio file not found: {node_audio}")
            self._set_error_variables(client_socket, result_dict)
    
    def _set_redirect_variables(self, client_socket, result_dict: Dict[str, Any]):
        """设置重定向模式的 AGI 变量"""
        audio_file = result_dict.get('audio_file', '')
        redirect_endpoint = result_dict.get('redirect_endpoint', '')
        redirect_node_id = result_dict.get('redirect_node_id', None)
        
        if audio_file and redirect_endpoint:
            if os.path.exists(audio_file):
                audio_file_path = audio_file.replace('.wav', '')
                self.agi.send_command(client_socket, "SET VARIABLE AGI_ACTION \"redirect\"")
                self.agi.read_response(client_socket)
                self.agi.send_command(client_socket, f"SET VARIABLE AGI_AUDIO_FILE \"{audio_file_path}\"")
                self.agi.read_response(client_socket)
                self.agi.send_command(client_socket, f"SET VARIABLE AGI_REDIRECT_ENDPOINT \"{redirect_endpoint}\"")
                self.agi.read_response(client_socket)
                
                if redirect_node_id is not None:
                    self.agi.send_command(client_socket, f"SET VARIABLE AGI_REDIRECT_NODE_ID \"{redirect_node_id}\"")
                    self.agi.read_response(client_socket)
                    self.logger.info(f"Redirect mode: audio={audio_file_path}, endpoint={redirect_endpoint}, node_id={redirect_node_id}")
                else:
                    self.logger.warning("Redirect mode: node_id not provided, node name audio may not play correctly")
                    self.logger.info(f"Redirect mode: audio={audio_file_path}, endpoint={redirect_endpoint}")
            else:
                self.logger.error(f"Redirect audio file not found: {audio_file}")
                self._set_error_variables(client_socket, result_dict)
        else:
            self.logger.error(f"Missing redirect information: audio_file={audio_file}, endpoint={redirect_endpoint}")
            self._set_error_variables(client_socket, result_dict)
    
    def _set_error_variables(self, client_socket, result_dict: Dict[str, Any] = None):
        """设置错误模式的 AGI 变量"""
        self.agi.send_command(client_socket, "SET VARIABLE AGI_ACTION \"error\"")
        self.agi.read_response(client_socket)
        
        if result_dict:
            error_msg = result_dict.get('error', 'Unknown error')
            self.logger.error(f"Processing failed: {error_msg}")

