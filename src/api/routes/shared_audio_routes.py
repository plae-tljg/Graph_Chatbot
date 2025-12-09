"""
共享音频管理路由
处理共享音频的上传、生成、版本管理等
"""

from flask import request, jsonify, send_file
from src.DAL.db.db_factory import db_factory
from src.utils.load_config import get_tts_config, get_audio_config, get_shared_audio_texts
from src.utils.audio_manager import AudioManager
from src.domain.constants.shared_audio import SHARED_AUDIO_FILES, SHARED_AUDIO_MAP
from typing import Dict, Any
from pathlib import Path
import requests
from . import admin_bp

# 辅助函数（从 admin_routes.py 迁移）
_audio_manager = None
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

def _get_shared_audio_definition(key: str) -> Dict[str, Any]:
    return SHARED_AUDIO_MAP.get(key)

def get_audio_manager():
    """获取音频管理器实例（单例模式）"""
    global _audio_manager
    if _audio_manager is None:
        current_file = Path(__file__).resolve()
        project_root = current_file.parent.parent.parent.parent
        
        if not (project_root / 'data').exists():
            import os
            cwd = Path(os.getcwd()).resolve()
            if (cwd / 'data').exists():
                project_root = cwd
            else:
                raise RuntimeError(f"无法确定项目根目录。当前计算路径: {project_root}, 工作目录: {cwd}")

        audio_config = get_audio_config()
        _audio_manager = AudioManager(project_root, audio_config)
    return _audio_manager

def get_voice_config(voice_id=None):
    """根据voice_id获取音色配置"""
    tts_config = get_tts_config()
    voices = tts_config.get('voices', [])
    default_voice_id = tts_config.get('default_voice_id', 'default')
    
    if not voice_id:
        voice_id = default_voice_id
    
    for voice in voices:
        if voice.get('id') == voice_id:
            return {
                'ref_audio_path': voice.get('ref_audio_path', tts_config.get('ref_audio_path', 'data/行动出发_魔王.wav')),
                'prompt_text': voice.get('prompt_text', tts_config.get('prompt_text', '罗德岛的战士们，愿你们凯旋。')),
                'prompt_lang': voice.get('prompt_lang', tts_config.get('prompt_lang', 'zh'))
            }
    
    return {
        'ref_audio_path': tts_config.get('ref_audio_path', 'data/行动出发_魔王.wav'),
        'prompt_text': tts_config.get('prompt_text', '罗德岛的战士们，愿你们凯旋。'),
        'prompt_lang': tts_config.get('prompt_lang', 'zh')
    }

# 路由
@admin_bp.route('/shared-audio/files', methods=['GET'])
def get_shared_audio_files():
    """获取共享音频列表"""
    try:
        audio_manager = get_audio_manager()
        items = []
        for item in SHARED_AUDIO_FILES:
            custom_path = item.get('custom_path')
            if custom_path:
                file_path = audio_manager.output_dir / custom_path / item['filename']
            else:
                file_path = audio_manager.output_dir / item['filename']
            exists = file_path.exists()
            info = {
                'key': item['key'],
                'label': item['label'],
                'description': item['description'],
                'filename': item['filename'],
                'exists': exists,
                'size': file_path.stat().st_size if exists else 0,
                'updated_time': file_path.stat().st_mtime if exists else None,
                'play_url': f"/api/admin/shared-audio/play/{item['key']}"
            }
            items.append(info)
        return jsonify({'success': True, 'audios': items})
    except Exception as e:
        return jsonify({'success': False, 'error': f'获取共享音频失败: {str(e)}'}), 500

@admin_bp.route('/shared-audio/<key>/versions', methods=['GET'])
def get_shared_audio_versions(key: str):
    """获取共享音频的版本列表"""
    try:
        definition = _get_shared_audio_definition(key)
        if not definition:
            return jsonify({'success': False, 'error': '无效的音频标识'}), 400

        audio_manager = get_audio_manager()
        custom_path = definition.get('custom_path')
        custom_backup_dir = definition.get('custom_backup_dir')
        versions = audio_manager.get_shared_audio_versions(
            key, definition['filename'], 
            custom_path=custom_path, 
            custom_backup_dir=custom_backup_dir
        )

        return jsonify({'success': True, 'versions': versions})
    except Exception as e:
        return jsonify({'success': False, 'error': f'获取版本列表失败: {str(e)}'}), 500

