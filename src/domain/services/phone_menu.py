#! /usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能电话导航系统 - 核心单元模块

該模組提供電話菜單導航系統的核心功能，
包括 PhoneMenu 類，用於構建和導航電話菜單樹。
"""
from typing import List, Optional, Tuple, Union, Dict, Any
from src.domain.entities.phone_menu_node import PhoneMenuNode
from src.domain.services.phone_menu_node_navigation import NavigationStrategy, SUCCESS_RESULT
from src.domain.constants.navigation_strategy import NavigationConstants
from src.utils.logger import get_logger

class PhoneMenu:
    """電話菜單類，用於管理電話導航系統的菜單結構和導航邏輯"""
    #region: initialization
    # ============================================================
    def __init__(self, root_node: PhoneMenuNode = None, debug: bool = False,
                 training_mode: bool = False, navigator: Any = None):
        self.logger = get_logger(f"{__name__}")
        self.debug = debug
        self.training_mode = training_mode
        self.current_node = None
        self.root_node = None
        self.history = []
        self.navigation_strategy = None
        self.last_navigation_result = None
        self.navigator = navigator
        
        try:
            self.root_node = root_node if root_node else PhoneMenuNode.get_node(training_mode=self.training_mode)
            if not self.reset():
                raise Exception("初始化菜单失败：无法重置到根节点")
        except Exception as e:
            self.logger.error(f"初始化菜单失败: {e}", exc_info=True)
            raise

    def reset(self) -> bool:
        """重置導航到根菜單
        
        完全重置導航狀態：將當前節點設置為根節點，並清空歷史記錄
        
        Returns:
            bool: 操作是否成功
        """
        try:
            if not self.root_node:
                self.logger.error("重置失败：根节点未初始化")
                return False
                
            self.current_node = self.root_node
            self.history = [self.root_node]
            self.navigation_strategy = None
            self.last_navigation_result = None

            if self.debug:
                self.logger.debug(f"初始化電話菜單:根節點={self.root_node.node_id}")
            if self.training_mode:
                self.logger.info("训练模式已启用，将记录对话数据")
            return True
        except Exception as e:
            self.logger.error(f"重置菜单状态失败: {e}", exc_info=True)
            return False
    # ============================================================
    #endregion

    #region: navigation strategy, mechanical navigation
    # ============================================================
    def _create_navigation_strategy(self, user_prompt: str, original_query: str = None, asr_suggestions: List[str] = None) -> NavigationStrategy:
        """創建導航策略
        
        Args:
            user_prompt: 用戶查詢（校正後）
            original_query: 原始ASR查詢（如果與校正後不同）
            asr_suggestions: ASR校正候選建議列表
        """
        if self.debug:
            self.logger.debug(f"create_navigation_strategy - 創建導航策略: 用戶提示={user_prompt}, 當前節點={self.current_node.node_id}")
        
        try:
            strategy = NavigationStrategy(
                self.current_node,
                user_prompt,
                original_query=original_query,
                asr_suggestions=asr_suggestions,
                debug=self.debug,
                training_mode=self.training_mode,
                navigator=getattr(self, "navigator", None)
            )
            self.navigation_strategy = strategy
            return strategy
        except Exception as e:
            self.logger.error(f"创建导航策略异常: {e}", exc_info=True)
            raise
    
    def navigate_to(self, node_id: int) -> Tuple[bool, str]:
        """導航到指定ID的子節點 directly, return (success, message)"""
        current_node_name = self.current_node.name
        if self.debug:
            self.logger.info(f"Try to navigate from '{current_node_name}' to '{node_id}'")
            
        try:
            # 正常導航邏輯
            # 嘗試獲取子節點
            child_node = self.current_node.get_child(node_id)

            if not child_node:
                error_msg = f"在 '{current_node_name}' 找不到子節點: {node_id}"
                self.logger.warning(f"導航失敗: {error_msg}")
                return False, error_msg
                
            # 導航成功，更新狀態
            self.current_node = child_node
            
            # 更新歷史記錄
            self.add_to_history(child_node)
            
            success_msg = f"已從 '{current_node_name}' 導航至: '{child_node.name}'"
            self.logger.info(f"導航成功: {success_msg}")
            return True, success_msg
        except Exception as e:
            self.logger.error(f"导航异常: {e}", exc_info=True)
            return False, f"导航过程中发生错误: {str(e)}"
    
    def process_query(self, query: str, ai_returned_key: Union[str, int] = None) -> Tuple[bool, str]:
        """處理用戶查詢，支持快捷導航操作 for mechanical navigation
        
        Args:
            query: 用戶輸入
            ai_returned_key: AI分析返回的子節點鍵
            
        Returns:
            Tuple: (成功標誌, 響應消息)
        """
        # 使用AI返回的鍵進行導航
        if ai_returned_key:
            return self.navigate_to(ai_returned_key)
            
        # 默認情況：提供幫助信息
        return self._create_help_message(query)
    # ============================================================
    #endregion

    #region: navigation, auxiliary navigation
    # ============================================================
    def add_to_history(self, node: PhoneMenuNode) -> None:
        """將節點添加到歷史記錄中，避免重複添加
        
        Args:
            node: 要添加到歷史記錄的節點
        """
        # 避免重複添加到歷史記錄
        if not self.history or self.history[-1] != node:
            self.history.append(node)
        
    def node_navigation(self, user_prompt: str, original_query: str = None,
                        asr_suggestions: List[str] = None,
                        phone_request_allowed: bool = True) -> Tuple[PhoneMenuNode, str, str, str]:
        """根據用戶輸入執行導航，並在成功時更新當前節點
        
        Args:
            user_prompt: 用戶查詢（校正後）
            original_query: 原始ASR查詢（如果與校正後不同）
            asr_suggestions: ASR校正候選建議列表
        """
        try:
            self.logger.debug(f"執行節點導航, 用戶輸入: '{user_prompt}'")
            self.navigation_strategy = self._create_navigation_strategy(
                user_prompt, original_query=original_query, asr_suggestions=asr_suggestions)
            navigation_result = self.navigation_strategy.navigate(phone_request_allowed=phone_request_allowed)
            self.last_navigation_result = navigation_result

            node, status, *_ = navigation_result
            if status == SUCCESS_RESULT and node:
                self.current_node = node
                self.add_to_history(node)

            return navigation_result
        except Exception as e:
            self.logger.error(f"導航處理異常: {e}", exc_info=True)
            import traceback
            traceback.print_exc()
            return self.current_node, NavigationConstants.Result.FAILED, NavigationConstants.Strategy.NAVIGATION_FAILED, self.current_node.phone
    # ============================================================
    #endregion

    #region: navigation, auxiliary method
    # ============================================================
    def _create_help_message(self, query: str) -> Tuple[bool, str]:
        """創建幫助信息
        
        Args:
            query: 無法處理的用戶輸入
            
        Returns:
            Tuple: (False, 幫助信息)
        """
        # 獲取可用選項
        try:
            available_options = ", ".join(
                [f"{key}: {self.current_node.children_immediate_dict[key].get('name', '')}" 
                 for key in self.current_node.children_immediate]
            )
            
            # 構建幫助消息
            help_message = [
                f"抱歉，我无法理解您的查询 '{query}'。",
                f"您当前位于 '{self.current_node.info['name']}' 菜单。"
            ]
            
            if available_options:
                help_message.append(f"可用选项有: {available_options}")
            
            help_message.append("您也可以输入 '0' 返回主菜单，或 '*' 返回上一级。")
                
            return False, "\n".join(help_message)
        except Exception as e:
            self.logger.error(f"创建帮助消息异常: {e}", exc_info=True)
            return False, f"抱歉，系统处理您的请求时遇到问题。请稍后再试或联系客服。"
    # ============================================================
    #endregion

    #region: 信息獲取與系統控制
    # ============================================================
    def get_current_info(self) -> Dict[str, Any]:
        """獲取當前節點信息"""
        try:
            if not self.current_node:
                self.logger.error("获取当前节点信息失败：当前节点未初始化")
                return {"error": "菜单未正确初始化"}
            return self.current_node.get_info()
        except Exception as e:
            self.logger.error(f"获取当前节点信息失败: {e}", exc_info=True)
            return {"error": f"获取节点信息时发生错误: {str(e)}"}
    
    def get_next_node_info(self) -> Dict[str, Any]:
        """為兼容保留的接口，目前返回當前節點信息"""
        return self.get_current_info()
        
    def get_tree(self) -> Dict[str, Any]:
        """獲取整個菜單樹的結構"""
        return {} if not self.root_node else self.root_node.to_dict()
        
    def return_to_root_preserve_history(self) -> Tuple[bool, str]:
        """返回根節點但保留歷史記錄
        
        與reset()不同，此方法不會清除歷史記錄
        用於聯繫請求確認後返回根節點的情況
        
        Returns:
            Tuple[bool, str]: (成功標誌, 成功消息)
        """
        if not self.root_node:
            return False, "根節點未初始化"
            
        try:
            old_node = self.current_node
            self.current_node = self.root_node
            
            # 更新歷史記錄
            self.add_to_history(self.root_node)
            
            success_msg = f"已从 '{old_node.info['name']}' 返回主菜单，并保留历史记录"
            self.logger.info(f"返回主菜單並保留歷史記錄: {success_msg}")
            return True, success_msg
        except Exception as e:
            self.logger.error(f"返回根节点异常: {e}", exc_info=True)
            return False, f"返回主菜单时出现错误: {str(e)}"
    # ============================================================
    #endregion
    
    #region: 顯示與字符串表示
    # ============================================================
    def __str__(self) -> str:
        """菜單的字符串表示"""
        if not self.current_node:
            return "菜单未初始化"
            
        # 基本信息
        result = [
            f"当前位置: {self.current_node.name}", 
            f"描述: {self.current_node.description}",
            f"联系电话: {self.current_node.phone}"
        ]            
        return "\n".join(result)
    
    # ============================================================
    #endregion
