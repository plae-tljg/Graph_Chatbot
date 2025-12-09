"""
历史记录和日志管理路由
处理会话日志、对话日志、LLM提示日志的查询
"""

from flask import request, jsonify
from src.DAL.db.db_factory import db_factory
from typing import Optional, Any
from . import admin_bp

def _safe_iso(dt: Optional[Any]) -> Optional[str]:
    """安全地将日期时间对象转换为ISO格式字符串"""
    if not dt:
        return None
    try:
        return dt.isoformat()
    except AttributeError:
        return str(dt)

@admin_bp.route('/history/summary', methods=['GET'])
def get_history_summary():
    """获取日志看板汇总信息"""
    try:
        session_repo = db_factory.session_log_repo
        conversation_repo = db_factory.conversation_log_repo
        llm_repo = db_factory.llm_prompt_log_repo

        return jsonify({
            'success': True,
            'summary': {
                'total_sessions': session_repo.get_session_count(),
                'total_conversations': conversation_repo.count_logs(),
                'total_prompts': llm_repo.count_logs(),
                'latest_session_at': _safe_iso(session_repo.get_latest_timestamp()),
                'latest_conversation_at': _safe_iso(conversation_repo.get_latest_timestamp()),
                'latest_prompt_at': _safe_iso(llm_repo.get_latest_timestamp())
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': f'获取汇总失败: {str(e)}'}), 500

@admin_bp.route('/history/session-logs', methods=['GET'])
def list_session_logs():
    """分页获取 session_logs 记录"""
    try:
        limit = min(100, max(1, request.args.get('limit', 20, type=int)))
        offset = max(0, request.args.get('offset', 0, type=int))
        keyword = request.args.get('keyword', type=str)

        repo = db_factory.session_log_repo
        records = repo.list_sessions(keyword=keyword, limit=limit, offset=offset)
        total = repo.count_sessions(keyword=keyword)

        return jsonify({
            'success': True,
            'data': [record.to_dict() for record in records],
            'pagination': {
                'limit': limit,
                'offset': offset,
                'total': total
            }
        })
    except Exception as e:
        import traceback
        error_msg = f'获取会话日志失败: {str(e)}'
        print(f"[ERROR] {error_msg}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        return jsonify({'success': False, 'error': error_msg}), 500

@admin_bp.route('/history/conversation-logs', methods=['GET'])
def list_conversation_logs():
    """分页获取 conversation_logs 记录，包含反馈信息"""
    try:
        limit = min(100, max(1, request.args.get('limit', 20, type=int)))
        offset = max(0, request.args.get('offset', 0, type=int))
        session_id = request.args.get('session_id', type=str)
        keyword = request.args.get('keyword', type=str)
        node_id = request.args.get('node_id', type=int)
        has_feedback = request.args.get('has_feedback', type=str)  # 'true' or 'false'

        repo = db_factory.conversation_log_repo
        feedback_repo = db_factory.navigation_feedback_repo
        
        # 如果过滤有反馈的记录，需要先获取所有记录再过滤
        if has_feedback == 'true':
            # 获取更多记录用于过滤（因为过滤后会减少）
            all_records = repo.get_logs(
                session_id=session_id,
                keyword=keyword,
                node_id=node_id,
                limit=limit * 3,  # 获取更多记录用于过滤
                offset=offset,
                order_by="created_at ASC"
            )
            
            # 获取所有对话记录的反馈信息
            all_conversation_ids = [r.id for r in all_records if r.id]
            feedbacks_by_conversation = {}
            if all_conversation_ids:
                for conv_id in all_conversation_ids:
                    feedbacks = feedback_repo.get_by_conversation_log_id(conv_id)
                    if feedbacks:
                        feedbacks_by_conversation[conv_id] = [f.to_dict() for f in feedbacks]
            
            # 过滤出有反馈的记录
            filtered_records = [r for r in all_records if r.id and r.id in feedbacks_by_conversation]
            records = filtered_records[:limit]  # 限制返回数量
            
            # 计算总数（需要查询所有有反馈的记录）
            all_records_for_count = repo.get_logs(
                session_id=session_id,
                keyword=keyword,
                node_id=node_id,
                limit=10000,
                offset=0,
                order_by="created_at ASC"
            )
            all_conv_ids_for_count = [r.id for r in all_records_for_count if r.id]
            all_feedbacks_for_count = {}
            if all_conv_ids_for_count:
                for conv_id in all_conv_ids_for_count:
                    feedbacks = feedback_repo.get_by_conversation_log_id(conv_id)
                    if feedbacks:
                        all_feedbacks_for_count[conv_id] = feedbacks
            total = len(all_feedbacks_for_count)
        else:
            records = repo.get_logs(
                session_id=session_id,
                keyword=keyword,
                node_id=node_id,
                limit=limit,
                offset=offset,
                order_by="created_at ASC"
            )
            
            # 获取所有对话记录的反馈信息
            conversation_ids = [r.id for r in records if r.id]
            feedbacks_by_conversation = {}
            if conversation_ids:
                for conv_id in conversation_ids:
                    feedbacks = feedback_repo.get_by_conversation_log_id(conv_id)
                    if feedbacks:
                        feedbacks_by_conversation[conv_id] = [f.to_dict() for f in feedbacks]
            
            total = repo.count_logs(
                session_id=session_id,
                keyword=keyword,
                node_id=node_id
            )
        
        # 构建返回数据，包含反馈信息
        data = []
        for record in records:
            record_dict = record.to_dict()
            # 添加反馈信息
            if record.id in feedbacks_by_conversation:
                record_dict['feedbacks'] = feedbacks_by_conversation[record.id]
                record_dict['has_feedback'] = True
            else:
                record_dict['feedbacks'] = []
                record_dict['has_feedback'] = False
            data.append(record_dict)

        return jsonify({
            'success': True,
            'data': data,
            'pagination': {
                'limit': limit,
                'offset': offset,
                'total': total
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': f'获取对话日志失败: {str(e)}'}), 500

@admin_bp.route('/history/llm-prompts', methods=['GET'])
def list_llm_prompt_logs():
    """分页获取 llm_prompt_logs 记录"""
    try:
        limit = min(100, max(1, request.args.get('limit', 20, type=int)))
        offset = max(0, request.args.get('offset', 0, type=int))
        session_id = request.args.get('session_id', type=str)
        conversation_log_id = request.args.get('conversation_log_id', type=int)
        prompt_type = request.args.get('prompt_type', type=str)
        keyword = request.args.get('keyword', type=str)

        repo = db_factory.llm_prompt_log_repo
        records = repo.get_logs(
            session_id=session_id,
            conversation_log_id=conversation_log_id,
            prompt_type=prompt_type,
            keyword=keyword,
            limit=limit,
            offset=offset,
            order_by="created_at ASC"
        )
        total = repo.count_logs(
            session_id=session_id,
            conversation_log_id=conversation_log_id,
            prompt_type=prompt_type,
            keyword=keyword
        )

        return jsonify({
            'success': True,
            'data': [record.to_dict() for record in records],
            'pagination': {
                'limit': limit,
                'offset': offset,
                'total': total
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': f'获取LLM提示日志失败: {str(e)}'}), 500

