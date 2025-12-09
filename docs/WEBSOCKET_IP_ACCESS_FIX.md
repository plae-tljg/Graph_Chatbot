# WebSocket IP 地址访问问题解决方案

## 问题描述

当通过 IP 地址（如 `http://192.168.8.108:8003`）访问 SIP.js 测试页面时，WebRTC 功能无法正常工作，但通过 `localhost` 或 `file://` 协议访问时正常。

## 问题原因

**WebRTC 安全限制**：现代浏览器要求 WebRTC 必须在**安全上下文**中运行：
- ✅ HTTPS/WSS 连接
- ✅ localhost/127.0.0.1（本地连接例外）
- ❌ 通过 IP 地址的 HTTP 连接（会被阻止）

这是浏览器的安全策略，无法绕过。

## 解决方案

### 方案 1：配置 HTTPS/WSS（推荐 - 生产环境）

这是最标准和安全的解决方案。

#### 1.1 生成自签名 SSL 证书（开发/测试环境）

```bash
# 创建证书目录
sudo mkdir -p /etc/ssl/asterisk
cd /etc/ssl/asterisk

# 生成自签名证书
sudo openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes \
  -subj "/C=CN/ST=State/L=City/O=Organization/CN=192.168.8.108"

# 设置权限
sudo chown asterisk:asterisk *.pem
sudo chmod 600 key.pem
sudo chmod 644 cert.pem
```

#### 1.2 配置 Asterisk PJSIP WebSocket Transport (WSS)

编辑 `/etc/asterisk/pjsip.conf`：

```ini
[transport-wss]
type=transport
protocol=wss
bind=0.0.0.0:8089
cert_file=/etc/ssl/asterisk/cert.pem
priv_key_file=/etc/ssl/asterisk/key.pem
```

#### 1.3 配置 Flask 应用使用 HTTPS

修改 Flask 应用启动代码（`src/api/app.py`）：

```python
if __name__ == '__main__':
    # ... 其他代码 ...
    
    # 使用 HTTPS
    app.run(
        host='0.0.0.0', 
        port=8003, 
        debug=debug_mode,
        ssl_context=('/etc/ssl/asterisk/cert.pem', '/etc/ssl/asterisk/key.pem')
    )
```

或者使用环境变量：

```python
import os

SSL_CERT = os.environ.get('SSL_CERT', '/etc/ssl/asterisk/cert.pem')
SSL_KEY = os.environ.get('SSL_KEY', '/etc/ssl/asterisk/key.pem')

if os.path.exists(SSL_CERT) and os.path.exists(SSL_KEY):
    app.run(host='0.0.0.0', port=8003, ssl_context=(SSL_CERT, SSL_KEY))
else:
    app.run(host='0.0.0.0', port=8003)
```

#### 1.4 更新 SIP.js 配置

创建或更新配置文件，使用 WSS：

```json
{
  "sipServerIp": "192.168.8.108",
  "sipWebSocketPort": 8089,
  "sipExtension": "3000",
  "sipPassword": "password",
  "targetExtension": "6003",
  "secureWebSocket": true,
  "webSocketPath": "ws"
}
```

#### 1.5 访问方式

- Web 应用：`https://192.168.8.108:8003/test-sip-phone`
- WebSocket：`wss://192.168.8.108:8089/ws`

**注意**：首次访问时浏览器会显示证书警告（因为是自签名证书），点击"高级" → "继续访问"即可。

### 方案 2：使用反向代理（推荐 - 生产环境）

使用 Nginx 作为反向代理，提供 HTTPS 和 SSL 终止。

#### 2.1 安装 Nginx

```bash
sudo apt update
sudo apt install nginx
```

#### 2.2 配置 Nginx

创建配置文件 `/etc/nginx/sites-available/phone_ai`：

