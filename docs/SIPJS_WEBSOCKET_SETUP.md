# SIP.js WebSocket 配置问题解决方案

## 问题描述

在使用 SIP.js 通过 WebSocket 连接 Asterisk 时遇到两个主要问题：

1. **使用 chan_sip 而不是 PJSIP**：日志显示 `chan_sip.c` 而不是 `res_pjsip.c`
2. **音频和安全警告**：
   - `Received SAVPF profile in audio offer but AVPF is not enabled`
   - `Rejecting secure audio stream without encryption details`

## 问题原因

### 问题 1：chan_sip vs PJSIP

Asterisk 默认可能同时加载 `chan_sip` 和 `res_pjsip`，两者都可以处理 WebSocket 连接。如果 `chan_sip` 的 WebSocket 启用，它会优先处理连接，导致使用旧的 SIP 通道驱动而不是 PJSIP。

### 问题 2：SAVPF 和安全 RTP

SIP.js 默认尝试使用 **SAVPF**（Secure Audio/Video Profile with Feedback），这是安全 RTP 的扩展。但 Asterisk 需要明确配置才能支持：
- AVPF（Audio/Video Profile with Feedback）
- 媒体加密（如果需要安全 RTP）

## 解决方案

### 1. 禁用 chan_sip 的 WebSocket

编辑 `/etc/asterisk/sip.conf`，确保禁用 chan_sip 的 WebSocket：

```ini
websocket_enabled = false      ; 禁用 chan_sip 的 WebSocket，使用 PJSIP WebSocket transport
```

然后重新加载模块：
```bash
asterisk -rx "module reload chan_sip.so"
```

### 2. 配置 PJSIP WebSocket Transport

确保 `/etc/asterisk/pjsip.conf` 中有 WebSocket transport 配置：

```ini
[transport-ws]
type=transport
protocol=ws
bind=0.0.0.0:8088
```

### 3. 配置 PJSIP Endpoint 支持 WebRTC

在 endpoint 配置中添加以下设置：

```ini
[3000]
type=endpoint
context=default
disallow=all
allow=ulaw
allow=alaw
allow=opus                         ; WebRTC 推荐编解码器
aors=3000
auth=3000
webrtc=yes                         ; 启用 WebRTC
direct_media=no
rtp_symmetric=yes
force_rport=yes
rewrite_contact=yes
transport=transport-ws             ; 明确使用 WebSocket transport
use_avpf=yes                       ; 启用 AVPF (解决 SAVPF 警告)
dtmf_mode=rfc4733
media_encryption=no                ; 禁用加密（如果不需要安全 RTP）
```

**关键配置说明：**

- `transport=transport-ws`：明确指定使用 WebSocket transport
- `use_avpf=yes`：启用 AVPF 支持，解决 SAVPF 警告
- `media_encryption=no`：如果不需要安全 RTP，禁用加密以避免 "without encryption details" 错误
- `webrtc=yes`：启用 WebRTC 支持
- `allow=opus`：WebRTC 推荐使用 Opus 编解码器

### 4. 验证配置

#### 检查 WebSocket Transport
```bash
asterisk -rx "pjsip show transports" | grep transport-ws
```

应该显示：
```
Transport:  transport-ws               ws      0      0  0.0.0.0:8088
```

#### 检查 Endpoint 配置
```bash
asterisk -rx "pjsip show endpoint 3000" | grep -E "(Transport|use_avpf|media_encryption)"
```

#### 检查 chan_sip WebSocket 状态
```bash
asterisk -rx "sip show settings" | grep websocket
```

应该显示 `websocket_enabled: false` 或未启用。

### 5. 重新加载配置

```bash
# 重新加载 PJSIP
asterisk -rx "module reload res_pjsip.so"

# 重新加载 chan_sip（如果已加载）
asterisk -rx "module reload chan_sip.so"
```

## 如果仍然使用 chan_sip

如果问题仍然存在，可以尝试：

### 方法 1：完全禁用 chan_sip（如果不需要）

编辑 `/etc/asterisk/modules.conf`：
```ini
noload => chan_sip.so
```

然后重启 Asterisk：
```bash
sudo systemctl restart asterisk
```

### 方法 2：确保 PJSIP WebSocket Transport 模块加载

检查模块状态：
```bash
asterisk -rx "module show like websocket"
```

应该显示：
```
res_pjsip_transport_websocket.so PJSIP WebSocket Transport Support    X    Running    core
```

如果显示 "Not Running"，尝试：
```bash
asterisk -rx "module load res_pjsip_transport_websocket.so"
```

如果加载失败，检查依赖：
```bash
asterisk -rx "module show like pjsip" | grep -E "(res_pjsip\.so|res_pjsip_transport)"
```

## SIP.js 客户端配置

确保 SIP.js 客户端正确配置：

```javascript
const webSocketServer = "ws://192.168.8.108:8088/ws";  // 使用 PJSIP WebSocket transport
const registeredAor = `sip:3000@192.168.8.108`;

const simpleUserOptions = {
  delegate: simpleUserDelegate,
  aor: registeredAor,
  media: {
    remote: {
      audio: document.getElementById("remoteAudio")
    }
  },
  userAgentOptions: {
    // 如果需要禁用安全 RTP
    // 注意：这取决于 SIP.js 版本和配置
  }
};
```

## 关于安全 RTP (SRTP)

如果你**需要**安全 RTP，需要：

1. **启用媒体加密**：
```ini
media_encryption=sdes    ; 或 dtls
```

2. **配置加密密钥**（对于 SDES）或证书（对于 DTLS）

3. **在 SIP.js 中启用加密**（取决于 SIP.js 版本）

对于大多数内部网络环境，可以禁用加密以简化配置。

## 验证连接

连接后，检查日志应该看到：
- 使用 `res_pjsip` 而不是 `chan_sip`
- 没有 SAVPF 警告
- 没有加密错误

```bash
# 实时查看日志
asterisk -rvvvvvv | grep -E "(3000|WebSocket|PJSIP)"
```

## 常见问题

### Q: 仍然看到 chan_sip 日志？

A: 确保：
1. `websocket_enabled = false` 在 `sip.conf` 中
2. 已重新加载 chan_sip 模块
3. 或者完全禁用 chan_sip 模块

### Q: 仍然有 SAVPF 警告？

A: 确保 endpoint 配置中有：
- `use_avpf=yes`
- `media_encryption=no`（如果不需要加密）

### Q: 音频无法工作？

A: 检查：
1. 编解码器支持（ulaw, alaw, opus）
2. WebRTC 是否启用
3. 浏览器控制台是否有错误
4. Asterisk 日志中的 RTP 相关信息

## 参考资源

- [Asterisk PJSIP WebSocket Transport](https://wiki.asterisk.org/wiki/display/AST/WebSocket+Transport)
- [SIP.js Documentation](https://sipjs.com/)
- [WebRTC Configuration](https://wiki.asterisk.org/wiki/display/AST/WebRTC+Configuration)

## 更新日志

- 2025-11-28: 初始版本，解决 chan_sip vs PJSIP 和 SAVPF 警告问题

