# 服务器组件

本目录包含可选的独立服务器组件，用于特定的集成场景。

## 目录结构

```
servers/
├── fastagi/          # FastAGI服务器（Asterisk集成）
│   ├── src/          # 源代码
│   ├── configs/      # Asterisk配置文件
│   ├── data/         # 配置文件和数据
│   ├── docs/         # 文档
│   ├── tests/        # 测试文件
│   ├── main.py       # FastAGI服务器主程序
│   └── README.md     # FastAGI服务器使用说明
└── asr/              # ASR服务器（独立语音识别服务）
    ├── asr_fastapi.py  # ASR服务器主程序
    ├── environment_root.yml  # Conda环境配置
    └── README.md     # ASR服务器使用说明
```

## 使用说明

### FastAGI服务器

FastAGI服务器用于与Asterisk电话系统集成，允许Asterisk通过FastAGI协议调用图导航系统的API。

**配置说明：**
1. 编辑 `fastagi/data/config.json` 配置服务地址和路径
2. 所有路径和IP地址都需要根据您的实际环境修改

**启动方式：**
```bash
cd servers/fastagi
python main.py
```

### ASR服务器

ASR服务器提供独立的语音识别服务，可以作为独立的微服务运行。

**配置说明：**
1. 根据您的硬件环境修改 `asr_fastapi.py` 中的设备配置（`DEVICE`）
2. 如果使用Conda环境，请根据实际路径修改 `environment_root.yml` 和 `conda_env_create_script.txt`

**启动方式：**
```bash
cd servers/asr
python asr_fastapi.py
# 或使用 uvicorn
uvicorn asr_fastapi:app --host 0.0.0.0 --port 9999
```

## 注意事项

- 这些服务器组件是**可选的**，核心图导航系统（`src/`）可以独立运行
- 每个服务器组件应该有自己的依赖管理（requirements.txt）
- 服务器组件通过HTTP API与核心系统通信
- **重要**：所有配置文件中的IP地址、路径、密码等都需要根据您的实际环境进行修改

## 敏感信息清理

在公开项目前，请确保：
- ✅ 所有IP地址已替换为 `localhost` 或示例值
- ✅ 所有文件路径已替换为通用示例路径（如 `/path/to/your/project/`）
- ✅ 所有密码已替换为示例值或环境变量
- ✅ 所有用户名已替换为示例值
