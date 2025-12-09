from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List
from src.DAL.db.db_factory import db_factory


@dataclass
class VerbalTextRecord:
    id: Optional[int]
    source_type: str
    node_id: Optional[int]
    shared_key: Optional[str]
    source_text: str
    rule_text: Optional[str]
    llm_text: Optional[str]
    final_text: Optional[str]
    conversion_strategy: Optional[str]
    last_conversion_method: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    @classmethod
    def from_row(cls, row: Dict[str, Any]) -> "VerbalTextRecord":
        return cls(
            id=row.get('id'),
            source_type=row.get('source_type'),
            node_id=row.get('node_id'),
            shared_key=row.get('shared_key'),
            source_text=row.get('source_text', ''),
            rule_text=row.get('rule_text'),
            llm_text=row.get('llm_text'),
            final_text=row.get('final_text'),
            conversion_strategy=row.get('conversion_strategy'),
            last_conversion_method=row.get('last_conversion_method'),
            created_at=row.get('created_at'),
            updated_at=row.get('updated_at')
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'source_type': self.source_type,
            'node_id': self.node_id,
            'shared_key': self.shared_key,
            'source_text': self.source_text,
            'rule_text': self.rule_text,
            'llm_text': self.llm_text,
            'final_text': self.final_text,
            'conversion_strategy': self.conversion_strategy,
            'last_conversion_method': self.last_conversion_method,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class VerbalTextRepository:
    """负责 verbal_texts 表的数据访问"""

    def __init__(self, db=None):
        self.db = db or db_factory.db_connection
        self.table_name = "verbal_texts"
        # 不在初始化时自动创建表，避免在表创建脚本中导致循环依赖
        # self._ensure_table()  # 注释掉，只在需要时通过 create_table() 显式调用

    def _ensure_table(self):
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {self.table_name} (
            id SERIAL PRIMARY KEY,
            source_type VARCHAR(20) NOT NULL CHECK (source_type IN ('node','shared')),
            node_id INTEGER REFERENCES phone_nodes(node_id) ON DELETE CASCADE,
            shared_key VARCHAR(64),
            source_text TEXT NOT NULL,
            rule_text TEXT,
            llm_text TEXT,
            final_text TEXT,
            conversion_strategy VARCHAR(50),
            last_conversion_method VARCHAR(50),
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (node_id),
            UNIQUE (shared_key),
            CHECK (
                (source_type = 'node' AND node_id IS NOT NULL AND shared_key IS NULL) OR
                (source_type = 'shared' AND shared_key IS NOT NULL AND node_id IS NULL)
            )
        );
        """
        self.db.execute(create_table_sql)
        self.db.commit()

    def create_table(self):
        """供外部脚本显式创建数据表"""
        try:
            self._ensure_table()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"创建{self.table_name}表失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _fetch_one(self, query: str, params: tuple) -> Optional[VerbalTextRecord]:
        row = self.db.fetch_one(query, params)
        return VerbalTextRecord.from_row(row) if row else None

    def get_by_node_id(self, node_id: int) -> Optional[VerbalTextRecord]:
        query = f"SELECT * FROM {self.table_name} WHERE node_id = %s"
        return self._fetch_one(query, (node_id,))

    def get_by_shared_key(self, shared_key: str) -> Optional[VerbalTextRecord]:
        query = f"SELECT * FROM {self.table_name} WHERE shared_key = %s"
        return self._fetch_one(query, (shared_key,))

    def get_all_records(self) -> List[VerbalTextRecord]:
        query = f"SELECT * FROM {self.table_name}"
        rows = self.db.fetch_all(query)
        return [VerbalTextRecord.from_row(dict(row)) for row in rows]

    def upsert_node_text(self,
                         node_id: int,
                         source_text: str,
                         rule_text: Optional[str] = None,
                         llm_text: Optional[str] = None,
                         final_text: Optional[str] = None,
                         conversion_strategy: Optional[str] = None,
                         last_method: Optional[str] = None) -> VerbalTextRecord:
        query = f"""
        INSERT INTO {self.table_name} (
            source_type, node_id, shared_key, source_text,
            rule_text, llm_text, final_text, conversion_strategy, last_conversion_method, updated_at
        ) VALUES (
            'node', %s, NULL, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP
        )
        ON CONFLICT (node_id) DO UPDATE
        SET source_text = EXCLUDED.source_text,
            rule_text = EXCLUDED.rule_text,
            llm_text = EXCLUDED.llm_text,
            final_text = EXCLUDED.final_text,
            conversion_strategy = EXCLUDED.conversion_strategy,
            last_conversion_method = EXCLUDED.last_conversion_method,
            updated_at = CURRENT_TIMESTAMP
        RETURNING *;
        """
        row = self.db.fetch_one(query, (
            node_id, source_text, rule_text, llm_text, final_text,
            conversion_strategy, last_method
        ))
        self.db.commit()
        return VerbalTextRecord.from_row(row)

    def upsert_shared_text(self,
                           shared_key: str,
                           source_text: str,
                           rule_text: Optional[str] = None,
                           llm_text: Optional[str] = None,
                           final_text: Optional[str] = None,
                           conversion_strategy: Optional[str] = None,
                           last_method: Optional[str] = None) -> VerbalTextRecord:
        query = f"""
        INSERT INTO {self.table_name} (
            source_type, node_id, shared_key, source_text,
            rule_text, llm_text, final_text, conversion_strategy, last_conversion_method, updated_at
        ) VALUES (
            'shared', NULL, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP
        )
        ON CONFLICT (shared_key) DO UPDATE
        SET source_text = EXCLUDED.source_text,
            rule_text = EXCLUDED.rule_text,
            llm_text = EXCLUDED.llm_text,
            final_text = EXCLUDED.final_text,
            conversion_strategy = EXCLUDED.conversion_strategy,
            last_conversion_method = EXCLUDED.last_conversion_method,
            updated_at = CURRENT_TIMESTAMP
        RETURNING *;
        """
        row = self.db.fetch_one(query, (
            shared_key, source_text, rule_text, llm_text, final_text,
            conversion_strategy, last_method
        ))
        self.db.commit()
        return VerbalTextRecord.from_row(row)

    def update_final_text_for_node(self, node_id: int, final_text: str) -> VerbalTextRecord:
        query = f"""
        UPDATE {self.table_name}
        SET final_text = %s,
            updated_at = CURRENT_TIMESTAMP,
            last_conversion_method = 'manual'
        WHERE node_id = %s
        RETURNING *;
        """
        row = self.db.fetch_one(query, (final_text, node_id))
        self.db.commit()
        return VerbalTextRecord.from_row(row) if row else self.upsert_node_text(
            node_id=node_id,
            source_text=final_text,
            final_text=final_text,
            conversion_strategy='manual',
            last_method='manual'
        )

    def update_final_text_for_shared(self, shared_key: str, final_text: str) -> VerbalTextRecord:
        query = f"""
        UPDATE {self.table_name}
        SET final_text = %s,
            updated_at = CURRENT_TIMESTAMP,
            last_conversion_method = 'manual'
        WHERE shared_key = %s
        RETURNING *;
        """
        row = self.db.fetch_one(query, (final_text, shared_key))
        self.db.commit()
        return VerbalTextRecord.from_row(row) if row else self.upsert_shared_text(
            shared_key=shared_key,
            source_text=final_text,
            final_text=final_text,
            conversion_strategy='manual',
            last_method='manual'
        )

