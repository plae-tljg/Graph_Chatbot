from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from src.DAL.json.json_dal import JsonDAL
from src.DAL.db.db_factory import db_factory

@dataclass
class PhoneNode:
    name: str
    description: str
    standard_response: str
    additional_response: Optional[str] = None
    confirmation_response: Optional[str] = None
    phone: Optional[str] = None
    keywords: Optional[list] = None
    node_type: Optional[str] = None
    node_id: Optional[int] = None
    rules: Optional[List[str]] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PhoneNode':
        """从字典创建 PhoneNode 实例，不自动获取规则
        
        Args:
            data: 包含节点数据的字典
            
        Returns:
            PhoneNode: 新创建的节点实例
        """
        # 使用 get 方法并提供默认值，避免 KeyError
        return cls(
            node_id=data.get('node_id'),
            name=data.get('name', ''),
            description=data.get('description', ''),
            standard_response=data.get('standard_response', ''),
            additional_response=data.get('additional_response'),
            confirmation_response=data.get('confirmation_response'),
            phone=data.get('phone'),
            keywords=data.get('keywords'),
            node_type=data.get('node_type'),
            rules=data.get('rules')  # 直接使用传入的规则数据
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'node_id': self.node_id,
            'name': self.name,
            'description': self.description,
            'standard_response': self.standard_response,
            'additional_response': self.additional_response,
            'confirmation_response': self.confirmation_response,
            'phone': self.phone,
            'keywords': self.keywords,
            'node_type': self.node_type,
            'rules': self.rules if self.rules is not None else []  # 如果规则为 None，返回空列表
        }

