# SQL 脚本说明

本目录包含用于创建数据库表的 SQL 脚本，供开发者参考使用。

**注意**：这些 SQL 脚本主要用于参考和文档目的。实际表创建通过 Python 代码（`create_tables.py`）完成，以确保与代码逻辑保持一致。

## 表创建顺序

由于表之间存在外键依赖关系，创建表时必须按照以下顺序执行：

### 1. 基础表（无依赖）
- `create_phone_nodes.sql` - 电话节点表（核心表）

### 2. 依赖 phone_nodes 的表
- `create_node_edges.sql` - 节点关系表（依赖 phone_nodes）
- `create_node_rules.sql` - 节点规则表（依赖 phone_nodes）
- `create_verbal_texts.sql` - 口语化文本表（依赖 phone_nodes）

### 3. 会话和日志表
- `create_session_logs.sql` - 会话日志表（独立表）
- `create_conversation_logs.sql` - 对话日志表（依赖 session_logs）
- `create_navigation_feedback.sql` - 导航反馈表（依赖 session_logs 和 conversation_logs）

## 表结构说明

### phone_nodes
电话导航系统的核心节点表，存储所有菜单节点信息。

### node_edges
存储节点之间的父子关系（边）。

### node_rules
存储每个节点的匹配规则。

### verbal_texts
存储口语化文本（主要用于数字转中文等TTS优化），支持两种类型：
- `node`: 节点相关的口语文本（关联 node_id）
- `shared`: 共享音频的口语文本（使用 shared_key）

### session_logs
记录会话的初始化信息，包括：
- 会话ID
- 创建和更新时间
- LLM提供商
- 训练模式
- 消息总数

### conversation_logs
记录详细的对话信息，包括：
- 用户输入
- 系统回复
- 当前节点和下一节点
- 导航状态和策略
- LLM结果

### navigation_feedback
记录用户通过DTMF键反馈的导航错误信息，包括：
- 会话ID（关联到 session_logs）
- 对话记录ID（关联到 conversation_logs，可选）
- 反馈类型（node_audio、phone_redirecting、unrelated_prompt）
- DTMF输入（如 '*' 或 '1'）
- 当前节点ID
- 用户备注（可选）

## 使用方式

### 方式1：使用 Python 脚本（推荐）
```bash
python -m src.DAL.db.db_clients.create_tables
```

### 方式2：直接执行 SQL 脚本
如果需要手动执行 SQL 脚本，请按照上述顺序依次执行：

```bash
psql -U postgres -d graph_chatbot -f create_phone_nodes.sql
psql -U postgres -d graph_chatbot -f create_node_edges.sql
psql -U postgres -d graph_chatbot -f create_node_rules.sql
psql -U postgres -d graph_chatbot -f create_verbal_texts.sql
psql -U postgres -d graph_chatbot -f create_session_logs.sql
psql -U postgres -d graph_chatbot -f create_conversation_logs.sql
psql -U postgres -d graph_chatbot -f create_navigation_feedback.sql
```

## 注意事项

1. **外键约束**：确保按照依赖顺序创建表，否则会报错
2. **级联删除**：删除父表记录时，相关子表记录会自动删除（ON DELETE CASCADE）
3. **唯一约束**：某些字段有唯一性约束，插入重复数据会失败
4. **索引**：所有表都创建了必要的索引以提高查询性能

