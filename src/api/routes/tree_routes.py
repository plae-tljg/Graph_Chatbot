"""
树结构管理路由
处理节点关系和树结构操作
"""

from flask import request, jsonify
from src.DAL.db.db_factory import db_factory
from . import admin_bp

@admin_bp.route('/tree', methods=['GET'])
def get_tree_structure():
    """获取完整的树结构数据（节点和边）"""
    try:
        node_repo = db_factory.phone_node_repo
        edge_repo = db_factory.node_edge_repo
        
        # 获取所有节点和边
        try:
            nodes = node_repo.get_all_nodes()
            edges = edge_repo.get_all_edges()
        except Exception as e:
            return jsonify({'success': False, 'error': f'获取数据失败: {str(e)}'}), 500
        
        # 转换为字典格式
        nodes_data = [node.to_dict() for node in nodes]
        edges_data = [edge.to_dict() for edge in edges]
        
        # 前端期望的格式是 { success: true, tree: { nodes: [...], edges: [...] } }
        return jsonify({
            'success': True,
            'tree': {
                'nodes': nodes_data,
                'edges': edges_data
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/tree', methods=['POST'])
def update_tree_structure():
    """更新树结构（节点和边）"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '缺少数据'}), 400
        
        node_repo = db_factory.phone_node_repo
        edge_repo = db_factory.node_edge_repo
        
        # 处理节点更新
        if 'nodes' in data:
            nodes = data['nodes']
            for node_data in nodes:
                from src.DAL.db.db_clients.phone_node import PhoneNode
                node = PhoneNode(
                    node_id=node_data.get('node_id'),
                    name=node_data.get('name', ''),
                    description=node_data.get('description', ''),
                    standard_response=node_data.get('standard_response', ''),
                    additional_response=node_data.get('additional_response'),
                    confirmation_response=node_data.get('confirmation_response'),
                    phone=node_data.get('phone'),
                    keywords=node_data.get('keywords', []),
                    node_type=node_data.get('node_type')
                )
                node_repo.create_or_update_node(node)
        
        # 处理边更新
        if 'edges' in data:
            # 获取当前所有边
            current_edges = edge_repo.get_all_edges()
            current_edges_set = set((edge.parent_node_id, edge.child_node_id) for edge in current_edges)
            
            # 处理新的边
            new_edges_set = set()
            for edge in data['edges']:
                if 'parent_node_id' not in edge or 'child_node_id' not in edge:
                    continue
                parent_id = edge['parent_node_id']
                child_id = edge['child_node_id']
                new_edges_set.add((parent_id, child_id))
                
                # 如果边不存在，创建它
                if (parent_id, child_id) not in current_edges_set:
                    # 验证节点是否存在
                    parent_exists = node_repo.get_node(parent_id) is not None
                    child_exists = node_repo.get_node(child_id) is not None
                    
                    if not parent_exists or not child_exists:
                        continue
                    
                    edge_repo.create_edge(parent_id, child_id)
            
            # 删除不再存在的边
            edges_to_delete = current_edges_set - new_edges_set
            for parent_id, child_id in edges_to_delete:
                edge_repo.delete_edge(parent_id, child_id)
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

