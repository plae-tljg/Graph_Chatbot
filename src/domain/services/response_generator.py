#! /usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能电话导航系统 - 响应生成模块

该模块提供统一的响应生成功能，负责根据不同的导航状态和节点类型生成相应的响应消息。
可同时服务于机械导航和AI导航。
"""

from typing import Tuple
from src.domain.entities.phone_menu_node import PhoneMenuNode
from src.utils.logger import get_logger

class ResponseGenerator:
    """
    ResponseGenerator类负责生成各种类型的响应消息，
    包括成功导航、确认请求、联系请求、帮助信息等。
    """
    
    def __init__(self):
        """初始化响应生成器"""
        self.logger = get_logger(__name__)
    
    def create_success_response(self, node: PhoneMenuNode) -> Tuple[bool, str]:
        """创建成功导航的响应
        
        Args:
            node: 导航目标节点
            
        Returns:
            Tuple[bool, str]: (True, 响应消息)
        """
        # 构建响应消息
        welcome_message = node.standard_response or f"欢迎来到 {node.name}"
        additional_info = node.additional_response or f"我们可以为您提供 {node.description}"
        
        # 检查是否为联系人节点，如果是则添加电话号码信息
        if node.node_type == "contact_request":
            phone_info = f"联系电话: {node.phone}"
            contact_prompt = "是否需要我们的专人联系您提供进一步咨询？（请回答 '是' 或 '否'）"
            structured_response = f"{welcome_message}\n\n{additional_info}\n\n{phone_info}\n\n{contact_prompt}"
        else:
            structured_response = f"{welcome_message}\n\n{additional_info}"
        
        self.logger.debug(f"导航成功: 当前节点={node.name}")
        return True, structured_response
    
    def create_confirmation_response(self, node: PhoneMenuNode) -> Tuple[bool, str]:
        """创建需要用户确认的响应
        
        Args:
            node: 待确认的目标节点
            
        Returns:
            Tuple[bool, str]: (True, 确认提示)
        """
        if node.node_type == "contact_request":
            # 针对联系人节点的确认提示
            node_intro = f"您正在导航到 {node.name}"
            service_info = node.standard_response or f"此服务提供 {node.description}"
            phone_info = f"联系电话: {node.phone}"
            contact_prompt = "是否需要我们的专人联系您提供进一步咨询？（请回答 '是' 或 '否'）"
            
            return True, f"{node_intro}\n\n{service_info}\n\n{phone_info}\n\n{contact_prompt}"
        
        # 构建确认提示
        confirmation_response = node.confirmation_response or f"您是否要导航到 {node.name}? (请回答 '是' 或 '否')"
        welcome_response = node.standard_response or f"导航到 {node.name}"
        additional_response = node.additional_response or f"在这里您可以了解关于 {node.description} 的信息"
        
        # 构建结构化响应
        structured_confirmation = f"{welcome_response}\n\n{additional_response}"
        if node.phone != "":
            phone_response = f"联系电话: {node.phone}"
            structured_confirmation = f"{structured_confirmation}\n\n{phone_response}"
        
        structured_confirmation = f"{structured_confirmation}\n\n{confirmation_response}"
        
        self.logger.debug(f"需要用户确认: 目标节点={node.name}")
        return True, structured_confirmation
    
    def create_contact_confirmed_response(self, node: PhoneMenuNode) -> Tuple[bool, str]:
        """创建联系人节点确认成功后的响应
        
        Args:
            node: 联系人节点

        Returns:
            Tuple[bool, str]: (True, 响应消息)
        """
        # 构建响应消息
        welcome_message = f"欢迎来到 {node.name}"
        phone_info = f"联系电话: {node.phone}"
        service_info = f"我们可以为您提供 {node.description}"
        contact_prompt = "是否需要我们的专人联系您提供进一步咨询？（请回答 '是' 或 '否'）"
        
        structured_response = f"{welcome_message}\n\n{service_info}\n\n{phone_info}\n\n{contact_prompt}"
        
        self.logger.debug(f"导航到联系节点: 当前节点={node.name}")
        return True, structured_response
    
    def create_make_contact_response(self, node: PhoneMenuNode) -> Tuple[bool, str]:
        """创建用户确认联系请求后的响应
        
        Args:
            node: 联系人节点
            
        Returns:
            Tuple[bool, str]: (True, 响应消息)
        """
        # 构建响应消息
        phone_info = f"联系电话: {node.phone}"
        confirmation_success = "谢谢您的确认，我们已记录您的联系需求。"
        contact_info = "我们的专人将尽快与您联系，为您提供更详细的咨询服务。"
        
        structured_response = f"{confirmation_success}\n\n{contact_info}\n\n{phone_info}"
        
        return True, structured_response
    
    def create_contact_with_return_response(self, node: PhoneMenuNode) -> Tuple[bool, str]:
        """创建用户确认联系请求并返回根节点的响应
        
        Args:
            node: 联系人节点
            
        Returns:
            Tuple[bool, str]: (True, 响应消息)
        """
        # 构建响应消息
        phone_info = f"联系电话: {node.phone}"
        confirmation_success = "谢谢您的确认，我们已记录您的联系需求。"
        contact_info = "我们的专人将尽快与您联系，为您提供更详细的咨询服务。"
        return_info = "已为您返回至主菜单，您可以继续查询其他服务。"
        
        structured_response = f"{confirmation_success}\n\n{contact_info}\n\n{phone_info}\n\n{return_info}"
        
        self.logger.info(f"用户确认联系请求后返回主菜单")
        return True, structured_response
    
    def create_contact_cancelled_response(self, node: PhoneMenuNode) -> Tuple[bool, str]:
        """创建用户取消联系请求的响应"""
        cancel_message = f"您已取消与 {node.name} 的联系需求。"
        guidance = "如需其他协助，请告诉我您的新需求或返回主菜单选择其他服务。"
        return True, f"{cancel_message}\n\n{guidance}"
    
    def create_help_message(self, current_node: PhoneMenuNode, query: str = None) -> Tuple[bool, str]:
        """创建帮助信息
        
        Args:
            current_node: 当前节点
            query: 无法处理的用户输入(可选)
            
        Returns:
            Tuple[bool, str]: (False, 帮助信息)
        """
        # 获取可用选项
        available_options = ", ".join(
            [f"{key}: {current_node.children_immediate_dict[key].name}" 
             for key in current_node.children_immediate_dict]
        )
        
        # 构建帮助消息
        help_message = []
        
        if query:
            help_message.append(f"抱歉，我无法理解您的查询 '{query}'。")
        else:
            help_message.append(f"抱歉，无法确定您的查询意图。")
            
        help_message.append(f"您当前位于 '{current_node.name}' 菜单。")
        
        if available_options:
            help_message.append(f"可用选项有: {available_options}")
        
        help_message.append("您也可以输入 '0' 返回主菜单，或 '*' 返回上一级。")
        help_message.append("请尝试使用菜单选项或明确指出您想了解的信息。")
        help_message.append("示例问题：")
        help_message.append("1. 我想要了解产品咨询")
        help_message.append("2. 我想要联系技术支持")
        help_message.append("3. 我想要查询订单服务")
        
        self.logger.debug(f"提供帮助信息")
        return False, "\n".join(help_message)
    
    def create_navigation_result(self, success: bool, message: str) -> Tuple[bool, str]:
        """创建一般导航结果的响应
        
        Args:
            success: 导航是否成功
            message: 导航消息
            
        Returns:
            Tuple[bool, str]: (success, message)
        """
        return success, message
    
    def create_error_response(self, error_message: str) -> Tuple[bool, str]:
        """创建错误响应
        
        Args:
            error_message: 错误消息
            
        Returns:
            Tuple[bool, str]: (False, 错误消息)
        """
        return False, error_message 