from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from src.DAL.db.db_factory import db_factory

@dataclass
class NodeExampleAnswer:
    example_id: Optional[int] = None
    node_id: int = None
    input_text: str = None  # 输入/查询文本（如："苹果手机"）
    output_text: str = None  # 输出/答案文本（如："查询苹果手机价格"）
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NodeExampleAnswer':
        return cls(
            example_id=data.get('example_id'),
            node_id=data['node_id'],
            input_text=data.get('input_text', ''),
            output_text=data.get('output_text', ''),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at')
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'example_id': self.example_id,
            'node_id': self.node_id,
            'input_text': self.input_text,
            'output_text': self.output_text,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    def get_formatted_example(self) -> str:
        """获取格式化的示例字符串，用于向后兼容"""
        if self.input_text and self.output_text:
            return f"{self.input_text} → {self.output_text}"
        elif self.output_text:
            return self.output_text
        return ""

class NodeExampleAnswerRepository:
    """处理与node_example_answers表相关的数据操作"""
    
    def __init__(self):
        self.db = db_factory.db_connection
        self.table_name = "node_example_answers"

    def create_table(self):
        """创建node_example_answers表"""
        # 读取并执行SQL文件
        try:
            with open('src/DAL/db/db_clients/create_tables/sql/create_node_example_answers.sql', 'r', encoding='utf-8') as f:
                query = f.read()
            self.db.execute(query)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"创建node_example_answers表失败: {e}")
            return False

    def get_example_answers_for_node(self, node_id: int) -> List[NodeExampleAnswer]:
        """获取指定节点的所有示例答案"""
        query = f"SELECT * FROM {self.table_name} WHERE node_id = %s ORDER BY created_at"
        results = self.db.fetch_all(query, (node_id,))
        return [NodeExampleAnswer.from_dict(dict(row)) for row in results]

    def add_example_answer(self, node_id: int, input_text: str, output_text: str) -> Optional[int]:
        """为节点添加新示例答案"""
        query = f"""
        INSERT INTO {self.table_name} (node_id, input_text, output_text)
        VALUES (%s, %s, %s)
        RETURNING example_id
        """
        try:
            result = self.db.execute(query, (node_id, input_text, output_text))
            new_id = result.fetchone()['example_id']
            self.db.commit()
            return new_id
        except Exception as e:
            self.db.rollback()
            print(f"添加示例答案失败: {e}")
            return None

    def update_example_answer(self, example_id: int, input_text: str, output_text: str) -> bool:
        """更新示例答案内容"""
        query = f"""
        UPDATE {self.table_name}
        SET input_text = %s, output_text = %s
        WHERE example_id = %s
        """
        try:
            self.db.execute(query, (input_text, output_text, example_id))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"更新示例答案失败: {e}")
            return False

    def delete_example_answer(self, example_id: int) -> bool:
        """删除示例答案"""
        query = f"DELETE FROM {self.table_name} WHERE example_id = %s"
        try:
            self.db.execute(query, (example_id,))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"删除示例答案失败: {e}")
            return False

    def delete_all_example_answers_for_node(self, node_id: int) -> bool:
        """删除节点的所有示例答案"""
        query = f"DELETE FROM {self.table_name} WHERE node_id = %s"
        try:
            self.db.execute(query, (node_id,))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"删除节点示例答案失败: {e}")
            return False

    def get_all_example_answers(self) -> List[NodeExampleAnswer]:
        """获取所有示例答案"""
        query = f"SELECT * FROM {self.table_name} ORDER BY node_id, created_at"
        results = self.db.fetch_all(query)
        return [NodeExampleAnswer.from_dict(dict(row)) for row in results]

