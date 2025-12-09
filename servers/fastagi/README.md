# FastAGI服务器

这是一个FastAGI服务器，用于与Asterisk电话服务器集成，提供图导航系统的语音交互功能。

```bash
python3 -m src.servers.fastagi_server
```

## 📁 项目结构

```
graph_chatbot/
├── src/                          # 源代码目录
│   ├── core/                     # 核心模块
│   │   ├── __init__.py
│   │   ├── config.py            # 配置管理
│   │   └── phone_chatbot.py     # 主处理器
│   ├── clients/                  # 客户端模块
│   │   ├── __init__.py
│   │   ├── asr_client.py        # ASR语音识别客户端
│   │   ├── llm_client.py        # LLM大语言模型客户端
│   │   └── tts_client.py        # TTS文本转语音客户端
│   ├── handlers/                 # 处理器模块
│   │   ├── __init__.py
│   │   └── asterisk_handler.py  # Asterisk处理器
│   ├── utils/                    # 工具模块
│   │   ├── __init__.py
│   │   └── logger.py            # 自定义日志系统
│   └── __init__.py
├── tests/                        # 测试目录
│   └── test_system.py           # 系统测试脚本
├── scripts/                      # 脚本目录
│   ├── phone_chatbot.agi        # Asterisk AGI脚本
│   └── start_system.py          # 系统启动脚本
├── configs/                      # 配置目录
│   └── asterisk_dialplan_example.conf  # Asterisk拨号计划示例
├── docs/                         # 文档目录
│   └── INSTALLATION.md          # 安装指南
├── examples/                     # 示例目录
│   ├── basic_usage.py           # 基本使用示例
│   ├── test_asr_simple.py       # 简单ASR测试
│   ├── test_llm_simple.py       # 简单LLM测试
│   └── test_tts_simple.py       # 简单TTS测试
├── main.py                      # 主入口文件
├── requirements.txt             # Python依赖
└── README.md                    # 项目说明
```

## 🏗️ 系统架构

系统采用模块化设计，包含以下主要组件：

- **核心模块** (`src/core/`) - 配置管理和主处理器
- **客户端模块** (`src/clients/`) - ASR、LLM、TTS服务调用
- **处理器模块** (`src/handlers/`) - Asterisk服务器交互
- **工具模块** (`src/utils/`) - 日志系统等工具

## 🔄 工作流程

1. **Asterisk扩展** 发送录音文件到Python脚本
2. **ASR服务** 将语音转换为文本
3. **LLM服务** 处理用户输入并生成回复
4. **TTS服务** 将回复文本转换为语音
5. **返回结果** 将生成的音频文件返回给Asterisk

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
export ASR_SERVER_URL=http://localhost:9999/transcribe
export LLM_SERVER_URL=http://localhost:8003
export TTS_SERVER_URL=http://localhost:9880/tts
export TEMP_DIR=/tmp/phone_chatbot
```

### 3. 测试系统

```bash
# 运行系统测试
python tests/test_system.py

# 查看系统状态
python main.py status

# 运行示例
python examples/basic_usage.py

# 直接测试各个客户端（推荐）
python src/clients/asr_client.py
python src/clients/llm_client.py
python src/clients/tts_client.py

# 或者使用示例脚本
python examples/test_asr_simple.py
python examples/test_llm_simple.py
python examples/test_tts_simple.py
```

### 4. 处理音频文件

```bash
python main.py input.wav output.wav conversation_123
```

## 📖 使用方法

### 命令行使用

```bash
# 基本用法
python main.py input_audio.wav output_audio.wav

# 带对话ID的用法
python main.py input_audio.wav output_audio.wav conversation_123

# 系统管理命令
python main.py status    # 显示系统状态
python main.py test      # 测试系统
python main.py cleanup   # 清理系统
```

### 编程接口使用

```python
from src.handlers.asterisk_handler import AsteriskHandler

# 创建处理器
handler = AsteriskHandler()

# 处理音频文件
success, error_msg = handler.handle_audio_file(
    "input.wav", 
    "output.wav", 
    "conversation_123"
)

if success:
    print("处理成功")
else:
    print(f"处理失败: {error_msg}")
```

### 客户端测试

每个客户端文件都包含内置测试，可以直接运行：

```bash
# ASR客户端测试
python src/clients/asr_client.py

# LLM客户端测试
python src/clients/llm_client.py

# TTS客户端测试
python src/clients/tts_client.py
```

### ASR测试

```python
from src.clients.asr_client import ASRClient

# 创建ASR客户端
asr_client = ASRClient()

# 简单ASR测试
success = asr_client.test_simple_recognition("input.wav")

# 带请求ID的ASR识别
success, result = asr_client.recognize_speech("input.wav", "request_123")
```

### LLM测试

```python
from src.clients.llm_client import LLMClient

