# FastAGI 服务器端事实检查文档

## 概述

本文档用于 FastAGI 服务器端进行自我检查（fact check），确保正确识别和处理联系类型节点的确认状态和电话转接需求。

## 问题描述

当用户在联系类型节点（contact type node）成功确认需要转接电话时，后端 API 会设置转接就绪状态，但 FastAGI 服务器端可能没有正确识别这个状态，导致没有执行电话转接。

## API 响应格式

### 标准响应结构

每次调用 `/api/sessions/<session_id>/chat` 或 `/api/sessions/<session_id>/info` 时，API 会返回以下 JSON 格式：

```json
{
  "success": true,
  "message": "响应消息内容",
  "node_info": {
    "node_id": 123,
    "name": "节点名称",
    "description": "节点描述",
    "phone": "电话号码",
    "node_type": "contact_request"
  },
  "awaiting_contact_confirmation": false,
  "contact_redirect_ready": true,
  "contact_phone": "12345678"
}
```

### 关键字段说明

| 字段名 | 类型 | 说明 | 可能的值 |
|--------|------|------|----------|
| `awaiting_contact_confirmation` | boolean | 是否正在等待用户确认联系请求 | `true` / `false` |
| `contact_redirect_ready` | boolean | **是否准备好执行电话转接** | `true` / `false` |
| `contact_phone` | string | **需要转接的电话号码** | 电话号码字符串，如 `"12345678"` 或空字符串 `""` |
| `node_info.node_type` | string | 节点类型 | `"contact_request"` 或其他类型 |

## 状态转换流程

### 阶段 1: 导航到联系节点

**API 响应状态：**
```json
{
  "awaiting_contact_confirmation": true,
  "contact_redirect_ready": false,
  "contact_phone": ""
}
```

**FastAGI 检查点：**
- [ ] `awaiting_contact_confirmation` 必须为 `true`
- [ ] `contact_redirect_ready` 必须为 `false`
- [ ] `contact_phone` 应该为空字符串或当前节点的电话号码
- [ ] `node_info.node_type` 应该为 `"contact_request"`

**FastAGI 应执行的操作：**
- 播放节点音频
- 播放确认提示音频（询问用户是否需要专人联系）
- 等待用户输入（"是" 或 "否"）

---

### 阶段 2: 用户确认需要转接

**用户输入：** "是"、"好的"、"需要" 等确认词汇

**API 响应状态：**
```json
{
  "awaiting_contact_confirmation": false,
  "contact_redirect_ready": true,
  "contact_phone": "12345678"
}
```

**FastAGI 检查点（关键）：**
- [ ] `awaiting_contact_confirmation` 必须为 `false`（已确认，不再等待）
- [ ] **`contact_redirect_ready` 必须为 `true`（这是转接就绪的标志）**
- [ ] **`contact_phone` 必须包含有效的电话号码（非空字符串）**
- [ ] `node_info.node_type` 应该为 `"contact_request"` 或已返回根节点

**FastAGI 应执行的操作：**
- [ ] **检测到 `contact_redirect_ready === true`**
- [ ] **提取 `contact_phone` 字段的值**
- [ ] **执行电话转接：`Dial(PJSIP/${contact_phone})` 或类似操作**
- [ ] 播放确认消息（可选）

---

### 阶段 3: 用户取消转接

**用户输入：** "否"、"不需要"、"取消" 等拒绝词汇

**API 响应状态：**
```json
{
  "awaiting_contact_confirmation": false,
  "contact_redirect_ready": false,
  "contact_phone": ""
}
```

**FastAGI 检查点：**
- [ ] `awaiting_contact_confirmation` 必须为 `false`
- [ ] `contact_redirect_ready` 必须为 `false`
- [ ] `contact_phone` 应该为空字符串

**FastAGI 应执行的操作：**
- 播放取消确认消息
- 继续导航流程或返回主菜单

---

### 阶段 4: 用户输入无关内容

**用户输入：** 与确认无关的其他查询