```nginx
# HTTP 重定向到 HTTPS
server {
    listen 80;
    server_name 192.168.8.108;
    return 301 https://$server_name$request_uri;
}

# HTTPS 配置
server {
    listen 443 ssl http2;
    server_name 192.168.8.108;

    # SSL 证书（使用 Let's Encrypt 或自签名）
    ssl_certificate /etc/ssl/asterisk/cert.pem;
    ssl_certificate_key /etc/ssl/asterisk/key.pem;

    # SSL 配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # WebSocket 代理
    location /ws {
        proxy_pass http://127.0.0.1:8088;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Flask 应用代理
    location / {
        proxy_pass http://127.0.0.1:8003;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### 2.3 启用配置

```bash
sudo ln -s /etc/nginx/sites-available/phone_ai /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

#### 2.4 更新 SIP.js 配置

```json
{
  "sipServerIp": "192.168.8.108",
  "sipWebSocketPort": 443,
  "sipExtension": "3000",
  "sipPassword": "password",
  "targetExtension": "6003",
  "secureWebSocket": true,
  "webSocketPath": "ws"
}
```

### 方案 3：使用 localhost 访问（开发环境）

如果只是本地开发，可以通过 SSH 隧道访问：

```bash
# 在本地机器上执行
ssh -L 8003:localhost:8003 lkm@192.168.8.108
ssh -L 8088:localhost:8088 lkm@192.168.8.108
```

然后访问 `http://localhost:8003/test-sip-phone`

### 方案 4：浏览器开发标志（仅开发测试）

**不推荐用于生产环境**，仅用于快速测试：

#### Chrome/Edge
```bash
# Linux
google-chrome --unsafely-treat-insecure-origin-as-secure=http://192.168.8.108:8003

# Windows
chrome.exe --unsafely-treat-insecure-origin-as-secure=http://192.168.8.108:8003
```

#### Firefox
1. 访问 `about:config`
2. 搜索 `media.getusermedia.insecure.enabled`
3. 设置为 `true`
4. 搜索 `media.getusermedia.screensharing.allowed_domains`
5. 添加 `192.168.8.108`

**警告**：这会降低浏览器安全性，仅用于开发测试。

## 代码修改

我已经修改了 `test_sip_phone.js`，使其自动检测当前页面的协议：

- 如果页面是 HTTPS，自动使用 WSS
- 如果页面是 HTTP，使用 WS（但 WebRTC 可能仍无法工作）
- 如果通过 IP 地址访问且不是 HTTPS，会在控制台显示警告

## 推荐配置流程

### 开发环境
1. 使用方案 3（SSH 隧道）或方案 4（浏览器标志）
2. 或者配置自签名证书（方案 1）

### 生产环境
1. 使用方案 2（Nginx 反向代理 + Let's Encrypt 证书）
2. 或方案 1（直接配置 HTTPS/WSS）

## 验证配置

### 检查 HTTPS 是否工作
```bash
curl -k https://192.168.8.108:8003/test-sip-phone
```

### 检查 WSS 是否工作
```bash
# 使用 wscat 工具
npm install -g wscat
wscat -c wss://192.168.8.108:8089/ws
```

### 浏览器控制台检查
打开浏览器开发者工具（F12），查看：
- Network 标签：WebSocket 连接应该是 `wss://`
- Console 标签：不应该有 WebRTC 相关的安全错误

## 常见问题

### Q: 自签名证书显示警告怎么办？

A: 这是正常的。自签名证书用于开发/测试。生产环境应使用：
- Let's Encrypt 免费证书
- 商业 SSL 证书

### Q: 配置 HTTPS 后仍然无法工作？

A: 检查：
1. 证书路径是否正确
2. 端口是否正确（HTTPS 通常是 443）
3. 防火墙是否开放端口
4. 浏览器控制台是否有错误信息

### Q: 可以使用 HTTP 但强制使用 WSS 吗？

A: 可以，但需要配置反向代理（方案 2）或使用不同的端口。

## 参考资源

- [WebRTC 安全上下文要求](https://developer.mozilla.org/en-US/docs/Web/API/WebRTC_API/WebRTC_basics#security)
- [Let's Encrypt 证书申请](https://letsencrypt.org/)
- [Nginx WebSocket 代理配置](https://nginx.org/en/docs/http/websocket.html)

## 更新日志

- 2025-11-28: 初始版本，解决 IP 地址访问 WebRTC 问题

