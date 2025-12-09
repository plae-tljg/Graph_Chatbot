#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
训练数据生成工具

该工具用于生成训练数据，包括：
1. 生成 chat_template.json 文件，包含每个节点的系统提示词
2. 生成用户查询列表，用于后续手动添加助手回复
3. 合并生成最终的训练数据文件
"""

import json
import os
from typing import List, Dict, Optional
from src.utils.logger import get_logger
from src.DAL.db.db_factory import DBFactory
from src.DAL.json.node_prompt_helper import NodePromptHelper

class TrainingDataGenerator:
    def __init__(self):
        self.logger = get_logger(__name__)
        self.db_factory = DBFactory()
        self.phone_node_repo = self.db_factory.phone_node_repo
        self.node_edge_repo = self.db_factory.node_edge_repo
        
    def get_all_nodes(self) -> List[Dict]:
        """获取所有节点信息"""
        try:
            nodes = self.phone_node_repo.get_all_nodes()
            return [node.to_dict() for node in nodes]
        except Exception as e:
            self.logger.error(f"获取节点信息失败: {e}", exc_info=True)
            return []
            
    def generate_chat_templates(self, output_file: str = "data/training/chat_template.json") -> None:
        """生成聊天模板文件
        
        Args:
            output_file: 输出文件路径
        """
        try:
            templates = {}
            nodes = self.get_all_nodes()
            
            for node in nodes:
                node_id = node['node_id']
                prompt_helper = NodePromptHelper(node_id)
                
                # 获取系统提示词
                system_prompt = prompt_helper.prepare_system_prompt()
                
                # 获取语法规则
                grammar = prompt_helper.prepare_grammar()
                
                # 获取节点信息
                node_info = {
                    'name': node['name'],
                    'description': node['description'],
                    'node_type': node['node_type'],
                    'system_prompt': system_prompt,
                    'grammar': grammar
                }
                
                templates[str(node_id)] = node_info
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # 写入文件
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(templates, f, ensure_ascii=False, indent=2)
                
            self.logger.info(f"聊天模板已生成: {output_file}")
            
        except Exception as e:
            self.logger.error(f"生成聊天模板失败: {e}", exc_info=True)
            raise
            
    def generate_user_queries(self, output_file: str = "data/training/user_queries.json") -> None:
        """生成用户查询列表
        
        注意：这是一个通用模板，您需要根据实际的业务场景修改查询模板和变量。
        当前模板基于通用的客服系统场景（产品咨询、技术支持、订单服务等）。
        
        Args:
            output_file: 输出文件路径
        """
        try:
            # 这里可以定义一些查询模板和变体
            # 注意：您需要根据实际的业务场景修改这些模板
            query_templates = {
                '产品咨询': [
                    "我想了解{产品}的功能",
                    "请问{产品}的价格是多少",
                    "帮我查询一下{产品}的规格",
                    "我需要了解{产品}的详细信息",
                    "{产品}有什么特点"
                ],
                '技术支持': [
                    "我的{产品}出现了问题",
                    "请问{产品}如何使用",
                    "帮我解决{产品}的故障",
                    "我需要{产品}的技术支持",
                    "{产品}无法正常工作"
                ],
                '订单查询': [
                    "我想查询我的订单状态",
                    "请问订单{订单号}的详情",
                    "帮我查看一下订单信息",
                    "我需要查询历史订单",
                    "订单什么时候能送达"
                ],
                '账户管理': [
                    "我想修改账户信息",
                    "请问如何重置密码",
                    "帮我查询账户余额",
                    "我需要管理我的账户",
                    "账户登录出现问题"
                ]
            }
            
            # 产品/服务名称列表（示例数据）
            # 注意：您需要根据实际业务修改这些数据
            products = [
                "产品A",
                "产品B",
                "产品C",
                "服务A",
                "服务B"
            ]
            
            # 生成查询列表
            queries = []
            
            # 生成产品咨询查询
            for product in products:
                for template in query_templates['产品咨询']:
                    query = template.format(产品=product)
                    queries.append({
                        'type': '产品咨询',
                        'query': query,
                        'variables': {'产品': product}
                    })
            
            # 生成技术支持查询
            for product in products:
                for template in query_templates['技术支持']:
                    query = template.format(产品=product)
                    queries.append({
                        'type': '技术支持',
                        'query': query,
                        'variables': {'产品': product}
                    })
            
            # 生成订单查询（不需要产品变量）
            for template in query_templates['订单查询']:
                queries.append({
                    'type': '订单查询',
                    'query': template,
                    'variables': {}
                })
            
            # 生成账户管理查询（不需要产品变量）
            for template in query_templates['账户管理']:
                queries.append({
                    'type': '账户管理',
                    'query': template,
                    'variables': {}
                })
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # 写入文件
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(queries, f, ensure_ascii=False, indent=2)
                
            self.logger.info(f"用户查询列表已生成: {output_file}")
            
        except Exception as e:
            self.logger.error(f"生成用户查询列表失败: {e}", exc_info=True)
            raise

    def merge_training_data(self, 
                          template_file: str = "data/training/chat_template.json",
                          query_file: str = "data/training/user_queries.json",
                          output_file: str = "data/training/generated_training_data.jsonl") -> None:
        """合并模板和查询，生成最终的训练数据文件
        
        Args:
            template_file: 聊天模板文件路径
            query_file: 用户查询文件路径
            output_file: 输出文件路径
        """
        try:
            # 读取模板文件
            with open(template_file, 'r', encoding='utf-8') as f:
                templates = json.load(f)
            
            # 读取查询文件
            with open(query_file, 'r', encoding='utf-8') as f:
                queries = json.load(f)
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # 打开输出文件
            with open(output_file, 'w', encoding='utf-8') as f:
                # 遍历每个查询
                for query in queries:
                    # 根据查询类型选择对应的模板
                    # 这里需要根据实际情况选择合适的模板
                    # 暂时使用第一个模板作为示例
                    template = templates['1']  # 这里需要根据实际情况选择模板
                    
                    # 构建训练数据
                    training_data = {
                        "messages": [
                            {
                                "role": "system",
                                "content": template['system_prompt']
                            },
                            {
                                "role": "user",
                                "content": query['query']
                            },
                            {
                                "role": "assistant",
                                "content": ""  # 留空，等待手动填写
                            }
                        ]
                    }
                    
                    # 写入文件，每行一条数据
                    f.write(json.dumps(training_data, ensure_ascii=False) + '\n')
            
            self.logger.info(f"训练数据已生成: {output_file}")
            print(f"\n训练数据已生成到: {output_file}")
            print("请手动填写每条数据中的 assistant 回复内容")
            
        except Exception as e:
            self.logger.error(f"生成训练数据失败: {e}", exc_info=True)
            raise

def main():
    """主函数"""
    try:
        generator = TrainingDataGenerator()
        
        # 生成聊天模板
        generator.generate_chat_templates()
        
        # 生成用户查询列表
        generator.generate_user_queries()
        
        # 合并生成训练数据
        generator.merge_training_data()
        
        print("\n训练数据生成完成！")
        print("1. 聊天模板已生成到: data/training/chat_template.json")
        print("2. 用户查询列表已生成到: data/training/user_queries.json")
        print("3. 训练数据已生成到: data/training/generated_training_data.jsonl")
        print("\n接下来您可以：")
        print("1. 查看 chat_template.json 中的系统提示词")
        print("2. 查看 user_queries.json 中的用户查询")
        print("3. 在 generated_training_data.jsonl 中手动填写每条数据的 assistant 回复内容")
        
    except Exception as e:
        print(f"生成训练数据时发生错误: {e}")

if __name__ == "__main__":
    main() 