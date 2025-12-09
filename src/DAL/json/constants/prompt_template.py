from typing import List, Dict, Any
from src.utils.load_config import get_asr_config, load_template_config

# 全局模板数据缓存
_template_data: Dict[str, Any] = None

def _load_template_data() -> Dict[str, Any]:
    """加载模板数据（懒加载，带缓存）"""
    global _template_data
    if _template_data is None:
        _template_data = load_template_config()
    return _template_data

def _get_nested_value(data: Dict[str, Any], key_path: str, default: Any = None) -> Any:
    """从嵌套字典中获取值，支持点号分隔的路径"""
    keys = key_path.split('.')
    value = data
    for key in keys:
        if isinstance(value, dict):
            value = value.get(key)
            if value is None:
                return default
        else:
            return default
    return value if value is not None else default

class _TemplateDescriptor:
    """描述符类，用于从JSON懒加载模板数据"""
    def __init__(self, key: str, default: Any = None):
        self.key = key
        self.default = default
        self._cache = None
    
    def __get__(self, obj, objtype=None):
        if self._cache is None:
            data = _load_template_data()
            self._cache = data.get(self.key, self.default)
            # 确保返回的是字典类型（如果default是dict）
            if self.default is not None and isinstance(self.default, dict) and not isinstance(self._cache, dict):
                self._cache = self.default
        return self._cache

class PromptTemplate:
    """统一的提示模板类，从 JSON 文件加载模板数据"""
    
    # 节点类型常量（从JSON加载，带默认值）
    NODE_TYPE_GENERAL_CLASSIFICATION = "general_classification"
    NODE_TYPE_CONTACT_REQUEST = "contact_request"
    NODE_TYPE_RECONFIRM_YES_NO = "reconfirm_yes_no"
    
    # 使用描述符从JSON加载数据
    VARIABLES = _TemplateDescriptor("variables", {})
    UNRELATED_SETTINGS = _TemplateDescriptor("unrelated_settings", {})
    REPEAT_SETTINGS = _TemplateDescriptor("repeat_settings", {})
    RESERVED_PLACEHOLDER = _TemplateDescriptor("reserved_placeholders", {})
    GENERAL_TEMPLATE = _TemplateDescriptor("general_template", {})
    GENERAL_CLASSIFICATION = _TemplateDescriptor("general_classification", {})
    CONTACT_REQUEST = _TemplateDescriptor("contact_request", {})
    RECONFIRM_YES_NO = _TemplateDescriptor("reconfirm_yes_no", {})
    
    @staticmethod
    def get_variable(variable: str) -> str:
        """获取变量"""
        variables = PromptTemplate.VARIABLES
        return variables.get(variable) if isinstance(variables, dict) else None
    
    @staticmethod
    def check_contact_type(node_type: str) -> bool:
        """检查节点是否为联结类型"""
        return node_type == PromptTemplate.NODE_TYPE_CONTACT_REQUEST
    
    @staticmethod
    def replace_prompt_template(prompt_template: str, user_prompt: str, original_query: str = None, asr_suggestions: List[str] = None) -> str:
        """替换提示模板中的变量
        
        Args:
            prompt_template: 提示模板
            user_prompt: 用户查询（校正后）
            original_query: 原始ASR查询（如果与校正后不同）
            asr_suggestions: ASR候选建议列表
        """
        placeholders = PromptTemplate.RESERVED_PLACEHOLDER
        if not isinstance(placeholders, dict):
            placeholders = {}
        
        result = prompt_template.replace(placeholders.get("QUERY", "{{query}}"), user_prompt)
        # 获取占位符，如果不存在则使用默认值
        original_query_placeholder = placeholders.get("ORIGINAL_QUERY", "{{original_query}}")
        asr_suggestions_placeholder = placeholders.get("ASR_SUGGESTIONS", "{{asr_suggestions}}")
        
        # 获取ASR配置
        asr_config = get_asr_config()
        include_original_asr = asr_config.get("include_original_asr_in_prompt", False)
        
        # 构建ASR信息（仅在配置允许时，且大幅简化）
        asr_info = ""
        if include_original_asr:
            asr_info_parts = []
            # 如果原始查询与校正后不同，只显示简化的对比
            if original_query and original_query != user_prompt:
                asr_info_parts.append(f"原始ASR：{original_query} → 校正後：{user_prompt}")
            
            # 如果有候选建议，只显示前3个，用逗号分隔
            if asr_suggestions:
                suggestions_text = "、".join(asr_suggestions[:3])
                asr_info_parts.append(f"候選：{suggestions_text}")
            
            if asr_info_parts:
                asr_info = "\n\n" + " | ".join(asr_info_parts)
        
        # 替换占位符
        result = result.replace(original_query_placeholder, asr_info)
        result = result.replace(asr_suggestions_placeholder, "")
        
        return result
    
    @staticmethod
    def replace_template_with_context(prompt_template: str, context: str) -> str:
        """替换提示模板中的上下文"""
        placeholders = PromptTemplate.RESERVED_PLACEHOLDER
        if not isinstance(placeholders, dict):
            placeholders = {}
        return prompt_template.replace(placeholders.get("CONTEXT", "{{context}}"), context)
    
    @staticmethod
    def validate_contact_request(query: str, ai_result: str) -> bool:
        """check if the contact request is agree or disagree"""
        variables = PromptTemplate.VARIABLES
        if not isinstance(variables, dict):
            return False
        return ai_result == variables.get("CONTACT_REQUEST_NEED")
    
    @staticmethod
    def is_unrelated_response(response: str) -> bool:
        """检查是否是无关响应"""
        unrelated_settings = PromptTemplate.UNRELATED_SETTINGS
        variables = PromptTemplate.VARIABLES
        if not isinstance(unrelated_settings, dict) or not isinstance(variables, dict):
            return False
        return response == unrelated_settings.get("UNRELATED_OPTION") or response == variables.get("NEGATIVE_RESPONSE")
    
    @staticmethod
    def is_repeat_response(response: str) -> bool:
        """检查是否是重复播放响应"""
        variables = PromptTemplate.VARIABLES
        if not isinstance(variables, dict):
            return False
        return response == variables.get("REPEAT_OPTION")
    
    @staticmethod
    def validate_reconfirm_yes_no(prompt: str, ai_result: str) -> bool:
        """check if the reconfirm yes no is agree or disagree"""
        variables = PromptTemplate.VARIABLES
        if not isinstance(variables, dict):
            return False
        return ai_result == variables.get("POSITIVE_RESPONSE")

# 为了向后兼容，保留 PromptTemplateNew 作为别名
PromptTemplateNew = PromptTemplate
