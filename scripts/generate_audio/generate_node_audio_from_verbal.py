#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量根据口语化文本为节点生成TTS音频，并直接将其更新为当前版本
"""

import sys
from pathlib import Path
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.DAL.db.db_factory import db_factory  # noqa: E402
from src.DAL.db.db_clients.verbal_text import VerbalTextRepository  # noqa: E402
from src.utils.load_config import get_tts_config, get_audio_config  # noqa: E402
from src.utils.audio_manager import AudioManager  # noqa: E402


def get_audio_manager() -> AudioManager:
    audio_config = get_audio_config()
    return AudioManager(PROJECT_ROOT, audio_config)


def call_tts_api(text: str, tts_config: dict) -> bytes:
    tts_url = tts_config.get('api_url')
    if not tts_url:
        raise RuntimeError('TTS API URL not set')

    payload = {
        'text': text,
        'text_lang': tts_config.get('text_lang', 'zh'),
        'ref_audio_path': tts_config.get('ref_audio_path', 'data/行动出发_魔王.wav'),
        'prompt_lang': tts_config.get('prompt_lang', 'zh'),
        'prompt_text': tts_config.get('prompt_text', '罗德岛的战士们，愿你们凯旋。'),
        'batch_size': tts_config.get('batch_size', 1),
        'media_type': tts_config.get('media_type', 'wav')
    }

    response = requests.post(tts_url, json=payload, timeout=tts_config.get('timeout', 30))
    response.raise_for_status()
    return response.content


def main():
    tts_config = get_tts_config()
    audio_manager = get_audio_manager()
    phone_repo = db_factory.phone_node_repo
    verbal_repo = VerbalTextRepository()

    nodes = phone_repo.get_all_nodes()
    generated = 0

    for node in nodes:
        record = verbal_repo.get_by_node_id(node.node_id)
        if not record or not record.final_text:
            continue

        text = record.final_text.strip()
        if not text:
            continue

        try:
            audio_data = call_tts_api(text, tts_config)
            backup_path, version = audio_manager.save_generated_audio(node.node_id, audio_data)
            audio_manager.confirm_audio_version(node.node_id, version)
            generated += 1
            print(f"[✓] Node {node.node_id} - 已生成并设为现行版本 ({backup_path.name})")
        except Exception as exc:
            print(f"[✗] Node {node.node_id} - 生成失败: {exc}")

    print(f"\n完成：共处理 {len(nodes)} 个节点，成功生成 {generated} 条音频。")


if __name__ == "__main__":
    main()

