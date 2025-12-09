# -*- coding: utf-8 -*-
"""
配置文件 - FastAGI服务器配置
用于与Asterisk集成，调用图导航系统API
"""

import os
import json
from typing import Dict, Any
from pathlib import Path

def _load_config_file():
    """从JSON文件加载配置"""
    current_file = Path(__file__)
    project_root = current_file.parent.parent.parent
    config_file = project_root / "data" / "config.json"
    
    if not config_file.exists():
        return {}
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"警告: 无法加载配置文件 {config_file}: {e}")
        return {}

def _get_config_value(config: dict, section: str, key: str, default: Any = None) -> Any:
    """获取配置值，优先使用环境变量，其次使用JSON配置"""
    # 环境变量优先级最高
    env_key = f"{section.upper()}_{key.upper()}"
    env_value = os.getenv(env_key)
    if env_value is not None:
        # 尝试转换为整数
        if isinstance(default, int):
            try:
                return int(env_value)
            except ValueError:
                return default
        return env_value
    
    # 从JSON配置读取
    if section in config and key in config[section]:
        return config[section][key]
    
    return default

def _build_url(host: str, port: int, path: str) -> str:
    """构建服务URL"""
    if path and not path.startswith("/"):
        path = "/" + path
    return f"http://{host}:{port}{path}"

# 加载配置
_config = _load_config_file()

class Config:
    """系统配置类"""
    
    # 基础配置
    DEBUG = _get_config_value(_config, "base", "debug", True)
    LOG_LEVEL = _get_config_value(_config, "base", "log_level", "INFO")
    LOG_FILE = _get_config_value(_config, "base", "log_file", "fastagi_server.log")
    
    # Asterisk配置
    ASTERISK_HOST = _get_config_value(_config, "asterisk", "host", "localhost")
    ASTERISK_PORT = _get_config_value(_config, "asterisk", "port", 5038)
    ASTERISK_USERNAME = _get_config_value(_config, "asterisk", "username", "admin")
    ASTERISK_PASSWORD = _get_config_value(_config, "asterisk", "password", "password")
    
    # ASR服务配置
    ASR_HOST = _get_config_value(_config, "asr", "host", "localhost")
    ASR_PORT = _get_config_value(_config, "asr", "port", 9999)
    ASR_PATH = _get_config_value(_config, "asr", "path", "/transcribe")
    ASR_TIMEOUT = _get_config_value(_config, "asr", "timeout", 30)
    ASR_LANGUAGE = _get_config_value(_config, "asr", "language", "zh-CN")
    
    # LLM服务配置
    LLM_HOST = _get_config_value(_config, "llm", "host", "localhost")
    LLM_PORT = _get_config_value(_config, "llm", "port", 8003)
    LLM_PATH = _get_config_value(_config, "llm", "path", "")
    LLM_TIMEOUT = _get_config_value(_config, "llm", "timeout", 60)
    LLM_MODEL = _get_config_value(_config, "llm", "model", "gpt-3.5-turbo")
    LLM_MAX_TOKENS = _get_config_value(_config, "llm", "max_tokens", 1000)
    
    # TTS服务配置
    TTS_HOST = _get_config_value(_config, "tts", "host", "localhost")
    TTS_PORT = _get_config_value(_config, "tts", "port", 9880)
    TTS_PATH = _get_config_value(_config, "tts", "path", "/tts")
    TTS_TIMEOUT = _get_config_value(_config, "tts", "timeout", 120)
    TTS_VOICE = _get_config_value(_config, "tts", "voice", "zh-CN-XiaoxiaoNeural")
    TTS_FORMAT = _get_config_value(_config, "tts", "format", "wav")
    
    # 音频配置
    AUDIO_SAMPLE_RATE = _get_config_value(_config, "audio", "sample_rate", 16000)
    AUDIO_CHANNELS = _get_config_value(_config, "audio", "channels", 1)
    AUDIO_FORMAT = _get_config_value(_config, "audio", "format", "wav")
    AUDIO_SOUNDS_DIR = _get_config_value(_config, "audio", "sounds_dir", "/path/to/your/project/data/sounds")
    AUDIO_MUSICONHOLD_DIR = _get_config_value(_config, "audio", "musiconhold_dir", "/path/to/your/project/data/sounds/musiconhold")
    
    # 临时文件配置
    _default_temp_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "tmp")
    TEMP_DIR = _get_config_value(_config, "temp", "dir", _default_temp_dir)
    MAX_TEMP_FILES = _get_config_value(_config, "temp", "max_files", 100)
    
    # 确保临时目录存在
    if not os.path.exists(TEMP_DIR):
        try:
            os.makedirs(TEMP_DIR, mode=0o755, exist_ok=True)
        except Exception:
            pass  # 如果创建失败，会在使用时处理
    
    # 服务URL（优先使用环境变量，否则从配置构建）
    ASR_SERVER_URL = os.getenv("ASR_SERVER_URL") or _build_url(
        _get_config_value(_config, "asr", "host", "localhost"),
        _get_config_value(_config, "asr", "port", 9999),
        _get_config_value(_config, "asr", "path", "/transcribe")
    )
    LLM_SERVER_URL = os.getenv("LLM_SERVER_URL") or _build_url(
        _get_config_value(_config, "llm", "host", "localhost"),
        _get_config_value(_config, "llm", "port", 8003),
        _get_config_value(_config, "llm", "path", "")
    )
    TTS_SERVER_URL = os.getenv("TTS_SERVER_URL") or _build_url(
        _get_config_value(_config, "tts", "host", "localhost"),
        _get_config_value(_config, "tts", "port", 9880),
        _get_config_value(_config, "tts", "path", "/tts")
    )
    
    @classmethod
    def get_asr_config(cls) -> Dict[str, Any]:
        """获取ASR配置"""
        return {
            "url": cls.ASR_SERVER_URL,
            "timeout": cls.ASR_TIMEOUT,
            "language": cls.ASR_LANGUAGE,
            "sample_rate": cls.AUDIO_SAMPLE_RATE,
            "channels": cls.AUDIO_CHANNELS,
            "format": cls.AUDIO_FORMAT
        }
    
    @classmethod
    def get_llm_config(cls) -> Dict[str, Any]:
        """获取LLM配置"""
        return {
            "url": cls.LLM_SERVER_URL,
            "timeout": cls.LLM_TIMEOUT,
            "model": cls.LLM_MODEL,
            "max_tokens": cls.LLM_MAX_TOKENS
        }
    
    @classmethod
    def get_tts_config(cls) -> Dict[str, Any]:
        """获取TTS配置"""
        return {
            "url": cls.TTS_SERVER_URL,
            "timeout": cls.TTS_TIMEOUT,
            "voice": cls.TTS_VOICE,
            "format": cls.TTS_FORMAT,
            "sample_rate": cls.AUDIO_SAMPLE_RATE,
            "channels": cls.AUDIO_CHANNELS
        }

