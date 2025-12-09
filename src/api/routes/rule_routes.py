"""
规则管理路由
处理节点规则的增删改查
"""

from flask import request, jsonify
from src.DAL.db.db_factory import db_factory

# 从 __init__.py 导入主蓝图
from . import admin_bp

@admin_bp.route('/rules/<int:node_id>', methods=['GET'])
def get_node_rules(node_id: int):
    """获取节点的规则
    
    查询参数:
        parent_node_id: 可选的父节点ID。如果指定，返回针对该父节点的特定规则；
                       如果未指定，返回该节点的所有规则（包括通用和特定规则）
    """
    try:
        parent_node_id = request.args.get('parent_node_id', type=int)
        if parent_node_id is not None:
            # 获取特定父节点的规则
            rules = db_factory.node_rule_repo.get_rules_for_node(node_id, parent_node_id=parent_node_id)
        else:
            # 获取所有规则（包括通用和特定规则）
            rules = db_factory.node_rule_repo.get_all_rules_for_node(node_id)
        
        # 确保 parent_node_id 字段正确返回（即使是 None）
        from datetime import datetime
        rules_data = []
        for rule in rules:
            rule_dict = rule.to_dict()
            # 确保 parent_node_id 字段存在（即使为 None）
            if 'parent_node_id' not in rule_dict:
                rule_dict['parent_node_id'] = rule.parent_node_id
            
            # 将 datetime 对象转换为字符串（确保JSON序列化正常）
            if isinstance(rule_dict.get('created_at'), datetime):
                rule_dict['created_at'] = rule_dict['created_at'].isoformat()
            if isinstance(rule_dict.get('updated_at'), datetime):
                rule_dict['updated_at'] = rule_dict['updated_at'].isoformat()
            
            rules_data.append(rule_dict)
        
        return jsonify({
            'success': True,
            'rules': rules_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取规则失败: {str(e)}'
        }), 500

@admin_bp.route('/rules', methods=['POST'])
def add_rule():
    """添加新规则
    
    请求体:
        node_id: 规则应用的节点（必需）
        rule: 规则内容（必需）
        parent_node_id: 可选的父节点ID。如果指定，创建针对该父节点的特定规则；
                       如果未指定或为null，创建通用规则
    """
    try:
        data = request.json
        if not data or 'node_id' not in data or 'rule' not in data:
            return jsonify({
                'success': False,
                'error': '缺少必要参数'
            }), 400
        
        parent_node_id = data.get('parent_node_id')
        if parent_node_id is not None and parent_node_id == '':
            parent_node_id = None
        
        rule_id = db_factory.node_rule_repo.add_rule(
            node_id=data['node_id'],
            rule=data['rule'],
            parent_node_id=parent_node_id
        )
        
        if rule_id is None:
            return jsonify({
                'success': False,
                'error': '添加规则失败'
            }), 500
        
        return jsonify({
            'success': True,
            'rule_id': rule_id
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'添加规则失败: {str(e)}'
        }), 500

@admin_bp.route('/rules/<int:rule_id>', methods=['PUT'])
def update_rule(rule_id: int):
    """更新规则
    请求体:
        rule: 规则内容（必需）
        parent_node_id: 可选的父节点ID。如果指定，更新为针对该父节点的特定规则；
                       如果为null，更新为通用规则
    """
    try:
        data = request.json
        if not data or 'rule' not in data:
            return jsonify({
                'success': False,
                'error': '缺少必要参数'
            }), 400
        
        # 获取 parent_node_id（如果提供）
        parent_node_id = data.get('parent_node_id')
        if parent_node_id is not None and parent_node_id == '':
            parent_node_id = None
        
        # 更新规则内容和 parent_node_id
        success = db_factory.node_rule_repo.update_rule(
            rule_id=rule_id,
            rule=data['rule'],
            parent_node_id=parent_node_id
        )
        
        if not success:
            return jsonify({
                'success': False,
                'error': '更新规则失败'
            }), 500
        
        return jsonify({
            'success': True
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'更新规则失败: {str(e)}'
        }), 500

@admin_bp.route('/rules/<int:rule_id>', methods=['DELETE'])
def delete_rule(rule_id: int):
    """删除规则"""
    try:
        success = db_factory.node_rule_repo.delete_rule(rule_id)
        
        if not success:
            return jsonify({
                'success': False,
                'error': '删除规则失败'
            }), 500
        
        return jsonify({
            'success': True
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'删除规则失败: {str(e)}'
        }), 500

@admin_bp.route('/rules/node/<int:node_id>', methods=['DELETE'])
def delete_node_rules(node_id: int):
    """删除节点的规则
    
    查询参数:
        parent_node_id: 可选的父节点ID。如果指定，只删除针对该父节点的规则；
                       如果未指定，删除该节点的所有规则（包括通用和特定规则）
    """
    try:
        parent_node_id = request.args.get('parent_node_id', type=int)
        success = db_factory.node_rule_repo.delete_all_rules_for_node(node_id, parent_node_id=parent_node_id)
        
        if not success:
            return jsonify({
                'success': False,
                'error': '删除节点规则失败'
            }), 500
        
        return jsonify({
            'success': True
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'删除节点规则失败: {str(e)}'
        }), 500

