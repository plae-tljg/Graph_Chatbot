# 导航错误反馈 API 文档

## 概述

本文档说明如何使用导航错误反馈功能，允许用户在通话流程中通过按DTMF键（如`*`或`1`）来标记导航错误，并记录到数据库用于调试和分析。

## ⚠️ 重要更新说明

为了支持反馈功能，以下**现有API端点**已经增强，在响应中新增了 `conversation_id` 和 `session_id` 字段：

- `POST /api/sessions/<session_id>/chat` - 现在返回 `conversation_id` 和 `session_id`
- `GET /api/sessions/<session_id>/info` - 现在返回 `conversation_id` 和 `session_id`

这些字段是**向后兼容的**，不会影响现有功能，但FastAGI应该利用这些字段来记录反馈。详细说明请参见"获取会话和对话ID"章节。

## 功能说明

用户可以在以下三种场景中提供反馈：

1. **节点音频播放时** (`node_audio`)：当导航将用户带到一个节点并播放音频时，如果用户认为导航不正确，可以按DTMF键反馈。

2. **电话转接时** (`phone_redirecting`)：在联系类型节点上，当系统检查用户提示是否要转接到人工热线时，如果用户认为处理不正确，可以按DTMF键反馈。

3. **无关提示处理** (`unrelated_prompt`)：当用户提示无法向下导航或通过全局导航到其他地方，得到LLM响应如"unrelated"等，然后播放节点错误提示让用户重新说话时，如果用户认为处理不正确，可以按DTMF键反馈。

## API 端点

### 1. 创建反馈记录

**端点：** `POST /api/admin/feedback`

**请求体：**
```json
{
    "session_id": "会话ID（必需）",
    "feedback_type": "反馈类型（必需）",
    "dtmf_input": "DTMF输入（必需）",
    "conversation_log_id": 对话记录ID（可选）,
    "current_node_id": 当前节点ID（可选）,
    "user_comment": "用户备注（可选）"
}
```

**反馈类型 (`feedback_type`) 有效值：**
- `node_audio`: 节点音频播放时的反馈
- `phone_redirecting`: 电话转接时的反馈
- `unrelated_prompt`: 无关提示处理时的反馈

**DTMF输入 (`dtmf_input`)：**
- 用户按下的DTMF键，如 `"*"` 或 `"1"`

**响应：**
```json
{
    "success": true,
    "feedback_id": 123,
    "message": "反馈已记录"
}
```

**错误响应：**
```json
{
    "success": false,
    "error": "错误消息"
}
```

**状态码：**
- `201`: 成功创建
- `400`: 请求参数错误
- `404`: 会话不存在
- `500`: 服务器错误

### 2. 获取反馈列表

**端点：** `GET /api/admin/feedback`

**查询参数：**
- `session_id` (可选): 会话ID
- `feedback_type` (可选): 反馈类型
- `node_id` (可选): 节点ID
- `limit` (可选, 默认50): 限制数量
- `offset` (可选, 默认0): 偏移量

**响应：**
```json
{
    "success": true,
    "feedbacks": [
        {
            "id": 123,
            "session_id": "session-uuid",
            "feedback_type": "node_audio",
            "dtmf_input": "*",
            "current_node_id": 5,
            "conversation_log_id": 456,
            "user_comment": null,
            "created_at": "2024-01-01T12:00:00Z"
        }
    ],
    "total": 100
}
```

### 3. 获取单个反馈详情

**端点：** `GET /api/admin/feedback/<feedback_id>`

**响应：**
```json
{
    "success": true,
    "feedback": {
        "id": 123,
        "session_id": "session-uuid",
        "feedback_type": "node_audio",
        "dtmf_input": "*",
        "current_node_id": 5,
        "conversation_log_id": 456,
        "user_comment": null,
        "created_at": "2024-01-01T12:00:00Z"
    }
}
```

### 4. 获取会话的所有反馈

**端点：** `GET /api/admin/feedback/session/<session_id>`

**查询参数：**
- `limit` (可选, 默认50): 限制数量
- `offset` (可选, 默认0): 偏移量

**响应：**
```json
{
    "success": true,
    "feedbacks": [...],
    "total": 10
}
```

## 获取会话和对话ID

为了记录反馈，FastAGI需要获取 `session_id` 和 `conversation_log_id`。这些信息可以从以下API端点获取：

### ⚠️ 重要更新：现有端点增强

以下端点已经更新，现在在响应中包含 `conversation_id` 和 `session_id` 字段，以便FastAGI可以用于记录反馈。这些字段是**新增的**，不会影响现有功能，但FastAGI应该利用这些字段来记录反馈。

### 1. 创建新会话

**端点：** `POST /api/sessions/new`

**响应：**
```json
{
    "success": true,
    "session_id": "session-uuid",
    "session": {...}
}
```

