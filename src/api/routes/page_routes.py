"""
页面路由
处理管理界面的页面渲染
"""

from flask import render_template, redirect
from . import admin_bp

# 管理页面路由
@admin_bp.route('/panel')
def admin_panel():
    """管理面板页面(已弃用，保留向后兼容)"""
    return redirect('/api/admin/node')

@admin_bp.route('/node')
def node_panel():
    """节点管理页面"""
    return render_template('admin-node.html')

@admin_bp.route('/tree-editor', methods=['GET'])
def tree_panel():
    """树结构管理页面"""
    return render_template('admin-tree.html')

@admin_bp.route('/rules')
def rules_panel():
    """规则管理页面（已合并到节点管理页面）"""
    return redirect('/api/admin/node')

@admin_bp.route('/shared-audio')
def shared_audio_panel():
    """共享音频管理页面"""
    return render_template('admin-shared-audio.html')

@admin_bp.route('/tts-test', methods=['GET'])
def tts_test_panel():
    """TTS测试页面"""
    return render_template('admin-tts-test.html')

@admin_bp.route('/history')
def history_panel():
    """历史记录页面"""
    return render_template('admin-history.html')

@admin_bp.route('/template')
def template_panel():
    """模板管理页面"""
    return render_template('admin-template.html')

