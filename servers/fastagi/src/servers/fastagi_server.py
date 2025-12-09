# -*- coding: utf-8 -*-
"""
FastAGI Server - 异步AGI服务器实现
支持非阻塞处理、DTMF监听、MusicOnHold等功能
"""

import os
import sys
import socket
import threading
import time
from typing import Dict, Any

# 添加src目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.logger import get_logger
from handlers.asterisk_handler import AsteriskHandler
from agi import AGIProtocol, AGIVariableSetter, FeedbackHandler, AudioDurationCalculator


class FastAGIServer:
    """FastAGI服务器 - 处理Asterisk的AGI请求"""
    
    def __init__(self, host='127.0.0.1', port=4573):
        self.host = host
        self.port = port
        self.logger = get_logger("FastAGIServer")
        self.handler = AsteriskHandler()
        self.running = False
        self.server_socket = None
        
        # 初始化各个模块
        self.agi_protocol = AGIProtocol()
        self.variable_setter = AGIVariableSetter(self.agi_protocol)
        self.feedback_handler = FeedbackHandler(self.agi_protocol)
        self.duration_calculator = AudioDurationCalculator()
    
    def start(self):
        """启动FastAGI服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.running = True
            
            self.logger.info(f"FastAGI Server started on {self.host}:{self.port}")
            self.logger.info("Waiting for Asterisk connections...")
            
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    self.logger.info(f"New connection from {address}")
                    
                    # 为每个连接创建新线程
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except Exception as e:
                    if self.running:
                        self.logger.error(f"Error accepting connection: {str(e)}")
                        
        except Exception as e:
            self.logger.error(f"Failed to start FastAGI server: {str(e)}")
            raise
        finally:
            self.stop()
    
    def stop(self):
        """停止FastAGI服务器"""
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        self.logger.info("FastAGI Server stopped")
    
    def handle_client(self, client_socket: socket.socket, address: tuple):
        """处理客户端连接"""
        try:
            # 解析 AGI 环境变量
            agi_env = self.agi_protocol.parse_environment(client_socket)
            
            # 解析参数
            params, is_feedback = self.agi_protocol.parse_parameters(agi_env)
            
            # 如果是反馈端点，处理反馈请求
            if is_feedback:
                self.feedback_handler.handle_feedback_request(client_socket, params)
                return
            
            # 解析正常处理流程的参数
            input_audio = params[0] if len(params) > 0 else ''
            output_audio = params[1] if len(params) > 1 else ''
            conversation_id = params[2] if len(params) > 2 else ''
            
            self.logger.info(f"Parsed parameters: input={input_audio}, output={output_audio}, conv_id={conversation_id}")
            
            if not input_audio or not output_audio:
                self.logger.error("Missing required parameters")
                self.agi_protocol.send_response(client_socket, "200 result=-1")
                return
            
            # 发送 AGI 响应（必须先发送200响应）
            self.agi_protocol.send_response(client_socket, "200 result=0")
            
            # 获取最小等待时间
            min_wait_time = self.duration_calculator.get_min_wait_time(default=4.0)
            
            # 记录开始时间
            start_time = time.time()
            
            # 在后台线程中处理音频
            processing_thread = threading.Thread(
                target=self.process_audio_async,
                args=(client_socket, input_audio, output_audio, conversation_id, start_time, min_wait_time)
            )
            processing_thread.daemon = True
            processing_thread.start()
            
            # 等待处理完成（保持连接活跃）
            processing_thread.join(timeout=120)  # 最多等待120秒
            
            if processing_thread.is_alive():
                self.logger.warning("Processing timeout, closing connection")
                try:
                    self.agi_protocol.send_command(client_socket, "SET VARIABLE AGI_ACTION \"error\"")
                    self.agi_protocol.read_response(client_socket)
                except:
                    pass
            
        except Exception as e:
            self.logger.error(f"Error handling client {address}: {str(e)}")
        finally:
            try:
                client_socket.close()
            except:
                pass
    
    def process_audio_async(self, client_socket: socket.socket, 
                           input_audio: str, output_audio: str, 
                           conversation_id: str,
                           start_time: float, min_wait_time: float):
        """异步处理音频（在线程中运行）"""
        try:
            self.logger.info(f"Starting async audio processing: {input_audio}")
            
            # 处理音频
            success, result_dict, error_msg = self.handler.handle_audio_file(
                input_audio, output_audio, conversation_id
            )
            
            # 计算实际处理时间
            actual_processing_time = time.time() - start_time
            self.logger.info(f"Audio processing completed in {actual_processing_time:.2f} seconds")
            
            # 确保总等待时间至少等于最小等待时间
            if actual_processing_time < min_wait_time:
                remaining_time = min_wait_time - actual_processing_time
                self.logger.info(f"Processing completed before minimum wait time, waiting {remaining_time:.2f} seconds to ensure prompt plays")
                time.sleep(remaining_time)
            
            total_time = time.time() - start_time
            self.logger.info(f"Total wait time: {total_time:.2f} seconds (ensured >= {min_wait_time:.2f} seconds)")
            
            # 设置 AGI 变量
            if success:
                action = result_dict.get('action', 'tts')
                self.logger.info(f"Processing action: {action}")
                
                # 设置反馈相关变量
                self.variable_setter.set_feedback_variables(client_socket, result_dict)
                
                # 根据 action 设置相应的变量
                self.variable_setter.set_action_variables(client_socket, action, result_dict)
            else:
                # 错误处理
                self.variable_setter._set_error_variables(client_socket, result_dict)
            
            self.logger.info("Audio processing completed, AGI variables set")
            
        except Exception as e:
            self.logger.error(f"Error in async audio processing: {str(e)}")
            try:
                self.agi_protocol.send_command(client_socket, "EXEC StopMusicOnHold")
                self.agi_protocol.read_response(client_socket)
            except:
                pass
            try:
                self.agi_protocol.send_command(client_socket, "SET VARIABLE AGI_ACTION \"error\"")
                self.agi_protocol.read_response(client_socket)
                self.agi_protocol.send_command(client_socket, f"SET VARIABLE AGI_ERROR_MSG \"{str(e)}\"")
                self.agi_protocol.read_response(client_socket)
            except Exception as e2:
                self.logger.error(f"Failed to set error variables: {str(e2)}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='FastAGI Server for Phone Chatbot')
    parser.add_argument('--host', default='127.0.0.1', help='Server host (default: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=4573, help='Server port (default: 4573)')
    
    args = parser.parse_args()
    
    server = FastAGIServer(host=args.host, port=args.port)
    
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nShutting down FastAGI server...")
        server.stop()


if __name__ == "__main__":
    main()
