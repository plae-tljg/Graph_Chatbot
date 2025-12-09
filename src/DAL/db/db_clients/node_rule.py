from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from src.DAL.db.db_factory import db_factory

@dataclass
class NodeRule:
    rule_id: Optional[int] = None
    node_id: int = None
    parent_node_id: Optional[int] = None  # 如果指定，表示这是针对特定父节点的规则；如果为NULL，则是通用规则
    rule: str = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NodeRule':
        return cls(
            rule_id=data.get('rule_id'),
            node_id=data['node_id'],
            parent_node_id=data.get('parent_node_id'),
            rule=data['rule'],
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at')
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'rule_id': self.rule_id,
            'node_id': self.node_id,
            'parent_node_id': self.parent_node_id,
            'rule': self.rule,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

class NodeRuleRepository:
    """处理与node_rules表相关的数据操作"""
    
    def __init__(self):
        self.db = db_factory.db_connection
        self.table_name = "node_rules"

    def create_table(self):
        """创建node_rules表"""
        # 读取并执行SQL文件
        try:
            with open('src/DAL/db/db_clients/create_tables/sql/create_node_rules.sql', 'r') as f:
                query = f.read()
            self.db.execute(query)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"创建node_rules表失败: {e}")
            return False

    def get_rules_for_node(self, node_id: int, parent_node_id: Optional[int] = None) -> List[NodeRule]:
        """获取指定节点的规则
        
        Args:
            node_id: 规则应用的节点（用户所在的节点）
            parent_node_id: 可选的父节点ID。如果指定，优先返回针对该父节点的特定规则；
                          如果为None，返回通用规则（parent_node_id为NULL的规则）
        
        Returns:
            List[NodeRule]: 规则列表。如果有特定规则，只返回特定规则；否则返回通用规则
        """
        if parent_node_id is not None:
            # 优先查找特定父节点的规则
            query = f"""
            SELECT * FROM {self.table_name} 
            WHERE node_id = %s AND parent_node_id = %s 
            ORDER BY created_at
            """
            results = self.db.fetch_all(query, (node_id, parent_node_id))
            if results:
                # 如果找到特定规则，只返回特定规则
                return [NodeRule.from_dict(dict(row)) for row in results]
        
        # 如果没有特定规则，返回通用规则（parent_node_id为NULL）
        query = f"""
        SELECT * FROM {self.table_name} 
        WHERE node_id = %s AND parent_node_id IS NULL 
        ORDER BY created_at
        """
        results = self.db.fetch_all(query, (node_id,))
        return [NodeRule.from_dict(dict(row)) for row in results]

    def get_all_rules_for_node(self, node_id: int) -> List[NodeRule]:
        """获取指定节点的所有规则（包括通用规则和特定规则）
        
        Args:
            node_id: 规则应用的节点
        
        Returns:
            List[NodeRule]: 所有规则列表，包括通用规则和特定规则
        """
        query = f"""
        SELECT * FROM {self.table_name} 
        WHERE node_id = %s 
        ORDER BY parent_node_id NULLS FIRST, created_at
        """
        results = self.db.fetch_all(query, (node_id,))
        return [NodeRule.from_dict(dict(row)) for row in results]

    def add_rule(self, node_id: int, rule: str, parent_node_id: Optional[int] = None) -> Optional[int]:
        """为节点添加新规则
        
        Args:
            node_id: 规则应用的节点（用户所在的节点）
            rule: 规则内容
            parent_node_id: 可选的父节点ID。如果指定，创建针对该父节点的特定规则；
                          如果为None，创建通用规则
        
        Returns:
            Optional[int]: 新创建的规则ID，失败返回None
        """
        query = f"""
        INSERT INTO {self.table_name} (node_id, parent_node_id, rule)
        VALUES (%s, %s, %s)
        RETURNING rule_id
        """
        try:
            result = self.db.execute(query, (node_id, parent_node_id, rule))
            new_id = result.fetchone()['rule_id']
            self.db.commit()
            return new_id
        except Exception as e:
            self.db.rollback()
            print(f"添加规则失败: {e}")
            return None

    def update_rule(self, rule_id: int, rule: str, parent_node_id: Optional[int] = None) -> bool:
        """更新规则内容和父节点ID
        
        Args:
            rule_id: 规则ID
            rule: 规则内容
            parent_node_id: 可选的父节点ID。如果指定，更新为针对该父节点的特定规则；
                          如果为None，更新为通用规则
        """
        query = f"""
        UPDATE {self.table_name}
        SET rule = %s, parent_node_id = %s
        WHERE rule_id = %s
        """
        try:
            self.db.execute(query, (rule, parent_node_id, rule_id))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"更新规则失败: {e}")
            return False

    def delete_rule(self, rule_id: int) -> bool:
        """删除规则"""
        query = f"DELETE FROM {self.table_name} WHERE rule_id = %s"
        try:
            self.db.execute(query, (rule_id,))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"删除规则失败: {e}")
            return False

    def delete_all_rules_for_node(self, node_id: int, parent_node_id: Optional[int] = None) -> bool:
        """删除节点的所有规则
        
        Args:
            node_id: 规则应用的节点
            parent_node_id: 可选的父节点ID。如果指定，只删除针对该父节点的规则；
                          如果为None，删除该节点的所有规则（包括通用和特定规则）
        
        Returns:
            bool: 删除是否成功
        """
        if parent_node_id is not None:
            query = f"DELETE FROM {self.table_name} WHERE node_id = %s AND parent_node_id = %s"
            params = (node_id, parent_node_id)
        else:
            query = f"DELETE FROM {self.table_name} WHERE node_id = %s"
            params = (node_id,)
        
        try:
            self.db.execute(query, params)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"删除节点规则失败: {e}")
            return False 