# 反馈功能实现说明

## 概述

已实现结构化日志记录和反馈功能，允许用户在播放音频时按 `*` 键表示"不喜欢"，系统会记录反馈到LLM服务器。

## 实现的功能

### 1. 结构化日志记录

系统现在会记录以下结构化信息：

- **session_id**: LLM服务器返回的会话ID
- **conversation_id**: LLM服务器返回的对话记录ID（可能为null，如果日志被禁用）
- **node_id**: 当前节点ID
- **request_id**: FastAGI服务器生成的请求ID
- **UNIQUEID**: Asterisk通道的唯一ID

这些信息通过AGI变量传递给拨号计划，并用于反馈记录。

### 2. 反馈记录

当用户按 `*` 键时，系统会：

1. 停止当前音频播放
2. 记录反馈到LLM服务器API (`POST /api/admin/feedback`)
3. 继续正常流程（播放beep，返回录音循环）

### 3. 支持的反馈类型

根据FEEDBACK_ENDPOINTS.md文档，支持以下反馈类型：

- **node_audio**: 节点音频播放时的反馈
- **phone_redirecting**: 电话转接时的反馈
- **unrelated_prompt**: 无关提示处理时的反馈

## 文件修改

### 1. 新增文件

- `configs/asterisk_dialplan_fastagi_feedback.conf`: 支持反馈功能的拨号计划配置

### 2. 修改的文件

#### `src/clients/llm_client.py`
- 提取并返回 `conversation_id` 和 `session_id` 字段

#### `src/core/phone_chatbot.py`
- 传递 `conversation_id` 和 `session_id` 到结果字典

#### `src/servers/fastagi_server.py`
- 设置AGI变量：`AGI_SESSION_ID`, `AGI_CONVERSATION_ID`, `AGI_NODE_ID`
- 添加反馈处理端点：`/feedback`
- 实现 `handle_feedback()` 方法
- 实现 `_record_feedback_to_api()` 方法

## 使用方法

### 1. 使用新的拨号计划配置

将 `configs/asterisk_dialplan_fastagi_feedback.conf` 复制到Asterisk配置目录，或替换现有的拨号计划配置。

### 2. 配置LLM服务器地址

确保 `Config.LLM_URL` 正确配置，FastAGI服务器会使用此地址调用反馈API。

### 3. 测试反馈功能

1. 拨打电话
2. 在播放任何音频时按 `*` 键
3. 检查LLM服务器日志，确认反馈已记录

## AGI变量说明

FastAGI服务器会设置以下AGI变量，供拨号计划使用：

| 变量名 | 说明 | 示例值 |
|--------|------|--------|
| `AGI_SESSION_ID` | LLM服务器返回的会话ID | `"ad229d07-716b-44d0-aaef-1bd881fa86e3"` |
| `AGI_CONVERSATION_ID` | LLM服务器返回的对话记录ID | `"456"` 或 `""` (如果为null) |
| `AGI_NODE_ID` | 当前节点ID | `"21"` |
| `AGI_ACTION` | 操作类型 | `"node_audio"`, `"tts"`, `"redirect"`, `"error"` |
| `AGI_REDIRECT_NODE_ID` | 重定向节点ID（仅重定向时） | `"21"` |

## 反馈记录流程

```
用户按*键
    ↓
拨号计划检测到*键中断
    ↓
调用FastAGI反馈端点: agi://127.0.0.1:4573/feedback?session_id&conversation_id&feedback_type&node_id&*
    ↓
FastAGI服务器解析参数
    ↓
调用LLM服务器API: POST /api/admin/feedback
    ↓
记录反馈到数据库
    ↓
返回成功，继续正常流程
```

## 反馈API调用示例

FastAGI服务器会发送以下请求到LLM服务器：

```json
POST /api/admin/feedback
{
    "session_id": "ad229d07-716b-44d0-aaef-1bd881fa86e3",
    "feedback_type": "node_audio",
    "dtmf_input": "*",
    "conversation_log_id": 456,
    "current_node_id": 21
}
```

## 注意事项

1. **conversation_id可能为null**: 如果LLM服务器的日志记录被禁用，`conversation_id` 可能为 `null`。反馈API仍然可以记录（`conversation_log_id` 是可选的）。

2. **反馈记录失败不影响流程**: 如果反馈记录失败，系统会记录警告日志但继续正常流程，不会影响通话。

3. **多个prompting**: 一个channel可能有多个prompting（多次录音-处理循环），每次都会设置新的 `conversation_id`，确保反馈关联到正确的对话轮次。

4. **反馈时机**: 用户可以在播放任何音频时按 `*` 键，系统会根据当前 `AUDIO_STATE` 确定反馈类型。

## 调试

### 查看FastAGI日志

```bash
# 查看反馈记录日志
grep "Recording feedback" /path/to/fastagi.log

# 查看AGI变量设置
grep "Set feedback variables" /path/to/fastagi.log
```

### 查看拨号计划日志

在Asterisk CLI中：
```
asterisk -rvvv
# 查看拨号计划执行日志
```

### 验证反馈记录

使用LLM服务器的管理API查询反馈：

```bash
curl "http://llm-server:8003/api/admin/feedback?session_id=<session_id>"
```

## 后续改进建议

1. **反馈统计**: 在LLM服务器端添加反馈统计和分析功能
2. **实时监控**: 添加实时反馈监控面板
3. **自动改进**: 根据反馈数据自动调整导航逻辑
4. **用户确认**: 在记录反馈后播放确认音频（可选）

