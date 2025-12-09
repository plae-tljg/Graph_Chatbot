from src.utils.logger import get_logger
from src.DAL.db.db_factory import db_factory
from src.DAL.json.constants.prompt_template import PromptTemplate

class NodePromptHelper:
    def __init__(self, node_id: int=1):
        self.logger = get_logger(__name__)
        self.node_id = node_id
        self.db_connection = db_factory.db_connection
        self.phone_node_repo = db_factory.phone_node_repo
        self.node_edge_repo = db_factory.node_edge_repo

        try:
            self.node_data_db = self.phone_node_repo.get_node(self.node_id)
            self.children_immediate = self.node_edge_repo.get_child_nodes(self.node_id)
            self.children_immediate_db_info = self.phone_node_repo.get_child_nodes(self.node_id)
        except Exception as e:
            self.logger.error(f"初始化 NodePromptHelper 时发生错误: {e}", exc_info=True)
            raise

    #region: prepare prompt replacement text
    # ============================================================
    def prepare_prompt_choice_text(self) -> str:
        """准备选择提示，返回格式化的文本字符串，如 '1: 选项1, 2: 选项2'"""
        choices = {node.node_id: node.name for node in self.children_immediate_db_info}
        
        # 使用列表推导式生成格式化的文本，使用枚举从1开始编号
        formatted_choices = [f"{i+1}: {v}" for i, (_, v) in enumerate(choices.items())]
        
        # 添加"无关上述"选项
        formatted_choices.append(f"{len(formatted_choices)+1}: {PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION']}")
        
        return ", ".join(formatted_choices)
    
    def prepare_example_answer_text(self) -> str:
        """准备示例答案提示，返回格式化的文本字符串，如 '1: 选项1, 2: 选项2'"""
        if not self.children_immediate_db_info:
            return PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION']
        return self.children_immediate_db_info[0].name

    def prepare_grammar_condition_text(self) -> str:
        """准备语法条件提示，返回格式化的JSON语法条件字符串
        例如: "\"\\\"选项1\\\"\" | \"\\\"选项2\\\"\" | \"\\\"选项3\\\"\" | \"\\\"無關上述\\\"\""
        """
        if not self.children_immediate_db_info:
            return ""
            
        # 获取所有节点名称并处理为语法条件格式
        node_names = [f"\"\\\"{ node.name }\\\"\"" for node in self.children_immediate_db_info]
        
        # 添加"无关上述"选项
        unrelated_option = f"\"\\\"{ PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION'] }\\\"\""
        node_names.append(unrelated_option)
        
        # 用 OR 操作符连接所有选项
        return " | ".join(node_names)

    def prepare_prompt_synonyms_text(self) -> str:
        """准备同义词提示，返回格式化的文本字符串，包含选项名称、描述和同义词"""
        formatted_text = []
        
        for i, node in enumerate(self.children_immediate_db_info):
            option_text = f"{i+1}: {node.name}"
            
            if node.description:
                option_text += f"\n描述: {node.description}"
                
            if node.keywords and len(node.keywords) > 0:
                option_text += f"\n同义词: {', '.join(node.keywords)}"
                
            formatted_text.append(option_text)
        
        # 添加"无关上述"选项
        unrelated_option = f"{len(formatted_text)+1}: {PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION']}\n描述: 以上选项都不符合用户查询的内容"
        formatted_text.append(unrelated_option)
            
        return "\n\n".join(formatted_text)
    # ============================================================
    #endregion

    #region: validation methods
    # ============================================================
    def check_contact_type(self) -> bool:
        """检查节点是否为联结类型"""
        return PromptTemplate.check_contact_type(self.node_data_db.node_type)
    # ============================================================
    #endregion

    #region: prepare prompt
    # ============================================================
    def prepare_assist_text(self) -> str:
        """准备辅助提示文本"""
        # 获取GENERAL_CLASSIFICATION中的ASSIST模板
        assist_template = PromptTemplate.GENERAL_CLASSIFICATION["ASSIST"]
        
        # 获取示例答案
        example_answer = self.prepare_example_answer_text()
        
        # 替换模板中的占位符
        assist = assist_template.replace(
            PromptTemplate.RESERVED_PLACEHOLDER["EXAMPLE_ANSWER"], example_answer
        )
        
        return assist

    def prepare_prompt(self) -> str:
        """准备完整的提示"""
        if not self.check_contact_type():
            # 使用GENERAL_CLASSIFICATION中的LLM_PROMPT模板
            prompt_template = PromptTemplate.GENERAL_CLASSIFICATION["LLM_PROMPT"]
            
            # 替换模板中的变量
            prompt_choice = self.prepare_prompt_choice_text()
            prompt_synonyms = self.prepare_prompt_synonyms_text()
            prompt_assist = self.prepare_assist_text()
            
            # 替换模板中的占位符
            prompt = prompt_template.replace(
                PromptTemplate.RESERVED_PLACEHOLDER["PROMPT_CHOICE"], prompt_choice
            ).replace(
                PromptTemplate.RESERVED_PLACEHOLDER["PROMPT_SYNONYMS"], prompt_synonyms
            ).replace(
                PromptTemplate.RESERVED_PLACEHOLDER["PROMPT_ASSIST"], prompt_assist
            )
            
            return prompt
        else:
            # 使用CONTACT_REQUEST中的LLM_PROMPT模板
            return PromptTemplate.CONTACT_REQUEST["LLM_PROMPT"]
            
        
    def prepare_grammar(self) -> str:
        """准备语法规则"""
        if not self.check_contact_type():
            # 使用GENERAL_CLASSIFICATION中的GRAMMAR模板
            grammar_template = PromptTemplate.GENERAL_CLASSIFICATION["GRAMMAR"]
            
            # 替换语法条件
            grammar_condition = self.prepare_grammar_condition_text()
            
            # 替换模板中的占位符
            grammar = grammar_template.replace(
                PromptTemplate.RESERVED_PLACEHOLDER["GRAMMAR_CONDITION"], grammar_condition
            )
            
            return grammar
        else:
            # 使用CONTACT_REQUEST中的GRAMMAR模板
            return PromptTemplate.CONTACT_REQUEST["GRAMMAR"]
        
    def prepare_system_prompt(self) -> str:
        """准备系统提示"""
        if not self.check_contact_type():
            # 使用GENERAL_CLASSIFICATION中的SYSTEM_PROMPT模板
            system_prompt_template = PromptTemplate.GENERAL_CLASSIFICATION["SYSTEM_PROMPT"]
            
            # 替换模板中的占位符
            return system_prompt_template.replace(
                PromptTemplate.RESERVED_PLACEHOLDER["SYSTEM_GRAMMAR"], self.prepare_grammar()
            )
        else:
            # 使用CONTACT_REQUEST中的SYSTEM_PROMPT模板
            return PromptTemplate.CONTACT_REQUEST["SYSTEM_PROMPT"].replace(
                PromptTemplate.RESERVED_PLACEHOLDER["SYSTEM_GRAMMAR"], self.prepare_grammar()
            )
        
    def prepare_reconfirm_yes_no_prompt(self) -> str:
        """准备确认提示"""
        return PromptTemplate.RECONFIRM_YES_NO["LLM_PROMPT"]
    
    def prepare_reconfirm_yes_no_grammar(self) -> str:
        """准备确认提示语法规则"""
        return PromptTemplate.RECONFIRM_YES_NO["GRAMMAR"]
    
    def prepare_reconfirm_yes_no_system_prompt(self) -> str:
        """准备确认提示系统提示"""
        return PromptTemplate.RECONFIRM_YES_NO["SYSTEM_PROMPT"].replace(
            PromptTemplate.RESERVED_PLACEHOLDER["SYSTEM_GRAMMAR"], self.prepare_reconfirm_yes_no_grammar()
        )
    # ============================================================
    #endregion

if __name__ == "__main__":
    node_prompt_helper = NodePromptHelper(1)
    print("节点信息:")
    print(node_prompt_helper.node_data_db)
    print("\n子节点ID:")
    print(node_prompt_helper.children_immediate)
    
    print("\n选项文本:")
    print(node_prompt_helper.prepare_prompt_choice_text())
    
    print("\n同义词文本:")
    print(node_prompt_helper.prepare_prompt_synonyms_text())
    
    print("\n语法条件:")
    print(node_prompt_helper.prepare_grammar_condition_text())
    
    print("\n语法规则:")
    print(node_prompt_helper.prepare_grammar())
    
    print("\n系统提示:")
    print(node_prompt_helper.prepare_system_prompt())
    
    print("\n完整提示:")
    print(node_prompt_helper.prepare_prompt())

    print("\n确认提示:")
    print(node_prompt_helper.prepare_reconfirm_yes_no_prompt())

    print("\n确认提示语法规则:")
    print(node_prompt_helper.prepare_reconfirm_yes_no_grammar())
    
    print("\n确认提示系统提示:")
    print(node_prompt_helper.prepare_reconfirm_yes_no_system_prompt())