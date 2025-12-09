"""
音频生成和版本管理路由
处理节点音频的生成、版本管理、播放等
"""

from flask import request, jsonify, send_file
from src.DAL.db.db_factory import db_factory
from src.utils.load_config import get_tts_config, get_audio_config, load_config
from src.utils.audio_manager import AudioManager
from typing import Optional, Dict, Any
from pathlib import Path
import requests
from . import admin_bp

# 辅助函数
_audio_manager = None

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

def get_voice_config(voice_id: Optional[str] = None) -> Dict[str, Any]:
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

@admin_bp.route('/nodes/<int:node_id>/generate-audio', methods=['POST'])
def generate_node_audio(node_id: int):
    """为节点生成音频文件（保存到备份目录）"""
    try:
        data = request.json or {}
        text = (data.get('text') or '').strip()

        if not text:
            record = db_factory.verbal_text_repo.get_by_node_id(node_id)
            if record and record.final_text:
                text = record.final_text.strip()
        
        if not text or not text.strip():
            return jsonify({
                'success': False,
                'error': '文本内容为空，无法生成音频'
            }), 400
        
        tts_config = get_tts_config()
        if not tts_config:
            return jsonify({
                'success': False,
                'error': 'TTS配置未找到，请检查config.json'
            }), 500
        
        tts_url = tts_config.get('api_url')
        if not tts_url:
            return jsonify({
                'success': False,
                'error': 'TTS API URL未配置'
            }), 500
        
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
            return jsonify({
                'success': False,
                'error': f'TTS API调用失败: {str(e)}'
            }), 500
        
        audio_manager = get_audio_manager()
        backup_path, version = audio_manager.save_generated_audio(node_id, response.content)
        
        if not backup_path.exists():
            return jsonify({
                'success': False,
                'error': f'文件保存失败: {backup_path}'
            }), 500
        
        try:
            relative_path = backup_path.relative_to(audio_manager.project_root)
        except ValueError:
            relative_path = backup_path
        
        return jsonify({
            'success': True,
            'message': f'音频生成成功，已保存到备份目录',
            'version': version,
            'filename': backup_path.name,
            'path': str(relative_path),
            'absolute_path': str(backup_path),
            'size': backup_path.stat().st_size
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'生成音频失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/audio-versions', methods=['GET'])
def get_audio_versions(node_id: int):
    """获取节点的所有音频版本"""
    try:
        audio_manager = get_audio_manager()
        versions = audio_manager.get_audio_versions(node_id)
        
        return jsonify({
            'success': True,
            'versions': versions
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取音频版本失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/audio/confirm', methods=['POST'])
def confirm_audio_version(node_id: int):
    """确认使用某个版本的音频（设为当前版本）"""
    try:
        data = request.json
        version = data.get('version')
        
        if not version:
            return jsonify({
                'success': False,
                'error': '缺少版本参数'
            }), 400
        
        audio_manager = get_audio_manager()
        success = audio_manager.confirm_audio_version(node_id, version)
        
        if not success:
            return jsonify({
                'success': False,
                'error': '确认音频版本失败，版本可能不存在'
            }), 400
        
        return jsonify({
            'success': True,
            'message': '音频版本已确认'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'确认音频版本失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/audio/play/<path:version>', methods=['GET'])
def play_audio_version(node_id: int, version: str):
    """播放指定版本的音频文件"""
    try:
        from urllib.parse import unquote
        version = unquote(version)
        
        audio_manager = get_audio_manager()
        audio_path = audio_manager.get_audio_file_path(node_id, version)
        
        if not audio_path or not audio_path.exists():
            return jsonify({
                'success': False,
                'error': f'音频文件不存在: {version}'
            }), 404
        
        return send_file(str(audio_path), mimetype='audio/wav', as_attachment=False)
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'error': f'播放音频失败: {str(e)}',
            'traceback': traceback.format_exc()
        }), 500

@admin_bp.route('/nodes/<int:node_id>/audio/delete/<version>', methods=['DELETE'])
def delete_audio_version(node_id: int, version: str):
    """删除指定版本的音频"""
    try:
        audio_manager = get_audio_manager()
        success = audio_manager.delete_audio_version(node_id, version)
        
        if not success:
            return jsonify({
                'success': False,
                'error': '删除音频版本失败'
            }), 400
        
        return jsonify({
            'success': True,
            'message': '音频版本已删除'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'删除音频版本失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/node-name-audio/generate', methods=['POST'])
def generate_node_name_audio(node_id: int):
    """为节点生成名称音频"""
    try:
        node_repo = db_factory.phone_node_repo
        node = node_repo.get_node(node_id)
        
        if not node:
            return jsonify({'success': False, 'error': '节点不存在'}), 404
        
        if not node.name or not node.name.strip():
            return jsonify({'success': False, 'error': '节点名称为空，无法生成音频'}), 400
        
        config = load_config()
        tts_config = get_tts_config()
        node_name_config = config.get("node_name_audio_config", {})
        
        audio_manager = get_audio_manager()
        node_name_dir = audio_manager.project_root / node_name_config.get("directory", "data/sounds/node_names")
        node_name_dir.mkdir(parents=True, exist_ok=True)
        
        filename_pattern = node_name_config.get("filename_pattern", "node_name_{node_id}.wav")
        filename = filename_pattern.format(node_id=node_id)
        output_path = node_name_dir / filename
        
        tts_url = tts_config.get('api_url')
        if not tts_url:
            return jsonify({'success': False, 'error': 'TTS API URL未配置'}), 500
        
        data = request.json or {}
        voice_id = data.get('voice_id')
        voice_config = get_voice_config(voice_id)
        
        tts_data = {
            'text': node.name,
            'text_lang': tts_config.get('text_lang', 'zh'),
            'ref_audio_path': voice_config['ref_audio_path'],
            'prompt_lang': voice_config['prompt_lang'],
            'prompt_text': voice_config['prompt_text'],
            'batch_size': tts_config.get('batch_size', 1),
            'media_type': tts_config.get('media_type', 'wav')
        }
        
        timeout = tts_config.get('timeout', 30)
        response = requests.post(tts_url, json=tts_data, timeout=timeout)
        response.raise_for_status()
        audio_data = response.content
        
        converted_audio = audio_manager.convert_to_asterisk(audio_data)
        
        target_path, version, version_path = audio_manager.save_node_name_audio(
            node_id=node_id,
            audio_data=converted_audio,
            node_name_config=node_name_config
        )
        
        if not target_path.exists() or target_path.stat().st_size == 0:
            return jsonify({'success': False, 'error': '音频文件保存失败'}), 500
        
        return jsonify({
            'success': True,
            'message': '节点名称音频生成成功',
            'filename': filename,
            'version': version,
            'path': str(target_path.relative_to(audio_manager.project_root))
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'生成节点名称音频失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/node-name-audio/play', methods=['GET'])
def play_node_name_audio(node_id: int):
    """播放节点名称音频（当前版本）"""
    try:
        config = load_config()
        audio_manager = get_audio_manager()
        node_name_config = config.get("node_name_audio_config", {})
        
        audio_path = audio_manager.get_current_node_name_audio_path(node_id, node_name_config)
        
        if not audio_path.exists():
            return jsonify({'success': False, 'error': '节点名称音频不存在'}), 404
        
        return send_file(str(audio_path), mimetype='audio/wav', as_attachment=False)
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'播放节点名称音频失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/node-name-audio/versions', methods=['GET'])
def get_node_name_audio_versions(node_id: int):
    """获取节点名称音频的所有版本"""
    try:
        config = load_config()
        audio_manager = get_audio_manager()
        node_name_config = config.get("node_name_audio_config", {})
        
        versions = audio_manager.get_node_name_audio_versions(node_id, node_name_config)
        
        return jsonify({
            'success': True,
            'versions': versions
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取版本列表失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/node-name-audio/play/<path:version>', methods=['GET'])
def play_node_name_audio_version(node_id: int, version: str):
    """播放节点名称音频的指定版本"""
    try:
        from urllib.parse import unquote
        version = unquote(version)
        
        config = load_config()
        audio_manager = get_audio_manager()
        node_name_config = config.get("node_name_audio_config", {})
        
        audio_path = audio_manager.get_node_name_audio_file_path(node_id, version, node_name_config)
        
        if not audio_path or not audio_path.exists():
            return jsonify({
                'success': False,
                'error': f'音频文件不存在: {version}'
            }), 404
        
        return send_file(str(audio_path), mimetype='audio/wav', as_attachment=False)
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'播放音频失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/<int:node_id>/node-name-audio/confirm', methods=['POST'])
def confirm_node_name_audio_version(node_id: int):
    """确认使用某个版本的节点名称音频（设为当前版本）"""
    try:
        data = request.json
        version = data.get('version')
        
        if not version:
            return jsonify({
                'success': False,
                'error': '缺少版本参数'
            }), 400
        
        config = load_config()
        audio_manager = get_audio_manager()
        node_name_config = config.get("node_name_audio_config", {})
        
        success = audio_manager.confirm_node_name_audio_version(node_id, version, node_name_config)
        
        if not success:
            return jsonify({
                'success': False,
                'error': '确认音频版本失败，版本可能不存在'
            }), 400
        
        return jsonify({
            'success': True,
            'message': '音频版本已确认'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'确认音频版本失败: {str(e)}'
        }), 500

@admin_bp.route('/nodes/node-name-audio/batch-generate', methods=['POST'])
def batch_generate_node_name_audio():
    """批量生成所有节点的名称音频"""
    try:
        node_repo = db_factory.phone_node_repo
        nodes = node_repo.get_all_nodes()
        
        config = load_config()
        tts_config = get_tts_config()
        node_name_config = config.get("node_name_audio_config", {})
        
        audio_manager = get_audio_manager()
        node_name_dir = audio_manager.project_root / node_name_config.get("directory", "data/sounds/node_names")
        node_name_dir.mkdir(parents=True, exist_ok=True)
        
        filename_pattern = node_name_config.get("filename_pattern", "node_name_{node_id}.wav")
        
        generated = 0
        skipped = 0
        failed = []
        
        for node in nodes:
            if not node.name or not node.name.strip():
                skipped += 1
                continue
            
            filename = filename_pattern.format(node_id=node.node_id)
            output_path = node_name_dir / filename
            
            if output_path.exists():
                skipped += 1
                continue
            
            try:
                tts_url = tts_config.get('api_url')
                voice_config = get_voice_config(None)
                tts_data = {
                    'text': node.name,
                    'text_lang': tts_config.get('text_lang', 'zh'),
                    'ref_audio_path': voice_config['ref_audio_path'],
                    'prompt_lang': voice_config['prompt_lang'],
                    'prompt_text': voice_config['prompt_text'],
                    'batch_size': tts_config.get('batch_size', 1),
                    'media_type': tts_config.get('media_type', 'wav')
                }
                
                timeout = tts_config.get('timeout', 30)
                response = requests.post(tts_url, json=tts_data, timeout=timeout)
                response.raise_for_status()
                audio_data = response.content
                
                converted_audio = audio_manager.convert_to_asterisk(audio_data)
                
                with open(output_path, 'wb') as f:
                    f.write(converted_audio)
                
                if output_path.exists() and output_path.stat().st_size > 0:
                    generated += 1
                else:
                    failed.append(node.node_id)
            except Exception as e:
                failed.append({'node_id': node.node_id, 'error': str(e)})
        
        return jsonify({
            'success': True,
            'message': '批量生成完成',
            'generated': generated,
            'skipped': skipped,
            'failed': failed,
            'total': len(nodes)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'批量生成失败: {str(e)}'
        }), 500

