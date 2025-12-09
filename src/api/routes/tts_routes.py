"""
TTS 相关路由
处理 TTS 音色列表和测试
"""

from flask import request, jsonify
from src.utils.load_config import get_tts_config
import requests
from . import admin_bp

@admin_bp.route('/tts/voices', methods=['GET'])
def get_tts_voices():
    """获取可用的TTS音色列表"""
    try:
        tts_config = get_tts_config()
        if not tts_config:
            return jsonify({'success': False, 'error': 'TTS配置未找到'}), 500
        
        voices = tts_config.get('voices', [])
        default_voice_id = tts_config.get('default_voice_id', 'default')
        
        return jsonify({
            'success': True,
            'voices': voices,
            'default_voice_id': default_voice_id
        })
    except Exception as e:
        return jsonify({'success': False, 'error': f'获取音色列表失败: {str(e)}'}), 500

@admin_bp.route('/tts/test', methods=['POST'])
def test_tts():
    """测试TTS生成"""
    try:
        data = request.json or {}
        text = (data.get('text') or '').strip()
        
        if not text:
            return jsonify({'success': False, 'error': '文本内容为空'}), 400
        
        tts_config = get_tts_config()
        if not tts_config:
            return jsonify({'success': False, 'error': 'TTS配置未找到'}), 500
        
        tts_url = tts_config.get('api_url')
        if not tts_url:
            return jsonify({'success': False, 'error': 'TTS API URL未配置'}), 500
        
        # 获取音色配置
        voice_id = data.get('voice_id')
        from src.api.routes.shared_audio_routes import get_voice_config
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
            
            # 返回音频数据（直接返回二进制流）
            from flask import Response
            return Response(
                response.content,
                mimetype='audio/wav',
                headers={
                    'Content-Disposition': 'inline; filename=tts-test.wav'
                }
            )
        except requests.exceptions.RequestException as e:
            return jsonify({
                'success': False,
                'error': f'TTS API调用失败: {str(e)}'
            }), 500
    except Exception as e:
        return jsonify({'success': False, 'error': f'测试TTS失败: {str(e)}'}), 500

