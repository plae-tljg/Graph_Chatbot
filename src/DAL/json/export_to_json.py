import json
from typing import Dict, List, Any, Optional
from src.DAL.db.db_clients.phone_node import PhoneNodeRepository
from src.DAL.db.db_clients.node_edge import NodeEdgeRepository
from src.DAL.db.db_clients.node_rule import NodeRuleRepository
from src.DAL.db.db_clients.node_example_answer import NodeExampleAnswerRepository
from src.DAL.db.db_clients.verbal_text import VerbalTextRepository
from src.DAL.json.json_dal import JsonKey

class JsonExporter:
    """JSON数据导出工具，用于将数据库中的数据导出为JSON格式"""
    
    @staticmethod
    def export_to_json(output_file_path: str = "data/exported_phone_node.json") -> bool:
        """
        将数据库中的节点和关系数据导出为JSON格式，并保存到指定文件
        
        Args:
            output_file_path: 输出文件路径，默认为"data/exported_phone_node.json"
            
        Returns:
            bool: 导出成功返回True，否则返回False
        """
        try:
            # 初始化存储库
            node_repo = PhoneNodeRepository()
            edge_repo = NodeEdgeRepository()
            rule_repo = NodeRuleRepository()
            example_answer_repo = NodeExampleAnswerRepository()
            
            # 获取所有节点、关系和规则
            all_nodes = node_repo.get_all_nodes()
            all_edges = edge_repo.get_all_edges()
            
            # 构建JSON结构
            json_data = {"node_list": {}}
            
            # 处理节点数据
            for node in all_nodes:
                # 将节点ID转换为字符串作为键
                node_id_str = str(node.node_id)
                
                # 查找该节点的所有子节点ID
                child_ids = edge_repo.get_child_nodes(node.node_id)
                # 将子节点ID转换为字符串列表
                next_node = [str(child_id) for child_id in child_ids] if child_ids else []
                
                # 获取节点的所有规则（包括通用规则和特定规则）
                node_rules = rule_repo.get_all_rules_for_node(node.node_id)
                # 导出规则，支持新格式（包含 parent_node_id）和旧格式（向后兼容）
                # 新格式：{"rule": "规则内容", "parent_node_id": null 或 数字}
                # 如果只有通用规则，使用旧格式（字符串数组）以保持向后兼容
                if node_rules:
                    # 检查是否只有通用规则
                    has_specific_rules = any(r.parent_node_id is not None for r in node_rules)
                    if has_specific_rules:
                        # 有新格式：包含 parent_node_id
                        rules = [
                            {
                                "rule": r.rule,
                                "parent_node_id": r.parent_node_id
                            } for r in node_rules
                        ]
                    else:
                        # 只有通用规则：使用旧格式（字符串数组）以保持向后兼容
                        rules = [r.rule for r in node_rules]
                else:
                    rules = []
                
                # 获取节点的所有示例答案
                node_example_answers = example_answer_repo.get_example_answers_for_node(node.node_id)
                example_answers = [
                    {
                        'input_text': ea.input_text,
                        'output_text': ea.output_text
                    } for ea in node_example_answers
                ] if node_example_answers else []
                
                # 构建节点数据结构
                node_data = {
                    JsonKey.NAME: node.name or "",
                    JsonKey.DESCRIPTION: node.description or "",
                    JsonKey.PHONE: node.phone or "",
                    JsonKey.NODE_TYPE: node.node_type or "",
                    JsonKey.KEYWORDS: node.keywords or [],
                    JsonKey.STANDARD_RESPONSE: node.standard_response or "",
                    JsonKey.ADDITIONAL_RESPONSE: node.additional_response or "",
                    JsonKey.CONFIRMATION_RESPONSE: node.confirmation_response or "",
                    JsonKey.NEXT_NODE: next_node or [],
                    "rules": rules,
                    "example_answers": example_answers
                }
                
                # 将节点数据添加到JSON结构中
                json_data[JsonKey.NODE_LIST][node_id_str] = node_data
            
            # 追加口语化文本的备份
            verbal_repo = VerbalTextRepository()
            records = verbal_repo.get_all_records()
            json_data["verbal_texts"] = [rec.to_dict() for rec in records]
            
            # 将JSON数据写入文件
            with open(output_file_path, 'w', encoding='utf-8') as file:
                json.dump(json_data, file, ensure_ascii=False, indent=4)
            
            print(f"成功导出 {len(all_nodes)} 个节点、{len(all_edges)} 个关系和规则数据到文件 {output_file_path}")
            return True
            
        except Exception as e:
            print(f"导出JSON数据失败: {e}")
            return False


if __name__ == "__main__":
    # 执行导出操作的示例
    JsonExporter.export_to_json()
    