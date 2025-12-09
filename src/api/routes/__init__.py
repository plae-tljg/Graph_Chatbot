"""
管理界面路由模块
将所有路由按功能模块化
"""

from flask import Blueprint

# 创建主蓝图
admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')

# 导入所有路由模块（导入时会自动注册路由）
# 注意：导入顺序很重要，确保所有路由都被注册
from . import page_routes  # 页面路由（必须在最前面）
from . import rule_routes  # 规则路由
from . import node_routes  # 节点路由
from . import tree_routes  # 树结构路由
from . import shared_audio_routes  # 共享音频路由
from . import verbal_text_routes  # 口语化文本路由
from . import example_answer_routes  # 示例答案路由
from . import audio_generation_routes  # 音频生成路由
from . import history_routes  # 历史记录路由
from . import template_routes  # 模板管理路由
from . import tts_routes  # TTS 路由
from . import feedback_routes  # 反馈路由

