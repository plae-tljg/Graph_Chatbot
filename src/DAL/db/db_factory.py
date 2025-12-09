from src.DAL.db.database import DatabaseConnection

class DBFactory:
    """
    数据库工厂类，管理所有数据库相关实例的单例模式
    确保整个应用程序中共用同一个数据库连接和仓库实例
    """
    _instance = None
    _db_connection = None
    _phone_node_repo = None
    _node_edge_repo = None
    _node_rule_repo = None
    _node_example_answer_repo = None
    _verbal_text_repo = None
    _session_log_repo = None
    _conversation_log_repo = None
    _llm_prompt_log_repo = None
    _navigation_feedback_repo = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DBFactory, cls).__new__(cls)
            # 初始化数据库连接（单例）
            cls._db_connection = DatabaseConnection()
            
            # 初始化各个仓库实例（共用同一个数据库连接）
            cls._phone_node_repo = None
            cls._node_edge_repo = None
            cls._node_rule_repo = None
        return cls._instance
    
    @property
    def db_connection(self):
        """获取单例数据库连接实例"""
        return self._db_connection
    
    @property
    def phone_node_repo(self):
        """获取单例PhoneNodeRepository实例"""
        if self._phone_node_repo is None:
            # 延迟导入，避免循环引用
            from src.DAL.db.db_clients.phone_node import PhoneNodeRepository
            self._phone_node_repo = PhoneNodeRepository()
            # 确保使用工厂的数据库连接
            self._phone_node_repo.db = self._db_connection
            
            # 如果已经创建了edge_repo，确保设置正确的引用
            if self._node_edge_repo:
                self._phone_node_repo.edge_repo = self._node_edge_repo
            # 如果已经创建了rule_repo，确保设置正确的引用
            if self._node_rule_repo:
                self._phone_node_repo.rule_repo = self._node_rule_repo
        return self._phone_node_repo
    
    @property
    def node_edge_repo(self):
        """获取单例NodeEdgeRepository实例"""
        if self._node_edge_repo is None:
            # 延迟导入，避免循环引用
            from src.DAL.db.db_clients.node_edge import NodeEdgeRepository
            self._node_edge_repo = NodeEdgeRepository()
            # 确保使用工厂的数据库连接
            self._node_edge_repo.db = self._db_connection
            
            # 如果phone_node_repo已经创建，确保edge_repo使用相同的实例
            if self._phone_node_repo:
                self._phone_node_repo.edge_repo = self._node_edge_repo
        return self._node_edge_repo

    @property
    def node_rule_repo(self):
        """获取单例NodeRuleRepository实例"""
        if self._node_rule_repo is None:
            # 延迟导入，避免循环引用
            from src.DAL.db.db_clients.node_rule import NodeRuleRepository
            self._node_rule_repo = NodeRuleRepository()
            # 确保使用工厂的数据库连接
            self._node_rule_repo.db = self._db_connection
            
            # 如果phone_node_repo已经创建，确保rule_repo使用相同的实例
            if self._phone_node_repo:
                self._phone_node_repo.rule_repo = self._node_rule_repo
        return self._node_rule_repo
    
    @property
    def node_example_answer_repo(self):
        """获取单例NodeExampleAnswerRepository实例"""
        if self._node_example_answer_repo is None:
            # 延迟导入，避免循环引用
            from src.DAL.db.db_clients.node_example_answer import NodeExampleAnswerRepository
            self._node_example_answer_repo = NodeExampleAnswerRepository()
            # 确保使用工厂的数据库连接
            self._node_example_answer_repo.db = self._db_connection
        return self._node_example_answer_repo

    @property
    def verbal_text_repo(self):
        """获取口语化文本仓库"""
        if self._verbal_text_repo is None:
            from src.DAL.db.db_clients.verbal_text import VerbalTextRepository
            self._verbal_text_repo = VerbalTextRepository(self._db_connection)
        return self._verbal_text_repo
    
    @property
    def session_log_repo(self):
        """获取会话日志仓库"""
        if self._session_log_repo is None:
            from src.DAL.db.db_clients.session_log import SessionLogRepository
            self._session_log_repo = SessionLogRepository(self._db_connection)
        return self._session_log_repo
    
    @property
    def conversation_log_repo(self):
        """获取对话日志仓库"""
        if self._conversation_log_repo is None:
            from src.DAL.db.db_clients.conversation_log import ConversationLogRepository
            self._conversation_log_repo = ConversationLogRepository(self._db_connection)
        return self._conversation_log_repo

    @property
    def llm_prompt_log_repo(self):
        """获取LLM提示日志仓库"""
        if self._llm_prompt_log_repo is None:
            from src.DAL.db.db_clients.llm_prompt_log import LLMPromptLogRepository
            self._llm_prompt_log_repo = LLMPromptLogRepository(self._db_connection)
        return self._llm_prompt_log_repo

    @property
    def navigation_feedback_repo(self):
        """获取导航反馈仓库"""
        if self._navigation_feedback_repo is None:
            from src.DAL.db.db_clients.navigation_feedback import NavigationFeedbackRepository
            self._navigation_feedback_repo = NavigationFeedbackRepository(self._db_connection)
        return self._navigation_feedback_repo

# 为了方便使用，提供一个全局实例
db_factory = DBFactory()