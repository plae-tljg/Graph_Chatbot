#! /usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能电话导航系统 - 核心单元模块

该模块提供电话菜单导航系统的核心功能，
包括 PhoneMenuNode 类，用于表示呼叫流程中的一个节点。
"""

from typing import List, Dict, Optional, Union, Tuple, Any
from src.utils.logger import get_logger
from src.utils.load_config import get_llm_provider
from src.utils.lazy_property import lazy_property  # 假设存在这个装饰器，如果不存在需要添加
from src.DAL.db.db_factory import DBFactory
from src.models.llm.llm_factory import LLMAdapterFactory
from src.DAL.json.constants.prompt_template import PromptTemplate
from src.DAL.json.node_prompt_helper import NodePromptHelper
from src.DAL.db.db_clients.phone_node import PhoneNode  # 添加PhoneNode的导入

DB_Factory = DBFactory()

class PhoneMenuNode:
    """菜单节点类，表示呼叫流程中的一个节点"""

    # 定义类变量作为根节点引用
    _root_node = None
    _logger = get_logger(f"phone_menu_node")

    #region: 初始化
    # ============================================================
    def __init__(self, node_id: int=1, debug: bool=False, llm_provider: str=None, training_mode: bool=True):
        self.logger = get_logger(f"{__name__}")
        self.node_id: int = node_id
        self.debug: bool = debug
        self.training_mode: bool = training_mode
        self.llm_provider: str = llm_provider if llm_provider else get_llm_provider()
        self.llm_adapter = LLMAdapterFactory.get_llm_adapter(self.llm_provider, training_mode=self.training_mode)
        
        # 防止递归创建根节点
        if node_id == 1 and PhoneMenuNode._root_node is None:
            self.root_node = self
            PhoneMenuNode._root_node = self
        elif node_id != 1:
            # 非根节点时获取根节点引用
            self.root_node = PhoneMenuNode._root_node if PhoneMenuNode._root_node else PhoneMenuNode(training_mode=self.training_mode)
        
        self.node_repo = DB_Factory.phone_node_repo
        self.edge_repo = DB_Factory.node_edge_repo
        self.rule_repo = DB_Factory.node_rule_repo
        self.node_prompt_helper = NodePromptHelper(node_id)
        self.root_node_prompt_helper = NodePromptHelper()
        self._user_input = ""
        self._user_confirmation = False
        self._next_node_id: int = node_id
        self._node_data = None  # 缓存节点数据

    @staticmethod
    def get_node(node_id: int=1, training_mode: bool=True) -> 'PhoneMenuNode':
        """获取指定节点ID的菜单节点
        
        参数:
            node_id: 节点ID，默认为1(根节点)
            training_mode: 是否启用训练模式
            
        返回:
            PhoneMenuNode: 菜单节点实例
        """
        try:
            PhoneMenuNode._logger.debug(f"获取节点: node_id={node_id}")
            return PhoneMenuNode(node_id, training_mode=training_mode)
        except Exception as e:
            PhoneMenuNode._logger.error(f"获取节点失败: node_id={node_id}, 错误: {e}", exc_info=True)
            # 如果失败，返回根节点
            return PhoneMenuNode(1, training_mode=training_mode) if node_id != 1 else None
    
    def get_child(self, child_id: Union[str, int]) -> Optional['PhoneMenuNode']:
        """获取指定ID的子节点"""
        try:
            # 确保ID为整数
            actual_id = int(child_id) if isinstance(child_id, str) else child_id
            
            if not self.edge_repo.check_edge_exists(self.node_id, actual_id):
                self.logger.debug(f"子节点不存在: parent_id={self.node_id}, child_id={actual_id}")
                return None
            else:
                self.logger.debug(f"获取子节点: parent_id={self.node_id}, child_id={actual_id}")
                return PhoneMenuNode(actual_id, training_mode=self.training_mode)
            
        except Exception as e:
            self.logger.error(f"获取子节点时发生错误: node_id={self.node_id}, child_id={child_id}, 错误: {e}", exc_info=True)
            return None
    # ============================================================
    #endregion

    #region: 节点属性, purely data for this node directly from db
    '''
    # 1. node_data_db: data for this node directly from db, without those ai prompt thing
    # 2. info: info for this node directly from callflow.json
    # 3. node_type: type of this node
    # 4. map: map for this node
    # 5. map_reverse: reverse map for this node
    # 6. children_immediate: immediate children for this node
    # 7. standard_response: standard response for this node
    # 8. additional_response: additional response for this node
    # 9. confirmation_response: confirmation response for this node
    '''
    # ============================================================
    @lazy_property
    def node_data_db(self) -> dict:
        """获取节点完整数据"""
        node = self.node_repo.get_node(self.node_id)
        if node:
            return node.to_dict()
        return {}
    
    @lazy_property
    def info(self) -> Dict[str, str]:
        """获取节点基本信息"""
        if not self.node_data_db:
            return {'name': '', 'description': ''}
        return {
            'name': self.node_data_db.get('name', ''),
            'description': self.node_data_db.get('description', '')
        }
    
    @lazy_property
    def name(self) -> str:
        """获取节点名称"""
        return self.node_data_db.get('name', '')
    
    @lazy_property
    def description(self) -> str:
        """获取节点描述"""
        return self.node_data_db.get('description', '')
    
    @lazy_property
    def phone(self) -> str:
        """获取节点电话号码"""
        return self.node_data_db.get('phone', '')
    
    @lazy_property
    def node_type(self) -> str:
        """获取节点类型"""
        return self.node_data_db.get('node_type', '')
    
    @lazy_property
    def children_immediate(self) -> Dict[str, Dict]:
        """获取直接子节点"""
        return self.edge_repo.get_child_nodes(self.node_id)
    
    @lazy_property
    def children_immediate_info(self) -> List[PhoneNode]:
        """获取所有子节点信息"""
        return self.node_repo.get_child_nodes(self.node_id)
    
    @lazy_property
    def children_immediate_dict(self) -> Dict[int, PhoneNode]:
        """获取所有子节点信息，以node_id为键的字典形式"""
        nodes = self.children_immediate_info
        return {node.node_id: node for node in nodes} if nodes else {}
    
    @lazy_property
    def map(self) -> Dict[str, int]:
        """获取所有子节点名称到ID的映射"""
        name_to_id_map = {}
        for node in self.children_immediate_info:
            name = node.name
            if name:
                name_to_id_map[name] = node.node_id
        return name_to_id_map
    
    @lazy_property
    def map_reverse(self) -> Dict[int, str]:
        """获取节点ID到节点名称的反向映射"""
        id_to_name_map = {}
        for node in self.children_immediate_info:
            name = node.name
            if name:
                id_to_name_map[node.node_id] = name
        return id_to_name_map
    
    @lazy_property
    def map_global(self) -> Dict[str, Dict]:
        """获取所有子节点"""
        return self.root_node.map
    
    @lazy_property
    def keywords(self) -> List[str]:
        """获取节点关键词"""
        return self.node_data_db.get('keywords', [])
    
    @lazy_property
    def standard_response(self) -> str:
        """获取节点标准回复"""
        return self.node_data_db.get('standard_response', '')
    
    @lazy_property
    def additional_response(self) -> str:
        """获取节点附加回复"""
        return self.node_data_db.get('additional_response', '')
    
    @lazy_property
    def confirmation_response(self) -> str:
        """获取节点确认回复"""
        return self.node_data_db.get('confirmation_response', '')
    # ============================================================
    #endregion

    #region: 节点属性, LLM相关
    # ============================================================
    #navigation downward:
    @lazy_property
    def prompt(self) -> str:
        """获取节点提示，这部分可能需要根据实际业务逻辑补充"""
        return self.node_prompt_helper.prepare_prompt()
    
    @lazy_property
    def grammar(self) -> str:
        """获取节点语法，这部分可能需要根据实际业务逻辑补充"""
        return self.node_prompt_helper.prepare_grammar()
    
    @lazy_property
    def system_prompt(self) -> str:
        """获取节点系统提示"""
        return self.node_prompt_helper.prepare_system_prompt()
    
    #reconfirm:
    @lazy_property
    def reconfirm_prompt(self) -> str:
        """获取节点选项提示"""
        return self.node_prompt_helper.prepare_reconfirm_yes_no_prompt()
    
    @lazy_property
    def reconfirm_grammar(self) -> str:
        """获取节点选项语法"""
        return self.node_prompt_helper.prepare_reconfirm_yes_no_grammar()
    
    @lazy_property
    def reconfirm_system_prompt(self) -> str:
        """获取节点选项系统提示"""
        return self.node_prompt_helper.prepare_reconfirm_yes_no_system_prompt()
    
    #global navigation:
    @lazy_property
    def global_navigation_prompt(self) -> str:
        """获取节点全局导航提示"""
        return self.root_node_prompt_helper.prepare_prompt()
    
    @lazy_property
    def global_navigation_grammar(self) -> str:
        """获取节点全局导航语法"""
        return self.root_node_prompt_helper.prepare_grammar()
    
    @lazy_property
    def global_navigation_system_prompt(self) -> str:
        """获取节点全局导航系统提示"""
        return self.root_node_prompt_helper.prepare_system_prompt()
    # ============================================================
    #endregion

    #region: 用户设置方法
    # ============================================================
    def set_user_input(self, input_text: str) -> None:
        """设置用户的自由格式输入"""
        self._user_input = input_text
    
    def set_user_confirmation(self, confirmed: bool) -> None:
        """设置用户的确认回复"""
        self._user_confirmation = confirmed
    
    def set_next_node(self, node_id: str) -> None:
        """设置下一个节点的名称或ID, 用于重定向记录"""
        self._next_node_id = node_id
    
    @property
    def user_confirmation(self) -> bool:
        """获取用户确认状态"""
        return self._user_confirmation
    
    def replace_prompt_template(self, prompt_template: str, user_prompt: str, original_query: str = None, asr_suggestions: List[str] = None) -> str:
        """替换提示模板中的变量
        
        参数:
            prompt_template: 提示模板
            user_prompt: 用户查询（校正后）
            original_query: 原始ASR查询（如果与校正后不同）
            asr_suggestions: ASR候选建议列表
        """
        return PromptTemplate.replace_prompt_template(prompt_template, user_prompt, original_query=original_query, asr_suggestions=asr_suggestions)
    
    def replace_template_with_context(self, prompt_template: str, context: str) -> str:
        """替换提示模板中的上下文"""
        return PromptTemplate.replace_template_with_context(prompt_template, context)
    
    def validate_contact_request(self, query: str, ai_result: str) -> bool:
        """验证联系请求"""
        return PromptTemplate.validate_contact_request(query, ai_result)
    
    def is_unrelated_response(self, response: str) -> bool:
        """检查是否是无关响应"""
        return PromptTemplate.is_unrelated_response(response)
    
    def is_repeat_response(self, response: str) -> bool:
        """检查是否是重复播放响应"""
        return PromptTemplate.is_repeat_response(response)
    
    def validate_reconfirm_yes_no(self, prompt: str, ai_result: str) -> bool:
        """验证确认响应"""
        return PromptTemplate.validate_reconfirm_yes_no(prompt, ai_result)
    # ============================================================
    #endregion
    
    #region: 验证方法
    # ============================================================
    def check_contact_type(self) -> bool:
        """检查节点是否为联系类型"""
        return PromptTemplate.check_contact_type(self.node_type)
    
    def check_has_subnode(self) -> bool:
        """检查节点是否有子节点"""
        return bool(self.children_immediate)
    # ============================================================
    #endregion

    #region: 输出和表示方法
    # ============================================================
    def __str__(self) -> str:
        """节点的字符串表示"""
        return f"{self.node_id}: {self.name}"
    
    def get_info(self) -> Dict:
        """获取节点的详细信息"""
        return {
            'id': self.node_id,
            'name': self.name,
            'description': self.description,
            'phone': self.phone,
            'node_type': self.node_type,
            'children': self.children_immediate
        }
    
    def to_dict(self) -> Dict:
        """将节点转换为字典表示, 用于前端渲染"""
        return {
            **self.info,
            'standard_response': self.standard_response,
            'additional_response': self.additional_response,
            'confirmation_response': self.confirmation_response,
            'keywords': self.keywords,
        }

    def _format_response_data(self) -> tuple[List[str], str, str, str]:
        """格式化节点响应数据, 返回 (关键词列表, 标准回复, 附加回复, 确认提示)"""
        # 确保标准回复不为空
        standard_response = self.standard_response
        if not standard_response:
            standard_response = f"欢迎来到 {self.name}"
        
        # 确保附加回复不为空
        additional_response = self.additional_response
        if not additional_response:
            additional_response = f"我们可以提供有关{self.description}的信息"
        
        # 确保确认提示不为空
        confirmation_response = self.confirmation_response
        if not confirmation_response:
            confirmation_response = f"您是否要导航到 {self.name}? (请回答 '是' 或 '否')"
            
        return self.keywords, standard_response, additional_response, confirmation_response
    # ============================================================
    #endregion

    #region: 跳转及LLM方法
    # ============================================================
    def query_llm(self, prompt: str='', grammar: str='', system_prompt: str='') -> Tuple[Any, Any, Any]:
        """查询LLM，返回 (响应, 发送时间, 接收时间)"""
        from datetime import datetime
        from src.utils.load_config import get_llm_temperature_config
        
        if self.debug:
            self.logger.debug(f"发送LLM查询:\n提示词: {prompt}\n语法: {grammar}\n系统提示: {system_prompt}")
        
        # 记录发送时间
        prompt_sent_at = datetime.now()
        
        # 使用默认temperature，不再区分分类任务
        temp_config = get_llm_temperature_config()
        temperature = temp_config.get("default_temperature", 0.7)
        
        # 不再传递grammar，始终传递None（保持接口兼容性）
        response = self.llm_adapter.query(
            query=prompt, 
            grammar=None,  # Grammar功能已禁用，不再使用
            system_prompt=system_prompt,
            temperature=temperature
        )
        
        # 记录接收时间
        response_received_at = datetime.now()
        
        # 记录训练数据
        if self.training_mode:
            self.llm_adapter._log_training_data(
                system_prompt=system_prompt,
                user_prompt=prompt,
                assistant_response=response
            )
        
        if self.debug:
            self.logger.debug(f"LLM响应: {response}")
        
        return response, prompt_sent_at, response_received_at
    # ============================================================
    #endregion

if __name__ == "__main__":
    node = PhoneMenuNode(6)
    print(node.get_child(7))
    print(node.check_has_subnode())
    print(node.info)
    print(node.phone)
    print(node.node_type)
    print(node.children_immediate_info)
    print(node.children_immediate_dict)