**说明：** 此端点返回 `session_id`，这是记录反馈所需的第一个字段。

### 2. 处理用户查询（聊天）✨ 已增强

**端点：** `POST /api/sessions/<session_id>/chat`

**请求体：**
```json
{
    "message": "用户输入文本"
}
```

**响应（已增强）：**
```json
{
    "success": true,
    "message": "系统响应",
    "node_info": {...},
    "awaiting_contact_confirmation": false,
    "contact_redirect_ready": false,
    "contact_phone": "",
    "conversation_id": 456,  // ✨ 新增：对话记录ID（用于关联反馈）
    "session_id": "session-uuid"  // ✨ 新增：会话ID（用于确认和验证）
}
```

**重要说明：**
- `conversation_id`：这是本次对话的记录ID，用于将反馈关联到特定的对话轮次。如果日志记录被禁用，此字段可能为 `null`。
- `session_id`：会话ID，用于确认和验证。建议FastAGI保存此值以便后续使用。
- 这两个字段是**新增的**，不会破坏现有功能，但FastAGI应该利用它们来记录反馈。

### 3. 获取会话信息 ✨ 已增强

**端点：** `GET /api/sessions/<session_id>/info`

**响应（已增强）：**
```json
{
    "current_node": {...},
    "awaiting_contact_confirmation": false,
    "contact_redirect_ready": false,
    "contact_phone": "",
    "conversation_id": 456,  // ✨ 新增：最新的对话记录ID
    "session_id": "session-uuid"  // ✨ 新增：会话ID（用于确认和验证）
}
```

**重要说明：**
- `conversation_id`：返回该会话中**最新的**对话记录ID。如果会话中还没有对话记录，此字段可能为 `null`。
- `session_id`：会话ID，用于确认和验证。
- 此端点可用于在需要时获取最新的 `conversation_id`，例如在节点音频播放后需要记录反馈时。

### 4. 获取会话详情

**端点：** `GET /api/sessions/<session_id>`

**说明：** 此端点主要用于Web界面，返回会话的完整信息。虽然它不直接返回 `conversation_id`，但可以通过 `/api/sessions/<session_id>/info` 端点获取。

## FastAGI 集成指南

### 步骤 1: 保存会话和对话ID

在处理每个用户查询后，FastAGI应该保存返回的 `session_id` 和 `conversation_id`：

```python
# 调用聊天API
response = requests.post(
    f"http://api-server:8003/api/sessions/{session_id}/chat",
    json={"message": user_input}
)
data = response.json()

# 保存conversation_id和session_id（这些是新增的字段）
current_conversation_id = data.get('conversation_id')  # 可能为None（如果日志被禁用）
current_session_id = data.get('session_id', session_id)  # 用于确认

# 存储到变量或上下文中，以便后续使用
# 注意：如果conversation_id为None，仍然可以记录反馈（conversation_log_id是可选的）
```

**重要提示：**
- `conversation_id` 可能为 `None`（如果日志记录被禁用），但这不影响反馈记录，因为 `conversation_log_id` 在反馈API中是可选的。
- `session_id` 应该始终存在，用于验证会话的有效性。

### 步骤 2: 检测DTMF输入

在以下场景中，FastAGI应该监听DTMF输入：

1. **节点音频播放后**：播放节点音频后，等待用户输入或DTMF
2. **电话转接确认时**：在联系类型节点，等待用户确认时
3. **错误提示播放后**：当系统播放"无关提示"错误消息后

```python
# 示例：检测DTMF输入
dtmf_input = agi.get_data('prompt', timeout=5000)  # 等待5秒

# 检查是否是反馈DTMF键（如'*'或'1'）
if dtmf_input in ['*', '1']:
    # 这是反馈信号
    record_feedback(
        session_id=current_session_id,
        conversation_id=current_conversation_id,
        feedback_type='node_audio',  # 根据场景调整
        dtmf_input=dtmf_input,
        current_node_id=current_node_id
    )
```

### 步骤 3: 记录反馈

当检测到反馈DTMF键时，调用反馈API：

```python
def record_feedback(session_id, conversation_id, feedback_type, dtmf_input, current_node_id=None):
    """记录导航错误反馈"""
    api_url = "http://api-server:8003/api/admin/feedback"
    payload = {
        "session_id": session_id,
        "feedback_type": feedback_type,
        "dtmf_input": dtmf_input,
        "conversation_log_id": conversation_id,
        "current_node_id": current_node_id
    }
    
    try:
        response = requests.post(api_url, json=payload)
        if response.status_code == 201:
            print(f"反馈已记录: {feedback_type}")
            return True
        else:
            print(f"记录反馈失败: {response.json()}")
            return False
    except Exception as e:
        print(f"记录反馈时出错: {e}")
        return False
```

