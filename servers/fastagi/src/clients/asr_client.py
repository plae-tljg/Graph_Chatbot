# -*- coding: utf-8 -*-
"""
ASR客户端模块 - 语音识别服务调用
"""

import os
import sys
import time
import requests
import wave
from typing import Dict, Any, Optional, Tuple

# 添加src目录到Python路径，确保在任意环境中能正确导入
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.config import Config
from utils.logger import get_logger

class ASRClient:
    """语音识别客户端"""
    
    def __init__(self):
        self.config = Config.get_asr_config()
        self.logger = get_logger("ASRClient")
        self.session = requests.Session()
        self.session.timeout = self.config["timeout"]
    
    def recognize_speech(self, audio_file_path: str, request_id: str) -> Tuple[bool, str]:
        """
        识别语音文件
        
        Args:
            audio_file_path: 音频文件路径
            request_id: 请求ID
            
        Returns:
            Tuple[bool, str]: (是否成功, 识别结果文本)
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"[RequestID: {request_id}] Starting ASR recognition for file: {audio_file_path}")
            
            # 验证音频文件
            if not self._validate_audio_file(audio_file_path):
                return False, "Invalid audio file"
            
            # 获取音频文件信息
            audio_info = self._get_audio_info(audio_file_path)
            self.logger.info(f"[RequestID: {request_id}] Audio info: {audio_info}")
            
            # 准备请求数据 - 简化版本，只需要文件
            files = {
                'file': (os.path.basename(audio_file_path), open(audio_file_path, 'rb'), 'audio/wav')
            }
            
            # 发送请求到ASR服务器
            self.logger.info(f"[RequestID: {request_id}] Sending request to ASR server: {self.config['url']}")
            
            response = self.session.post(
                self.config["url"],
                files=files,
                timeout=self.config["timeout"]
            )
            
            # 检查响应状态
            if response.status_code == 200:
                result = response.json()
                
                # 获取识别结果
                transcription = result.get("transcription", "")
                
                duration = time.time() - start_time
                self.logger.info(f"[RequestID: {request_id}] ASR recognition completed in {duration:.3f}s")
                self.logger.info(f"[RequestID: {request_id}] Recognized text: '{transcription}'")
                
                return True, transcription
            else:
                error_msg = f"HTTP error: {response.status_code}"
                self.logger.error(f"[RequestID: {request_id}] ASR server {error_msg}")
                self.logger.error(f"[RequestID: {request_id}] Error response: {response.text}")
                return False, error_msg
                
        except requests.exceptions.Timeout:
            self.logger.error(f"[RequestID: {request_id}] ASR request timeout")
            return False, "ASR request timeout"
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"[RequestID: {request_id}] ASR request failed: {str(e)}")
            return False, f"ASR request failed: {str(e)}"
            
        except Exception as e:
            self.logger.error(f"[RequestID: {request_id}] Unexpected error in ASR: {str(e)}")
            return False, f"Unexpected error: {str(e)}"
    
    def _validate_audio_file(self, audio_file_path: str) -> bool:
        """验证音频文件"""
        if not os.path.exists(audio_file_path):
            self.logger.error(f"Audio file not found: {audio_file_path}")
            return False
        
        # 支持更多音频格式
        supported_formats = ['.wav', '.mp3', '.m4a', '.flac', '.ogg']
        file_ext = os.path.splitext(audio_file_path)[1].lower()
        
        if file_ext not in supported_formats:
            self.logger.error(f"Unsupported audio format: {audio_file_path}")
            return False
        
        file_size = os.path.getsize(audio_file_path)
        if file_size == 0:
            self.logger.error(f"Audio file is empty: {audio_file_path}")
            return False
        
        return True
    
    def _get_audio_info(self, audio_file_path: str) -> Dict[str, Any]:
        """获取音频文件信息"""
        try:
            file_ext = os.path.splitext(audio_file_path)[1].lower()
            
            # 只对WAV文件获取详细信息
            if file_ext == '.wav':
                with wave.open(audio_file_path, 'rb') as wav_file:
                    frames = wav_file.getnframes()
                    sample_rate = wav_file.getframerate()
                    duration = frames / float(sample_rate)
                    channels = wav_file.getnchannels()
                    
                    return {
                        "format": "wav",
                        "sample_rate": sample_rate,
                        "channels": channels,
                        "duration": duration,
                        "frames": frames,
                        "file_size": os.path.getsize(audio_file_path)
                    }
            else:
                # 对于其他格式，只返回基本信息
                return {
                    "format": file_ext[1:],  # 去掉点号
                    "file_size": os.path.getsize(audio_file_path)
                }
        except Exception as e:
            self.logger.error(f"Error reading audio file info: {str(e)}")
            return {}
    
    def test_connection(self) -> bool:
        """测试ASR服务器连接"""
        try:
            response = self.session.get(
                self.config["url"].replace("/transcribe", "/health"),
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"ASR server connection test failed: {str(e)}")
            return False
    
    def test_simple_recognition(self, audio_file_path: str) -> bool:
        """
        简单的ASR识别测试
        
        Args:
            audio_file_path: 音频文件路径
            
        Returns:
            bool: 是否成功
        """
        print("=== ASR识别测试 ===")
        
        if not os.path.exists(audio_file_path):
            print(f"错误: 音频文件不存在: {audio_file_path}")
            return False
        
        # 准备请求数据
        files = {
            'file': (os.path.basename(audio_file_path), open(audio_file_path, 'rb'), 'audio/wav')
        }
        
        try:
            response = self.session.post(self.config["url"], files=files)
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                transcription = result.get("transcription", "")
                
                print(f"识别结果: {transcription}")
                print("✅ ASR识别成功！")
                return True
            else:
                print(f"错误: {response.text}")
                return False
                
        except Exception as e:
            print(f"请求失败: {e}")
            return False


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


if __name__ == "__main__":
    print("ASR客户端测试")
    print("=" * 50)
    
    # 创建ASR客户端
    asr_client = ASRClient()
    
    # 检查并创建测试音频文件
    test_audio_path = "data/test/audio.wav"
    if not os.path.exists(test_audio_path):
        print("测试音频文件不存在，正在创建...")
        if not create_test_audio():
            print("无法创建测试音频文件，退出测试")
            exit(1)
    
    try:
        # 测试1: 连接测试
        print("\n1. 测试ASR服务连接...")
        connection_ok = asr_client.test_connection()
        print(f"连接状态: {'✅ 成功' if connection_ok else '❌ 失败'}")
        
        # 测试2: 简单识别测试
        print("\n2. 测试ASR识别...")
        success = asr_client.test_simple_recognition(test_audio_path)
        print(f"识别测试: {'✅ 成功' if success else '❌ 失败'}")
        
        # 测试3: 带请求ID的识别测试
        print("\n3. 测试带请求ID的ASR识别...")
        success, result = asr_client.recognize_speech(test_audio_path, "test_request_123")
        print(f"带ID识别测试: {'✅ 成功' if success else '❌ 失败'}")
        if success:
            print(f"识别结果: {result}")
        else:
            print(f"错误信息: {result}")
        
        # 测试4: 音频文件验证
        print("\n4. 测试音频文件验证...")
        is_valid = asr_client._validate_audio_file(test_audio_path)
        print(f"文件验证: {'✅ 有效' if is_valid else '❌ 无效'}")
        
        # 测试5: 音频文件信息
        print("\n5. 测试音频文件信息...")
        audio_info = asr_client._get_audio_info(test_audio_path)
        print(f"音频信息: {audio_info}")
        
        print("\n" + "=" * 50)
        print("🎉 ASR客户端测试完成！")
        
    except Exception as e:
        print(f"❌ 测试过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc() 