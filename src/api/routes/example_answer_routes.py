"""
示例答案管理路由
处理节点示例答案的增删改查
"""

from flask import request, jsonify
from src.DAL.db.db_factory import db_factory
from . import admin_bp

@admin_bp.route('/example-answers/<int:node_id>', methods=['GET'])
def get_node_example_answers(node_id: int):
    """获取节点的所有示例答案"""
    try:
        example_answers = db_factory.node_example_answer_repo.get_example_answers_for_node(node_id)
        return jsonify({
            'success': True,
            'example_answers': [ea.to_dict() for ea in example_answers]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取示例答案失败: {str(e)}'
        }), 500

@admin_bp.route('/example-answers', methods=['POST'])
def add_example_answer():
    """添加新示例答案"""
    try:
        data = request.json
        if not data or 'node_id' not in data or 'input_text' not in data or 'output_text' not in data:
            return jsonify({
                'success': False,
                'error': '缺少必要参数（需要 node_id, input_text, output_text）'
            }), 400
        
        example_id = db_factory.node_example_answer_repo.add_example_answer(
            node_id=data['node_id'],
            input_text=data['input_text'],
            output_text=data['output_text']
        )
        
        if example_id is None:
            return jsonify({
                'success': False,
                'error': '添加示例答案失败'
            }), 500
        
        return jsonify({
            'success': True,
            'example_id': example_id,
            'message': '示例答案已添加'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'添加示例答案失败: {str(e)}'
        }), 500

@admin_bp.route('/example-answers/<int:example_id>', methods=['PUT'])
def update_example_answer(example_id: int):
    """更新示例答案"""
    try:
        data = request.json
        if not data or 'input_text' not in data or 'output_text' not in data:
            return jsonify({
                'success': False,
                'error': '缺少必要参数（需要 input_text, output_text）'
            }), 400
        
        success = db_factory.node_example_answer_repo.update_example_answer(
            example_id=example_id,
            input_text=data['input_text'],
            output_text=data['output_text']
        )
        
        if not success:
            return jsonify({
                'success': False,
                'error': '更新示例答案失败'
            }), 500
        
        return jsonify({
            'success': True,
            'message': '示例答案已更新'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'更新示例答案失败: {str(e)}'
        }), 500

@admin_bp.route('/example-answers/<int:example_id>', methods=['DELETE'])
def delete_example_answer(example_id: int):
    """删除示例答案"""
    try:
        success = db_factory.node_example_answer_repo.delete_example_answer(example_id)
        
        if not success:
            return jsonify({
                'success': False,
                'error': '删除示例答案失败'
            }), 500
        
        return jsonify({
            'success': True,
            'message': '示例答案已删除'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'删除示例答案失败: {str(e)}'
        }), 500

@admin_bp.route('/example-answers/node/<int:node_id>', methods=['DELETE'])
def delete_node_example_answers(node_id: int):
    """删除节点的所有示例答案"""
    try:
        success = db_factory.node_example_answer_repo.delete_all_example_answers_for_node(node_id)
        
        if not success:
            return jsonify({
                'success': False,
                'error': '删除节点示例答案失败'
            }), 500
        
        return jsonify({
            'success': True,
            'message': '节点示例答案已删除'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'删除节点示例答案失败: {str(e)}'
        }), 500

