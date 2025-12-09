import json
from typing import Dict, List, Any, Tuple
from collections import OrderedDict
from src.DAL.json.json_dal import JsonKey

class JsonNormalizer:
    """JSON数据规范化工具，用于重新分配节点ID"""
    
    @staticmethod
    def normalize_node_ids(input_file: str, output_file: str) -> Tuple[bool, Dict[int, int]]:
        """
        规范化JSON数据中的节点ID，使其连续
        
        Args:
            input_file: 输入JSON文件路径
            output_file: 输出JSON文件路径
            
        Returns:
            Tuple[bool, Dict[int, int]]: (是否成功, 新旧ID映射字典)
        """
        try:
            # 读取原始JSON数据
            with open(input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if JsonKey.NODE_LIST not in data:
                print("错误: JSON数据格式不正确，缺少node_list字段")
                return False, {}
            
            # 获取所有节点ID并排序
            old_ids = sorted([int(id_str) for id_str in data[JsonKey.NODE_LIST].keys()])
            
            # 创建新旧ID映射
            id_mapping = {old_id: new_id for new_id, old_id in enumerate(old_ids, start=1)}
            
            # 创建新的有序节点列表
            new_node_list = OrderedDict()
            # 按照新ID的顺序添加节点
            for new_id in range(1, len(old_ids) + 1):
                # 找到对应的旧ID
                old_id = next(old for old, new in id_mapping.items() if new == new_id)
                old_id_str = str(old_id)
                
                # 复制节点数据
                node_data = data[JsonKey.NODE_LIST][old_id_str].copy()
                
                # 更新next_node中的ID
                if JsonKey.NEXT_NODE in node_data:
                    node_data[JsonKey.NEXT_NODE] = [
                        str(id_mapping[int(next_id)]) 
                        for next_id in node_data[JsonKey.NEXT_NODE]
                    ]
                
                # 使用新ID作为键添加到有序字典中
                new_node_list[str(new_id)] = node_data
            
            # 创建新的JSON数据
            new_data = {
                JsonKey.NODE_LIST: new_node_list
            }
            
            # 保存新的JSON数据
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(new_data, f, ensure_ascii=False, indent=4)
            
            print(f"成功规范化节点ID:")
            print(f"- 原始节点数: {len(old_ids)}")
            print(f"- 新ID范围: 1-{len(old_ids)}")
            print(f"- 新旧ID映射已保存")
            
            # 打印一些示例映射
            print("\n示例ID映射:")
            for old_id in old_ids[:5]:  # 只显示前5个映射
                print(f"  {old_id} -> {id_mapping[old_id]}")
            if len(old_ids) > 5:
                print("  ...")
            
            return True, id_mapping
            
        except Exception as e:
            print(f"规范化JSON数据失败: {e}")
            return False, {}
    
    @staticmethod
    def validate_normalized_json(file_path: str) -> bool:
        """
        验证规范化后的JSON数据
        
        Args:
            file_path: JSON文件路径
            
        Returns:
            bool: 验证是否通过
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if JsonKey.NODE_LIST not in data:
                print("错误: JSON数据格式不正确，缺少node_list字段")
                return False
            
            # 获取所有节点ID
            node_ids = [int(id_str) for id_str in data[JsonKey.NODE_LIST].keys()]
            
            # 检查ID是否连续
            expected_ids = set(range(1, len(node_ids) + 1))
            actual_ids = set(node_ids)
            
            if expected_ids != actual_ids:
                missing_ids = expected_ids - actual_ids
                extra_ids = actual_ids - expected_ids
                print("错误: 节点ID不连续")
                if missing_ids:
                    print(f"- 缺失的ID: {sorted(missing_ids)}")
                if extra_ids:
                    print(f"- 多余的ID: {sorted(extra_ids)}")
                return False
            
            # 检查next_node引用
            for node_id, node_data in data[JsonKey.NODE_LIST].items():
                if JsonKey.NEXT_NODE in node_data:
                    for next_id in node_data[JsonKey.NEXT_NODE]:
                        if int(next_id) not in actual_ids:
                            print(f"错误: 节点 {node_id} 引用了不存在的节点 {next_id}")
                            return False
            
            print("验证通过: JSON数据格式正确，节点ID连续")
            return True
            
        except Exception as e:
            print(f"验证JSON数据失败: {e}")
            return False

if __name__ == "__main__":
    # 示例用法
    input_file = "data/exported_phone_node.json"
    output_file = "data/normalized_phone_node.json"
    
    # 规范化节点ID
    success, id_mapping = JsonNormalizer.normalize_node_ids(input_file, output_file)
    
    if success:
        # 验证规范化后的数据
        JsonNormalizer.validate_normalized_json(output_file)
        
        print("\n使用说明:")
        print("1. 使用规范化后的JSON文件 (normalized_phone_node.json) 重新导入数据")
        print("2. 如果需要参考原始ID，可以使用id_mapping字典")
        print("3. 建议在导入前备份原始数据") 