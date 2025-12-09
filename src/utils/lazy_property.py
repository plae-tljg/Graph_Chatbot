"""
惰性计算的属性装饰器，用于延迟计算属性值直到首次访问时再进行计算

使用该装饰器的方法会在首次调用时计算其值并缓存，后续调用直接返回缓存值
"""

def lazy_property(fn):
    """
    惰性属性装饰器
    
    将方法转换为只计算一次的属性，后续访问时直接返回之前计算的结果
    
    参数:
        fn: 要装饰的方法
        
    返回:
        装饰后的属性
    """
    attr_name = '_lazy_' + fn.__name__
    
    def _lazy_property(self):
        if not hasattr(self, attr_name):
            setattr(self, attr_name, fn(self))
        return getattr(self, attr_name)
    
    return property(_lazy_property) 