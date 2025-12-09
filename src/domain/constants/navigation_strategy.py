"""
导航策略常量定义
集中维护导航策略相关的状态和类型常量，避免硬编码字符串
"""


class NavigationConstants:
    """导航策略常量类
    
    集中定义所有导航策略相关的常量，包括：
    - 导航结果状态（成功、失败、重定向）
    - 导航策略类型（电话导航、向下导航、全局导航等）
    - 节点类型名称（仅用于参考）
    """
    
    # 导航结果状态
    class Result:
        """导航结果状态常量"""
        SUCCESS = "success"
        FAILED = "failed"
        REDIRECT = "redirect"
    
    # 导航策略类型
    class Strategy:
        """导航策略类型常量
        
        用于标识导航过程中使用的不同策略类型
        """
        # 电话导航：在联系类型节点上，用户确认需要转接 (i.e. finished confirming already)
        PHONE_NAVIGATION = "phone navigation"
        
        # 向下导航：从当前节点向下导航到子节点
        DOWNWARD_NAVIGATION = "downward navigation"
        
        # 全局导航：从任意节点导航到系统中的其他节点
        GLOBAL_NAVIGATION = "global navigation"
        
        # 重复播放音频：用户要求重复播放当前节点的音频
        REPEAT_AUDIO = "repeat_audio"
        
        # 导航失败：所有导航策略都失败
        NAVIGATION_FAILED = "navigation failed"
        
        # 向下导航失败：向下导航策略失败
        DOWNWARD_FAILED = "downward failed"
    
    # 节点类型名称（仅用于参考/日志）
    class NodeTypeName:
        """节点类型名称常量（仅用于参考）"""
        ORDINARY_NODE = "ordinary node"
        CONTACT_NODE = "contact node"
    
    # 导航结果名称（仅用于参考/日志）
    class ResultName:
        """导航结果名称常量（仅用于参考）"""
        SUCCESS = "success"
        FAILED = "failed"
        REDIRECT_TO_CONTACT = "redirect to contact"