**API 响应状态：**
```json
{
  "awaiting_contact_confirmation": false,
  "contact_redirect_ready": false,
  "contact_phone": ""
}
```

**FastAGI 检查点：**
- [ ] `awaiting_contact_confirmation` 必须为 `false`
- [ ] `contact_redirect_ready` 必须为 `false`
- [ ] 系统会尝试全局导航处理新查询

**FastAGI 应执行的操作：**
- 继续处理新的导航请求

## FastAGI 自我检查清单

### 每次 API 调用后必须检查

1. **解析 JSON 响应**
   - [ ] 成功解析 JSON 格式
   - [ ] 检查响应中是否包含 `contact_redirect_ready` 字段
   - [ ] 检查响应中是否包含 `contact_phone` 字段
   - [ ] 检查响应中是否包含 `awaiting_contact_confirmation` 字段

2. **检查转接就绪状态**
   ```python
   # 伪代码示例
   if response.get('contact_redirect_ready') == True:
       phone_number = response.get('contact_phone', '')
       if phone_number and phone_number.strip():
           # 执行转接
           execute_redirect(phone_number)
       else:
           # 错误：转接就绪但电话号码为空
           log_error("contact_redirect_ready is True but contact_phone is empty")
   ```

3. **验证电话号码格式**
   - [ ] `contact_phone` 不为 `None`
   - [ ] `contact_phone` 不为空字符串 `""`
   - [ ] `contact_phone` 去除空格后不为空
   - [ ] `contact_phone` 符合电话号码格式（根据你的系统要求）

4. **状态一致性检查**
   - [ ] 如果 `contact_redirect_ready === true`，则 `awaiting_contact_confirmation` 应该为 `false`
   - [ ] 如果 `contact_redirect_ready === true`，则 `contact_phone` 不应该为空

## 常见错误场景

### 错误 1: 未检查 `contact_redirect_ready` 字段

**错误代码：**
```python
# 错误：只检查 awaiting_contact_confirmation
if not response.get('awaiting_contact_confirmation'):
    # 执行转接 - 这是错误的！
    redirect(response.get('contact_phone'))
```

**正确代码：**
```python
# 正确：明确检查 contact_redirect_ready
if response.get('contact_redirect_ready') == True:
    phone = response.get('contact_phone', '')
    if phone:
        redirect(phone)
```

---

### 错误 2: 未验证电话号码是否为空

**错误代码：**
```python
# 错误：直接使用电话号码，可能为空
if response.get('contact_redirect_ready'):
    redirect(response.get('contact_phone'))  # 可能为空字符串！
```

**正确代码：**
```python
# 正确：验证电话号码非空
if response.get('contact_redirect_ready'):
    phone = response.get('contact_phone', '').strip()
    if phone:  # 确保不为空
        redirect(phone)
    else:
        log_error("contact_redirect_ready but phone is empty")
```

---

### 错误 3: 混淆状态字段

**错误代码：**
```python
# 错误：使用错误的字段判断
if response.get('awaiting_contact_confirmation') == False:
    # 这不能确定是否需要转接！
    redirect(response.get('contact_phone'))
```

**正确代码：**
```python
# 正确：使用 contact_redirect_ready 字段
if response.get('contact_redirect_ready') == True:
    redirect(response.get('contact_phone'))
```

## FastAGI 实现建议

### Python FastAGI 示例

```python
import json
import requests

def handle_contact_confirmation(session_id, user_input):
    """处理联系确认请求"""
    
    # 调用 API
    api_url = f"http://your-api-server:8003/api/sessions/{session_id}/chat"
    payload = {"message": user_input}
    response = requests.post(api_url, json=payload)
    data = response.json()
    
    # 事实检查：验证响应格式
    required_fields = ['contact_redirect_ready', 'contact_phone', 'awaiting_contact_confirmation']
    for field in required_fields:
        if field not in data:
            print(f"ERROR: Missing field '{field}' in API response")
            return False
    
    # 事实检查：检查转接就绪状态
    if data.get('contact_redirect_ready') == True:
        phone = data.get('contact_phone', '').strip()
        
        # 事实检查：验证电话号码
        if not phone:
            print(f"ERROR: contact_redirect_ready is True but contact_phone is empty")
            return False
        
        # 事实检查：验证状态一致性
        if data.get('awaiting_contact_confirmation') == True:
            print(f"WARNING: contact_redirect_ready is True but awaiting_contact_confirmation is also True")
            # 这可能表示状态不一致，但优先执行转接
        
        # 执行转接
        print(f"INFO: Redirecting to phone: {phone}")
        # 执行 Asterisk Dial 命令
        # agi.appexec('Dial', f'PJSIP/{phone}')
        return True
    
    return False
```