@admin_bp.route('/shared-audio/upload', methods=['POST'])
def upload_shared_audio():
    """上传或替换共享音频"""
    try:
        key = request.form.get('key')
        if not key:
            return jsonify({'success': False, 'error': '缺少音频标识 key'}), 400
        
        definition = _get_shared_audio_definition(key)
        if not definition:
            return jsonify({'success': False, 'error': '无效的音频标识'}), 400
        
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '缺少音频文件'}), 400
        
        file = request.files['file']
        audio_data = file.read()
        if not audio_data:
            return jsonify({'success': False, 'error': '音频文件为空'}), 400
        
        audio_manager = get_audio_manager()
        custom_path = definition.get('custom_path')
        custom_backup_dir = definition.get('custom_backup_dir')
        saved_path, version, version_path = audio_manager.save_shared_audio(
            key, definition['filename'], audio_data,
            custom_path=custom_path,
            custom_backup_dir=custom_backup_dir
        )

        return jsonify({
            'success': True,
            'message': '音频上传成功',
            'filename': definition['filename'],
            'path': str(saved_path),
            'version': version,
            'version_path': str(version_path)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': f'上传音频失败: {str(e)}'}), 500

@admin_bp.route('/shared-audio/<key>/generate', methods=['POST'])
def generate_shared_audio(key: str):
    """通过TTS生成共享音频并保存"""
    try:
        definition = _get_shared_audio_definition(key)
        if not definition:
            return jsonify({'success': False, 'error': '无效的音频标识'}), 400

        data = request.json or {}
        text = (data.get('text') or '').strip()
        if not text:
            record = db_factory.verbal_text_repo.get_by_shared_key(key)
            if record and record.final_text:
                text = record.final_text.strip()
            else:
                text = resolve_shared_audio_text(key)

        if not text or not text.strip():
            return jsonify({'success': False, 'error': '文本内容为空，无法生成音频'}), 400

        tts_config = get_tts_config()
        if not tts_config:
            return jsonify({'success': False, 'error': 'TTS配置未找到，请检查config.json'}), 500

        tts_url = tts_config.get('api_url')
        if not tts_url:
            return jsonify({'success': False, 'error': 'TTS API URL未配置'}), 500

        voice_id = data.get('voice_id')
        voice_config = get_voice_config(voice_id)

        tts_data = {
            'text': text,
            'text_lang': tts_config.get('text_lang', 'zh'),
            'ref_audio_path': voice_config['ref_audio_path'],
            'prompt_lang': voice_config['prompt_lang'],
            'prompt_text': voice_config['prompt_text'],
            'batch_size': tts_config.get('batch_size', 1),
            'media_type': tts_config.get('media_type', 'wav')
        }

        timeout = tts_config.get('timeout', 30)
        try:
            response = requests.post(tts_url, json=tts_data, timeout=timeout)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            return jsonify({'success': False, 'error': f'TTS API调用失败: {str(e)}'}), 500

        audio_manager = get_audio_manager()
        custom_path = definition.get('custom_path')
        custom_backup_dir = definition.get('custom_backup_dir')
        
        auto_replace = data.get('auto_replace', False)
        saved_path, version, version_path = audio_manager.save_shared_audio(
            key, definition['filename'], response.content,
            custom_path=custom_path,
            custom_backup_dir=custom_backup_dir,
            auto_replace=auto_replace
        )

        message = '音频生成成功，已保存到备份目录' if not auto_replace else '音频生成成功，已保存并覆盖当前版本'
        return jsonify({
            'success': True,
            'message': message,
            'version': version,
            'path': str(saved_path),
            'version_path': str(version_path),
            'needs_confirm': not auto_replace
        })
    except Exception as e:
        return jsonify({'success': False, 'error': f'生成共享音频失败: {str(e)}'}), 500

@admin_bp.route('/shared-audio/<key>/confirm', methods=['POST'])
def confirm_shared_audio(key: str):
    """确认共享音频版本"""
    try:
        definition = _get_shared_audio_definition(key)
        if not definition:
            return jsonify({'success': False, 'error': '无效的音频标识'}), 400

        data = request.json or {}
        version = data.get('version')
        if not version:
            return jsonify({'success': False, 'error': '缺少版本参数'}), 400

        audio_manager = get_audio_manager()
        custom_path = definition.get('custom_path')
        custom_backup_dir = definition.get('custom_backup_dir')
        success = audio_manager.confirm_shared_audio_version(
            key, definition['filename'], version,
            custom_path=custom_path,
            custom_backup_dir=custom_backup_dir
        )

        if not success:
            return jsonify({'success': False, 'error': '确认版本失败，文件不存在'}), 400

        return jsonify({'success': True, 'message': '音频版本已设为当前版本'})
    except Exception as e:
        return jsonify({'success': False, 'error': f'确认版本失败: {str(e)}'}), 500

@admin_bp.route('/shared-audio/play/<key>', methods=['GET'])
def play_shared_audio(key: str):
    """播放共享音频"""
    try:
        definition = _get_shared_audio_definition(key)
        if not definition:
            return jsonify({'success': False, 'error': '无效的音频标识'}), 400
        
        audio_manager = get_audio_manager()
        custom_path = definition.get('custom_path')
        if custom_path:
            audio_path = audio_manager.output_dir / custom_path / definition['filename']
        else:
            audio_path = audio_manager.output_dir / definition['filename']
        
        if not audio_path.exists():
            return jsonify({'success': False, 'error': '音频文件不存在'}), 404
        
        return send_file(str(audio_path), mimetype='audio/wav')
    except Exception as e:
        return jsonify({'success': False, 'error': f'播放音频失败: {str(e)}'}), 500

@admin_bp.route('/shared-audio/play-version/<key>/<path:version>', methods=['GET'])
def play_shared_audio_version(key: str, version: str):
    """播放共享音频的指定版本"""
    try:
        definition = _get_shared_audio_definition(key)
        if not definition:
            return jsonify({'success': False, 'error': '无效的音频标识'}), 400

        from urllib.parse import unquote
        version = unquote(version)

        audio_manager = get_audio_manager()
        
        if version == 'current':
            custom_path = definition.get('custom_path')
            if custom_path:
                version_path = audio_manager.output_dir / custom_path / definition['filename']
            else:
                version_path = audio_manager.output_dir / definition['filename']
        else:
            custom_backup_dir = definition.get('custom_backup_dir')
            version_path = audio_manager.get_shared_version_path(
                key, definition['filename'], version,
                custom_backup_dir=custom_backup_dir
            )
        
        if not version_path or not version_path.exists():
            return jsonify({'success': False, 'error': '指定版本音频不存在'}), 404

        return send_file(str(version_path), mimetype='audio/wav')
    except Exception as e:
        return jsonify({'success': False, 'error': f'播放版本音频失败: {str(e)}'}), 500

