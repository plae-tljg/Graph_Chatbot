from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List
from src.DAL.db.db_factory import db_factory


@dataclass
class SessionLogRecord:
    session_id: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    llm_provider: Optional[str]
    training_mode: Optional[bool]
    total_messages: int
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: Dict[str, Any]) -> "SessionLogRecord":
        return cls(
            id=row.get('id'),
            session_id=row.get('session_id', ''),
            created_at=row.get('created_at'),
            updated_at=row.get('updated_at'),
            llm_provider=row.get('llm_provider'),
            training_mode=row.get('training_mode', False),
            total_messages=row.get('total_messages', 0)
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'session_id': self.session_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'llm_provider': self.llm_provider,
            'training_mode': self.training_mode,
            'total_messages': self.total_messages
        }


class SessionLogRepository:
    """负责 session_logs 表的数据访问"""

    def __init__(self, db=None):
        self.db = db or db_factory.db_connection
        self.table_name = "session_logs"

    def create_table(self):
        """创建 session_logs 表"""
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {self.table_name} (
            id SERIAL PRIMARY KEY,
            session_id VARCHAR(255) NOT NULL UNIQUE,
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            llm_provider VARCHAR(50),
            training_mode BOOLEAN DEFAULT FALSE,
            total_messages INTEGER DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_session_logs_session_id ON {self.table_name}(session_id);
        CREATE INDEX IF NOT EXISTS idx_session_logs_created_at ON {self.table_name}(created_at);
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

    def list_sessions(self, keyword: Optional[str] = None, limit: int = 50,
                      offset: int = 0, order_by: str = "created_at DESC") -> List[SessionLogRecord]:
        """分页获取会话记录，可按 session_id 模糊查询"""
        query = f"SELECT * FROM {self.table_name}"
        params: List[Any] = []

        if keyword:
            query += " WHERE session_id ILIKE %s"
            params.append(f"%{keyword}%")

        query += f" ORDER BY {order_by} LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        rows = self.db.fetch_all(query, tuple(params))
        return [SessionLogRecord.from_row(dict(row)) for row in rows]

    def count_sessions(self, keyword: Optional[str] = None) -> int:
        """统计会话记录数量"""
        query = f"SELECT COUNT(*) as count FROM {self.table_name}"
        params: List[Any] = []

        if keyword:
            query += " WHERE session_id ILIKE %s"
            params.append(f"%{keyword}%")

        result = self.db.fetch_one(query, tuple(params))
        return result['count'] if result else 0

    def get_latest_timestamp(self) -> Optional[datetime]:
        """获取最近一次更新时间"""
        query = f"SELECT MAX(updated_at) AS latest FROM {self.table_name}"
        result = self.db.fetch_one(query)
        return result['latest'] if result else None

    def create_session(self, session_id: str, llm_provider: Optional[str] = None, 
                      training_mode: bool = False) -> bool:
        """创建新会话记录"""
        query = f"""
        INSERT INTO {self.table_name} (session_id, llm_provider, training_mode, total_messages)
        VALUES (%s, %s, %s, 0)
        ON CONFLICT (session_id) DO NOTHING
        """
        try:
            self.db.execute(query, (session_id, llm_provider, training_mode))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            raise e

    def update_session(self, session_id: str, total_messages: Optional[int] = None,
                      llm_provider: Optional[str] = None, training_mode: Optional[bool] = None) -> bool:
        """更新会话记录"""
        updates = []
        params = []
        
        if total_messages is not None:
            updates.append("total_messages = %s")
            params.append(total_messages)
        
        if llm_provider is not None:
            updates.append("llm_provider = %s")
            params.append(llm_provider)
        
        if training_mode is not None:
            updates.append("training_mode = %s")
            params.append(training_mode)
        
        if not updates:
            return True
        
        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(session_id)
        
        query = f"""
        UPDATE {self.table_name}
        SET {', '.join(updates)}
        WHERE session_id = %s
        """
        try:
            self.db.execute(query, tuple(params))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            raise e

    def get_by_session_id(self, session_id: str) -> Optional[SessionLogRecord]:
        """根据session_id获取会话记录"""
        query = f"SELECT * FROM {self.table_name} WHERE session_id = %s"
        row = self.db.fetch_one(query, (session_id,))
        return SessionLogRecord.from_row(row) if row else None

    def get_all_sessions(self, limit: Optional[int] = None, offset: int = 0,
                        order_by: str = "created_at DESC") -> List[SessionLogRecord]:
        """获取所有会话记录"""
        query = f"SELECT * FROM {self.table_name} ORDER BY {order_by}"
        if limit:
            query += f" LIMIT {limit} OFFSET {offset}"
        rows = self.db.fetch_all(query)
        return [SessionLogRecord.from_row(dict(row)) for row in rows]

    def delete_session(self, session_id: str) -> bool:
        """删除会话记录（级联删除相关conversation_logs）"""
        query = f"DELETE FROM {self.table_name} WHERE session_id = %s"
        try:
            self.db.execute(query, (session_id,))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            raise e

    def get_session_count(self) -> int:
        """获取会话总数"""
        query = f"SELECT COUNT(*) as count FROM {self.table_name}"
        result = self.db.fetch_one(query)
        return result['count'] if result else 0

