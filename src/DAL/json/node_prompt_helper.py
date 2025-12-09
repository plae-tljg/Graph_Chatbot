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
        self.node_rule_repo = db_factory.node_rule_repo
        self.node_example_answer_repo = db_factory.node_example_answer_repo

        try:
            self.node_data_db = self.phone_node_repo.get_node(self.node_id)
            if not self.node_data_db:
                raise ValueError(f"节点 {self.node_id} 不存在")
            self.children_immediate = self.node_edge_repo.get_child_nodes(self.node_id)
            self.children_immediate_db_info = self.phone_node_repo.get_child_nodes_with_rules(self.node_id)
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
        
        # 添加"重复播放"选项
        formatted_choices.append(f"{len(formatted_choices)+1}: {PromptTemplate.VARIABLES.get('REPEAT_OPTION', '重複播放')}")
        
        # 添加"无关上述"选项
        formatted_choices.append(f"{len(formatted_choices)+1}: {PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION']}")
        
        return ", ".join(formatted_choices)
    
    def prepare_example_answer_text(self) -> str:
        """准备示例答案提示，优先使用数据库中的示例答案，否则返回第一个子节点名称"""
        # 首先尝试从数据库获取示例答案
        try:
            example_answers = self.node_example_answer_repo.get_example_answers_for_node(self.node_id)
            if example_answers and len(example_answers) > 0:
                # 如果有多个示例答案，使用第一个的输出文本
                return example_answers[0].output_text
        except Exception as e:
            self.logger.warning(f"获取节点 {self.node_id} 的示例答案失败: {e}")
        
        # 如果没有示例答案，使用默认行为：返回第一个子节点名称
        if not self.children_immediate_db_info:
            return PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION']
        return self.children_immediate_db_info[0].name
    
    def prepare_examples_text(self) -> str:
        """准备示例文本，格式化为 Examples 部分"""
        try:
            example_answers = self.node_example_answer_repo.get_example_answers_for_node(self.node_id)
            if not example_answers or len(example_answers) == 0:
                return ""  # 如果没有示例答案，返回空字符串
            
            examples_lines = []
            for ea in example_answers:
                input_text = ea.input_text or ""
                output_text = ea.output_text or ""
                if input_text:
                    # 格式：- "输入" → {"entity": "输出"}
                    examples_lines.append(f'- "{input_text}" → {{"entity": "{output_text}"}}')
                else:
                    # 如果只有输出文本，只显示输出
                    examples_lines.append(f'- {{"entity": "{output_text}"}}')
            
            if examples_lines:
                return "Examples:\n" + "\n".join(examples_lines)
            return ""
        except Exception as e:
            self.logger.warning(f"获取节点 {self.node_id} 的示例答案失败: {e}")
            return ""

    def prepare_grammar_condition_text(self) -> str:
        """准备语法条件提示，返回格式化的JSON语法条件字符串
        例如: "\"\\\"选项1\\\"\" | \"\\\"选项2\\\"\" | \"\\\"选项3\\\"\" | \"\\\"重複播放\\\"\" | \"\\\"無關上述\\\"\""
        """
        if not self.children_immediate_db_info:
            return ""
            
        # 获取所有节点名称并处理为语法条件格式
        node_names = [f"\"\\\"{ node.name }\\\"\"" for node in self.children_immediate_db_info]
        
        # 添加"重复播放"选项
        repeat_option = f"\"\\\"{ PromptTemplate.VARIABLES.get('REPEAT_OPTION', '重複播放') }\\\"\""
        node_names.append(repeat_option)
        
        # 添加"无关上述"选项
        unrelated_option = f"\"\\\"{ PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION'] }\\\"\""
        node_names.append(unrelated_option)
        
        # 用 OR 操作符连接所有选项
        return " | ".join(node_names)

    def prepare_system_prompt_option_text(self) -> str:
        """准备系统提示选项文本，返回格式化的分类规则文本
        
        Returns:
            str: 格式化的分类规则文本，例如：
                1. 选项1
                产品咨询、技术支持
                - **規則**
                查詢產品信息、功能、價格等相關問題，或技術支持相關問題
                
                2. 选项2
                
                - **規則**
                無特定規則
                
                3. 重複播放
                
                - **規則**
                當用戶表示未聽清楚或需要重複播放音訊時使用
        """
        options_text = ""
        template_text = PromptTemplate.GENERAL_TEMPLATE["OPTIONS"]
        
        # 初始化选项编号计数器
        option_number = 0
        
        # 处理每个子节点
        for i, node in enumerate(self.children_immediate_db_info):
            # 构建选项文本块
            option_number = i + 1
            intermediate_text = template_text.replace(
                PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_NAME"], f"{option_number}. {node.name}"
            ).replace(
                PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_KEYWORDS"], ", ".join(node.keywords)
            ).replace(
                PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_RULES"], ", ".join(getattr(node, 'rules', []))
            )
            options_text += intermediate_text
        
        # 添加"重复播放"选项
        option_number += 1
        repeat_option_text = template_text.replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_NAME"], f"{option_number}. {PromptTemplate.VARIABLES.get('REPEAT_OPTION', '重複播放')}"
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_KEYWORDS"], PromptTemplate.REPEAT_SETTINGS.get('REPEAT_KEYWORDS', '重複、再講一次、再播一次、聽不清楚、沒聽清楚、再說一次、再說一遍')
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_RULES"], PromptTemplate.REPEAT_SETTINGS.get('REPEAT_RULE', '當用戶表示未聽清楚或需要重複播放音訊時使用')
        )
        options_text += repeat_option_text
        
        # 添加"无关上述"选项
        option_number += 1
        unrelated_option_text = template_text.replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_NAME"], f"{option_number}. {PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION']}"
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_KEYWORDS"], ""
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_RULES"], PromptTemplate.UNRELATED_SETTINGS['UNRELATED_RULE']
        )
        options_text += unrelated_option_text
        
        # 使用模板格式化最终输出
        return options_text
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
    def prepare_prompt(self) -> str:
        """NEW VERSION - 包含查询和原始查询占位符"""
        # 包含 {{query}} 和 {{original_query}} 占位符，后者会在 replace_prompt_template 中被处理
        return PromptTemplate.RESERVED_PLACEHOLDER["QUERY"] + "\n" + PromptTemplate.RESERVED_PLACEHOLDER.get("ORIGINAL_QUERY", "")
            
        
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
        
    def prepare_contact_request_option_text(self) -> str:
        """准备contact_request类型的选项文本，返回格式化的分类规则文本
        
        Returns:
            str: 格式化的分类规则文本，例如：
                1. 需要專人聯絡
                - 關鍵字：是、對、好、可以、OK
                - 規則：簡單肯定回答應優先判斷為需要專人聯絡
                
                2. 不需要專人聯絡
                - 關鍵字：不用、不需要、不用了
                - 規則：明確表示不需要時使用
                
                3. 無關上述
                - 關鍵字：重複、再說一次、聽不清楚
                - 規則：用戶要求重複播放音訊或與聯絡確認無關時使用
        """
        options_text = ""
        template_text = PromptTemplate.GENERAL_TEMPLATE["OPTIONS"]
        
        # 选项1: 需要專人聯絡
        option1_text = template_text.replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_NAME"], "1. 需要專人聯絡"
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_KEYWORDS"], "是、對、好、可以、OK、嗯、行、對啊、是的、沒錯"
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_RULES"], "簡單肯定回答（如「嗯」、「是」、「對」、「好」）應優先判斷為需要專人聯絡"
        )
        options_text += option1_text
        
        # 选项2: 不需要專人聯絡
        option2_text = template_text.replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_NAME"], "2. 不需要專人聯絡"
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_KEYWORDS"], "不用、不需要、不用了"
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_RULES"], "明確表示「不用」、「不需要」、「不用了」等否定詞語時使用"
        )
        options_text += option2_text
        
        # 选项3: 無關上述
        repeat_keywords = PromptTemplate.REPEAT_SETTINGS.get('REPEAT_KEYWORDS', '重複、再講一次、再播一次、聽不清楚、沒聽清楚、再說一次、再說一遍、可唔可以重複、可唔可以重複一下')
        unrelated_option_text = template_text.replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_NAME"], f"3. {PromptTemplate.UNRELATED_SETTINGS['UNRELATED_OPTION']}"
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_KEYWORDS"], repeat_keywords
        ).replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OPTIONS_RULES"], "用戶要求重複播放音訊或與聯絡確認無關的內容時使用（優先級最高）"
        )
        options_text += unrelated_option_text
        
        return options_text
    
    def prepare_system_prompt(self) -> str:
        """准备系统提示"""
        if not self.check_contact_type():
            # 使用GENERAL_CLASSIFICATION中的SYSTEM_PROMPT模板
            output_format = PromptTemplate.GENERAL_TEMPLATE["OUTPUT_FORMAT"].replace(
                PromptTemplate.RESERVED_PLACEHOLDER["EXAMPLE_ANSWER"], self.prepare_example_answer_text()
            )
            examples_text = self.prepare_examples_text()
            system_prompt = PromptTemplate.GENERAL_CLASSIFICATION["SYSTEM_PROMPT"].replace(
                PromptTemplate.RESERVED_PLACEHOLDER["CLASSIFICATION"], self.prepare_system_prompt_option_text()
            ).replace(
                PromptTemplate.RESERVED_PLACEHOLDER["OUTPUT_FORMAT"], output_format
            ).replace(
                PromptTemplate.RESERVED_PLACEHOLDER.get("EXAMPLES", "{{examples}}"), examples_text
            )
            return system_prompt
        else:
            # 使用CONTACT_REQUEST中的SYSTEM_PROMPT模板，添加编号选项列表
            output_format = PromptTemplate.GENERAL_TEMPLATE["OUTPUT_FORMAT"].replace(
                PromptTemplate.RESERVED_PLACEHOLDER["EXAMPLE_ANSWER"], PromptTemplate.VARIABLES["CONTACT_REQUEST_NEED"]
            )
            # 准备编号选项文本
            option_text = self.prepare_contact_request_option_text()
            system_prompt = PromptTemplate.CONTACT_REQUEST["SYSTEM_PROMPT"].replace(
                PromptTemplate.RESERVED_PLACEHOLDER["CLASSIFICATION"], option_text
            ).replace(
                PromptTemplate.RESERVED_PLACEHOLDER["OUTPUT_FORMAT"], output_format
            )
            return system_prompt
        
    def prepare_reconfirm_yes_no_prompt(self) -> str:
        """准备确认提示"""
        return PromptTemplate.RESERVED_PLACEHOLDER["QUERY"]
    
    def prepare_reconfirm_yes_no_grammar(self) -> str:
        """准备确认提示语法规则"""
        return PromptTemplate.RECONFIRM_YES_NO["GRAMMAR"]
    
    def prepare_reconfirm_yes_no_system_prompt(self) -> str:
        """准备确认提示系统提示"""
        output_format = PromptTemplate.GENERAL_TEMPLATE["OUTPUT_FORMAT"].replace(
            PromptTemplate.RESERVED_PLACEHOLDER["EXAMPLE_ANSWER"], PromptTemplate.VARIABLES["POSITIVE_RESPONSE"]
        )
        system_prompt = PromptTemplate.RECONFIRM_YES_NO["SYSTEM_PROMPT"].replace(
            PromptTemplate.RESERVED_PLACEHOLDER["OUTPUT_FORMAT"], output_format
        )
        return system_prompt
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
