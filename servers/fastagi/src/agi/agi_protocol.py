# -*- coding: utf-8 -*-
"""
AGI 协议处理模块
处理与 Asterisk 的 AGI 协议通信
"""

import json
from typing import Dict, Optional, Tuple
from utils.logger import get_logger


class AGIProtocol:
    """AGI 协议处理器"""
    
    def __init__(self):
        self.logger = get_logger("AGIProtocol")
    
    def parse_environment(self, client_socket) -> Dict[str, str]:
        """
        解析 AGI 环境变量
        
        Args:
            client_socket: 客户端 socket
            
        Returns:
            Dict[str, str]: 解析后的环境变量字典
        """
        agi_env = {}
        try:
            buffer = b""
            empty_line_received = False
            
            while not empty_line_received:
                data = client_socket.recv(4096)
                if not data:
                    break
                buffer += data
                
                # 检查是否收到空行（环境变量结束标志）
                if b'\n\n' in buffer or b'\r\n\r\n' in buffer:
                    empty_line_received = True
                    if b'\n\n' in buffer:
                        env_data = buffer.split(b'\n\n', 1)[0]
                    else:
                        env_data = buffer.split(b'\r\n\r\n', 1)[0]
                    break
                elif len(buffer) > 100 and (buffer.endswith(b'\n') or buffer.endswith(b'\r\n')):
                    if b'\n' in buffer:
                        env_data = buffer
                        empty_line_received = True
                        break
            
            # 解析环境变量
            env_text = env_data.decode('utf-8', errors='ignore')
            for line in env_text.split('\n'):
                line = line.strip()
                if not line:
                    continue
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    agi_env[key] = value
            
            self.logger.info(f"AGI Environment: {json.dumps(agi_env, indent=2)}")
            return agi_env
            
        except Exception as e:
            self.logger.error(f"Error parsing AGI environment: {str(e)}")
            return {}
    
    def parse_parameters(self, agi_env: Dict[str, str]) -> Tuple[list, bool]:
        """
        从 AGI 环境变量中解析参数
        
        Args:
            agi_env: AGI 环境变量字典
            
        Returns:
            tuple: (参数列表, 是否为反馈请求)
        """
        agi_request = agi_env.get('agi_request', '')
        agi_network_script = agi_env.get('agi_network_script', '')
        
        # 检查是否是反馈端点
        is_feedback = 'feedback' in agi_network_script.lower() or 'feedback' in agi_request.lower()
        
        # 从URL中解析参数
        params = []
        if agi_network_script:
            if '?' in agi_network_script:
                param_str = agi_network_script.split('?', 1)[1]
                params = param_str.split('&')
        elif agi_request and '?' in agi_request:
            param_str = agi_request.split('?', 1)[1]
            params = param_str.split('&')
        
        return params, is_feedback
    
    def send_response(self, client_socket, response: str):
        """发送 AGI 响应"""
        try:
            data = (response + '\n').encode('utf-8')
            client_socket.sendall(data)
            self.logger.debug(f"Sent response: {response}")
        except Exception as e:
            self.logger.error(f"Error sending response: {str(e)}")
            raise
    
    def send_command(self, client_socket, command: str):
        """发送 AGI 命令"""
        try:
            self.logger.debug(f"Sending AGI command: {command}")
            data = (command + '\n').encode('utf-8')
            client_socket.sendall(data)
        except Exception as e:
            self.logger.error(f"Error sending command: {str(e)}")
            raise
    
    def read_response(self, client_socket, timeout=5) -> str:
        """读取 AGI 响应"""
        try:
            client_socket.settimeout(timeout)
            response = b''
            while True:
                chunk = client_socket.recv(1)
                if not chunk:
                    break
                response += chunk
                if chunk == b'\n':
                    break
                if len(response) > 4096:
                    break
            
            response_str = response.decode('utf-8', errors='ignore').strip()
            self.logger.debug(f"AGI response: {response_str}")
            return response_str
        except Exception as e:
            self.logger.debug(f"Error reading response: {str(e)}")
            return ""

