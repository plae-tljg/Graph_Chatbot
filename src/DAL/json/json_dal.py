from typing import Dict, List, Set
from src.utils.load_config import load_phone_node_data

class JsonKey:
    NODE_LIST = 'node_list'
    NODE_ID = 'node_id'
    NAME = 'name'
    DESCRIPTION = 'description'
    STANDARD_RESPONSE = 'standard_response'
    ADDITIONAL_RESPONSE = 'additional_response'
    CONFIRMATION_RESPONSE = 'confirmation_response'
    PHONE = 'phone'
    KEYWORDS = 'keywords'
    NODE_TYPE = 'node_type'
    NEXT_NODE = 'next_node'
    RULES = 'rules'

class JsonDAL:
    """JSON数据访问层，用于处理JSON数据的加载和转换"""
    
    @staticmethod
    def get_phone_nodes(json_data: Dict=None) -> List[Dict]:
        """从JSON数据中提取电话节点数据，并转换为规范格式"""
        if json_data is None:
            json_data = load_phone_node_data()
        nodes = []
        
        # 确保json_data包含node_list
        if 'node_list' not in json_data:
            print("警告: JSON数据中没有'node_list'字段")
            return nodes
        
        # 处理每个节点
        for node_id, node_data in json_data[JsonKey.NODE_LIST].items():
            # 跳过不是数字的node_id
            if not node_id.isdigit():
                print(f"警告: 节点ID '{node_id}'不是有效的数字，已跳过")
                continue
            
            # 创建规范化的节点数据
            node = {
                'node_id': int(node_id),
                'name': node_data.get(JsonKey.NAME, ''),
                'description': node_data.get(JsonKey.DESCRIPTION, ''),
                'standard_response': node_data.get(JsonKey.STANDARD_RESPONSE, ''),
                'additional_response': node_data.get(JsonKey.ADDITIONAL_RESPONSE, ''),
                'confirmation_response': node_data.get(JsonKey.CONFIRMATION_RESPONSE, ''),
                'phone': node_data.get(JsonKey.PHONE, ''),
                'keywords': node_data.get(JsonKey.KEYWORDS, []),
                'node_type': node_data.get(JsonKey.NODE_TYPE, '')
            }
            
            nodes.append(node)
        
        return nodes
    
    @staticmethod
    def get_node_edges(json_data: Dict=None) -> List[Dict]:
        """从JSON数据中提取节点之间的关系"""
        if json_data is None:
            json_data = load_phone_node_data()
        edges = []
        
        # 确保json_data包含node_list
        if 'node_list' not in json_data:
            print("警告: JSON数据中没有'node_list'字段")
            return edges
        
        # 获取所有有效的节点ID
        valid_node_ids = set()
        for node_id in json_data[JsonKey.NODE_LIST].keys():
            if node_id.isdigit():
                valid_node_ids.add(int(node_id))
        
        # 处理每个节点的关系
        for node_id, node_data in json_data[JsonKey.NODE_LIST].items():
            if not node_id.isdigit():
                continue
                
            parent_id = int(node_id)
            
            # 获取next_node列表
            next_nodes = node_data.get(JsonKey.NEXT_NODE, [])
            if not next_nodes:
                continue
                
            # 处理每个子节点关系
            for child_node_id in next_nodes:
                if not isinstance(child_node_id, str) or not child_node_id.isdigit():
                    print(f"警告: 子节点ID '{child_node_id}'不是有效的字符串数字，已跳过")
                    continue
                    
                child_id = int(child_node_id)
                
                # 检查子节点是否存在
                if child_id not in valid_node_ids:
                    print(f"警告: 子节点 {child_id} 在JSON中不存在，无法建立与节点 {parent_id} 的关系")
                    continue
                
                # 创建边关系
                edge = {
                    'parent_node_id': parent_id,
                    'child_node_id': child_id
                }
                
                edges.append(edge)
        
        return edges
    
    @staticmethod
    def get_node_ids(json_data: Dict) -> Set[int]:
        """获取JSON数据中所有有效的节点ID"""
        node_ids = set()
        
        if JsonKey.NODE_LIST in json_data:
            for node_id in json_data[JsonKey.NODE_LIST].keys():
                if node_id.isdigit():
                    node_ids.add(int(node_id))
        
        return node_ids 