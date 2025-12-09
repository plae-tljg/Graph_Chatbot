#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成共享音频 node_thanks1 和 node_thanks2 的音频文件

该脚本会为 node_thanks1 和 node_thanks2 生成音频文件，存储在 data/sounds 目录中。
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import requests
from src.utils.load_config import get_tts_config, load_config
from src.utils.audio_manager import AudioManager
from src.domain.constants.shared_audio import SHARED_AUDIO_MAP

def get_audio_manager() -> AudioManager:
    """获取音频管理器实例"""
    config = load_config()
    audio_config = config.get("audio_config", {})
    return AudioManager(PROJECT_ROOT, audio_config)

def call_tts_api(text: str, tts_config: dict) -> bytes:
    """调用TTS API生成音频"""
    tts_url = tts_config.get('api_url')
    if not tts_url:
        raise ValueError("TTS API URL未配置")
    
    tts_data = {
        'text': text,
        'text_lang': tts_config.get('text_lang', 'zh'),
        'ref_audio_path': tts_config.get('ref_audio_path', 'data/行动出发_魔王.wav'),
        'prompt_lang': tts_config.get('prompt_lang', 'zh'),
        'prompt_text': tts_config.get('prompt_text', '罗德岛的战士们，愿你们凯旋。'),
        'batch_size': tts_config.get('batch_size', 1),
        'media_type': tts_config.get('media_type', 'wav')
    }
    
    timeout = tts_config.get('timeout', 30)
    response = requests.post(tts_url, json=tts_data, timeout=timeout)
    response.raise_for_status()
    
    return response.content

def main():
    """主函数：为 node_thanks1 和 node_thanks2 生成音频"""
    config = load_config()
    tts_config = get_tts_config()
    audio_manager = get_audio_manager()
    
    # 要生成的共享音频键
    audio_keys = ['node_thanks1', 'node_thanks2']
    
    generated = 0
    failed = []
    
    print(f"开始为共享音频生成音频文件...")
    print(f"输出目录: {audio_manager.output_dir}")
    print("-" * 80)
    
    for key in audio_keys:
        # 获取音频定义
        definition = SHARED_AUDIO_MAP.get(key)
        if not definition:
            print(f"[跳过] {key} - 未找到定义")
            continue
        
        filename = definition['filename']
        default_text = definition.get('default_text', '')
        custom_path = definition.get('custom_path')
        
        # 确定输出路径
        if custom_path:
            output_path = audio_manager.output_dir / custom_path / filename
        else:
            output_path = audio_manager.output_dir / filename
        
        # 检查文件是否已存在
        if output_path.exists():
            print(f"[已存在] {key} ({filename})")
            continue
        
        # 获取文本（优先从数据库获取，否则使用默认值）
        text = default_text
        try:
            from src.DAL.db.db_factory import db_factory
            repo = db_factory.verbal_text_repo
            record = repo.get_by_shared_key(key)
            if record and record.final_text:
                text = record.final_text.strip()
        except Exception as e:
            print(f"[警告] 无法从数据库获取 {key} 的文本，使用默认值: {e}")
        
        if not text or not text.strip():
            print(f"[跳过] {key} - 文本为空")
            failed.append({'key': key, 'error': '文本为空'})
            continue
        
        try:
            # 调用TTS生成音频
            print(f"[生成中] {key} ({filename}) - 文本: {text}...", end=" ", flush=True)
            audio_data = call_tts_api(text, tts_config)
            
            # 转换为 Asterisk 兼容格式
            converted_audio = audio_manager.convert_to_asterisk(audio_data)
            
            # 保存音频文件（使用共享音频保存方法）
            target_path, version, version_path = audio_manager.save_shared_audio(
                key=key,
                filename=filename,
                audio_data=converted_audio,
                custom_path=custom_path
            )
            
            if target_path.exists() and target_path.stat().st_size > 0:
                print(f"✓ 成功 ({target_path.stat().st_size} 字节)")
                generated += 1
            else:
                print(f"✗ 失败：文件保存失败")
                failed.append({'key': key, 'error': '文件保存失败'})
                
        except Exception as e:
            print(f"✗ 失败：{str(e)}")
            failed.append({'key': key, 'error': str(e)})
    
    print("-" * 80)
    print(f"完成：共處理 {len(audio_keys)} 個共享音訊")
    print(f"  - 成功生成: {generated} 個")
    print(f"  - 失敗: {len(failed)} 個")
    
    if failed:
        print("\n失敗詳情:")
        for item in failed:
            print(f"  - {item['key']}: {item['error']}")

if __name__ == "__main__":
    main()