### Asterisk Dialplan 示例

```ini
[your-context]
; 处理 API 响应
exten => process_response,1,NoOp(Processing API response)
same => n,Set(API_RESPONSE=${FILTER(agi,${API_RESPONSE_JSON})})
same => n,NoOp(API Response: ${API_RESPONSE})

; 检查 contact_redirect_ready
same => n,GotoIf($["${JSON_DECODE(contact_redirect_ready,${API_RESPONSE})}" != "true"]?no_redirect)

; 提取电话号码
same => n,Set(CONTACT_PHONE=${JSON_DECODE(contact_phone,${API_RESPONSE})})
same => n,NoOp(Contact Phone: ${CONTACT_PHONE})

; 验证电话号码非空
same => n,GotoIf($["${CONTACT_PHONE}" = ""]?error_no_phone)

; 执行转接
same => n,NoOp(Redirecting to ${CONTACT_PHONE})
same => n,Dial(PJSIP/${CONTACT_PHONE},30)
same => n,Hangup()

no_redirect:
same => n,NoOp(No redirect needed)
same => n,Return()

error_no_phone:
same => n,NoOp(ERROR: contact_redirect_ready is true but contact_phone is empty)
same => n,Playback(error)
same => n,Return()
```

## 调试和日志

### 建议的日志输出

每次处理 API 响应时，FastAGI 应该记录：

```
[INFO] API Response received
[INFO]   - awaiting_contact_confirmation: false
[INFO]   - contact_redirect_ready: true
[INFO]   - contact_phone: 12345678
[INFO]   - node_type: contact_request
[INFO] Status check: READY FOR REDIRECT
[INFO] Executing redirect to: 12345678
```

### 错误日志示例

```
[ERROR] Missing field 'contact_redirect_ready' in API response
[ERROR] contact_redirect_ready is True but contact_phone is empty
[WARNING] contact_redirect_ready is True but awaiting_contact_confirmation is also True
```

## 测试用例

### 测试用例 1: 正常转接流程

1. 用户导航到联系节点
   - 预期：`awaiting_contact_confirmation = true`
2. 用户输入 "是"
   - 预期：`contact_redirect_ready = true`, `contact_phone = "12345678"`
3. FastAGI 检查
   - 预期：检测到转接就绪，执行转接

### 测试用例 2: 取消转接

1. 用户导航到联系节点
   - 预期：`awaiting_contact_confirmation = true`
2. 用户输入 "否"
   - 预期：`contact_redirect_ready = false`, `contact_phone = ""`
3. FastAGI 检查
   - 预期：不执行转接

### 测试用例 3: 状态不一致检测

1. API 返回异常状态
   - `contact_redirect_ready = true` 但 `contact_phone = ""`
2. FastAGI 检查
   - 预期：记录错误日志，不执行转接

## 总结

FastAGI 服务器端必须：

1. ✅ **始终检查 `contact_redirect_ready` 字段**（不是 `awaiting_contact_confirmation`）
2. ✅ **验证 `contact_phone` 字段非空**（在转接前）
3. ✅ **执行状态一致性检查**（确保逻辑正确）
4. ✅ **记录详细的日志**（便于调试）
5. ✅ **处理错误情况**（电话号码为空、字段缺失等）

**关键点：** `contact_redirect_ready === true` 是执行转接的唯一判断条件，必须配合非空的 `contact_phone` 使用。

