#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能电话导航系统 - 核心模块

该模块提供 AI 电话导航系统的核心功能，
包括 AI 分类和菜单导航逻辑。
"""
import os
import json
from typing import Dict, Tuple, Any, List, Optional
from src.domain.entities.phone_menu_node import PhoneMenuNode
from src.domain.services.phone_menu import PhoneMenu
from src.domain.services.response_generator import ResponseGenerator
from src.utils.logger import get_logger
from src.DAL.json.constants.prompt_template import PromptTemplate
from src.domain.constants.navigation_strategy import NavigationConstants

# 常量定义（为了向后兼容，保留此常量，但建议使用 NavigationConstants.Result.SUCCESS）
STATUS_SUCCESS = NavigationConstants.Result.SUCCESS

class AIPhoneNavigator:
    """AIPhoneNavigator 类负责处理电话导航的 AI 逻辑。"""
    #region: 初始化
    # ============================================================
    def __init__(self, llm_provider: str = "local", debug: bool = False, training_mode: bool = True):
        self.debug = debug
        self.logger = get_logger(__name__)
        self.llm_provider_list = ["local", "ali", "chatglm"]
        self.llm_provider = llm_provider
        self.training_mode = training_mode
        self.phone_menu = None
        self.awaiting_contact_confirmation = False
        self.contact_redirect_ready = False
        self.contact_redirect_phone = ""
        self.response_generator = None
        self.session_id: Optional[str] = None
        self.log_llm_prompts_enabled: bool = False
        self.llm_prompt_buffer: List[Dict[str, Any]] = []
        
        try:
            self.reset()
            # 记录调试信息，测试日志级别是否工作
            self.logger.debug("AIPhoneNavigator已初始化，调试日志已启用")
            if self.training_mode:
                self.logger.info("训练模式已启用，将记录对话数据")
        except Exception as e:
            self.logger.error(f"AIPhoneNavigator初始化失败: {e}", exc_info=True)
            raise

    def reset(self) -> bool:
        """重置导航状态"""
        try:
            self.phone_menu = PhoneMenu(debug=self.debug, training_mode=self.training_mode, navigator=self)
            self.awaiting_contact_confirmation = False
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            self.response_generator = ResponseGenerator()
            
            # 验证初始化是否成功
            if not self.phone_menu or not self.phone_menu.current_node:
                raise Exception("PhoneMenu初始化失败：无法获取当前节点")
                
            self.logger.debug("重置导航状态完成")
            return True
        except Exception as e:
            self.logger.error(f"重置导航状态失败: {e}", exc_info=True)
            self.phone_menu = None
            self.awaiting_contact_confirmation = False
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            self.response_generator = None
            raise
    # ============================================================
    #endregion

    #region: 属性
    # ============================================================
    @property
    def current_node(self) -> PhoneMenuNode:
        if not self.phone_menu:
            self.logger.error("获取当前节点失败：PhoneMenu未初始化")
            return None
        return self.phone_menu.current_node
    # ============================================================
    #endregion

    #region: 查询处理，process_query 为总入口，_handle_confirmation 为二次确认，_handle_ai_navigation 是AI处理，navigate 方法供API直接调用
    # ============================================================
    def process_query(self, query: str, original_query: str = None, asr_suggestions: List[str] = None) -> Tuple[bool, str]:
        self.logger.debug(f"处理用户查询: '{query}'")
        if original_query and original_query != query:
            self.logger.debug(f"原始ASR查询: '{original_query}'")
        if asr_suggestions:
            self.logger.debug(f"ASR候选建议: {asr_suggestions}")
        
        try:
            # 每轮请求默认清空转接状态，除非本轮确认成功
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""

            if self.awaiting_contact_confirmation:
                self.logger.debug("当前处于联络确认流程，优先处理用户输入")
                return self._handle_contact_confirmation(query)

            return self._handle_ai_navigation(query, original_query=original_query, asr_suggestions=asr_suggestions)
            
        except Exception as e:
            # 最终的异常处理，确保不至于系统完全崩溃
            self.logger.error(f"处理查询时发生未预期异常: {e}", exc_info=True)
            if hasattr(self, 'debug') and self.debug:
                import traceback
                traceback.print_exc()
            return self.response_generator.create_error_response("系统处理您的请求时遇到问题，请稍后再试或尝试其他查询。")
        
    def _handle_ai_navigation(self, query: str, original_query: str = None,
                              asr_suggestions: List[str] = None,
                              allow_phone_navigation: bool = True) -> Tuple[bool, str]:
        """处理AI导航，在用户初始化导航请求后调用（服务器发二次确认提示之前）

        Args:
            query: 用户查询（已矫正）
            original_query: 原始ASR查询（如与校正后不同）
            asr_suggestions: ASR校正候选建议列表
            
        Returns:
            Tuple[bool, str]: (成功标志, 响应消息)
        """
        self.logger.debug(f"处理AI导航查询: '{query}'")
        
        try:
            navigation_result = self.phone_menu.node_navigation(
                query,
                original_query=original_query,
                asr_suggestions=asr_suggestions,
                phone_request_allowed=allow_phone_navigation
            )
                
            node, status, strategy, phone = navigation_result
            
            # 确保节点不为None
            if node is None:
                self.logger.warning("导航结果的节点为None，使用当前节点")
                return self.response_generator.create_help_message(self.current_node)
            
            # 处理不同状态的导航结果
            if status == STATUS_SUCCESS:
                # 检查是否为重复播放响应
                if strategy == NavigationConstants.Strategy.REPEAT_AUDIO:
                    self.logger.debug(f"用户要求重复播放当前节点语音: {node.name}")
                    # 如果节点是联络类型，保持 awaiting_contact_confirmation 状态
                    if node.check_contact_type():
                        self.awaiting_contact_confirmation = True
                        self.contact_redirect_ready = False
                        self.contact_redirect_phone = ""
                        self.logger.debug("节点为联络类型，保持联络确认状态")
                        return self.response_generator.create_contact_confirmed_response(node)
                    # 返回成功响应，系统会重新播放当前节点语音
                    return self.response_generator.create_success_response(node)
                
                # 检查是否为电话导航成功（用户在联络节点确认需要转接）
                if strategy == NavigationConstants.Strategy.PHONE_NAVIGATION and node.check_contact_type():
                    self.logger.info(f"电话导航成功，用户确认需要转接到: {node.name}")
                    self.awaiting_contact_confirmation = False
                    self.contact_redirect_ready = True
                    self.contact_redirect_phone = node.phone
                    contact_node = node
                    self.phone_menu.return_to_root_preserve_history()
                    return self.response_generator.create_contact_with_return_response(contact_node)
                
                self.logger.debug(f"导航成功，抵达节点: {node.name}")
                if node.check_contact_type():
                    self.awaiting_contact_confirmation = True
                    self.contact_redirect_ready = False
                    self.contact_redirect_phone = ""
                    self.logger.debug("节点为联络类型，等待用户确认是否需要转接")
                    return self.response_generator.create_contact_confirmed_response(node)
                self.contact_redirect_ready = False
                self.contact_redirect_phone = ""
                return self.response_generator.create_success_response(node)

            # 非导航成功状态，提供帮助信息
            self.logger.debug("导航未成功，提供帮助信息")
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            return self.response_generator.create_help_message(self.current_node)
                
        except Exception as e:
            self.logger.error(f"AI导航异常: {e}", exc_info=True)
            if self.debug:
                import traceback
                traceback.print_exc()
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            return self.response_generator.create_help_message(self.current_node)
    
    def set_session_id(self, session_id: str) -> None:
        """设置关联的会话ID"""
        self.session_id = session_id
    
    def set_llm_prompt_logging_enabled(self, enabled: bool) -> None:
        """配置是否启用LLM提示日志"""
        self.log_llm_prompts_enabled = enabled
    
    def add_llm_prompt_entry(self, entry: Dict[str, Any]) -> None:
        """缓存一次LLM提示日志"""
        if not self.log_llm_prompts_enabled:
            return
        buffered = entry.copy()
        buffered.setdefault("session_id", self.session_id)
        self.llm_prompt_buffer.append(buffered)
    
    def consume_llm_prompt_entries(self) -> List[Dict[str, Any]]:
        """取出并清空缓存的LLM提示日志"""
        entries = self.llm_prompt_buffer[:]
        self.llm_prompt_buffer.clear()
        return entries

    def record_llm_prompt(self, prompt: str, system_prompt: str, grammar: str,
                           response: Any, prompt_type: str, llm_provider: Optional[str],
                           prompt_sent_at=None, response_received_at=None) -> None:
        """记录一次LLM提示日志"""
        if not self.log_llm_prompts_enabled:
            return
        response_text = response
        if isinstance(response, (dict, list)):
            try:
                import json
                response_text = json.dumps(response, ensure_ascii=False)
            except Exception:
                response_text = str(response)
        entry = {
            "prompt": prompt,
            "system_prompt": system_prompt,
            "grammar": grammar,
            "response": response_text,
            "prompt_type": prompt_type,
            "llm_provider": llm_provider,
            "prompt_sent_at": prompt_sent_at,
            "response_received_at": response_received_at
        }
        self.add_llm_prompt_entry(entry)
    
    def _handle_contact_confirmation(self, query: str) -> Tuple[bool, str]:
        """处理联络节点的确认流程"""
        node = self.current_node
        if not node or not node.check_contact_type():
            self.logger.warning("联络确认流程异常：当前节点不是联络类型")
            self.awaiting_contact_confirmation = False
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            return self.response_generator.create_help_message(self.current_node, query)

        try:
            # 首先检查是否是重复播放请求（在LLM调用之前检查，避免误判）
            repeat_keywords_str = PromptTemplate.REPEAT_SETTINGS.get('REPEAT_KEYWORDS', '')
            if repeat_keywords_str:
                repeat_keywords = [kw.strip() for kw in repeat_keywords_str.split('、') if kw.strip()]
                query_lower = query.lower()
                if any(keyword in query_lower for keyword in repeat_keywords):
                    self.logger.debug("用户在联络确认流程中要求重复播放语音")
                    # 保持 awaiting_contact_confirmation 状态，返回 contact_confirmed_response
                    # 这样系统会重新播放节点语音，然后播放 reconfirm 语音
                    self.awaiting_contact_confirmation = True
                    self.contact_redirect_ready = False
                    self.contact_redirect_phone = ""
                    return self.response_generator.create_contact_confirmed_response(node)
            
            prompt = node.replace_prompt_template(node.prompt, query)
            grammar = node.grammar
            system_prompt = node.system_prompt

            analysis_result, prompt_sent_at, response_received_at = node.query_llm(prompt, grammar, system_prompt)
            self.logger.debug(f"联络确认LLM结果: {analysis_result}")
            self.record_llm_prompt(
                prompt=prompt,
                system_prompt=system_prompt,
                grammar=grammar,
                response=analysis_result,
                prompt_type="contact_confirmation",
                llm_provider=getattr(node, "llm_provider", None),
                prompt_sent_at=prompt_sent_at,
                response_received_at=response_received_at
            )

            if node.validate_contact_request(query, analysis_result):
                self.logger.info(f"用户确认联络节点: {node.name}")
                self.awaiting_contact_confirmation = False
                self.contact_redirect_ready = True
                self.contact_redirect_phone = node.phone
                contact_node = node
                self.phone_menu.return_to_root_preserve_history()
                return self.response_generator.create_contact_with_return_response(contact_node)

            # 检查是否为无关响应或不需要专人联络
            # 这两种情况都应该继续尝试全局导航，看看用户是否想去其他节点
            is_unrelated = node.is_unrelated_response(analysis_result)
            is_not_need_contact = analysis_result == PromptTemplate.VARIABLES.get("CONTACT_REQUEST_NOT_NEED")
            
            if is_unrelated or is_not_need_contact:
                if is_unrelated:
                    self.logger.debug("用户输入与联络确认无关，视为新的导航请求")
                else:
                    self.logger.debug("用户表示不需要专人联络，视为新的导航请求，尝试全局导航")
                self.awaiting_contact_confirmation = False
                self.contact_redirect_ready = False
                self.contact_redirect_phone = ""
                return self._handle_ai_navigation(query, allow_phone_navigation=False)

            self.logger.debug("用户取消联络请求")
            self.awaiting_contact_confirmation = False
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            return self.response_generator.create_contact_cancelled_response(node)
        except Exception as e:
            self.logger.error(f"联络确认处理异常: {e}", exc_info=True)
            self.awaiting_contact_confirmation = False
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            return self.response_generator.create_error_response("联络确认过程中出现问题，请重新输入您的需求")
        
    def navigate(self, code: str) -> Tuple[bool, str]:
        """导航到指定代码的节点

        Args:
            code: 导航代码，通常是子节点ID

        Returns:
            Tuple[bool, str]: (成功标志, 响应消息)
        """
        # 使用PhoneMenu的导航功能
        self.logger.debug(f"使用PhoneMenu处理导航请求: {code}")
        
        try:
            success, message = self.phone_menu.navigate_to(code)
            
            # 根据结果创建适合的响应
            if success:
                if self.current_node.check_contact_type():
                    self.awaiting_contact_confirmation = True
                    self.contact_redirect_ready = False
                    self.contact_redirect_phone = ""
                    return self.response_generator.create_contact_confirmed_response(self.current_node)
                self.contact_redirect_ready = False
                self.contact_redirect_phone = ""
                return self.response_generator.create_success_response(self.current_node)
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            return self.response_generator.create_navigation_result(success, message)
        except Exception as e:
            self.logger.error(f"导航异常: {e}", exc_info=True)
            self.contact_redirect_ready = False
            self.contact_redirect_phone = ""
            return self.response_generator.create_error_response(f"导航异常: {e}")
    # ============================================================
    #endregion

    #region: 系统管理与信息检索
    # ============================================================
    def add_to_history(self, node: PhoneMenuNode) -> None:
        """将节点添加到历史记录中

        Args:
            node: 要添加的节点
        """
        if node not in self.phone_menu.history:
            self.phone_menu.history.append(node)
    
    def get_current_info(self) -> Dict[str, Any]:
        """获取当前节点信息

        Returns:
            Dict[str, Any]: 节点信息字典
        """
        info = self.phone_menu.get_current_info()
        info["llm_provider"] = self.llm_provider
        info["training_mode"] = self.training_mode
        return info
    
    def get_next_node_info(self) -> Dict[str, Any]:
        info = self.phone_menu.get_next_node_info()
        info["llm_provider"] = self.llm_provider
        info["training_mode"] = self.training_mode
        return info
    
    def get_full_tree(self) -> Dict[str, Any]:
        return self.get_tree()
    
    def get_tree(self) -> Dict[str, Any]:
        return self.phone_menu.get_tree()
    
    def set_llm_provider(self, provider: str) -> Tuple[bool, str]:
        """设置LLM提供商

        Args:
            provider: LLM提供商，可选值：'local'或'ali'

        Returns:
            Tuple[bool, str]: (成功标志, 响应消息)
        """
        if provider not in self.llm_provider_list:
            return False, f"不支持的LLM提供商: {provider}，仅支持 {self.llm_provider_list}"
            
        # 更新环境变量
        os.environ["LLM_PROVIDER"] = provider
        
        self.logger.debug(f"LLM提供商已更改为: {provider}")
        return True, f"已将LLM提供商切换为: {provider}"
        
    def set_training_mode(self, enabled: bool) -> Tuple[bool, str]:
        """设置训练模式

        Args:
            enabled: 是否启用训练模式

        Returns:
            Tuple[bool, str]: (成功标志, 响应消息)
        """
        if self.training_mode == enabled:
            return True, f"训练模式已经是{'启用' if enabled else '禁用'}状态"
            
        self.training_mode = enabled
        # 重新初始化以应用新的训练模式设置
        self.reset()
        
        status = "启用" if enabled else "禁用"
        self.logger.info(f"训练模式已{status}")
        return True, f"已{status}训练模式"
    # ============================================================
    #endregion
    
    #region: 显示与字符串表示
    # ============================================================
    def __str__(self) -> str:
        """菜单的字符串表示"""
        return str(self.phone_menu)
    # ============================================================
    #endregion


# 使用示例
if __name__ == "__main__":
    import sys
    from src.utils.logger import get_logger
    from src.services.asr_correction import get_asr_correction_service
    logger = get_logger(__name__)
    
    # 默认配置
    DEFAULT_CONFIG_FILE = "data/common/callflow.json"
    DEFAULT_API_URL = "http://localhost:8080/completion"
    DEFAULT_DEBUG_MODE = True
    
    # 命令行参数常量
    EXIT_COMMANDS = ['exit', 'quit', '退出']
    DEBUG_FLAGS = ["true", "debug", "1"]
    
    # 解析命令行参数
    config_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG_FILE
    api_url = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_API_URL
    debug = len(sys.argv) > 3 and sys.argv[3].lower() in DEBUG_FLAGS
    
    if debug:
        logger.info("启用调试模式")
    
    # 初始化ASR校正服务
    asr_correction_service = None
    try:
        asr_correction_service = get_asr_correction_service(enabled=True)
        logger.info("ASR校正服务已初始化")
    except Exception as e:
        logger.warning(f"ASR校正服务初始化失败，将禁用ASR校正: {e}")
        asr_correction_service = None
    
    try:
        # 初始化导航系统
        navigator = AIPhoneNavigator(debug=debug)
        
        logger.info("====== 智能电话导航系统 ======")
        logger.info("版本: 3.0 - 优化结构版本")
        logger.info(f"系统结构:\n{navigator}")
        logger.info("输入 'exit' 退出系统")
        
        while True:
            # 获取用户输入
            query = input("\n请输入您的查询: ")
            
            if query.lower() in EXIT_COMMANDS:
                logger.info("用户退出系统")
                break
            
            # ASR文本校正（在处理之前）
            original_query = query
            asr_suggestions = []
            if asr_correction_service:
                query, asr_suggestions = asr_correction_service.correct_text(query)
                if query != original_query:
                    logger.info(f"ASR校正: '{original_query}' -> '{query}'")
                elif asr_suggestions:
                    logger.info(f"ASR校正未找到完全匹配，但提供了候选建议: {asr_suggestions}")
                
            # 处理查询
            success, message = navigator.process_query(
                query,
                original_query=original_query if original_query != query else None,
                asr_suggestions=asr_suggestions if asr_suggestions else None
            )
            
            # 输出结果
            if success:
                logger.info("------ 结构化响应 ------")
                logger.info(f"{message}")
                logger.info("------------------------")
                
                # 输出当前位置信息
                info = navigator.get_current_info()
                logger.info(f"当前位置: {info['name']}")
                logger.info(f"描述: {info['description']}")
                logger.info(f"联系电话: {info['phone']}")
                
                # 判断是否处于联络确认状态
                if navigator.awaiting_contact_confirmation:
                    logger.info("[系统状态: 等待联络确认]")
            else:
                logger.error(f"[错误] {message}")
                
            # 显示当前菜单
            logger.info(f"当前菜单结构:\n{navigator}")
            
    except Exception as e:
        logger.critical(f"系统错误: {str(e)}")
        if debug:
            import traceback
            traceback.print_exc() 