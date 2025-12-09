"""
导航反馈路由模块
处理用户导航错误反馈的API端点
"""

from flask import request, jsonify
from src.DAL.db.db_factory import db_factory
from src.utils.logger import get_logger
from . import admin_bp

logger = get_logger(__name__)

# 反馈类型常量
FEEDBACK_TYPE_NODE_AUDIO = 'node_audio'
FEEDBACK_TYPE_PHONE_REDIRECTING = 'phone_redirecting'
FEEDBACK_TYPE_UNRELATED_PROMPT = 'unrelated_prompt'

VALID_FEEDBACK_TYPES = [
    FEEDBACK_TYPE_NODE_AUDIO,
    FEEDBACK_TYPE_PHONE_REDIRECTING,
    FEEDBACK_TYPE_UNRELATED_PROMPT
]


@admin_bp.route('/feedback', methods=['POST'])
def create_feedback():
    """创建导航错误反馈记录
    
    请求体:
    {
        "session_id": "会话ID（必需）",
        "feedback_type": "反馈类型（必需）: 'node_audio' | 'phone_redirecting' | 'unrelated_prompt'",
        "dtmf_input": "DTMF输入（必需）: 如'*'或'1'",
        "conversation_log_id": 对话记录ID（可选）,
        "current_node_id": 当前节点ID（可选）,
        "user_comment": "用户备注（可选）"
    }
    
    返回:
    {
        "success": true,
        "feedback_id": 反馈记录ID,
        "message": "反馈已记录"
    }
    """
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': '请求体不能为空'}), 400
        
        # 验证必需字段
        session_id = data.get('session_id')
        feedback_type = data.get('feedback_type')
        dtmf_input = data.get('dtmf_input')
        
        if not session_id:
            return jsonify({'success': False, 'error': 'session_id 是必需的'}), 400
        if not feedback_type:
            return jsonify({'success': False, 'error': 'feedback_type 是必需的'}), 400
        if not dtmf_input:
            return jsonify({'success': False, 'error': 'dtmf_input 是必需的'}), 400
        
        # 验证反馈类型
        if feedback_type not in VALID_FEEDBACK_TYPES:
            return jsonify({
                'success': False,
                'error': f'无效的反馈类型。有效类型: {", ".join(VALID_FEEDBACK_TYPES)}'
            }), 400
        
        # 获取可选字段
        conversation_log_id = data.get('conversation_log_id')
        current_node_id = data.get('current_node_id')
        user_comment = data.get('user_comment')
        
        # 验证会话是否存在
        session_repo = db_factory.session_log_repo
        session_record = session_repo.get_by_session_id(session_id)
        if not session_record:
            return jsonify({'success': False, 'error': '会话不存在'}), 404
        
        # 如果提供了conversation_log_id，验证其是否存在
        if conversation_log_id:
            conversation_repo = db_factory.conversation_log_repo
            # 这里可以添加验证，但为了性能可以省略
        
        # 创建反馈记录
        feedback_repo = db_factory.navigation_feedback_repo
        feedback_id = feedback_repo.create_feedback(
            session_id=session_id,
            feedback_type=feedback_type,
            dtmf_input=dtmf_input,
            current_node_id=current_node_id,
            conversation_log_id=conversation_log_id,
            user_comment=user_comment
        )
        
        if feedback_id:
            logger.info(f"已记录导航反馈: session_id={session_id}, type={feedback_type}, dtmf={dtmf_input}")
            return jsonify({
                'success': True,
                'feedback_id': feedback_id,
                'message': '反馈已记录'
            }), 201
        else:
            return jsonify({'success': False, 'error': '创建反馈记录失败'}), 500
            
    except Exception as e:
        logger.error(f"创建反馈记录时出错: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/feedback', methods=['GET'])
def list_feedbacks():
    """获取反馈记录列表
    
    查询参数:
    - session_id: 会话ID（可选）
    - feedback_type: 反馈类型（可选）
    - node_id: 节点ID（可选）
    - limit: 限制数量（默认50）
    - offset: 偏移量（默认0）
    
    返回:
    {
        "success": true,
        "feedbacks": [反馈记录列表],
        "total": 总数
    }
    """
    try:
        session_id = request.args.get('session_id')
        feedback_type = request.args.get('feedback_type')
        node_id = request.args.get('node_id', type=int)
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        feedback_repo = db_factory.navigation_feedback_repo
        
        # 获取反馈列表
        feedbacks = feedback_repo.get_feedbacks(
            session_id=session_id,
            feedback_type=feedback_type,
            node_id=node_id,
            limit=limit,
            offset=offset
        )
        
        # 获取总数
        total = feedback_repo.count_feedbacks(
            session_id=session_id,
            feedback_type=feedback_type,
            node_id=node_id
        )
        
        return jsonify({
            'success': True,
            'feedbacks': [f.to_dict() for f in feedbacks],
            'total': total
        })
        
    except Exception as e:
        logger.error(f"获取反馈列表时出错: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/feedback/<int:feedback_id>', methods=['GET'])
def get_feedback(feedback_id):
    """获取单个反馈记录详情
    
    返回:
    {
        "success": true,
        "feedback": 反馈记录对象
    }
    """
    try:
        feedback_repo = db_factory.navigation_feedback_repo
        feedback = feedback_repo.get_by_id(feedback_id)
        
        if not feedback:
            return jsonify({'success': False, 'error': '反馈记录不存在'}), 404
        
        return jsonify({
            'success': True,
            'feedback': feedback.to_dict()
        })
        
    except Exception as e:
        logger.error(f"获取反馈详情时出错: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/feedback/session/<session_id>', methods=['GET'])
def get_session_feedbacks(session_id):
    """获取指定会话的所有反馈记录
    
    查询参数:
    - limit: 限制数量（默认50）
    - offset: 偏移量（默认0）
    
    返回:
    {
        "success": true,
        "feedbacks": [反馈记录列表],
        "total": 总数
    }
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        feedback_repo = db_factory.navigation_feedback_repo
        feedbacks = feedback_repo.get_by_session_id(
            session_id=session_id,
            limit=limit,
            offset=offset
        )
        
        total = feedback_repo.count_feedbacks(session_id=session_id)
        
        return jsonify({
            'success': True,
            'feedbacks': [f.to_dict() for f in feedbacks],
            'total': total
        })
        
    except Exception as e:
        logger.error(f"获取会话反馈列表时出错: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

