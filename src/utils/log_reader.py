"""
日志读取工具
用于读取和分析会话日志和对话日志
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from src.DAL.db.db_factory import db_factory
from src.DAL.db.db_clients.session_log import SessionLogRecord
from src.DAL.db.db_clients.conversation_log import ConversationLogRecord


class LogReader:
    """日志读取器"""
    
    def __init__(self):
        self.session_repo = db_factory.session_log_repo
        self.conversation_repo = db_factory.conversation_log_repo
    
    def get_all_sessions(self, limit: Optional[int] = None, offset: int = 0) -> List[Dict[str, Any]]:
        """获取所有会话记录"""
        sessions = self.session_repo.get_all_sessions(limit=limit, offset=offset)
        return [session.to_dict() for session in sessions]
    
    def get_session_by_id(self, session_id: str) -> Optional[Dict[str, Any]]:
        """根据session_id获取会话记录"""
        session = self.session_repo.get_by_session_id(session_id)
        return session.to_dict() if session else None
    
    def get_conversations_by_session(self, session_id: str, limit: Optional[int] = None,
                                    offset: int = 0) -> List[Dict[str, Any]]:
        """获取指定会话的所有对话记录"""
        conversations = self.conversation_repo.get_by_session_id(
            session_id, limit=limit, offset=offset
        )
        return [conv.to_dict() for conv in conversations]
    
    def get_conversations_by_node(self, node_id: int, limit: Optional[int] = None,
                                 offset: int = 0) -> List[Dict[str, Any]]:
        """获取涉及指定节点的所有对话记录"""
        conversations = self.conversation_repo.get_by_node_id(
            node_id, limit=limit, offset=offset
        )
        return [conv.to_dict() for conv in conversations]
    
    def get_session_statistics(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """获取会话统计信息"""
        if session_id:
            session = self.session_repo.get_by_session_id(session_id)
            conv_count = self.conversation_repo.get_conversation_count(session_id)
            return {
                'session_id': session_id,
                'total_messages': conv_count,
                'created_at': session.created_at.isoformat() if session and session.created_at else None,
                'updated_at': session.updated_at.isoformat() if session and session.updated_at else None,
                'llm_provider': session.llm_provider if session else None,
                'training_mode': session.training_mode if session else None
            }
        else:
            total_sessions = self.session_repo.get_session_count()
            total_conversations = self.conversation_repo.get_conversation_count()
            return {
                'total_sessions': total_sessions,
                'total_conversations': total_conversations,
                'avg_conversations_per_session': (
                    total_conversations / total_sessions if total_sessions > 0 else 0
                )
            }
    
    def get_full_session_history(self, session_id: str) -> Dict[str, Any]:
        """获取完整的会话历史（包括会话信息和所有对话记录）"""
        session = self.session_repo.get_by_session_id(session_id)
        if not session:
            return None
        
        conversations = self.conversation_repo.get_by_session_id(session_id)
        
        return {
            'session': session.to_dict(),
            'conversations': [conv.to_dict() for conv in conversations],
            'total_conversations': len(conversations)
        }
    
    def search_conversations(self, keyword: str, limit: Optional[int] = None,
                           offset: int = 0) -> List[Dict[str, Any]]:
        """搜索包含关键词的对话记录"""
        # 通过数据库进行模糊匹配
        if limit is None:
            # 若未指定限制，默认拉取最多1000条以避免一次性拉取全部数据
            limit = 1000
        conversations = self.conversation_repo.get_logs(
            keyword=keyword,
            limit=limit,
            offset=offset
        )
        return [conv.to_dict() for conv in conversations]
    
    def get_node_usage_statistics(self, node_id: int) -> Dict[str, Any]:
        """获取节点使用统计"""
        conversations = self.conversation_repo.get_by_node_id(node_id)
        
        status_counts = {}
        strategy_counts = {}
        
        for conv in conversations:
            # 统计导航状态
            status = conv.navigation_status or 'unknown'
            status_counts[status] = status_counts.get(status, 0) + 1
            
            # 统计导航策略
            strategy = conv.navigation_strategy or 'unknown'
            strategy_counts[strategy] = strategy_counts.get(strategy, 0) + 1
        
        return {
            'node_id': node_id,
            'total_occurrences': len(conversations),
            'status_distribution': status_counts,
            'strategy_distribution': strategy_counts,
            'as_current_node': sum(1 for c in conversations if c.current_node_id == node_id),
            'as_next_node': sum(1 for c in conversations if c.next_node_id == node_id)
        }


if __name__ == "__main__":
    # 测试代码
    reader = LogReader()
    
    # 获取所有会话
    print("=== 所有会话 ===")
    sessions = reader.get_all_sessions(limit=10)
    for session in sessions:
        print(f"Session ID: {session['session_id']}, Messages: {session['total_messages']}")
    
    # 获取统计信息
    print("\n=== 统计信息 ===")
    stats = reader.get_session_statistics()
    print(f"总会话数: {stats['total_sessions']}")
    print(f"总对话数: {stats['total_conversations']}")
    print(f"平均每会话对话数: {stats['avg_conversations_per_session']:.2f}")
    
    # 如果有会话，获取第一个会话的完整历史
    if sessions:
        session_id = sessions[0]['session_id']
        print(f"\n=== 会话 {session_id} 的完整历史 ===")
        history = reader.get_full_session_history(session_id)
        if history:
            print(f"会话信息: {history['session']}")
            print(f"对话记录数: {history['total_conversations']}")
            for i, conv in enumerate(history['conversations'][:3], 1):  # 只显示前3条
                print(f"\n对话 {i}:")
                print(f"  用户输入: {conv['user_input']}")
                print(f"  系统回复: {conv['system_response'][:100]}...")
                print(f"  当前节点: {conv['current_node_id']}, 下一节点: {conv['next_node_id']}")

