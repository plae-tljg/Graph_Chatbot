#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能电话导航系统 - 管理界面API路由

该模块提供管理界面所需的API端点
"""

"""
智能电话导航系统 - 管理界面API路由

该模块已完全模块化，所有路由已迁移到 src/api/routes/ 目录下的各个模块文件。
此文件保留用于向后兼容，但不再包含任何路由定义。

所有路由模块：
- page_routes.py: 页面路由
- rule_routes.py: 规则管理路由
- node_routes.py: 节点管理路由
- tree_routes.py: 树结构管理路由
- shared_audio_routes.py: 共享音频管理路由
- verbal_text_routes.py: 口语化文本管理路由
- example_answer_routes.py: 示例答案管理路由
- audio_generation_routes.py: 音频生成和版本管理路由
- history_routes.py: 历史记录和日志管理路由
- template_routes.py: 模板管理路由
- tts_routes.py: TTS 相关路由
"""

# 从模块化路由导入蓝图（所有路由共享同一个蓝图）
from src.api.routes import admin_bp

#region: shared audio management (已迁移到 src/api/routes/shared_audio_routes.py)
# ============================================================
# 共享音频管理路由已迁移到 src/api/routes/shared_audio_routes.py
# 口语化文本管理路由已迁移到 src/api/routes/verbal_text_routes.py
# ============================================================
# ============================================================
#endregion: shared audio management

#region: phone nodes management (已迁移到 src/api/routes/node_routes.py)
# ============================================================
# 节点API路由已迁移到 src/api/routes/node_routes.py
# ============================================================
#endregion: phone nodes management

#region: tree structure management (已迁移到 src/api/routes/tree_routes.py)
# ============================================================
# 树结构API已迁移到 src/api/routes/tree_routes.py
# ============================================================
#endregion: tree structure management

#region: rules management (已迁移到 src/api/routes/rule_routes.py)
# ============================================================
# 规则管理路由已迁移到模块化文件 src/api/routes/rule_routes.py
# ============================================================
#endregion: rules management

#region: example answers management (已迁移到 src/api/routes/example_answer_routes.py)
# ============================================================
# 示例答案管理路由已迁移到 src/api/routes/example_answer_routes.py
# ============================================================
#endregion: example answers management

#region: audio generation and version management (已迁移到 src/api/routes/audio_generation_routes.py)
# ============================================================
# 音频生成和版本管理路由已迁移到 src/api/routes/audio_generation_routes.py
# ============================================================
#endregion: audio generation and version management

#region: history & logging dashboards (已迁移到 src/api/routes/history_routes.py)
# ============================================================
# 历史记录和日志管理路由已迁移到 src/api/routes/history_routes.py
# ============================================================
#endregion: history & logging dashboards

#region: template management (已迁移到 src/api/routes/template_routes.py)
# ============================================================
# 模板管理路由已迁移到 src/api/routes/template_routes.py
# ============================================================
#endregion: template management