class PhoneNodeRepository:
    """处理与phone_nodes表相关的数据操作"""
    
    #region: init
    # ============================================================
    def __init__(self):
        self.db = db_factory.db_connection
        self.table_name = "phone_nodes"
        self.edge_repo = db_factory.node_edge_repo
        self.rule_repo = db_factory.node_rule_repo

    def create_table(self):
        """创建phone_nodes表"""
        query = """
        CREATE TABLE IF NOT EXISTS phone_nodes (
            node_id SERIAL PRIMARY KEY,  -- 使用SERIAL类型自动创建序列并设为默认值
            name VARCHAR(255) NOT NULL,
            description TEXT,
            standard_response TEXT,
            additional_response TEXT,
            confirmation_response TEXT,
            phone VARCHAR(20),
            keywords TEXT[],
            node_type VARCHAR(50)
        )
        """
        try:
            # 确保数据库连接已建立
            if self.db.conn is None or self.db.conn.closed:
                self.db.connect()
            
            self.db.execute(query)
            self.db.commit()
            print(f"phone_nodes表创建SQL执行成功")
            return True
        except Exception as e:
            self.db.rollback()
            print(f"创建phone_nodes表失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    # ============================================================
    #endregion

    #region: get node
    # ============================================================
    def get_node(self, node_id: int=1) -> Optional[PhoneNode]:
        """根据node_id获取单个节点"""
        query = f"SELECT * FROM {self.table_name} WHERE node_id = %s"
        result = self.db.fetch_one(query, (node_id,))
        if result:
            return PhoneNode.from_dict(dict(result))
        return None
    
    def get_all_nodes(self) -> List[PhoneNode]:
        """获取所有节点（按node_id升序返回，確保批處理順序固定）"""
        query = f"SELECT * FROM {self.table_name} ORDER BY node_id ASC"
        results = self.db.fetch_all(query)
        return [PhoneNode.from_dict(dict(row)) for row in results]
    
    def get_child_nodes(self, node_id: int) -> List[PhoneNode]:
        """获取所有子节点"""
        child_ids = self.edge_repo.get_child_nodes(node_id)
        if not child_ids:
            return []
        
        # 构建 IN 查询的占位符
        placeholders = ', '.join(['%s'] * len(child_ids))
        query = f"SELECT * FROM {self.table_name} WHERE node_id IN ({placeholders})"
        results = self.db.fetch_all(query, tuple(child_ids))
        return [PhoneNode.from_dict(dict(row)) for row in results]
    
    def get_child_nodes_with_rules(self, node_id: int, parent_node_id: Optional[int] = None) -> List[PhoneNode]:
        """获取所有子节点，包括每个节点的规则信息
        
        Args:
            node_id: 父节点ID（用于获取子节点）
            parent_node_id: 可选的父节点ID，用于获取针对该父节点的特定规则。
                           如果为None，使用node_id作为parent_node_id（即当前节点作为父节点）
                           如果明确指定，使用指定的parent_node_id
        
        Returns:
            List[PhoneNode]: 包含规则信息的子节点列表
        """
        child_ids = self.edge_repo.get_child_nodes(node_id)
        if not child_ids:
            return []
        
        # 如果没有明确指定parent_node_id，使用node_id（当前节点）作为parent_node_id
        if parent_node_id is None:
            parent_node_id = node_id
        
        # 构建 IN 查询的占位符
        placeholders = ', '.join(['%s'] * len(child_ids))
        query = f"""
        SELECT n.*, 
               COALESCE(
                   (SELECT array_agg(r.rule ORDER BY r.parent_node_id NULLS LAST, r.created_at)
                    FROM node_rules r 
                    WHERE r.node_id = n.node_id 
                      AND (r.parent_node_id = %s OR (r.parent_node_id IS NULL 
                           AND NOT EXISTS (
                               SELECT 1 FROM node_rules r2 
                               WHERE r2.node_id = n.node_id AND r2.parent_node_id = %s
                           )))),
                   ARRAY[]::text[]
               ) as rules
        FROM {self.table_name} n
        WHERE n.node_id IN ({placeholders})
        """
        # 参数：parent_node_id（两次用于子查询），然后是child_ids
        params = tuple([parent_node_id, parent_node_id] + list(child_ids))
        results = self.db.fetch_all(query, params)
        
        # 转换结果，确保规则信息被正确加载
        nodes = []
        for row in results:
            node_data = dict(row)
            # 确保规则字段存在
            if 'rules' not in node_data or node_data['rules'] is None:
                node_data['rules'] = []
            nodes.append(PhoneNode.from_dict(node_data))
        
        return nodes
    
    def get_parent_nodes(self, node_id: int) -> List[PhoneNode]:
        """获取所有父节点"""
        parent_ids = self.edge_repo.get_parent_nodes(node_id)
        if not parent_ids:
            return []
        
        # 构建 IN 查询的占位符
        placeholders = ', '.join(['%s'] * len(parent_ids))
        query = f"SELECT * FROM {self.table_name} WHERE node_id IN ({placeholders})"
        results = self.db.fetch_all(query, tuple(parent_ids))
        return [PhoneNode.from_dict(dict(row)) for row in results]
    # ============================================================
    #endregion

    #region: create or update node
    # ============================================================
    def create_or_update_node(self, node: PhoneNode) -> bool:
        """创建或更新节点，使用 create_node 和 update_node 方法"""
        try:
            if node.node_id is not None:
                # 检查节点是否存在
                existing_node = self.get_node(node.node_id)
                if existing_node:
                    # 如果节点存在，使用 update_node
                    return self.update_node(node)
                else:
                    # 如果节点ID存在但节点不存在，使用 create_node
                    new_id = self.create_node(node)
                    if new_id:
                        node.node_id = new_id
                        return True
                    return False
            else:
                # 如果没有 node_id，使用 create_node
                new_id = self.create_node(node)
                if new_id:
                    node.node_id = new_id
                    return True
                return False
        except Exception as e:
            print(f"创建或更新节点失败: {e}")
            return False
    
    def create_node(self, node: PhoneNode) -> int:
        """创建新节点，返回新创建节点的ID
        
        如果节点有指定的node_id，则使用该ID；否则让数据库自动生成
        """
        # 如果节点有指定的node_id，使用它；否则让数据库自动生成
        if node.node_id is not None:
            query = f"""
            INSERT INTO {self.table_name} (
                node_id, name, description, standard_response, 
                additional_response, confirmation_response, phone,
                keywords, node_type
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING node_id
            """
            params = (
                node.node_id, node.name, node.description, node.standard_response,
                node.additional_response, node.confirmation_response,
                node.phone, node.keywords, node.node_type
            )
        else:
            query = f"""
            INSERT INTO {self.table_name} (
                name, description, standard_response, 
                additional_response, confirmation_response, phone,
                keywords, node_type
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING node_id
            """
            params = (
                node.name, node.description, node.standard_response,
                node.additional_response, node.confirmation_response,
                node.phone, node.keywords, node.node_type
            )
        
        try:
            result = self.db.execute(query, params)
            # 获取新插入记录的ID
            new_id = result.fetchone()['node_id']
            
            if node.rules:
                for rule in node.rules:
                    self.rule_repo.add_rule(new_id, rule, parent_node_id=None)  # 创建节点时，规则默认为通用规则
            
            self.db.commit()
            return new_id
        except Exception as e:
            self.db.rollback()
            print(f"创建节点失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def update_node(self, node: PhoneNode) -> bool:
        """更新节点信息"""
        query = f"""
        UPDATE {self.table_name} SET 
            name = %s, 
            description = %s, 
            standard_response = %s, 
            additional_response = %s, 
            confirmation_response = %s,
            phone = %s,
            keywords = %s,
            node_type = %s
        WHERE node_id = %s
        """
        try:
            self.db.execute(query, (
                node.name, node.description, node.standard_response,
                node.additional_response, node.confirmation_response,
                node.phone, node.keywords, node.node_type,
                node.node_id
            ))
            
            if node.node_id is not None:
                self.rule_repo.delete_all_rules_for_node(node.node_id)
                
                if node.rules:
                    for rule in node.rules:
                        self.rule_repo.add_rule(node.node_id, rule, parent_node_id=None)  # 更新节点时，规则默认为通用规则
            
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"更新节点失败: {e}")
            return False
    
    def delete_node(self, node_id: int) -> bool:
        """删除节点"""
        try:
            self.rule_repo.delete_all_rules_for_node(node_id)
            
            self.edge_repo.delete_all_edges_for_node(node_id)
            
            query = f"DELETE FROM {self.table_name} WHERE node_id = %s"
            self.db.execute(query, (node_id,))
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"删除节点失败: {e}")
            return False
    
    def add_child_node(self, parent_id: int, child_id: int) -> bool:
        """添加子节点关系"""
        try:
            self.edge_repo.create_edge(parent_id, child_id)
            return True
        except Exception as e:
            print(f"添加子节点关系失败: {e}")
            return False
    
    def remove_child_node(self, parent_id: int, child_id: int) -> bool:
        """移除子节点关系"""
        try:
            self.edge_repo.delete_edge(parent_id, child_id)
            return True
        except Exception as e:
            print(f"移除子节点关系失败: {e}")
            return False
    # ============================================================  
    #endregion

    #region: import from json
    # ============================================================
    def import_from_json(self, json_data=None):
        """从JSON数据或默认文件导入节点数据，不处理节点关系"""
        try:
            # 使用JsonDAL提取格式化后的节点数据
            nodes = JsonDAL.get_phone_nodes()
            
            # 打印所有要导入的节点ID，用于调试
            node_ids_in_json = [node['node_id'] for node in nodes]
            print(f"从JSON中提取到 {len(nodes)} 个节点，节点ID: {sorted(node_ids_in_json)}")
            
            # 将所有节点导入数据库
            nodes_count = 0
            failed_nodes = []  # 记录导入失败的节点
            
            for node_data in nodes:
                try:
                    # 创建节点对象
                    phone_node = PhoneNode(
                        node_id=node_data['node_id'],
                        name=node_data['name'],
                        description=node_data['description'],
                        standard_response=node_data['standard_response'],
                        additional_response=node_data['additional_response'],
                        confirmation_response=node_data['confirmation_response'],
                        phone=node_data['phone'],
                        keywords=node_data['keywords'],
                        node_type=node_data['node_type'],
                        rules=node_data.get('rules')
                    )
                    
                    # 插入或更新节点
                    if self.create_or_update_node(phone_node):
                        nodes_count += 1
                    else:
                        failed_nodes.append(node_data['node_id'])
                        print(f"警告: 节点 {node_data['node_id']} ({node_data['name']}) 导入失败 - create_or_update_node 返回 False")
                except Exception as e:
                    failed_nodes.append(node_data['node_id'])
                    print(f"警告: 处理节点 {node_data['node_id']} ({node_data.get('name', '未知')}) 时发生错误: {e}")
                    import traceback
                    traceback.print_exc()
            
            print(f"成功导入 {nodes_count} 个节点")
            if failed_nodes:
                print(f"警告: 以下节点导入失败: {failed_nodes}")
                print("请检查这些节点的数据是否正确")
            
            # 验证关键节点是否存在
            critical_nodes = [58]  # 添加需要特别验证的节点ID
            for node_id in critical_nodes:
                # 检查节点是否在JSON中
                node_in_json = any(n['node_id'] == node_id for n in nodes)
                # 检查节点是否在数据库中
                node = self.get_node(node_id)
                if not node:
                    if node_in_json:
                        print(f"错误: 关键节点 {node_id} 在JSON中存在，但未成功导入到数据库")
                    else:
                        print(f"警告: 关键节点 {node_id} 在JSON中不存在")
                else:
                    print(f"验证: 关键节点 {node_id} ({node.name}) 已成功导入")
            
            # 打印数据库中所有节点的ID，用于调试
            all_db_nodes = self.get_all_nodes()
            db_node_ids = [n.node_id for n in all_db_nodes]
            print(f"数据库中现有 {len(all_db_nodes)} 个节点，节点ID: {sorted(db_node_ids)}")
            
            return True
        except Exception as e:
            self.db.rollback()
            print(f"从JSON导入节点数据失败: {e}")
            return False
    # ============================================================
    #endregion

