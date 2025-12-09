from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from src.DAL.json.json_dal import JsonDAL
from src.DAL.db.db_factory import db_factory

@dataclass
class NodeEdge:
    """表示节点之间的关系"""
    parent_node_id: int       # 父节点ID
    child_node_id: int        # 子节点ID
    id: Optional[int] = None  # 主键ID，允许为空让数据库自动生成
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NodeEdge':
        return cls(
            parent_node_id=data['parent_node_id'],
            child_node_id=data['child_node_id'],
            id=data.get('id')
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'parent_node_id': self.parent_node_id,
            'child_node_id': self.child_node_id
        }

class NodeEdgeRepository:
    """处理节点间关系数据的访问操作"""
    
    def __init__(self):
        self.db = db_factory.db_connection
        self.table_name = "node_edges"
    
    #region: 创建表
    # ============================================================
    def create_table(self):
        """创建node_edges表"""
        query = """
        CREATE TABLE IF NOT EXISTS node_edges (
            id SERIAL PRIMARY KEY,
            parent_node_id INTEGER NOT NULL,
            child_node_id INTEGER NOT NULL,
            FOREIGN KEY (parent_node_id) REFERENCES phone_nodes (node_id),
            FOREIGN KEY (child_node_id) REFERENCES phone_nodes (node_id),
            CONSTRAINT unique_parent_child UNIQUE (parent_node_id, child_node_id)
        )
        """
        try:
            self.db.execute(query)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"创建node_edges表失败: {e}")
            return False
    # ============================================================
    #endregion

    #region: 获取节点关系
    # ============================================================
    def get_all_edges(self) -> List[NodeEdge]:
        """获取所有的节点关系"""
        query = f"SELECT * FROM {self.table_name}"
        results = self.db.fetch_all(query)
        return [NodeEdge.from_dict(dict(row)) for row in results]
    
    def get_child_nodes(self, parent_node_id: int) -> List[int]:
        """获取指定父节点的所有子节点ID"""
        query = f"SELECT child_node_id FROM {self.table_name} WHERE parent_node_id = %s"
        results = self.db.fetch_all(query, (parent_node_id,))
        return [row['child_node_id'] for row in results]
    
    def get_parent_nodes(self, child_node_id: int) -> List[int]:
        """获取指定子节点的所有父节点ID"""
        query = f"SELECT parent_node_id FROM {self.table_name} WHERE child_node_id = %s"
        results = self.db.fetch_all(query, (child_node_id,))
        return [row['parent_node_id'] for row in results]
    
    def check_edge_exists(self, parent_node_id: int, child_node_id: int) -> bool:
        """检查指定节点关系是否存在"""
        query = f"SELECT COUNT(*) FROM {self.table_name} WHERE parent_node_id = %s AND child_node_id = %s"
        result = self.db.fetch_one(query, (parent_node_id, child_node_id))
        return result['count'] > 0
    # ============================================================
    #endregion

    #region: 创建节点关系
    # ============================================================
    def create_edge(self, parent_node_id: int, child_node_id: int) -> Optional[int]:
        """创建节点间的关系，返回新创建的边ID"""
        # 首先检查是否已存在此边
        check_query = f"""
        SELECT id FROM {self.table_name} 
        WHERE parent_node_id = %s AND child_node_id = %s
        """
        
        try:
            result = self.db.fetch_one(check_query, (parent_node_id, child_node_id))
            if result:
                # 已存在此边，直接返回ID
                return result['id']
            
            # 不存在，插入新边
            insert_query = f"""
            INSERT INTO {self.table_name} (parent_node_id, child_node_id)
            VALUES (%s, %s)
            RETURNING id
            """
            result = self.db.execute(insert_query, (parent_node_id, child_node_id))
            self.db.commit()
            row = result.fetchone()
            return row['id'] if row else None
        except Exception as e:
            self.db.rollback()
            print(f"创建节点关系失败: {e}")
            return None
    # ============================================================
    #endregion

    #region: 删除节点关系
    # ============================================================
    def delete_edge(self, parent_node_id: int, child_node_id: int) -> bool:
        """删除节点间的关系"""
        query = f"DELETE FROM {self.table_name} WHERE parent_node_id = %s AND child_node_id = %s"
        try:
            self.db.execute(query, (parent_node_id, child_node_id))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"删除节点关系失败: {e}")
            return False
    
    def delete_all_edges_for_node(self, node_id: int) -> bool:
        """删除与指定节点相关的所有边"""
        query = f"""
        DELETE FROM {self.table_name} 
        WHERE parent_node_id = %s OR child_node_id = %s
        """
        try:
            self.db.execute(query, (node_id, node_id))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"删除节点相关关系失败: {e}")
            return False
    # ============================================================
    #endregion


    #region: 从JSON导入节点关系数据
    # ============================================================
    def import_from_json(self, json_data=None):
        """从JSON数据或默认文件导入节点关系数据"""
        try:
            # 使用JsonDAL提取格式化后的节点关系数据
            edges = JsonDAL.get_node_edges()
            
            # 获取所有已存在的节点ID
            phone_node_repo = db_factory.phone_node_repo
            all_nodes = phone_node_repo.get_all_nodes()
            existing_node_ids = {node.node_id for node in all_nodes}
            
            # 创建节点间的关系
            print(f"开始处理 {len(edges)} 个节点关系")
            edges_count = 0
            failed_edges = []  # 记录导入失败的边
            
            for edge in edges:
                parent_id = edge['parent_node_id']
                child_id = edge['child_node_id']
                
                # 验证节点是否存在
                if parent_id not in existing_node_ids:
                    print(f"警告: 父节点 {parent_id} 不存在，跳过此关系")
                    failed_edges.append((parent_id, child_id))
                    continue
                    
                if child_id not in existing_node_ids:
                    print(f"警告: 子节点 {child_id} 不存在，跳过此关系")
                    failed_edges.append((parent_id, child_id))
                    continue
                
                # 创建关系
                edge_id = self.create_edge(parent_id, child_id)
                if edge_id:
                    edges_count += 1
                else:
                    failed_edges.append((parent_id, child_id))
                    print(f"警告: 创建关系 {parent_id} -> {child_id} 失败")
            
            print(f"成功导入 {edges_count} 个节点关系")
            if failed_edges:
                print(f"警告: 以下关系导入失败: {failed_edges}")
                print("请检查这些关系的节点是否存在")
            
            return True
            
        except Exception as e:
            self.db.rollback()
            print(f"从JSON导入节点关系数据失败: {e}")
            return False
    # ============================================================
    #endregion