# 创建LLM客户端
llm_client = LLMClient()

# 简单LLM测试
success = llm_client.test_simple_chat("你好，这是一个测试")

# 带请求ID的LLM聊天
success, result = llm_client.chat("测试消息", "conversation_123", "request_456")

# 会话管理
success, session_id = llm_client.create_session()
llm_client.reset_conversation("conversation_123")
llm_client.delete_conversation("conversation_123")
```

### TTS测试

```python
from src.clients.tts_client import TTSClient

# 创建TTS客户端
tts_client = TTSClient()

# 简单TTS测试
success = tts_client.test_simple_synthesis("你好，这是一个测试。", "output.wav")

# 带请求ID的TTS合成
success, result = tts_client.synthesize_speech("测试文本", "output.wav", "request_123")
```

## 🔧 Asterisk集成

### 1. 配置Asterisk拨号计划

编辑 `/etc/asterisk/extensions.conf`：

```asterisk
[phone_chatbot]
exten => 1000,1,Answer()
exten => 1000,2,Record(/tmp/input_${UNIQUEID}.wav,0,10,beep)
exten => 1000,3,AGI(phone_chatbot.agi,/tmp/input_${UNIQUEID}.wav,/tmp/output_${UNIQUEID}.wav,conv_${UNIQUEID})
exten => 1000,4,Playback(/tmp/output_${UNIQUEID})
exten => 1000,5,Goto(1000,2)
```

### 2. 设置AGI脚本

```bash
# 复制AGI脚本到Asterisk目录
sudo cp scripts/phone_chatbot.agi /var/lib/asterisk/agi-bin/
sudo chmod +x /var/lib/asterisk/agi-bin/phone_chatbot.agi
```

### 3. 重启Asterisk

```bash
sudo systemctl restart asterisk
```

## 📋 服务要求

### ASR服务

需要提供HTTP API端点：
- URL: `POST /transcribe`
- 输入: 音频文件 (multipart/form-data)
- 输出: JSON格式的识别结果
```json
{
    "transcription": "识别出的文本内容"
}
```

### LLM服务

需要提供HTTP API端点：
- URL: `POST /api/sessions/new` - 创建新会话
- URL: `POST /api/sessions/{session_id}/chat` - 发送消息
- URL: `GET /api/sessions/{session_id}/info` - 获取会话信息
- URL: `POST /api/sessions/{session_id}/reset` - 重置会话
- URL: `DELETE /api/sessions/{session_id}` - 删除会话
- URL: `GET /api/sessions` - 获取会话列表

**聊天请求格式：**
```json
{
    "message": "用户消息"
}
```

**聊天响应格式：**
```json
{
    "success": true,
    "message": "AI回复内容",
    "node_info": {
        "name": "当前节点名称",
        "description": "节点描述"
    }
}
```

### TTS服务

需要提供HTTP API端点：
- URL: `POST /tts`
- 输入: JSON格式的文本请求
```json
{
    "text": "要转换的文本"
}
```
- 输出: JSON格式的响应
```json
{
    "status": "success",
    "message": "合成成功",
    "audio_data": "base64编码的音频数据"
}
```

## 🔍 日志系统

系统使用自定义日志模块，支持：

- 彩色控制台输出
- 文件日志记录
- 请求ID追踪
- 性能监控
- 错误追踪

日志文件位置：`phone_chatbot.log`

## 🛠️ 故障排除

### 常见问题

1. **模块导入错误**
   - 确保Python路径正确设置
   - 检查所有依赖是否安装

2. **服务连接失败**
   - 检查服务URL配置
   - 确认服务正在运行
   - 检查网络连接

3. **音频文件问题**
   - 确认音频格式为WAV
   - 检查采样率和声道数
   - 验证文件权限

### 调试模式

设置环境变量启用调试模式：

```bash
export DEBUG=True
export LOG_LEVEL=DEBUG
```

## 📚 文档

- [安装指南](docs/INSTALLATION.md)
- [基本使用示例](examples/basic_usage.py)
- [ASR测试示例](examples/test_asr_simple.py)
- [LLM测试示例](examples/test_llm_simple.py)
- [TTS测试示例](examples/test_tts_simple.py)
- [系统测试](tests/test_system.py)

## 🚀 性能优化

1. **并发处理** - 系统支持多请求并发处理
2. **文件清理** - 自动清理临时文件
3. **会话管理** - 维护对话历史，提高响应质量
4. **错误重试** - 网络错误自动重试机制

## 🔧 扩展功能

系统设计为可扩展架构，可以轻松添加：

- 新的ASR/TTS服务支持
- 不同的LLM模型
- 语音情感分析
- 多语言支持
- 实时流式处理

## �� 许可证

MIT License 