# FastAGI Server 设置指南

## 概述

FastAGI Server 提供了比传统 AGI Script 更好的功能：

1. **非阻塞处理** - 可以在处理期间播放 MusicOnHold
2. **更好的 DTMF 处理** - 可以实时监听和响应按键
3. **并发处理** - 可以同时处理多个呼叫
4. **状态管理** - 可以维护连接状态

## 安装和配置

### 1. 启动 FastAGI Server

```bash
# 基本启动（默认端口 4573）
python src/servers/fastagi_server.py

# 指定主机和端口
python src/servers/fastagi_server.py --host 0.0.0.0 --port 4573
```

### 2. 配置 Asterisk 拨号计划

使用 `configs/asterisk_dialplan_fastagi.conf` 作为拨号计划配置。

在 Asterisk 的 `extensions.conf` 中：

```ini
[internal]
exten => 1001,1,Answer()
exten => 1001,2,Set(SOUNDS_DIR=/path/to/your/project/data/sounds)
exten => 1001,3,Set(RECORDINGS_DIR=/path/to/your/project/data/recordings)
exten => 1001,4,System(mkdir -p ${RECORDINGS_DIR})
exten => 1001,5,Wait(1)
exten => 1001,6,Background(${SOUNDS_DIR}/node_start)
exten => 1001,7,Playback(${SOUNDS_DIR}/node_beep)
exten => 1001,8,Record(${RECORDINGS_DIR}/input_${UNIQUEID}.wav,2,30)
exten => 1001,9,Playback(${SOUNDS_DIR}/node_beep)
; 调用 FastAGI Server
exten => 1001,10,AGI(agi://127.0.0.1:4573/fastagi?${RECORDINGS_DIR}/input_${UNIQUEID}.wav&${RECORDINGS_DIR}/output_${UNIQUEID}.wav&conversation_${CALLERID(num)}_${UNIQUEID})
; ... 其余配置
```

### 3. 配置 MusicOnHold

确保 Asterisk 配置了 MusicOnHold：

在 `musiconhold.conf` 中：

```ini
[default]
mode=files
directory=/var/lib/asterisk/moh
```

### 4. 作为系统服务运行（可选）

创建 systemd 服务文件 `/etc/systemd/system/fastagi-server.service`：

```ini
[Unit]
Description=FastAGI Server for Phone Chatbot
After=network.target

[Service]
Type=simple
User=asterisk
WorkingDirectory=/path/to/your/project/servers/fastagi
ExecStart=/usr/bin/python3 /path/to/your/project/servers/fastagi/main.py --host 0.0.0.0 --port 4573
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl enable fastagi-server
sudo systemctl start fastagi-server
sudo systemctl status fastagi-server
```

## 工作原理

1. **录音完成后** - Asterisk 调用 FastAGI Server
2. **FastAGI Server 启动 MusicOnHold** - 用户听到等待音乐
3. **后台处理音频** - ASR → LLM → TTS 在后台线程中处理
4. **处理完成后** - 停止 MusicOnHold，设置 AGI 变量
5. **拨号计划继续** - 根据 AGI_ACTION 播放相应的音频

## 优势

### 相比传统 AGI Script：

- ✅ **非阻塞** - 可以在处理期间播放音频
- ✅ **更好的用户体验** - MusicOnHold 让用户知道系统在工作
- ✅ **DTMF 处理** - 可以实时监听按键（需要进一步实现）
- ✅ **并发** - 可以同时处理多个呼叫
- ✅ **状态管理** - 可以维护连接状态

## 故障排除

### FastAGI Server 无法启动

检查端口是否被占用：

```bash
netstat -tuln | grep 4573
```

### Asterisk 无法连接 FastAGI Server

检查防火墙设置和网络连接。

### MusicOnHold 不播放

检查 MusicOnHold 配置和音频文件是否存在。

## 进一步优化

1. **DTMF 监听** - 实现实时 DTMF 监听，允许用户中断处理
2. **超时处理** - 添加处理超时机制
3. **重试机制** - 添加失败重试逻辑
4. **监控和日志** - 添加更详细的监控和日志

