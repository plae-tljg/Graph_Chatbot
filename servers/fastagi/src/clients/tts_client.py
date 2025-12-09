# -*- coding: utf-8 -*-
"""
TTS客户端模块 - 文本转语音服务调用
"""

import os
import sys
import time
import requests
import base64
import wave
import subprocess
from io import BytesIO
from typing import Dict, Any, Optional, Tuple

# 添加src目录到Python路径，确保在任意环境中能正确导入
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.config import Config
from utils.logger import get_logger

class TTSClient:
    """文本转语音客户端"""
    
    def __init__(self):
        self.config = Config.get_tts_config()
        self.logger = get_logger("TTSClient")
        self.session = requests.Session()
        self.session.timeout = self.config["timeout"]
        
        # 检查sox是否可用
        self._check_sox_availability()
    
    def _check_sox_availability(self):
        """检查sox工具是否可用"""
        try:
            result = subprocess.run(['sox', '--version'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                self.logger.info("Sox audio converter is available")
                self.sox_available = True
            else:
                self.logger.warning("Sox audio converter is not available")
                self.sox_available = False
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
            self.logger.warning("Sox audio converter is not available")
            self.sox_available = False
    
    def _convert_wav_to_gsm(self, wav_path: str, gsm_path: str) -> bool:
        """
        将WAV文件转换为GSM格式
        
        Args:
            wav_path: WAV文件路径
            gsm_path: 输出GSM文件路径
            
        Returns:
            bool: 转换是否成功
        """
        if not self.sox_available:
            self.logger.warning("Sox not available, skipping GSM conversion")
            return False
        
        try:
            # 使用sox将WAV转换为GSM格式
            # -r 8000: 采样率8000Hz
            # -c 1: 单声道
            cmd = ['sox', wav_path, '-r', '8000', '-c', '1', gsm_path]
            
            self.logger.info(f"Converting WAV to GSM: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                self.logger.info(f"Successfully converted {wav_path} to {gsm_path}")
                return True
            else:
                self.logger.error(f"GSM conversion failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error("GSM conversion timeout")
            return False
        except Exception as e:
            self.logger.error(f"GSM conversion error: {str(e)}")
            return False
    
    def synthesize_speech(self, text: str, output_path: str, request_id: str) -> Tuple[bool, str]:
        """
        将文本转换为语音
        
        Args:
            text: 要转换的文本
            output_path: 输出音频文件路径（可以是WAV或GSM格式）
            request_id: 请求ID
            
        Returns:
            Tuple[bool, str]: (是否成功, 错误信息或音频文件路径)
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"[RequestID: {request_id}] Starting TTS synthesis for text: '{text}'")
            self.logger.info(f"[RequestID: {request_id}] Text length: {len(text)} characters")
            self.logger.info(f"[RequestID: {request_id}] TTS timeout: {self.config['timeout']} seconds")
            
            # 验证文本
            if not text or not text.strip():
                return False, "Empty text input"
            
            # 准备请求数据 - 简化版本
            tts_request = {
                "text": text
            }
            
            # 发送请求到TTS服务器
            self.logger.info(f"[RequestID: {request_id}] Sending request to TTS server: {self.config['url']}")
            
            response = self.session.post(
                self.config["url"],
                json=tts_request,
                headers={"Content-Type": "application/json"},
                timeout=self.config["timeout"]
            )
            
            # 检查响应状态
            if response.status_code == 200:
                result = response.json()
                self.logger.info(f"[RequestID: {request_id}] TTS response status: {result.get('status')}")
                self.logger.info(f"[RequestID: {request_id}] TTS response message: {result.get('message')}")
                
                # 检查是否有音频数据
                if result.get('audio_data'):
                    try:
                        # 解码base64音频数据
                        audio_bytes = base64.b64decode(result['audio_data'])
                        self.logger.info(f"[RequestID: {request_id}] Audio data size: {len(audio_bytes)} bytes")
                        
                        # 确定输出文件格式
                        output_ext = os.path.splitext(output_path)[1].lower()
                        is_gsm_output = output_ext == '.gsm'
                        
                        # 生成临时WAV文件路径
                        if is_gsm_output:
                            temp_wav_path = output_path.replace('.gsm', '_temp.wav')
                        else:
                            temp_wav_path = output_path
                        
                        # 保存WAV音频文件
                        with open(temp_wav_path, 'wb') as f:
                            f.write(audio_bytes)
                        
                        # 验证生成的WAV音频文件
                        if not self._validate_audio_file(temp_wav_path):
                            return False, "Generated WAV audio file is invalid"
                        
                        # 如果需要GSM格式，进行转换
                        final_output_path = output_path
                        if is_gsm_output:
                            self.logger.info(f"[RequestID: {request_id}] Converting WAV to GSM format")
                            if self._convert_wav_to_gsm(temp_wav_path, output_path):
                                # 转换成功，删除临时WAV文件
                                try:
                                    os.remove(temp_wav_path)
                                    self.logger.info(f"[RequestID: {request_id}] Removed temporary WAV file")
                                except Exception as e:
                                    self.logger.warning(f"[RequestID: {request_id}] Failed to remove temp WAV file: {str(e)}")
                            else:
                                # 转换失败，返回WAV文件
                                self.logger.warning(f"[RequestID: {request_id}] GSM conversion failed, returning WAV file")
                                final_output_path = temp_wav_path
                        else:
                            # 直接使用WAV文件
                            final_output_path = temp_wav_path
                        
                        # 获取最终音频文件信息
                        duration = time.time() - start_time
                        audio_info = self._get_audio_info(final_output_path) if os.path.exists(final_output_path) else {}
                        
                        self.logger.info(f"[RequestID: {request_id}] TTS synthesis completed in {duration:.3f}s")
                        self.logger.info(f"[RequestID: {request_id}] Audio file saved: {final_output_path}")
                        if audio_info:
                            self.logger.info(f"[RequestID: {request_id}] Audio info: {audio_info}")
                        
                        return True, final_output_path
                            
                    except Exception as e:
                        self.logger.error(f"[RequestID: {request_id}] Error saving audio file: {str(e)}")
                        return False, f"Error saving audio file: {str(e)}"
                else:
                    error_msg = "No audio data in response"
                    self.logger.error(f"[RequestID: {request_id}] {error_msg}")
                    self.logger.error(f"[RequestID: {request_id}] Full response: {result}")
                    return False, error_msg
            else:
                self.logger.error(f"[RequestID: {request_id}] TTS server HTTP error: {response.status_code}")
                self.logger.error(f"[RequestID: {request_id}] Error response: {response.text}")
                return False, f"HTTP error: {response.status_code}"
                
        except requests.exceptions.Timeout:
            elapsed = time.time() - start_time
            self.logger.error(f"[RequestID: {request_id}] TTS request timeout after {elapsed:.3f}s")
            return False, f"TTS request timeout after {elapsed:.3f}s"
            
        except requests.exceptions.RequestException as e:
            elapsed = time.time() - start_time
            self.logger.error(f"[RequestID: {request_id}] TTS request failed after {elapsed:.3f}s: {str(e)}")
            return False, f"TTS request failed: {str(e)}"
            
        except Exception as e:
            elapsed = time.time() - start_time
            self.logger.error(f"[RequestID: {request_id}] Unexpected error in TTS after {elapsed:.3f}s: {str(e)}")
            return False, f"Unexpected error: {str(e)}"
    
    def _validate_audio_file(self, audio_file_path: str) -> bool:
        """验证音频文件"""
        if not os.path.exists(audio_file_path):
            self.logger.error(f"Audio file not found: {audio_file_path}")
            return False
        
        file_size = os.path.getsize(audio_file_path)
        if file_size == 0:
            self.logger.error(f"Audio file is empty: {audio_file_path}")
            return False
        
        # 尝试读取WAV文件头
        try:
            with wave.open(audio_file_path, 'rb') as wav_file:
                frames = wav_file.getnframes()
                if frames == 0:
                    self.logger.error(f"Audio file has no frames: {audio_file_path}")
                    return False
        except Exception as e:
            self.logger.error(f"Error validating audio file: {str(e)}")
            return False
        
        return True
    
    def _get_audio_info(self, audio_file_path: str) -> Dict[str, Any]:
        """获取音频文件信息"""
        try:
            with wave.open(audio_file_path, 'rb') as wav_file:
                frames = wav_file.getnframes()
                sample_rate = wav_file.getframerate()
                duration = frames / float(sample_rate)
                channels = wav_file.getnchannels()
                
                return {
                    "sample_rate": sample_rate,
                    "channels": channels,
                    "duration": duration,
                    "frames": frames,
                    "file_size": os.path.getsize(audio_file_path)
                }
        except Exception as e:
            self.logger.error(f"Error reading audio file info: {str(e)}")
            return {}
    
    def test_connection(self) -> bool:
        """测试TTS服务器连接"""
        try:
            response = self.session.get(
                self.config["url"].replace("/tts", "/health"),
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"TTS server connection test failed: {str(e)}")
            return False
    
    def test_simple_synthesis(self, text: str, output_path: str = "test_output.wav") -> bool:
        """
        简单的TTS合成测试
        
        Args:
            text: 要转换的文本
            output_path: 输出音频文件路径
            
        Returns:
            bool: 是否成功
        """
        print("=== TTS合成测试 ===")
        
        # 准备请求数据
        tts_request = {
            "text": text
        }
        
        try:
            response = self.session.post(self.config["url"], json=tts_request)
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"状态: {result.get('status')}")
                print(f"消息: {result.get('message')}")
                
                # 保存音频文件
                if result.get('audio_data'):
                    audio_bytes = base64.b64decode(result['audio_data'])
                    
                    with open(output_path, 'wb') as f:
                        f.write(audio_bytes)
                    
                    print(f"音频已保存到: {output_path}")
                    
                    # 获取音频信息
                    audio_info = self._get_audio_info(output_path)
                    if audio_info:
                        print(f"音频长度: {audio_info['duration']:.2f}秒")
                        print(f"采样率: {audio_info['sample_rate']}Hz")
                        print(f"声道数: {audio_info['channels']}")
                    
                    return True
                else:
                    print("错误: 响应中没有音频数据")
                    return False
            else:
                print(f"错误: {response.text}")
                return False
                
        except Exception as e:
            print(f"请求失败: {e}")
            return False


if __name__ == "__main__":
    print("TTS客户端测试")
    print("=" * 50)
    
    # 创建TTS客户端
    tts_client = TTSClient()
    
    try:
        # 测试1: 连接测试
        print("\n1. 测试TTS服务连接...")
        connection_ok = tts_client.test_connection()
        print(f"连接状态: {'✅ 成功' if connection_ok else '❌ 失败'}")
        
        # 测试2: 简单TTS合成测试
        print("\n2. 测试简单TTS合成...")
        test_text = "你好，这是一个TTS测试。欢迎使用图导航系统！"
        test_output = "/tmp/test_tts_output.wav"
        
        print(f"测试文本: {test_text}")
        print(f"输出文件: {test_output}")
        
        success = tts_client.test_simple_synthesis(test_text, test_output)
        print(f"简单TTS测试: {'✅ 成功' if success else '❌ 失败'}")
        
        # 测试3: 带请求ID的TTS合成测试
        print("\n3. 测试带请求ID的TTS合成...")
        test_text2 = "这是第二个TTS测试，包含请求ID。"
        test_output2 = "/tmp/test_tts_with_id.wav"
        request_id = "test_tts_request_123"
        
        print(f"测试文本: {test_text2}")
        print(f"输出文件: {test_output2}")
        print(f"请求ID: {request_id}")
        
        success, result = tts_client.synthesize_speech(test_text2, test_output2, request_id)
        print(f"带ID TTS测试: {'✅ 成功' if success else '❌ 失败'}")
        if success:
            print(f"音频文件已保存到: {result}")
        else:
            print(f"错误信息: {result}")
        
        # 测试4: 音频文件验证
        print("\n4. 测试音频文件验证...")
        if os.path.exists(test_output):
            is_valid = tts_client._validate_audio_file(test_output)
            print(f"TTS音频文件验证: {'✅ 有效' if is_valid else '❌ 无效'}")
        else:
            print("TTS音频文件不存在，跳过验证测试")
        
        # 测试5: 音频文件信息
        print("\n5. 测试音频文件信息...")
        if os.path.exists(test_output):
            audio_info = tts_client._get_audio_info(test_output)
            print(f"音频信息: {audio_info}")
        else:
            print("TTS音频文件不存在，跳过信息测试")
        
        print("\n" + "=" * 50)
        print("🎉 TTS客户端测试完成！")
        
    except Exception as e:
        print(f"❌ 测试过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc() 

