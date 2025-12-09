# -*- coding: utf-8 -*-
"""
自定义日志模块 - FastAGI服务器日志
"""

import logging
import os
import sys
from datetime import datetime
from typing import Optional

# 添加src目录到Python路径，确保在任意环境中能正确导入
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from utils.config import Config

class CustomFormatter(logging.Formatter):
    """自定义日志格式化器"""
    
    # 颜色代码
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
        'RESET': '\033[0m'      # 重置
    }
    
    def format(self, record):
        # 添加时间戳
        record.timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
        
        # 添加颜色
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']
        
        # 格式化日志消息
        if hasattr(record, 'module_name'):
            log_msg = f"{color}[{record.timestamp}] [{record.levelname}] [{record.module_name}] {record.getMessage()}{reset}"
        else:
            log_msg = f"{color}[{record.timestamp}] [{record.levelname}] {record.getMessage()}{reset}"
        
        return log_msg

class PhoneChatbotLogger:
    """FastAGI服务器日志管理器"""
    
    _instance = None
    _loggers = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PhoneChatbotLogger, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self._setup_logging()
    
    def _setup_logging(self):
        """设置日志系统"""
        handlers = [logging.StreamHandler(sys.stdout)]
        
        # 尝试创建日志目录和文件处理器
        try:
            log_dir = os.path.dirname(Config.LOG_FILE)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)
            
            # 尝试创建文件处理器
            file_handler = logging.FileHandler(Config.LOG_FILE, encoding='utf-8')
            handlers.append(file_handler)
        except (PermissionError, OSError) as e:
            # 如果无法创建日志文件，只使用控制台输出
            # 这在Asterisk环境中很常见，因为权限限制
            pass
        
        # 设置根日志级别
        logging.basicConfig(
            level=getattr(logging, Config.LOG_LEVEL.upper()),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=handlers
        )
    
    def get_logger(self, module_name: str) -> logging.Logger:
        """获取指定模块的日志器"""
        if module_name not in self._loggers:
            logger = logging.getLogger(module_name)
            
            # 设置日志级别
            logger.setLevel(getattr(logging, Config.LOG_LEVEL.upper()))
            
            # 创建自定义格式化器
            formatter = CustomFormatter()
            
            # 尝试添加文件处理器
            try:
                file_handler = logging.FileHandler(Config.LOG_FILE, encoding='utf-8')
                file_handler.setFormatter(logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                ))
                logger.addHandler(file_handler)
            except (PermissionError, OSError):
                # 如果无法创建日志文件，只使用控制台输出
                pass
            
            # 添加控制台处理器
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
            
            # 防止日志重复
            logger.propagate = False
            
            self._loggers[module_name] = logger
        
        return self._loggers[module_name]
    
    def log_request(self, module_name: str, request_id: str, message: str, level: str = "INFO"):
        """记录请求日志"""
        logger = self.get_logger(module_name)
        log_message = f"[RequestID: {request_id}] {message}"
        getattr(logger, level.lower())(log_message)
    
    def log_error(self, module_name: str, request_id: str, error: Exception, context: str = ""):
        """记录错误日志"""
        logger = self.get_logger(module_name)
        error_message = f"[RequestID: {request_id}] Error in {context}: {str(error)}"
        logger.error(error_message, exc_info=True)
    
    def log_performance(self, module_name: str, request_id: str, operation: str, duration: float):
        """记录性能日志"""
        logger = self.get_logger(module_name)
        perf_message = f"[RequestID: {request_id}] {operation} completed in {duration:.3f}s"
        logger.info(perf_message)
    
    def log_audio_info(self, module_name: str, request_id: str, audio_path: str, 
                      sample_rate: int, duration: float, file_size: int):
        """记录音频信息"""
        logger = self.get_logger(module_name)
        audio_info = (f"[RequestID: {request_id}] Audio file: {audio_path}, "
                     f"Sample Rate: {sample_rate}Hz, Duration: {duration:.2f}s, "
                     f"Size: {file_size} bytes")
        logger.info(audio_info)

# 全局日志管理器实例
logger_manager = PhoneChatbotLogger()

def get_logger(module_name: str) -> logging.Logger:
    """获取日志器的便捷函数"""
    return logger_manager.get_logger(module_name) 
