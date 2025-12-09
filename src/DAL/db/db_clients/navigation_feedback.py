from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List
from src.DAL.db.db_factory import db_factory


@dataclass
class NavigationFeedbackRecord:
    session_id: str
    feedback_type: str  # 'node_audio', 'phone_redirecting', 'unrelated_prompt'
    dtmf_input: str  # DTMF键，如'*'或'1'
    current_node_id: Optional[int]
    conversation_log_id: Optional[int]  # 关联的对话记录ID
    user_comment: Optional[str]  # 可选的用户备注
    created_at: Optional[datetime]
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: Dict[str, Any]) -> "NavigationFeedbackRecord":
        return cls(
            id=row.get('id'),
            session_id=row.get('session_id', ''),
            feedback_type=row.get('feedback_type', ''),
            dtmf_input=row.get('dtmf_input', ''),
            current_node_id=row.get('current_node_id'),
            conversation_log_id=row.get('conversation_log_id'),
            user_comment=row.get('user_comment'),
            created_at=row.get('created_at')
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'session_id': self.session_id,
            'feedback_type': self.feedback_type,
            'dtmf_input': self.dtmf_input,
            'current_node_id': self.current_node_id,
            'conversation_log_id': self.conversation_log_id,
            'user_comment': self.user_comment,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class NavigationFeedbackRepository:
    """负责 navigation_feedback 表的数据访问"""

    def __init__(self, db=None):
        self.db = db or db_factory.db_connection
        self.table_name = "navigation_feedback"

    def create_table(self):
        """创建 navigation_feedback 表"""
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {self.table_name} (
            id SERIAL PRIMARY KEY,
            session_id VARCHAR(255) NOT NULL,
            feedback_type VARCHAR(50) NOT NULL,
            dtmf_input VARCHAR(10) NOT NULL,
            current_node_id INTEGER,
            conversation_log_id INTEGER,
            user_comment TEXT,
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES session_logs(session_id) ON DELETE CASCADE,
            FOREIGN KEY (conversation_log_id) REFERENCES conversation_logs(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_navigation_feedback_session_id ON {self.table_name}(session_id);
        CREATE INDEX IF NOT EXISTS idx_navigation_feedback_conversation_log_id ON {self.table_name}(conversation_log_id);
        CREATE INDEX IF NOT EXISTS idx_navigation_feedback_feedback_type ON {self.table_name}(feedback_type);
        CREATE INDEX IF NOT EXISTS idx_navigation_feedback_created_at ON {self.table_name}(created_at);
        """
        try:
            self.db.execute(create_table_sql)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"创建{self.table_name}表失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def create_feedback(self, session_id: str, feedback_type: str, dtmf_input: str,
                       current_node_id: Optional[int] = None,
                       conversation_log_id: Optional[int] = None,
                       user_comment: Optional[str] = None) -> Optional[int]:
        """创建新的导航反馈记录，返回记录ID"""
        query = f"""
        INSERT INTO {self.table_name} 
        (session_id, feedback_type, dtmf_input, current_node_id, conversation_log_id, user_comment)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        try:
            inserted = self.db.fetch_one(query, (
                session_id, feedback_type, dtmf_input, current_node_id,
                conversation_log_id, user_comment
            ))
            self.db.commit()
            return inserted['id'] if inserted else None
        except Exception as e:
            self.db.rollback()
            raise e

    def get_by_session_id(self, session_id: str, limit: Optional[int] = None,
                          offset: int = 0, order_by: str = "created_at DESC") -> List[NavigationFeedbackRecord]:
        """根据session_id获取反馈记录"""
        query = f"SELECT * FROM {self.table_name} WHERE session_id = %s ORDER BY {order_by}"
        if limit:
            query += f" LIMIT {limit} OFFSET {offset}"
        rows = self.db.fetch_all(query, (session_id,))
        return [NavigationFeedbackRecord.from_row(dict(row)) for row in rows]

    def get_by_conversation_log_id(self, conversation_log_id: int) -> List[NavigationFeedbackRecord]:
        """根据conversation_log_id获取反馈记录"""
        query = f"SELECT * FROM {self.table_name} WHERE conversation_log_id = %s ORDER BY created_at DESC"
        rows = self.db.fetch_all(query, (conversation_log_id,))
        return [NavigationFeedbackRecord.from_row(dict(row)) for row in rows]

    def get_feedbacks(self,
                     session_id: Optional[str] = None,
                     feedback_type: Optional[str] = None,
                     node_id: Optional[int] = None,
                     limit: int = 50,
                     offset: int = 0,
                     order_by: str = "created_at DESC") -> List[NavigationFeedbackRecord]:
        """获取反馈记录，可按会话、类型或节点过滤"""
        query = f"SELECT * FROM {self.table_name}"
        conditions = []
        params: List[Any] = []

        if session_id:
            conditions.append("session_id = %s")
            params.append(session_id)

        if feedback_type:
            conditions.append("feedback_type = %s")
            params.append(feedback_type)

        if node_id is not None:
            conditions.append("current_node_id = %s")
            params.append(node_id)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += f" ORDER BY {order_by} LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        rows = self.db.fetch_all(query, tuple(params))
        return [NavigationFeedbackRecord.from_row(dict(row)) for row in rows]

    def count_feedbacks(self,
                       session_id: Optional[str] = None,
                       feedback_type: Optional[str] = None,
                       node_id: Optional[int] = None) -> int:
        """统计反馈记录数量"""
        query = f"SELECT COUNT(*) as count FROM {self.table_name}"
        conditions = []
        params: List[Any] = []

        if session_id:
            conditions.append("session_id = %s")
            params.append(session_id)

        if feedback_type:
            conditions.append("feedback_type = %s")
            params.append(feedback_type)

        if node_id is not None:
            conditions.append("current_node_id = %s")
            params.append(node_id)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        result = self.db.fetch_one(query, tuple(params))
        return result['count'] if result else 0

    def get_by_id(self, feedback_id: int) -> Optional[NavigationFeedbackRecord]:
        """根据ID获取反馈记录"""
        query = f"SELECT * FROM {self.table_name} WHERE id = %s"
        row = self.db.fetch_one(query, (feedback_id,))
        return NavigationFeedbackRecord.from_row(dict(row)) if row else None

    def get_latest_timestamp(self) -> Optional[datetime]:
        """获取最近一次反馈记录时间"""
        query = f"SELECT MAX(created_at) AS latest FROM {self.table_name}"
        result = self.db.fetch_one(query)
        return result['latest'] if result else None