if __name__ == "__main__":
    test = 2
    try:
        # 创建仓库实例
        repo = PhoneNodeRepository()
        
        if test == 2:
            print(repo.get_child_nodes_with_rules(1))
            print(repo.get_child_nodes(1))
        
        if test == 1:
            # 确保表存在
            if repo.create_table():
                print("phone_nodes 表创建成功或已存在")
            
            
            # 创建测试节点
            test_node = PhoneNode(
                node_id=100,  # 测试使用一个较大的ID
                name="测试节点",
                description="这是一个测试节点",
                standard_response="这是标准回复",
                additional_response="这是额外回复",
                confirmation_response="这是确认回复",
                phone="1234567890",
                keywords=["测试", "关键词"],
                node_type="测试类型"
            )
            
            # 插入节点
            if repo.create_or_update_node(test_node):
                print(f"成功插入测试节点，节点ID: {test_node.node_id}")
                
                # 验证插入的数据
                inserted_node = repo.get_node(test_node.node_id)
                print("插入的节点数据:", inserted_node.to_dict())
                
                # 测试更新节点
                test_node.name = "更新后的测试节点"
                if repo.update_node(test_node):
                    print("节点更新成功")
                    updated_node = repo.get_node(test_node.node_id)
                    print("更新后的节点数据:", updated_node.to_dict())
                
                # 测试删除节点
                if repo.delete_node(test_node.node_id):
                    print(f"节点 {test_node.node_id} 删除成功")
        
    except Exception as e:
        print(f"测试过程中发生错误: {e}") 