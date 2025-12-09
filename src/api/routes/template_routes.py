"""
模板管理路由
处理 prompt 模板配置的获取、保存和构建
"""

from flask import request, jsonify
from src.utils.load_config import load_template_config, save_template_config
from src.utils.prompt_builder import build_complete_prompts
from . import admin_bp

@admin_bp.route('/template/config', methods=['GET'])
def get_template_config():
    """获取prompt模板配置"""
    try:
        template_data = load_template_config()
        return jsonify({'success': True, 'data': template_data})
    except Exception as e:
        return jsonify({'success': False, 'error': f'获取模板配置失败: {str(e)}'}), 500

@admin_bp.route('/template/config', methods=['POST'])
def save_template_config_route():
    """保存prompt模板配置"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '无效的请求数据'}), 400
        
        if save_template_config(data):
            return jsonify({'success': True, 'message': '模板配置已保存'})
        else:
            return jsonify({'success': False, 'error': '保存模板配置失败'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': f'保存模板配置失败: {str(e)}'}), 500

@admin_bp.route('/template/build', methods=['POST'])
def build_prompt_route():
    """构建完整的提示词"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '无效的请求数据'}), 400
        
        node_id = data.get('node_id')
        if not node_id:
            return jsonify({'success': False, 'error': '缺少节点ID'}), 400
        
        template_type = data.get('template_type')
        # 如果前端明确指定了 template_type，使用前端指定的值
        # 如果为 None 或空字符串，才自动判断
        if not template_type or template_type == '':
            template_type = None
        
        user_query = data.get('user_query', '')
        original_query = data.get('original_query')
        context = data.get('context')
        
        prompts = build_complete_prompts(
            node_id=int(node_id),
            template_type=template_type,
            user_query=user_query,
            original_query=original_query,
            context=context
        )
        
        return jsonify({'success': True, 'data': prompts})
    except Exception as e:
        return jsonify({'success': False, 'error': f'构建提示词失败: {str(e)}'}), 500

