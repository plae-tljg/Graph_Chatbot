# FastAGI服务器配置说明

## 重要提示

在使用FastAGI服务器前，**必须**修改以下配置文件中的敏感信息：

### 1. `data/config.json`

请修改以下配置项：

- **IP地址和主机**：
  - `asr.host`: 默认 `localhost`，请根据实际ASR服务器地址修改
  - `llm.host`: 默认 `localhost`，请根据实际图导航系统API地址修改
  - `tts.host`: 默认 `localhost`，请根据实际TTS服务器地址修改

- **Asterisk连接**：
  - `asterisk.host`: Asterisk服务器地址
  - `asterisk.port`: Asterisk AMI端口（默认5038）
  - `asterisk.username`: Asterisk AMI用户名
  - `asterisk.password`: **必须修改**，替换为您的实际密码

- **文件路径**：
  - `audio.sounds_dir`: 音频文件目录路径
  - `audio.musiconhold_dir`: MusicOnHold目录路径
  - `temp.dir`: 临时文件目录路径
  - `base.log_file`: 日志文件路径

### 2. Asterisk配置文件

在 `configs/` 目录下的所有配置文件（`.conf`）中，请将所有路径替换为您的实际路径：

- `/path/to/your/project/` → 您的实际项目路径
- `SOUNDS_DIR` 和 `RECORDINGS_DIR` 变量需要设置为实际路径

### 3. 环境变量（可选）

可以通过环境变量覆盖配置文件中的设置：

```bash
export ASR_SERVER_URL=http://your_asr_server:9999/transcribe
export LLM_SERVER_URL=http://your_llm_server:8003
export TTS_SERVER_URL=http://your_tts_server:9880/tts
```

## 安全检查清单

在公开项目前，请确认：

- [ ] 所有IP地址已替换为 `localhost` 或示例值
- [ ] 所有文件路径已替换为 `/path/to/your/project/` 格式
- [ ] 所有密码已替换为示例值（如 `password` 或 `your_password`）
- [ ] 所有用户名已替换为示例值（如 `admin` 或 `your_username`）
- [ ] 测试文件中的路径已清理或添加说明