### 步骤 4: 根据场景选择反馈类型

根据当前场景选择合适的 `feedback_type`：

```python
# 场景1: 节点音频播放后
if playing_node_audio:
    feedback_type = 'node_audio'

# 场景2: 电话转接确认时
elif awaiting_contact_confirmation:
    feedback_type = 'phone_redirecting'

# 场景3: 错误提示播放后
elif playing_error_prompt:
    feedback_type = 'unrelated_prompt'
```

## 完整示例

以下是一个完整的FastAGI集成示例：

```python
import requests
import json

# API服务器地址
API_BASE_URL = "http://api-server:8003"

# 当前会话和对话ID（应该从之前的API调用中获取）
current_session_id = None
current_conversation_id = None
current_node_id = None

def handle_user_input(user_input, session_id):
    """处理用户输入"""
    global current_session_id, current_conversation_id, current_node_id
    
    # 调用聊天API
    response = requests.post(
        f"{API_BASE_URL}/api/sessions/{session_id}/chat",
        json={"message": user_input}
    )
    data = response.json()
    
    # 保存conversation_id和session_id
    current_session_id = data.get('session_id', session_id)
    current_conversation_id = data.get('conversation_id')
    current_node_id = data.get('node_info', {}).get('node_id')
    
    return data

def check_for_feedback_dtmf(feedback_type):
    """检查是否有反馈DTMF输入"""
    global current_session_id, current_conversation_id, current_node_id
    
    # 等待DTMF输入（示例，实际实现取决于FastAGI框架）
    dtmf = wait_for_dtmf(timeout=5000)
    
    if dtmf in ['*', '1']:
        # 记录反馈
        record_feedback(
            session_id=current_session_id,
            conversation_id=current_conversation_id,
            feedback_type=feedback_type,
            dtmf_input=dtmf,
            current_node_id=current_node_id
        )
        return True
    return False

def record_feedback(session_id, conversation_id, feedback_type, dtmf_input, current_node_id=None):
    """记录反馈"""
    payload = {
        "session_id": session_id,
        "feedback_type": feedback_type,
        "dtmf_input": dtmf_input,
        "conversation_log_id": conversation_id,
        "current_node_id": current_node_id
    }
    
    response = requests.post(
        f"{API_BASE_URL}/api/admin/feedback",
        json=payload
    )
    
    if response.status_code == 201:
        print(f"反馈已记录: {feedback_type}")
        return True
    else:
        print(f"记录反馈失败: {response.text}")
        return False

# 使用示例
def main_flow():
    session_id = "your-session-id"
    
    # 处理用户输入
    response = handle_user_input("我想查询", session_id)
    
    # 根据响应状态决定是否监听反馈
    if response.get('node_info'):
        # 场景1: 节点音频播放后
        play_audio(response['node_info']['audio_url'])
        check_for_feedback_dtmf('node_audio')
    
    elif response.get('awaiting_contact_confirmation'):
        # 场景2: 电话转接确认时
        play_confirmation_prompt()
        check_for_feedback_dtmf('phone_redirecting')
    
    elif response.get('message') and 'unrelated' in response.get('message', '').lower():
        # 场景3: 错误提示播放后
        play_error_prompt()
        check_for_feedback_dtmf('unrelated_prompt')
```

## 注意事项

1. **会话ID管理**：确保FastAGI正确保存和传递 `session_id`，这是记录反馈的关键。

2. **对话ID获取**：`conversation_id` 只在成功记录对话日志后才会返回。如果日志记录被禁用，该字段可能为 `null`。

3. **反馈时机**：FastAGI应该在适当的时机监听DTMF输入，不要在所有场景都监听，以免干扰正常流程。

4. **错误处理**：如果反馈记录失败，不应该影响正常的通话流程。建议记录错误日志但继续处理。

5. **DTMF键选择**：建议使用 `*` 或 `1` 作为反馈键，但可以根据需要调整。

## 数据库表结构

反馈记录存储在 `navigation_feedback` 表中，包含以下字段：

- `id`: 主键
- `session_id`: 会话ID（外键到 `session_logs`）
- `feedback_type`: 反馈类型
- `dtmf_input`: DTMF输入
- `current_node_id`: 当前节点ID
- `conversation_log_id`: 对话记录ID（外键到 `conversation_logs`，可为空）
- `user_comment`: 用户备注（可选）
- `created_at`: 创建时间

## 查询和分析

可以使用管理API查询反馈记录，用于分析和调试：

```bash
# 获取所有反馈
curl "http://api-server:8003/api/admin/feedback"

# 获取特定会话的反馈
curl "http://api-server:8003/api/admin/feedback/session/<session_id>"

# 获取特定类型的反馈
curl "http://api-server:8003/api/admin/feedback?feedback_type=node_audio"
```

