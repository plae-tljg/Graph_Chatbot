#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成节点名称音频脚本

该脚本会为所有节点生成节点名称的音频文件，存储在 data/sounds/node_names 目录中。
节点名称音频用于重定向时播放，格式为：node_name_{node_id}.wav
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import requests
from src.DAL.db.db_factory import db_factory
from src.utils.load_config import get_tts_config, load_config
from src.utils.audio_manager import AudioManager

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
    """主函数：为所有节点生成名称音频"""
    config = load_config()
    tts_config = get_tts_config()
    node_name_config = config.get("node_name_audio_config", {})
    
    # 获取节点名称音频目录
    node_name_dir = PROJECT_ROOT / node_name_config.get("directory", "data/sounds/node_names")
    node_name_dir.mkdir(parents=True, exist_ok=True)
    
    # 获取文件名模式
    filename_pattern = node_name_config.get("filename_pattern", "node_name_{node_id}.wav")
    
    phone_repo = db_factory.phone_node_repo
    nodes = phone_repo.get_all_nodes()
    
    generated = 0
    skipped = 0
    failed = 0
    
    print(f"开始为 {len(nodes)} 个节点生成名称音频...")
    print(f"输出目录: {node_name_dir}")
    print("-" * 80)
    
    for node in nodes:
        node_id = node.node_id
        node_name = node.name
        
        if not node_name or not node_name.strip():
            print(f"[跳过] Node {node_id} - 节点名称为空")
            skipped += 1
            continue
        
        # 生成文件名
        filename = filename_pattern.format(node_id=node_id)
        output_path = node_name_dir / filename
        
        # 检查文件是否已存在
        if output_path.exists():
            print(f"[已存在] Node {node_id} ({node_name}) - {filename}")
            continue
        
        try:
            # 调用TTS生成音频
            print(f"[生成中] Node {node_id} ({node_name})...", end=" ", flush=True)
            audio_data = call_tts_api(node_name, tts_config)
            
            # 转换为 Asterisk 兼容格式
            audio_manager = get_audio_manager()
            converted_audio = audio_manager.convert_to_asterisk(audio_data)
            
            # 保存音频文件
            with open(output_path, 'wb') as f:
                f.write(converted_audio)
            
            if output_path.exists() and output_path.stat().st_size > 0:
                print(f"✓ 成功 ({output_path.stat().st_size} 字节)")
                generated += 1
            else:
                print(f"✗ 失败：文件保存失败")
                failed += 1
                
        except Exception as e:
            print(f"✗ 失败：{str(e)}")
            failed += 1
    
    print("-" * 80)
    print(f"完成：共處理 {len(nodes)} 個節點")
    print(f"  - 成功生成: {generated} 個")
    print(f"  - 已存在: {skipped} 個")
    print(f"  - 失敗: {failed} 個")

if __name__ == "__main__":
    main()

