#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提示词构建工具

该模块提供从模板和节点数据构建完整提示词的功能
"""

from typing import Dict, Any, Optional
from src.DAL.json.node_prompt_helper import NodePromptHelper
from src.DAL.json.constants.prompt_template import PromptTemplate
from src.utils.load_config import load_template_config
from src.utils.logger import get_logger

logger = get_logger(__name__)

def build_system_prompt(node_id: int, template_type: str = "general_classification", 
                       user_query: Optional[str] = None, 
                       original_query: Optional[str] = None,
                       context: Optional[str] = None) -> str:
    """从模板和节点数据构建完整的系统提示词
    
    Args:
        node_id: 节点ID
        template_type: 模板类型 ("general_classification", "contact_request", "reconfirm_yes_no")
        user_query: 用户查询（用于替换 {{query}}）
        original_query: 原始查询（用于替换 {{original_query}}）
        context: 上下文信息（用于替换 {{context}}）
    
    Returns:
        str: 构建完成的系统提示词
    """
    try:
        helper = NodePromptHelper(node_id)
        template_data = load_template_config()
        
        # 获取模板
        if template_type == "general_classification":
            template = template_data.get("general_classification", {}).get("SYSTEM_PROMPT", "")
            if not template:
                # 如果模板为空，使用 NodePromptHelper 的方法
                return helper.prepare_system_prompt()
        elif template_type == "contact_request":
            template = template_data.get("contact_request", {}).get("SYSTEM_PROMPT", "")
            if not template:
                return helper.prepare_system_prompt()
        elif template_type == "reconfirm_yes_no":
            template = template_data.get("reconfirm_yes_no", {}).get("SYSTEM_PROMPT", "")
            if not template:
                return helper.prepare_reconfirm_yes_no_system_prompt()
        else:
            raise ValueError(f"不支持的模板类型: {template_type}")
        
        # 准备替换数据
        placeholders = template_data.get("reserved_placeholders", {})
        
        # 替换分类规则
        if "{{classification}}" in template:
            if template_type == "general_classification":
                classification = helper.prepare_system_prompt_option_text()
            elif template_type == "contact_request":
                classification = helper.prepare_contact_request_option_text()
            else:
                classification = ""
            template = template.replace(placeholders.get("CLASSIFICATION", "{{classification}}"), classification)
        
        # 替换输出格式
        if "{{output_format}}" in template:
            general_template = template_data.get("general_template", {})
            output_format_template = general_template.get("OUTPUT_FORMAT", "")
            
            # 获取示例答案
            variables = PromptTemplate.VARIABLES
            if not isinstance(variables, dict):
                variables = {}
            
            if template_type == "general_classification":
                example_answer = helper.prepare_example_answer_text()
            elif template_type == "contact_request":
                example_answer = variables.get("CONTACT_REQUEST_NEED", "需要專人聯絡")
            else:
                example_answer = variables.get("POSITIVE_RESPONSE", "是")
            
            output_format = output_format_template.replace(
                placeholders.get("EXAMPLE_ANSWER", "{{example_answer}}"), 
                example_answer
            )
            template = template.replace(placeholders.get("OUTPUT_FORMAT", "{{output_format}}"), output_format)
        
        # 替换示例（Examples部分）
        if "{{examples}}" in template:
            examples_text = helper.prepare_examples_text()
            template = template.replace(placeholders.get("EXAMPLES", "{{examples}}"), examples_text)
        
        # 替换上下文（用于 reconfirm_yes_no）
        if context and "{{context}}" in template:
            template = template.replace(placeholders.get("CONTEXT", "{{context}}"), context)
        
        return template
        
    except Exception as e:
        logger.error(f"构建系统提示词失败: {e}", exc_info=True)
        raise

def build_llm_prompt(node_id: int, template_type: str = "general_classification",
                    user_query: str = "", 
                    original_query: Optional[str] = None,
                    asr_suggestions: Optional[list] = None) -> str:
    """从模板和节点数据构建完整的LLM提示词
    
    Args:
        node_id: 节点ID
        template_type: 模板类型
        user_query: 用户查询
        original_query: 原始查询
        asr_suggestions: ASR候选建议
    
    Returns:
        str: 构建完成的LLM提示词
    """
    try:
        template_data = load_template_config()
        
        # 获取模板
        if template_type == "general_classification":
            template = template_data.get("general_classification", {}).get("LLM_PROMPT", "{{query}}")
        elif template_type == "contact_request":
            template = template_data.get("contact_request", {}).get("LLM_PROMPT", "{{query}}")
        elif template_type == "reconfirm_yes_no":
            template = template_data.get("reconfirm_yes_no", {}).get("LLM_PROMPT", "{{query}}")
        else:
            template = "{{query}}"
        
        # 使用 PromptTemplate 的替换方法
        return PromptTemplate.replace_prompt_template(
            template, 
            user_query, 
            original_query=original_query,
            asr_suggestions=asr_suggestions
        )
        
    except Exception as e:
        logger.error(f"构建LLM提示词失败: {e}", exc_info=True)
        raise

def build_grammar(node_id: int, template_type: str = "general_classification") -> str:
    """从模板和节点数据构建完整的语法规则
    
    Args:
        node_id: 节点ID
        template_type: 模板类型
    
    Returns:
        str: 构建完成的语法规则
    """
    try:
        helper = NodePromptHelper(node_id)
        template_data = load_template_config()
        
        # 获取模板
        if template_type == "general_classification":
            template = template_data.get("general_classification", {}).get("GRAMMAR", "")
            if not template:
                return helper.prepare_grammar()
            
            # 替换语法条件
            if "{{grammar_condition}}" in template:
                grammar_condition = helper.prepare_grammar_condition_text()
                placeholders = template_data.get("reserved_placeholders", {})
                template = template.replace(
                    placeholders.get("GRAMMAR_CONDITION", "{{grammar_condition}}"), 
                    grammar_condition
                )
            
            return template
            
        elif template_type == "contact_request":
            template = template_data.get("contact_request", {}).get("GRAMMAR", "")
            if not template:
                return helper.prepare_grammar()
            return template
            
        elif template_type == "reconfirm_yes_no":
            template = template_data.get("reconfirm_yes_no", {}).get("GRAMMAR", "")
            if not template:
                return helper.prepare_reconfirm_yes_no_grammar()
            return template
            
        else:
            raise ValueError(f"不支持的模板类型: {template_type}")
        
    except Exception as e:
        logger.error(f"构建语法规则失败: {e}", exc_info=True)
        raise

def build_complete_prompts(node_id: int, template_type: Optional[str] = None,
                          user_query: str = "",
                          original_query: Optional[str] = None,
                          context: Optional[str] = None) -> Dict[str, str]:
    """构建完整的提示词集合（系统提示、LLM提示、语法规则）
    
    Args:
        node_id: 节点ID
        template_type: 模板类型，如果为None则根据节点类型自动判断
        user_query: 用户查询
        original_query: 原始查询
        context: 上下文信息
    
    Returns:
        Dict[str, str]: 包含 system_prompt, llm_prompt, grammar 的字典
    """
    try:
        helper = NodePromptHelper(node_id)
        
        # 如果没有指定模板类型，根据节点类型自动判断
        if template_type is None:
            if helper.check_contact_type():
                template_type = "contact_request"
            else:
                template_type = "general_classification"
        
        system_prompt = build_system_prompt(
            node_id, 
            template_type, 
            user_query=user_query,
            original_query=original_query,
            context=context
        )
        
        llm_prompt = build_llm_prompt(
            node_id,
            template_type,
            user_query=user_query,
            original_query=original_query
        )
        
        grammar = build_grammar(node_id, template_type)
        
        return {
            "system_prompt": system_prompt,
            "llm_prompt": llm_prompt,
            "grammar": grammar,
            "template_type": template_type,
            "node_id": node_id
        }
        
    except Exception as e:
        logger.error(f"构建完整提示词失败: {e}", exc_info=True)
        raise

