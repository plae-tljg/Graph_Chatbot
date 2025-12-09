from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List

from src.DAL.db.db_factory import db_factory


@dataclass
class LLMPromptLogRecord:
    session_id: str
    prompt: str
    system_prompt: Optional[str]
    grammar: Optional[str]
    llm_provider: Optional[str]
    response: Optional[str]
    prompt_type: Optional[str]
    created_at: Optional[datetime]
    conversation_log_id: Optional[int] = None
    id: Optional[int] = None
    prompt_sent_at: Optional[datetime] = None
    response_received_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: Dict[str, Any]) -> "LLMPromptLogRecord":
        return cls(
            id=row.get("id"),
            session_id=row.get("session_id", ""),
            conversation_log_id=row.get("conversation_log_id"),
            prompt=row.get("prompt", ""),
            system_prompt=row.get("system_prompt"),
            grammar=row.get("grammar"),
            llm_provider=row.get("llm_provider"),
            response=row.get("response"),
            prompt_type=row.get("prompt_type"),
            created_at=row.get("created_at"),
            prompt_sent_at=row.get("prompt_sent_at"),
            response_received_at=row.get("response_received_at")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'session_id': self.session_id,
            'conversation_log_id': self.conversation_log_id,
            'llm_provider': self.llm_provider,
            'prompt': self.prompt,
            'system_prompt': self.system_prompt,
            'grammar': self.grammar,
            'response': self.response,
            'prompt_type': self.prompt_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'prompt_sent_at': self.prompt_sent_at.isoformat() if self.prompt_sent_at else None,
            'response_received_at': self.response_received_at.isoformat() if self.response_received_at else None
        }

class LLMPromptLogRepository:
    """负责 llm_prompt_logs 表的数据访问"""

    def __init__(self, db=None):
        self.db = db or db_factory.db_connection
        self.table_name = "llm_prompt_logs"

    def create_table(self):
        """创建 llm_prompt_logs 表"""
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {self.table_name} (
            id SERIAL PRIMARY KEY,
            session_id VARCHAR(255) NOT NULL,
            conversation_log_id INTEGER,
            llm_provider VARCHAR(50),
            prompt TEXT NOT NULL,
            system_prompt TEXT,
            grammar TEXT,
            response TEXT,
            prompt_type VARCHAR(50),
            prompt_sent_at TIMESTAMPTZ,
            response_received_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES session_logs(session_id) ON DELETE CASCADE,
            FOREIGN KEY (conversation_log_id) REFERENCES conversation_logs(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_llm_prompt_logs_session_id ON {self.table_name}(session_id);
        CREATE INDEX IF NOT EXISTS idx_llm_prompt_logs_conversation_id ON {self.table_name}(conversation_log_id);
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

    def create_log(self,
                   session_id: str,
                   prompt: str,
                   system_prompt: Optional[str] = None,
                   grammar: Optional[str] = None,
                   llm_provider: Optional[str] = None,
                   response: Optional[str] = None,
                   prompt_type: Optional[str] = None,
                   conversation_log_id: Optional[int] = None,
                   prompt_sent_at: Optional[datetime] = None,
                   response_received_at: Optional[datetime] = None) -> Optional[int]:
        """插入新的LLM提示日志"""
        query = f"""
        INSERT INTO {self.table_name}
        (session_id, conversation_log_id, llm_provider, prompt, system_prompt, grammar, response, prompt_type, prompt_sent_at, response_received_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        try:
            result = self.db.fetch_one(query, (
                session_id,
                conversation_log_id,
                llm_provider,
                prompt,
                system_prompt,
                grammar,
                response,
                prompt_type,
                prompt_sent_at,
                response_received_at
            ))
            self.db.commit()
            return result['id'] if result else None
        except Exception as e:
            self.db.rollback()
            raise e

    def get_logs(self,
                 session_id: Optional[str] = None,
                 conversation_log_id: Optional[int] = None,
                 prompt_type: Optional[str] = None,
                 keyword: Optional[str] = None,
                 limit: int = 50,
                 offset: int = 0,
                 order_by: str = "created_at DESC") -> List[LLMPromptLogRecord]:
        """获取LLM提示日志"""
        query = f"SELECT * FROM {self.table_name}"
        conditions = []
        params: List[Any] = []

        if session_id:
            conditions.append("session_id = %s")
            params.append(session_id)

        if conversation_log_id:
            conditions.append("conversation_log_id = %s")
            params.append(conversation_log_id)

        if prompt_type:
            conditions.append("prompt_type = %s")
            params.append(prompt_type)

        if keyword:
            conditions.append("(prompt ILIKE %s OR response ILIKE %s)")
            keyword_like = f"%{keyword}%"
            params.extend([keyword_like, keyword_like])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += f" ORDER BY {order_by} LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        rows = self.db.fetch_all(query, tuple(params))
        return [LLMPromptLogRecord.from_row(dict(row)) for row in rows]

    def count_logs(self,
                   session_id: Optional[str] = None,
                   conversation_log_id: Optional[int] = None,
                   prompt_type: Optional[str] = None,
                   keyword: Optional[str] = None) -> int:
        """统计LLM提示日志数量"""
        query = f"SELECT COUNT(*) as count FROM {self.table_name}"
        conditions = []
        params: List[Any] = []

        if session_id:
            conditions.append("session_id = %s")
            params.append(session_id)

        if conversation_log_id:
            conditions.append("conversation_log_id = %s")
            params.append(conversation_log_id)

        if prompt_type:
            conditions.append("prompt_type = %s")
            params.append(prompt_type)

        if keyword:
            conditions.append("(prompt ILIKE %s OR response ILIKE %s)")
            keyword_like = f"%{keyword}%"
            params.extend([keyword_like, keyword_like])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        result = self.db.fetch_one(query, tuple(params))
        return result['count'] if result else 0

    def get_latest_timestamp(self) -> Optional[datetime]:
        """获取最新提示日志时间"""
        query = f"SELECT MAX(created_at) AS latest FROM {self.table_name}"
        result = self.db.fetch_one(query)
        return result['latest'] if result else None

