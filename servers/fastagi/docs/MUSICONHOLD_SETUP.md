# MusicOnHold 配置指南

## 概述

MusicOnHold 用于在 AGI 处理期间（ASR → LLM → TTS）循环播放等待音乐，让用户知道系统正在处理。

## 配置步骤

### 1. 准备音频文件

确保音乐文件位于：
```
/path/to/your/project/data/musiconhold.wav
```

**重要**：MusicOnHold 会尝试播放目录中的所有文件，所以：
- 确保目录中只有音频文件（.wav 或 .mp3）
- 如果目录中有其他文件（如 config.json），MusicOnHold 会尝试播放它们并报错
- 建议：将 musiconhold.wav 放在单独的目录，或确保目录中只有音频文件

**注意**：音频文件格式要求：
- 格式：WAV（推荐）或 MP3
- 采样率：8000 Hz（电话质量）或 16000 Hz
- 声道：单声道（mono）
- 编码：PCM（WAV）或 MP3

### 2. 配置 Asterisk MusicOnHold

#### 方法1：直接编辑配置文件

编辑 `/etc/asterisk/musiconhold.conf`，添加以下内容：

```ini
[default]
mode=files
directory=/path/to/your/project/data
sort=random
format=wav
```

#### 方法2：使用项目配置文件

将项目中的配置文件复制或链接到 Asterisk 配置目录：

```bash
# 复制配置文件
sudo cp /path/to/your/project/servers/fastagi/configs/musiconhold.conf /etc/asterisk/musiconhold.conf

# 或者创建符号链接
sudo ln -s /path/to/your/project/servers/fastagi/configs/musiconhold.conf /etc/asterisk/musiconhold.conf
```

### 3. 确保文件权限

```bash
# 确保 Asterisk 用户可以读取音频文件
sudo chmod 644 /path/to/your/project/data/musiconhold.wav
sudo chown asterisk:asterisk /path/to/your/project/data/musiconhold.wav

# 确保目录可读
sudo chmod 755 /path/to/your/project/data
```

### 4. 重新加载 Asterisk 配置

```bash
# 在 Asterisk CLI 中
asterisk -rx "module reload res_musiconhold.so"

# 或者重启 Asterisk
sudo systemctl restart asterisk
```

### 5. 验证配置

在 Asterisk CLI 中测试：

```bash
# 查看 MusicOnHold 类
asterisk -rx "moh show classes"

# 应该看到 default 类
```

## 工作流程

使用 FastAGI Server 时的音频播放流程：

1. **用户录音完成** → 播放 `node_beep`
2. **FastAGI 开始处理** → 播放 `node_processing`（让用户知道请求已收到）
3. **node_processing 播放完成** → 启动 MusicOnHold（循环播放 `musiconhold.wav`）
4. **ASR → LLM → TTS 处理中** → MusicOnHold 持续循环播放
5. **处理完成** → 停止 MusicOnHold → 播放 `node_beep` → 播放结果音频

## 故障排除

### MusicOnHold 不播放

1. **检查配置文件**：
   ```bash
   cat /etc/asterisk/musiconhold.conf
   ```

2. **检查音频文件**：
   ```bash
   ls -l /path/to/your/project/data/musiconhold.wav
   file /path/to/your/project/data/musiconhold.wav
   ```

3. **检查 Asterisk 日志**：
   ```bash
   tail -f /var/log/asterisk/full
   ```

4. **测试 MusicOnHold**：
   ```bash
   # 在 Asterisk CLI 中
   asterisk -rx "moh show classes"
   asterisk -rx "moh show files default"
   ```

### 音频格式问题

如果音频文件格式不正确，可以使用 `sox` 或 `ffmpeg` 转换：

```bash
# 使用 sox 转换
sox input.wav -r 8000 -c 1 -b 16 output.wav

# 使用 ffmpeg 转换
ffmpeg -i input.wav -ar 8000 -ac 1 -sample_fmt s16 output.wav
```

## 高级配置

### 多个音乐文件

如果目录中有多个音频文件，MusicOnHold 会随机播放：

```ini
[default]
mode=files
directory=/path/to/your/project/data
sort=random
format=wav
```

### 指定单个文件

如果只想播放特定文件，可以创建符号链接：

```bash
cd /path/to/your/project/data
ln -s musiconhold.wav moh.wav
```

然后在配置中使用：
```ini
[default]
mode=files
directory=/path/to/your/project/data
sort=alpha
format=wav
```

