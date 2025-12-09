import json
from typing import Dict, Any

def load_config(config_path: str="data/config.json"):
    with open(config_path, 'r') as f:
        return json.load(f)

def load_db_config(config_path: str="data/config.json"):
    config = load_config(config_path)
    return config["db_config"]

def load_phone_node_data(phone_node_data_path: str="data/phone_node.json"):
    with open(phone_node_data_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_llm_provider(config_path: str="data/config.json"):
    config = load_config(config_path)
    return config["llm_provider"]

def get_ali_llm_settings(config_file="data/config.json"):
    """获取阿里云LLM配置"""
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f).get('ali_llm_settings', {})
        return {
            "llm_provider": "ali",
            "api_url": config.get('api_url'),
            "api_key": config.get('api_key'),
            "app_id": config.get('app_id'),
            "model": config.get('model')
        }
    
def get_local_llm_settings(config_file="data/config.json"):
    """获取本地LLM配置"""
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f).get('local_llm_settings', {})
        return {
            "llm_provider": "local", 
            "api_url": config.get('api_url'),
            "api_key": config.get('api_key')
        }
    
def get_tts_config(config_file="data/config.json"):
    """获取TTS配置"""
    config = load_config(config_file)
    return config.get("tts_config", {})

def get_audio_config(config_file="data/config.json"):
    """获取音频输出配置"""
    config = load_config(config_file)
    return config.get("audio_config", {})

def get_verbal_converter_config(config_file="data/config.json"):
    """获取口语化文本转换器配置"""
    config = load_config(config_file)
    return config.get("verbal_converter", {})

def get_shared_audio_texts(config_file="data/config.json"):
    """获取共享音频默认文本（可在配置中覆盖）"""
    config = load_config(config_file)
    return config.get("shared_audio_texts", {})

def get_logging_config(config_file="data/config.json"):
    """获取日志记录配置"""
    config = load_config(config_file)
    logging_config = config.get("logging", {})
    return {
        "enabled": logging_config.get("enabled", True),
        "log_sessions": logging_config.get("log_sessions", True),
        "log_conversations": logging_config.get("log_conversations", True),
        "log_llm_prompts": logging_config.get("log_llm_prompts", True)
    }

def get_asr_config(config_file="data/config.json"):
    """获取ASR配置"""
    config = load_config(config_file)
    asr_config = config.get("asr_config", {})
    return {
        "include_original_asr_in_prompt": asr_config.get("include_original_asr_in_prompt", False)
    }

def get_llm_temperature_config(config_file="data/config.json"):
    """获取LLM温度参数配置"""
    config = load_config(config_file)
    temp_config = config.get("llm_temperature_config", {})
    return {
        "default_temperature": temp_config.get("default_temperature", 0.1)
    }

def load_template_config(template_file="data/template.json"):
    """加载prompt模板配置"""
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        # 如果文件不存在，返回空字典
        return {}
    except Exception as e:
        print(f"加载模板配置失败: {e}")
        return {}

def save_template_config(template_data: Dict[str, Any], template_file="data/template.json"):
    """保存prompt模板配置（合并更新，保留现有配置）"""
    try:
        # 先加载现有配置
        existing_data = load_template_config()
        
        # 合并新数据到现有配置中
        # 如果传入的数据包含某个模板类型，则更新该类型的所有字段
        for key, value in template_data.items():
            if isinstance(value, dict) and key in existing_data:
                # 合并字典，更新现有字段
                existing_data[key].update(value)
            else:
                # 如果是新键，直接添加
                existing_data[key] = value
        
        # 保存合并后的配置
        with open(template_file, 'w', encoding='utf-8') as f:
            json.dump(existing_data, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        print(f"保存模板配置失败: {e}")
        return False

def get_llm_settings(config_file="data/config.json"):
    """获取LLM配置，根据provider返回对应的配置"""
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
        provider = config.get('llm_provider', 'ali')
        
        if provider == 'ali':
            return get_ali_llm_settings(config_file)
        elif provider == 'local':
            return get_local_llm_settings(config_file)
        return {
            "llm_provider": provider,
            "api_url": None,
            "api_key": None
        }
    
if __name__ == "__main__":
    config = load_config("data/config.json")
    print(config)
    db_config = load_db_config("data/config.json")
    print(db_config)
    phone_node_data = load_phone_node_data("data/phone_node.json")
    print(phone_node_data)