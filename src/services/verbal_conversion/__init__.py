"""
普通话书面语转口语服务模块
"""

from .rule_converter import VerbalConverter
from .verbal_service import VerbalService, VerbalResult

__all__ = ["VerbalConverter", "VerbalService", "VerbalResult"]

