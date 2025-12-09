# -*- coding: utf-8 -*-
"""
音频时长计算模块
计算音频文件的时长
"""

import os
import glob
import wave
from utils.logger import get_logger
from utils.config import Config


class AudioDurationCalculator:
    """音频时长计算器"""
    
    def __init__(self):
        self.logger = get_logger("AudioDurationCalculator")
    
    def get_node_processing_duration(self) -> float:
        """
        动态获取 node_processing 音频文件的时长
        
        Returns:
            float: 音频时长（秒），如果无法获取则返回 0
        """
        try:
            musiconhold_dir = Config.AUDIO_MUSICONHOLD_DIR
            
            # 查找 node_processing 文件
            patterns = [
                os.path.join(musiconhold_dir, "load_node_processing.wav")
            ]
            
            node_processing_file = None
            for pattern in patterns:
                matches = glob.glob(pattern)
                if matches:
                    node_processing_file = matches[0]
                    break
            
            if not node_processing_file or not os.path.exists(node_processing_file):
                self.logger.warning(f"未找到 node_processing 文件在目录: {musiconhold_dir}")
                return 0.0
            
            # 使用 wave 模块获取音频时长
            try:
                with wave.open(node_processing_file, 'rb') as wav_file:
                    frames = wav_file.getnframes()
                    sample_rate = wav_file.getframerate()
                    duration = frames / float(sample_rate)
                    self.logger.info(f"从文件获取 node_processing 时长: {duration:.2f} 秒 (文件: {node_processing_file})")
                    return duration
            except Exception as e:
                self.logger.warning(f"无法读取音频文件时长: {str(e)}")
                return 0.0
                
        except Exception as e:
            self.logger.warning(f"获取 node_processing 音频时长失败: {str(e)}")
            return 0.0
    
    def get_min_wait_time(self, default: float = 4.0) -> float:
        """
        获取最小等待时间（node_processing 时长 + 1 秒）
        
        Args:
            default: 默认值（如果无法获取音频时长）
            
        Returns:
            float: 最小等待时间（秒）
        """
        duration = self.get_node_processing_duration()
        
        if duration > 0:
            min_wait_time = duration + 1.0
            self.logger.info(f"node_processing 音频时长: {duration:.2f} 秒，最小等待时间: {min_wait_time:.2f} 秒")
            return min_wait_time
        else:
            self.logger.warning(f"无法获取 node_processing 音频时长，使用默认值: {default} 秒")
            return default

