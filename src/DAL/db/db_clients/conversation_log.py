from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List
from src.DAL.db.db_factory import db_factory


@dataclass
class ConversationLogRecord:
    session_id: str
    user_input: str
    system_response: str
    current_node_id: Optional[int]
    next_node_id: Optional[int]
    navigation_status: Optional[str]
    navigation_strategy: Optional[str]
    llm_result: Optional[str]
    created_at: Optional[datetime]
    asr_corrected_input: Optional[str] = None
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: Dict[str, Any]) -> "ConversationLogRecord":
        return cls(
            id=row.get('id'),
            session_id=row.get('session_id', ''),
            user_input=row.get('user_input', ''),
            system_response=row.get('system_response', ''),
            current_node_id=row.get('current_node_id'),
            next_node_id=row.get('next_node_id'),
            navigation_status=row.get('navigation_status'),
            navigation_strategy=row.get('navigation_strategy'),
            llm_result=row.get('llm_result'),
            created_at=row.get('created_at'),
            asr_corrected_input=row.get('asr_corrected_input')
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'session_id': self.session_id,
            'user_input': self.user_input,
            'asr_corrected_input': self.asr_corrected_input,
            'system_response': self.system_response,
            'current_node_id': self.current_node_id,
            'next_node_id': self.next_node_id,
            'navigation_status': self.navigation_status,
            'navigation_strategy': self.navigation_strategy,
            'llm_result': self.llm_result,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class ConversationLogRepository:
    """负责 conversation_logs 表的数据访问"""

    def __init__(self, db=None):
        self.db = db or db_factory.db_connection
        self.table_name = "conversation_logs"

    def create_table(self):
        """创建 conversation_logs 表"""
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {self.table_name} (
            id SERIAL PRIMARY KEY,
            session_id VARCHAR(255) NOT NULL,
            user_input TEXT NOT NULL,
            asr_corrected_input TEXT,
            system_response TEXT NOT NULL,
            current_node_id INTEGER,
            next_node_id INTEGER,
            navigation_status VARCHAR(50),
            navigation_strategy VARCHAR(50),
            llm_result TEXT,
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES session_logs(session_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_conversation_logs_session_id ON {self.table_name}(session_id);
        CREATE INDEX IF NOT EXISTS idx_conversation_logs_created_at ON {self.table_name}(created_at);
        CREATE INDEX IF NOT EXISTS idx_conversation_logs_current_node_id ON {self.table_name}(current_node_id);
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

    def create_log(self, session_id: str, user_input: str, system_response: str,
                   current_node_id: Optional[int] = None, next_node_id: Optional[int] = None,
                   navigation_status: Optional[str] = None, navigation_strategy: Optional[str] = None,
                   llm_result: Optional[str] = None, asr_corrected_input: Optional[str] = None) -> Optional[int]:
        """创建新的对话记录，返回记录ID"""
        query = f"""
        INSERT INTO {self.table_name} 
        (session_id, user_input, asr_corrected_input, system_response, current_node_id, next_node_id, 
         navigation_status, navigation_strategy, llm_result)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        try:
            # 将复杂对象转换为字符串
            llm_result_str = None
            if llm_result is not None:
                if isinstance(llm_result, (dict, list)):
                    import json
                    llm_result_str = json.dumps(llm_result, ensure_ascii=False)
                else:
                    llm_result_str = str(llm_result)
            
            inserted = self.db.fetch_one(query, (
                session_id, user_input, asr_corrected_input, system_response,
                current_node_id, next_node_id,
                navigation_status, navigation_strategy, llm_result_str
            ))
            self.db.commit()
            return inserted['id'] if inserted else None
        except Exception as e:
            self.db.rollback()
            raise e

    def get_by_session_id(self, session_id: str, limit: Optional[int] = None,
                         offset: int = 0, order_by: str = "created_at ASC") -> List[ConversationLogRecord]:
        """根据session_id获取对话记录"""
        query = f"SELECT * FROM {self.table_name} WHERE session_id = %s ORDER BY {order_by}"
        if limit:
            query += f" LIMIT {limit} OFFSET {offset}"
        rows = self.db.fetch_all(query, (session_id,))
        return [ConversationLogRecord.from_row(dict(row)) for row in rows]

    def get_logs(self,
                 session_id: Optional[str] = None,
                 keyword: Optional[str] = None,
                 node_id: Optional[int] = None,
                 limit: int = 50,
                 offset: int = 0,
                 order_by: str = "created_at DESC") -> List[ConversationLogRecord]:
        """获取对话记录，可按会话、节点或关键字过滤"""
        query = f"SELECT * FROM {self.table_name}"
        conditions = []
        params: List[Any] = []

        if session_id:
            conditions.append("session_id = %s")
            params.append(session_id)

        if keyword:
            conditions.append("(user_input ILIKE %s OR system_response ILIKE %s)")
            keyword_like = f"%{keyword}%"
            params.extend([keyword_like, keyword_like])

        if node_id is not None:
            conditions.append("(current_node_id = %s OR next_node_id = %s)")
            params.extend([node_id, node_id])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += f" ORDER BY {order_by} LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        rows = self.db.fetch_all(query, tuple(params))
        return [ConversationLogRecord.from_row(dict(row)) for row in rows]

    def get_by_node_id(self, node_id: int, limit: Optional[int] = None,
                      offset: int = 0) -> List[ConversationLogRecord]:
        """根据节点ID获取对话记录"""
        query = f"""
        SELECT * FROM {self.table_name} 
        WHERE current_node_id = %s OR next_node_id = %s
        ORDER BY created_at DESC
        """
        if limit:
            query += f" LIMIT {limit} OFFSET {offset}"
        rows = self.db.fetch_all(query, (node_id, node_id))
        return [ConversationLogRecord.from_row(dict(row)) for row in rows]

    def delete_by_session_id(self, session_id: str) -> bool:
        """删除指定会话的所有对话记录"""
        query = f"DELETE FROM {self.table_name} WHERE session_id = %s"
        try:
            self.db.execute(query, (session_id,))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            raise e

    def get_conversation_count(self, session_id: Optional[str] = None) -> int:
        """获取对话总数"""
        if session_id:
            query = f"SELECT COUNT(*) as count FROM {self.table_name} WHERE session_id = %s"
            result = self.db.fetch_one(query, (session_id,))
        else:
            query = f"SELECT COUNT(*) as count FROM {self.table_name}"
            result = self.db.fetch_one(query)
        return result['count'] if result else 0

    def count_logs(self,
                   session_id: Optional[str] = None,
                   keyword: Optional[str] = None,
                   node_id: Optional[int] = None) -> int:
        """统计对话记录数量"""
        query = f"SELECT COUNT(*) as count FROM {self.table_name}"
        conditions = []
        params: List[Any] = []

        if session_id:
            conditions.append("session_id = %s")
            params.append(session_id)

        if keyword:
            conditions.append("(user_input ILIKE %s OR system_response ILIKE %s)")
            keyword_like = f"%{keyword}%"
            params.extend([keyword_like, keyword_like])

        if node_id is not None:
            conditions.append("(current_node_id = %s OR next_node_id = %s)")
            params.extend([node_id, node_id])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        result = self.db.fetch_one(query, tuple(params))
        return result['count'] if result else 0

    def get_latest_timestamp(self) -> Optional[datetime]:
        """获取最近一次对话记录时间"""
        query = f"SELECT MAX(created_at) AS latest FROM {self.table_name}"
        result = self.db.fetch_one(query)
        return result['latest'] if result else None

