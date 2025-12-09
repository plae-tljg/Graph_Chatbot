"""
节点管理路由
处理节点的增删改查
"""

from flask import request, jsonify
from src.DAL.db.db_factory import db_factory
from . import admin_bp

# 节点API路由
@admin_bp.route('/nodes', methods=['GET'])
def get_nodes():
    """获取所有节点"""
    try:
        node_repo = db_factory.phone_node_repo
        nodes = node_repo.get_all_nodes()
        
        # 将节点对象转换为字典
        nodes_dict = [node.to_dict() for node in nodes]
        
        return jsonify({'success': True, 'nodes': nodes_dict})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/nodes/<int:node_id>', methods=['GET'])
def get_node(node_id):
    """获取单个节点"""
    try:
        node_repo = db_factory.phone_node_repo
        node = node_repo.get_node(node_id)
        
        if not node:
            return jsonify({'success': False, 'error': '节点不存在'}), 404
        
        return jsonify({'success': True, 'node': node.to_dict()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/nodes', methods=['POST'])
def create_node():
    """创建新节点"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '缺少节点数据'}), 400
        
        from src.DAL.db.db_clients.phone_node import PhoneNode
        node = PhoneNode(
            name=data.get('name', ''),
            description=data.get('description', ''),
            standard_response=data.get('standard_response', ''),
            additional_response=data.get('additional_response'),
            confirmation_response=data.get('confirmation_response'),
            phone=data.get('phone'),
            keywords=data.get('keywords', []),
            node_type=data.get('node_type'),
            rules=data.get('rules')
        )
        
        node_repo = db_factory.phone_node_repo
        node_id = node_repo.create_node(node)
        
        if not node_id:
            return jsonify({'success': False, 'error': '创建节点失败'}), 500
        
        return jsonify({'success': True, 'node_id': node_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/nodes/<int:node_id>', methods=['PUT'])
def update_node(node_id):
    """更新节点"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '缺少节点数据'}), 400
        
        from src.DAL.db.db_clients.phone_node import PhoneNode
        node = PhoneNode(
            node_id=node_id,
            name=data.get('name', ''),
            description=data.get('description', ''),
            standard_response=data.get('standard_response', ''),
            additional_response=data.get('additional_response'),
            confirmation_response=data.get('confirmation_response'),
            phone=data.get('phone'),
            keywords=data.get('keywords', []),
            node_type=data.get('node_type'),
            rules=data.get('rules')
        )
        
        node_repo = db_factory.phone_node_repo
        success = node_repo.update_node(node)
        
        if not success:
            return jsonify({'success': False, 'error': '更新节点失败'}), 500
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/nodes/<int:node_id>', methods=['DELETE'])
def delete_node(node_id):
    """删除节点"""
    try:
        node_repo = db_factory.phone_node_repo
        success = node_repo.delete_node(node_id)
        
        if not success:
            return jsonify({'success': False, 'error': '删除节点失败'}), 500
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/nodes/<int:node_id>/children', methods=['GET'])
def get_child_nodes(node_id):
    """获取节点的所有子节点"""
    try:
        node_repo = db_factory.phone_node_repo
        
        # 检查节点是否存在
        if not node_repo.get_node(node_id):
            return jsonify({'success': False, 'error': '节点不存在'}), 404
        
        # 获取子节点
        children = node_repo.get_child_nodes(node_id)
        
        # 将节点对象转换为字典
        children_dict = [child.to_dict() for child in children]
        
        return jsonify({'success': True, 'children': children_dict})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/nodes/<int:node_id>/parents', methods=['GET'])
def get_parent_nodes(node_id):
    """获取节点的所有父节点"""
    try:
        node_repo = db_factory.phone_node_repo
        
        # 检查节点是否存在
        if not node_repo.get_node(node_id):
            return jsonify({'success': False, 'error': '节点不存在'}), 404
        
        # 获取父节点
        parents = node_repo.get_parent_nodes(node_id)
        
        # 将节点对象转换为字典
        parents_dict = [parent.to_dict() for parent in parents]
        
        return jsonify({'success': True, 'parents': parents_dict})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

