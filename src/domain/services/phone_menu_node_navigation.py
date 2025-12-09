#! /usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能电话导航系统 - 核心单元模块

該模組提供電話菜單導航系統的核心功能，
包括 NavigationStrategy 類，用於實現電話菜單導航的邏輯。
"""
from typing import List, Optional, Any
from src.utils.logger import get_logger
from src.domain.entities.phone_menu_node import PhoneMenuNode
from src.domain.constants.navigation_strategy import NavigationConstants

# 为了向后兼容，保留这些常量（但建议使用 NavigationConstants.Result.*）
SUCCESS_RESULT = NavigationConstants.Result.SUCCESS
FAILED_RESULT = NavigationConstants.Result.FAILED
REDIRECT_RESULT = NavigationConstants.Result.REDIRECT

class NavigationStrategy:
    """
    NavigationStrategy is a class that contains the logic for the navigation of the phone menu node.
    It is responsible for the navigation of the phone menu node, including the phone navigation, downward navigation, and global navigation.
    """
    #region: initialization
    # ============================================================
    def __init__(self, node: PhoneMenuNode=None, user_prompt: str=None, original_query: str=None,
                 asr_suggestions: Optional[List[str]]=None, debug: bool = False,
                 training_mode: bool = False, navigator: Optional[Any] = None):
        # Note that current node is the node that the user is currently at, not to be changed, changes are focused on next node
        self.logger = get_logger(f"{__name__}")
        self.debug: bool = debug
        self.training_mode: bool = training_mode
        self.current_node: PhoneMenuNode = node if node else PhoneMenuNode(training_mode=self.training_mode)
        self.user_prompt: str = user_prompt
        self.original_query: str = original_query  # 原始ASR查询
        self.asr_suggestions: List[str] = asr_suggestions or []  # ASR候选建议列表
        self.navigator = navigator
        
        if self.debug:
            self.logger.debug(f"初始化導航策略: 當前節點={node.node_id, node.name}, 用戶提示={user_prompt}")
        if self.training_mode:
            self.logger.info("训练模式已启用，将记录对话数据")
        
        # 使用常量定义（仅用于参考/日志）
        self.node_type_name_list = [
            NavigationConstants.NodeTypeName.ORDINARY_NODE,
            NavigationConstants.NodeTypeName.CONTACT_NODE
        ]
        self.navigation_result_name_list = [
            NavigationConstants.ResultName.SUCCESS,
            NavigationConstants.ResultName.FAILED,
            NavigationConstants.ResultName.REDIRECT_TO_CONTACT
        ]
        self.navigation_type_name_list = [
            NavigationConstants.Strategy.PHONE_NAVIGATION,
            NavigationConstants.Strategy.DOWNWARD_NAVIGATION,
            NavigationConstants.Strategy.GLOBAL_NAVIGATION,
            NavigationConstants.Strategy.NAVIGATION_FAILED
        ]

        self.reset()

    def reset(self):
        """重置導航策略狀態"""
        if self.debug:
            self.logger.debug("重置導航策略狀態")
        self.next_node: PhoneMenuNode = self.current_node
        self.analyzed_context: str = ""
        self.current_node_type: str = self.current_node.node_type
        self.next_node_type: str = self.current_node_type

        # attributes for navigation, proceed means attributes of next node
        try:
            self.proceed_prompt_template: str = self.next_node.prompt
            self.proceed_grammar: str = self.next_node.grammar
            self.proceed_system_prompt: str = self.next_node.system_prompt

            # attributes for global navigation
            self.global_navigation_prompt_template: str = self.current_node.global_navigation_prompt
            self.global_navigation_grammar: str = self.current_node.global_navigation_grammar
            self.global_navigation_system_prompt: str = self.current_node.global_navigation_system_prompt
        except Exception as e:
            self.logger.error(f"初始化导航模板失败: {e}", exc_info=True)
            raise

    def update_user_prompt(self, user_prompt: str):
        """更新用戶提示"""
        if self.debug:
            self.logger.debug(f"更新用戶提示: {user_prompt}")
        
        self.user_prompt = user_prompt

    def _record_llm_prompt(self, prompt: str, system_prompt: str, grammar: str,
                            llm_result: Any, prompt_type: str, 
                            prompt_sent_at=None, response_received_at=None) -> None:
        """记录LLM提示用于日志"""
        if not self.navigator:
            return
        self.navigator.record_llm_prompt(
            prompt=prompt,
            system_prompt=system_prompt,
            grammar=grammar,
            response=llm_result,
            prompt_type=prompt_type,
            llm_provider=getattr(self.next_node, "llm_provider", None),
            prompt_sent_at=prompt_sent_at,
            response_received_at=response_received_at
        )
    # ============================================================
    #endregion

    #region: navigation methods
    # ============================================================
    def navigate(self, max_retry_attempt: int = 1, intermediate_result = None, phone_request_allowed: bool = True) -> tuple[PhoneMenuNode, str, str, str]:
        """主導航流程，先嘗試電話/向下導航，失敗後嘗試全局導航, return (next_node, success/failed, navigation_type, phone_result)"""
        try:
            self.logger.debug(f"開始執行導航流程, 當前節點={self.current_node.node_id}")
            
            # 如果有中间结果（比如global_navigation已经执行过）
            if intermediate_result is not None:
                node, status, strategy, phone = intermediate_result
                self.logger.debug(f"收到中间结果: node_id={node.node_id}, name={node.name}, status={status}, strategy={strategy}")
                
                # 如果global_navigation失败，直接返回失败结果，不再尝试其他导航
                if status == FAILED_RESULT:
                    self.logger.debug(f"全局導航失敗，返回失敗結果")
                    return intermediate_result
                
                # 如果global_navigation成功，更新next_node为返回的节点，然后继续尝试向下导航
                if status == SUCCESS_RESULT:
                    self.logger.debug(f"全局導航成功，導航到節點 {node.node_id}，繼續嘗試向下導航")
                    self.next_node = node
                    self.proceed_prompt_template = node.prompt
                    self.proceed_grammar = node.grammar
                    self.proceed_system_prompt = node.system_prompt
                    # 保存global_navigation的结果，如果向下导航失败，返回这个结果
                    global_nav_result = intermediate_result
                    # 继续执行下面的向下导航逻辑
                else:
                    # 其他状态，直接返回
                    return intermediate_result
            
            # 1. 先嘗試電話導航(針對聯繫請求類型)
            if self.next_node.check_contact_type() and phone_request_allowed:
                phone_result = self.phone_navigation(self.user_prompt)
                if phone_result[1] == SUCCESS_RESULT:
                    if self.debug:  
                        self.logger.debug(f"電話導航成功")
                    return phone_result
            
            # 2. 嘗試向下導航（僅限非 contact_request 且確實有子節點的情況）
            can_attempt_downward = self.next_node.check_has_subnode()
            downward_failed = False
            if can_attempt_downward:
                self.logger.debug(f"節點有子節點，嘗試向下導航")
                downward_result = self.downward_navigation(self.user_prompt)
                if downward_result[1] == SUCCESS_RESULT:
                    if self.debug:
                        self.logger.debug(f"向下導航成功")
                    return downward_result
                else:
                    downward_failed = True
            else:
                if self.debug:
                    self.logger.debug("節點無子節點，跳過向下導航")
            
            # 3. 如果前面的導航都失敗，嘗試全局導航（只在第一次调用时，不是从global_navigation递归调用时）
            # 優化：在根節點上，全局導航等同於向下導航，如果向下導航已失敗或沒有子節點，則跳過全局導航以避免冗餘
            is_root_node = self.current_node.node_id == 1
            if is_root_node and (downward_failed or not can_attempt_downward):
                self.logger.debug(f"當前節點為根節點且向下導航已失敗或無子節點，全局導航等同於向下導航，跳過全局導航以避免冗餘")
                # 直接返回向下導航的失敗結果（如果有嘗試過）或當前節點的失敗結果
                if can_attempt_downward and downward_failed:
                    return downward_result
                else:
                    # 如果沒有子節點，返回失敗
                    return self.current_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.current_node.phone
            
            if max_retry_attempt > 0 and intermediate_result is None:
                if self.debug:
                    self.logger.debug(f"嘗試全局導航")
                global_nav_result = self.global_navigation(self.user_prompt)
                self.logger.debug(f"全局導航結果: node_id={global_nav_result[0].node_id}, status={global_nav_result[1]}, strategy={global_nav_result[2]}")
                # 如果全局导航失败，直接返回失败结果，不再递归调用
                if global_nav_result[1] == FAILED_RESULT:
                    self.logger.debug(f"全局導航失敗，直接返回失敗結果")
                    return global_nav_result
                # 如果全局导航成功，递归调用以尝试从新节点向下导航
                return self.navigate(
                    max_retry_attempt - 1,
                    global_nav_result,
                    phone_request_allowed=phone_request_allowed
                )
            
            # 4. 如果global_navigation成功但向下导航失败，返回global_navigation的结果
            if intermediate_result is not None:
                node, status, strategy, phone = intermediate_result
                if status == SUCCESS_RESULT:
                    self.logger.debug(f"全局導航成功但向下導航失敗，返回全局導航結果 (node_id={node.node_id})")
                    return intermediate_result

            # 所有導航方式均失敗，返回當前節點
            self.logger.debug(f"所有導航方式均失敗，返回當前節點 (node_id={self.current_node.node_id}, name={self.current_node.name})")
            return self.current_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.current_node.phone
        
        except Exception as e:
            self.logger.error(f"導航異常: {e}", exc_info=True)
            return self.current_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.current_node.phone
    
    def phone_navigation(self, user_prompt: str) -> tuple[PhoneMenuNode, str, str, str]:
        """電話導航"""
        try:
            if self.debug:
                self.logger.debug(f"執行電話導航: 用戶提示={user_prompt}")
            
            # 使用聯繫請求節點的提示模板和語法規則
            prompt = self.next_node.replace_prompt_template(self.next_node.prompt, user_prompt)
            grammar = self.next_node.grammar
            system_prompt = self.next_node.system_prompt
            
            if self.debug:
                self.logger.debug(f"電話導航結果: 節點={self.next_node.node_id}, 提示={prompt}, 語法={grammar}, 系統提示={system_prompt}")

            # 調用LLM進行分析
            llm_result, prompt_sent_at, response_received_at = self.next_node.query_llm(prompt, grammar, system_prompt)
            self._record_llm_prompt(prompt, system_prompt, grammar, llm_result, "phone_navigation", 
                                   prompt_sent_at, response_received_at)
            
            # 如果分析結果表明用戶想要聯繫
            if self.next_node.validate_contact_request(user_prompt, llm_result):
                self.logger.debug(f"檢測到聯繫請求，設置聯繫電話")
                # 保持在當前聯繫節點
                self.next_node = self.current_node
                return self.next_node, SUCCESS_RESULT, NavigationConstants.Strategy.PHONE_NAVIGATION, self.next_node.phone
            else:
                self.logger.debug(f"電話導航失敗")
                return self.next_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.next_node.phone
                
        except Exception as e:
            self.logger.error(f"電話導航異常: {e}", exc_info=True)
            return self.next_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.next_node.phone
        
    def downward_navigation(self, user_prompt: str, downward_times: int = 0) -> tuple[PhoneMenuNode, str, str, str]:
        """向下導航邏輯，嘗試找到匹配的子節點"""
        try:
            if self.debug:
                self.logger.debug(f"向下導航 - 深度: {downward_times}, 當前節點: {self.next_node.name}")
                self.logger.debug(f"當前節點可用選項: {list(self.next_node.map.keys())}")
            
            # 如果当前节点是contact_request类型，停止向下导航
            if self.next_node.check_contact_type():
                if self.debug:
                    self.logger.debug(f"当前节点是contact_request类型，停止向下导航")
                return self.next_node, SUCCESS_RESULT, NavigationConstants.Strategy.DOWNWARD_NAVIGATION, self.next_node.phone
            
            # 分析用戶輸入（传递原始查询、校正后的查询和ASR候选建议）
            prompt = self.next_node.replace_prompt_template(
                self.next_node.prompt, 
                user_prompt, 
                original_query=self.original_query if hasattr(self, 'original_query') else None,
                asr_suggestions=self.asr_suggestions if hasattr(self, 'asr_suggestions') else None
            )
            grammar = self.next_node.grammar
            system_prompt = self.next_node.system_prompt
            
            if self.debug:
                self.logger.debug(f"向下導航 - 發送LLM查詢:")
                self.logger.debug(f"提示詞: {prompt}")
                self.logger.debug(f"語法: {grammar}")
                self.logger.debug(f"系統提示: {system_prompt}")

            llm_result, prompt_sent_at, response_received_at = self.next_node.query_llm(prompt, grammar, system_prompt)
            self._record_llm_prompt(prompt, system_prompt, grammar, llm_result, "downward_navigation",
                                   prompt_sent_at, response_received_at)
            self.logger.debug(f"LLM分析結果: '{llm_result}'")
            
            # 處理重複播放響應
            if self.next_node.is_repeat_response(llm_result):
                self.logger.debug(f"分析结果为重复播放响应，返回当前节点")
                # 返回当前节点，不进行导航，系统会重新播放当前节点音频
                return (self.current_node, SUCCESS_RESULT, NavigationConstants.Strategy.REPEAT_AUDIO, self.current_node.phone)
            
            # 無關結果處理
            if self.next_node.is_unrelated_response(llm_result):
                # 如果downward_times == 0，返回current_node（导航失败，不改变节点）
                # 如果downward_times > 0，返回next_node（已经成功导航到某个子节点）
                return_node = self.next_node if downward_times > 0 else self.current_node
                self.logger.debug(f"分析结果为无关响应，返回节点 (node_id={return_node.node_id}, name={return_node.name}, downward_times={downward_times})")
                return (return_node, SUCCESS_RESULT if downward_times > 0 else FAILED_RESULT, 
                       NavigationConstants.Strategy.DOWNWARD_NAVIGATION if downward_times > 0 else NavigationConstants.Strategy.NAVIGATION_FAILED, 
                       return_node.phone)
            
            # 处理 LLM 结果，支持字典类型
            search_key = llm_result
            if isinstance(llm_result, dict):
                self.logger.debug(f"LLM返回字典結果: {llm_result}")
                if 'entity' in llm_result:
                    search_key = llm_result['entity']
                    self.logger.debug(f"從字典中提取實體: {search_key}")
                else:
                    # 安全處理：如果沒有'entity'，直接取第一個鍵的值
                    search_key = next(iter(llm_result.values()))
                    self.logger.debug(f"未找到'entity'鍵，取第一個鍵值作為search_key: {search_key}")
            # 處理有效導航結果
            if search_key in self.next_node.map:
                target_node_id = self.next_node.map[search_key]
                self.logger.debug(f"找到匹配節點ID: {target_node_id}")
                
                child_node = self.next_node.get_child(target_node_id)
                
                if child_node:
                    if self.debug:
                        self.logger.debug(f"找到子節點: {child_node.info['name']}")
                        self.logger.debug(f"子節點類型: {child_node.node_type}")
                        self.logger.debug(f"子節點描述: {child_node.description}")
                    self.next_node = child_node
                    self.proceed_prompt_template = child_node.prompt
                    self.proceed_grammar = child_node.grammar
                    
                    # 检查子节点是否为contact_request类型
                    if child_node.check_contact_type():
                        self.logger.debug(f"找到contact_request类型子节点，停止向下导航")
                        return child_node, SUCCESS_RESULT, NavigationConstants.Strategy.DOWNWARD_NAVIGATION, child_node.phone
                    
                    # 遞歸向下導航
                    return self.downward_navigation(user_prompt, downward_times + 1)
            else:
                self.logger.debug(f"未找到匹配節點，搜索鍵: {search_key}")
                self.logger.debug(f"可用選項: {list(self.next_node.map.keys())}")
            
            # 導航失敗處理
            self.logger.debug(f"向下導航結束: {'成功' if downward_times > 0 else '失敗'}")
            return (self.next_node if downward_times > 0 else self.current_node,
                    SUCCESS_RESULT if downward_times > 0 else REDIRECT_RESULT,
                    NavigationConstants.Strategy.DOWNWARD_NAVIGATION if downward_times > 0 else NavigationConstants.Strategy.DOWNWARD_FAILED,
                    self.next_node.phone)
                    
        except Exception as e:
            self.logger.error(f"向下導航異常: {e}", exc_info=True)
            return self.next_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.next_node.phone
    
    def global_navigation(self, user_prompt: str) -> tuple[PhoneMenuNode, str, str, str]:
        """全局導航"""
        try:
            if self.debug:
                self.logger.debug(f"執行全局導航: 用戶提示={user_prompt}")
                self.logger.debug(f"全局導航可用選項: {list(self.next_node.map_global.keys())}")
            
            # 構建全局導航提示和分析用戶輸入（传递原始查询、校正后的查询和ASR候选建议）
            prompt = self.next_node.replace_prompt_template(
                self.global_navigation_prompt_template, 
                user_prompt,
                original_query=self.original_query if hasattr(self, 'original_query') else None,
                asr_suggestions=self.asr_suggestions if hasattr(self, 'asr_suggestions') else None
            )
            grammar = self.global_navigation_grammar
            system_prompt = self.global_navigation_system_prompt
            
            if self.debug:
                self.logger.debug(f"全局導航 - 發送LLM查詢:")
                self.logger.debug(f"提示詞: {prompt}")
                self.logger.debug(f"語法: {grammar}")
                self.logger.debug(f"系統提示: {system_prompt}")
            
            ai_target_result, prompt_sent_at, response_received_at = self.next_node.query_llm(prompt, grammar, system_prompt)
            self._record_llm_prompt(prompt, system_prompt, grammar, ai_target_result, "global_navigation",
                                   prompt_sent_at, response_received_at)
            self.logger.debug(f"LLM導航分析結果: '{ai_target_result}'")
            
            # 處理重複播放響應
            if self.next_node.is_repeat_response(ai_target_result):
                self.logger.debug(f"分析结果为重复播放响应，返回当前节点")
                # 返回当前节点，不进行导航，系统会重新播放当前节点音频
                return (self.current_node, SUCCESS_RESULT, NavigationConstants.Strategy.REPEAT_AUDIO, self.current_node.phone)
            
            # 無效導航結果處理
            if not ai_target_result or self.next_node.is_unrelated_response(ai_target_result):
                self.logger.debug(f"全局導航無效，返回當前節點 (node_id={self.current_node.node_id}, name={self.current_node.name})")
                return self.current_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.current_node.phone
                
            # 处理 LLM 结果，支持字典类型
            search_key = ai_target_result
            if isinstance(ai_target_result, dict):
                self.logger.debug(f"LLM返回字典結果: {ai_target_result}")
                if 'entity' in ai_target_result:
                    search_key = ai_target_result['entity']
                    self.logger.debug(f"從字典中提取實體: {search_key}")
                
            # 查找匹配節點
            try:
                if search_key in self.next_node.map_global:
                    target_node_id = self.next_node.map_global[search_key]
                    self.logger.debug(f"找到匹配節點ID: {target_node_id}")
                    
                    self.next_node = self.next_node.root_node
                    result_node = self.next_node.get_child(target_node_id)
                    
                    # 處理導航結果
                    if result_node:
                        self.logger.debug(f"全局導航找到目標節點: {result_node.name}")
                        self.logger.debug(f"目標節點類型: {result_node.node_type}")
                        self.logger.debug(f"目標節點描述: {result_node.description}")
                        self.next_node = result_node
                        return result_node, SUCCESS_RESULT, NavigationConstants.Strategy.GLOBAL_NAVIGATION, result_node.phone
                else:
                    self.logger.debug(f"未找到匹配節點，搜索鍵: {search_key}")
                    self.logger.debug(f"可用選項: {list(self.next_node.map_global.keys())}")
            except Exception as e:
                self.logger.error(f"全局导航节点处理异常: {e}", exc_info=True)
            
            self.logger.debug(f"全局導航未找到匹配節點")
            return self.current_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.current_node.phone
            
        except Exception as e:
            self.logger.error(f"全局導航異常: {e}", exc_info=True)
            return self.current_node, FAILED_RESULT, NavigationConstants.Strategy.NAVIGATION_FAILED, self.current_node.phone
    # ============================================================
    #endregion