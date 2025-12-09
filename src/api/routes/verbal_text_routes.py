"""
口语化文本管理路由
处理节点和共享音频的口语化文本管理（主要用于数字转中文等TTS优化）
"""

from flask import request, jsonify
from src.DAL.db.db_factory import db_factory
from src.domain.constants.shared_audio import SHARED_AUDIO_MAP
from src.utils.load_config import get_shared_audio_texts
from typing import Dict, Any
from . import admin_bp

# 辅助函数
_shared_audio_text_cache = None

def get_shared_audio_text_cache() -> Dict[str, str]:
    global _shared_audio_text_cache
    if _shared_audio_text_cache is None:
        _shared_audio_text_cache = get_shared_audio_texts()
    return _shared_audio_text_cache

def resolve_shared_audio_text(key: str) -> str:
    overrides = get_shared_audio_text_cache()
    if overrides.get(key):
        return overrides[key]
    definition = SHARED_AUDIO_MAP.get(key, {})
    return definition.get('default_text', '') or ''

def _get_node_default_text(node_id: int) -> str:
    node = db_factory.phone_node_repo.get_node(node_id)
    if not node:
        return ''
    return (node.standard_response or '').strip()

def _build_node_verbal_payload(node_id: int, record=None) -> Dict[str, Any]:
    if record:
        data = record.to_dict()
    else:
        fallback = _get_node_default_text(node_id)
        data = {
            'id': None,
            'source_type': 'node',
            'node_id': node_id,
            'shared_key': None,
            'source_text': fallback,
            'rule_text': None,
            'llm_text': None,
            'final_text': fallback,
            'conversion_strategy': None,
            'last_conversion_method': None,
            'created_at': None,
            'updated_at': None
        }
    return data

def _build_shared_verbal_payload(key: str, record=None) -> Dict[str, Any]:
    if record:
        return record.to_dict()
    fallback = resolve_shared_audio_text(key)
    return {
        'id': None,
        'source_type': 'shared',
        'node_id': None,
        'shared_key': key,
        'source_text': fallback,
        'rule_text': None,
        'llm_text': None,
        'final_text': fallback,
        'conversion_strategy': None,
        'last_conversion_method': None,
        'created_at': None,
        'updated_at': None
    }

@admin_bp.route('/nodes/<int:node_id>/verbal-text', methods=['GET', 'POST'])
def manage_node_verbal_text(node_id: int):
    """获取或更新节点的口语化文本"""
    try:
        repo = db_factory.verbal_text_repo
        node = db_factory.phone_node_repo.get_node(node_id)
        if not node:
            return jsonify({'success': False, 'error': '节点不存在'}), 404

        if request.method == 'GET':
            record = repo.get_by_node_id(node_id)
            data = _build_node_verbal_payload(node_id, record)
            return jsonify({'success': True, 'data': data})

        payload = request.json or {}
        final_text = (payload.get('final_text') or '').strip()
        if not final_text:
            return jsonify({'success': False, 'error': 'final_text 不能为空'}), 400

        source_text = (payload.get('source_text') or '').strip() or _get_node_default_text(node_id)
        rule_text = payload.get('rule_text')
        llm_text = payload.get('llm_text')
        strategy = payload.get('conversion_strategy')
        last_method = payload.get('last_method', 'manual')

        record = repo.upsert_node_text(
            node_id=node_id,
            source_text=source_text or final_text,
            rule_text=rule_text,
            llm_text=llm_text,
            final_text=final_text,
            conversion_strategy=strategy or 'manual',
            last_method=last_method
        )
        return jsonify({'success': True, 'data': record.to_dict()})
    except Exception as e:
        return jsonify({'success': False, 'error': f'保存节点文本失败: {str(e)}'}), 500

@admin_bp.route('/shared-audio/<key>/verbal-text', methods=['GET', 'POST'])
def manage_shared_verbal_text(key: str):
    """获取或更新共享音频的口语化文本"""
    try:
        definition = SHARED_AUDIO_MAP.get(key)
        if not definition:
            return jsonify({'success': False, 'error': '无效的共享音频键'}), 404

        repo = db_factory.verbal_text_repo

        if request.method == 'GET':
            record = repo.get_by_shared_key(key)
            data = _build_shared_verbal_payload(key, record)
            return jsonify({'success': True, 'data': data})

        payload = request.json or {}
        final_text = (payload.get('final_text') or '').strip()
        if not final_text:
            return jsonify({'success': False, 'error': 'final_text 不能为空'}), 400

        source_text = (payload.get('source_text') or '').strip() or resolve_shared_audio_text(key)
        rule_text = payload.get('rule_text')
        llm_text = payload.get('llm_text')
        strategy = payload.get('conversion_strategy')
        last_method = payload.get('last_method', 'manual')

        record = repo.upsert_shared_text(
            shared_key=key,
            source_text=source_text or final_text,
            rule_text=rule_text,
            llm_text=llm_text,
            final_text=final_text,
            conversion_strategy=strategy or 'manual',
            last_method=last_method
        )
        return jsonify({'success': True, 'data': record.to_dict()})
    except Exception as e:
        return jsonify({'success': False, 'error': f'保存共享音频文本失败: {str(e)}'}), 500

