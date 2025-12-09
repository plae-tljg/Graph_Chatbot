# MusicOnHold 拨号计划控制方案

## 概述

这个方案将 MusicOnHold 的控制权交给拨号计划，而不是在 AGI 中控制。这样可以避免 AGI 中 MusicOnHold 命令的问题，并且更符合 Asterisk 的最佳实践。

## 工作原理

1. **拨号计划启动 MusicOnHold**：在调用 AGI 之前，拨号计划使用 `StartMusicOnHold()` 启动音乐
2. **MusicOnHold 自动播放**：MusicOnHold 会自动播放目录中的所有音频文件（包括 `node_processing`）
3. **AGI 处理音频**：FastAGI Server 处理音频（ASR → LLM → TTS），并确保等待时间至少覆盖 `node_processing` 的时长
4. **拨号计划停止 MusicOnHold**：AGI 完成后，拨号计划使用 `StopMusicOnHold()` 停止音乐

## 配置步骤

### 1. 准备音频文件

将 `node_processing.wav` 复制到 MusicOnHold 目录，并重命名为 `00_node_processing.wav`（确保按字母顺序先播放）：

```bash
# 创建 MusicOnHold 目录（如果不存在）
mkdir -p /path/to/your/project/data/musiconhold

# 复制 node_processing.wav 并重命名（请替换为您的实际路径）
cp /path/to/your/project/data/sounds/node_processing.wav \
   /path/to/your/project/data/musiconhold/00_node_processing.wav

# 确保 musiconhold.wav 也在目录中
# （如果还没有，从其他地方复制）
```

### 2. 配置 MusicOnHold

确保 `/etc/asterisk/musiconhold.conf` 配置为按字母顺序播放：

```ini
[default]
mode=files
directory=/path/to/your/project/data/musiconhold
sort=alpha
format=wav
```

这样 MusicOnHold 会：
1. 先播放 `00_node_processing.wav`（提示音）
2. 然后循环播放其他音乐文件（如 `musiconhold.wav`）

### 3. 确保文件权限

```bash
# 确保 Asterisk 用户可以读取音频文件
sudo chmod 644 /path/to/your/project/data/musiconhold/*.wav
sudo chown asterisk:asterisk /path/to/your/project/data/musiconhold/*.wav

# 确保目录可读
sudo chmod 755 /path/to/your/project/data/musiconhold
```

### 4. 重新加载 Asterisk 配置

```bash
# 在 Asterisk CLI 中
asterisk -rx "module reload res_musiconhold.so"

# 或者重启 Asterisk
sudo systemctl restart asterisk
```

### 5. 配置拨号计划

使用 `configs/asterisk_dialplan_fastagi_simple.conf` 作为拨号计划配置。

在 Asterisk 的 `extensions.conf` 中包含：

```ini
#include /path/to/your/project/servers/fastagi/configs/asterisk_dialplan_fastagi_simple.conf
```

## 工作流程

1. **用户录音完成** → 播放 `node_beep`
2. **拨号计划启动 MusicOnHold** → 自动播放 `00_node_processing.wav`（提示音）
3. **提示音播放完成后** → MusicOnHold 继续循环播放其他音乐文件
4. **FastAGI Server 处理音频** → ASR → LLM → TTS（同时 MusicOnHold 继续播放）
5. **FastAGI Server 确保最小等待时间** → 如果 LLM 很快完成，会等待确保总时间至少等于 `node_processing` 的时长
6. **拨号计划停止 MusicOnHold** → 播放结果音频

## 优势

- ✅ **简单**：无需在 AGI 中控制 MusicOnHold
- ✅ **可靠**：拨号计划控制 MusicOnHold，避免 AGI 命令问题
- ✅ **自动**：MusicOnHold 自动处理所有音频文件
- ✅ **灵活**：只需调整文件名前缀即可改变播放顺序
- ✅ **确保提示音播放**：即使 LLM 很快返回，也会确保 `node_processing` 播放完

## 测试

拨打扩展 `1001` 进行测试。

## 注意事项

1. **文件名排序**：使用 `00_`、`01_` 等前缀控制播放顺序
2. **时长配置**：确保 `NODE_PROCESSING_DURATION` 与实际音频文件长度匹配（约 2.74 秒，设置为 3 秒留余量）
3. **文件格式**：确保所有音频文件都是 WAV 格式，采样率 8000 Hz，单声道
4. **MusicOnHold 目录**：确保目录中只有音频文件，没有其他文件（如 `config.json`）

## 故障排除

### MusicOnHold 不播放

1. **检查配置文件**：
   ```bash
   cat /etc/asterisk/musiconhold.conf
   ```

2. **检查音频文件**：
   ```bash
   ls -l /path/to/your/project/data/musiconhold/
   file /path/to/your/project/data/musiconhold/00_node_processing.wav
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

### MusicOnHold 不停止

如果 MusicOnHold 在 AGI 完成后仍然播放，检查拨号计划是否正确调用了 `StopMusicOnHold()`。

### 提示音播放不完整

如果 `node_processing` 播放不完整，检查：
1. `NODE_PROCESSING_DURATION` 是否设置正确
2. FastAGI Server 是否正确实现了最小等待时间逻辑

