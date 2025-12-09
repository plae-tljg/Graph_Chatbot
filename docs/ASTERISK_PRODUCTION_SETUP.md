# Asterisk 生产环境配置指南

本文档说明如何在生产环境中正确配置 Asterisk 权限，确保系统安全且功能正常。

## 问题背景

在生产环境中，Asterisk **应该以非 root 用户运行**（通常是 `asterisk` 用户），这是安全最佳实践。但是，这需要正确配置文件和目录权限，以确保：

1. Asterisk 服务可以正常运行
2. 管理员可以访问和编辑配置文件
3. Asterisk 可以访问项目文件（脚本、音频文件等）
4. 控制套接字可以被管理员访问

## 系统要求

- Ubuntu/Debian 系统
- Asterisk 已安装
- 管理员用户（本文档使用 `lkm` 作为示例）

## 配置步骤

### 1. 用户和组配置

#### 1.1 确认 asterisk 用户存在
```bash
id asterisk
```

如果不存在，Asterisk 安装程序通常会创建。如果没有，可以手动创建：
```bash
sudo useradd -r -d /var/lib/asterisk -s /bin/false asterisk
```

#### 1.2 创建 asterisk-users 组（用于配置文件访问）
```bash
sudo groupadd asterisk-users
```

#### 1.3 将管理员用户添加到相关组
```bash
# 添加到 asterisk 组（用于访问控制套接字）
sudo usermod -aG asterisk <your_username>

# 添加到 asterisk-users 组（用于访问配置文件）
sudo usermod -aG asterisk-users <your_username>
```

**重要**：执行后需要**重新登录**或执行 `newgrp asterisk` 才能生效。

### 2. Asterisk 配置文件权限

#### 2.1 设置配置文件目录权限
```bash
# 设置目录所有者为 asterisk:asterisk-users
sudo chown -R asterisk:asterisk-users /etc/asterisk

# 设置目录权限（组可读写）
sudo find /etc/asterisk -type d -exec chmod 770 {} \;

# 设置文件权限（组可读写）
sudo find /etc/asterisk -type f -exec chmod 660 {} \;
```

#### 2.2 设置其他 Asterisk 目录权限
```bash
sudo chown -R asterisk:asterisk-users /var/lib/asterisk
sudo chown -R asterisk:asterisk-users /var/log/asterisk
sudo chown -R asterisk:asterisk-users /var/spool/asterisk

sudo find /var/lib/asterisk -type d -exec chmod 770 {} \;
sudo find /var/lib/asterisk -type f -exec chmod 660 {} \;
sudo find /var/log/asterisk -type d -exec chmod 770 {} \;
sudo find /var/log/asterisk -type f -exec chmod 660 {} \;
sudo find /var/spool/asterisk -type d -exec chmod 770 {} \;
sudo find /var/spool/asterisk -type f -exec chmod 660 {} \;
```

### 3. 控制套接字权限（重要！）

Asterisk 控制套接字 `/var/run/asterisk/asterisk.ctl` 需要特殊配置，因为它在服务重启时会重新创建。

#### 3.1 设置目录权限
```bash
sudo chgrp asterisk /var/run/asterisk
sudo chmod g+rwx /var/run/asterisk
```

#### 3.2 创建 systemd override 配置（持久化权限）

创建 systemd service override 文件，在每次启动后自动设置套接字权限：

```bash
sudo mkdir -p /etc/systemd/system/asterisk.service.d

sudo bash -c 'cat > /etc/systemd/system/asterisk.service.d/override.conf << EOF
[Service]
# 在服务启动后设置控制套接字权限
ExecStartPost=/bin/bash -c "sleep 1 && chmod g+rw /var/run/asterisk/asterisk.ctl 2>/dev/null || true"
EOF
'

sudo systemctl daemon-reload
sudo systemctl restart asterisk
```

#### 3.3 验证控制套接字权限
```bash
ls -la /var/run/asterisk/asterisk.ctl
# 应该显示：srwxrwxr-x 1 asterisk asterisk ...
```

#### 3.4 测试访问
```bash
# 应该可以直接使用，不需要 sudo
asterisk -rx "core show version"
```

### 4. 项目文件访问权限

如果 Asterisk 需要访问项目文件（如脚本、音频文件），需要确保 `asterisk` 用户可以访问。

#### 4.1 将 asterisk 用户添加到项目所有者组
```bash
# 假设项目在 /home/lkm/Pictures/phone_ai
# 将 asterisk 用户添加到 lkm 组
sudo usermod -aG lkm asterisk
```

#### 4.2 确保项目目录可访问
```bash
# 方法 1：设置组权限（推荐）
sudo chmod -R g+rwx /home/lkm/Pictures/phone_ai
sudo chmod -R g+rwx /home/lkm/Pictures/graph_chatbot_integrated

# 方法 2：如果目录已经是 777，则无需操作
# 检查权限：
ls -ld /home/lkm/Pictures/phone_ai
```

#### 4.3 确保脚本可执行
```bash
# 确保所有 Python 和 AGI 脚本可执行
sudo find /home/lkm/Pictures/phone_ai -type f -name "*.py" -exec chmod +x {} \;
sudo find /home/lkm/Pictures/graph_chatbot_integrated -type f -name "*.agi" -exec chmod +x {} \;
```

### 5. 验证配置

#### 5.1 验证 Asterisk 运行用户
```bash
sudo systemctl status asterisk | grep "Main PID"
# 应该显示：/usr/sbin/asterisk -g -f -p -U asterisk
```

#### 5.2 验证配置文件访问
```bash
# 应该可以直接编辑，不需要 sudo
nano /etc/asterisk/extensions.conf
```

#### 5.3 验证控制套接字访问
```bash
# 应该可以直接使用，不需要 sudo
asterisk -rx "core show version"
asterisk -rx "pjsip show endpoints"
```

#### 5.4 验证项目文件访问
```bash
# 以 asterisk 用户身份测试文件访问
sudo -u asterisk test -r /home/lkm/Pictures/phone_ai/data/sounds && echo "可访问" || echo "不可访问"
```

## 常见问题排查

### 问题 1：无法访问 /etc/asterisk 目录

**症状**：`ls: cannot open directory '.': Permission denied`

**解决方案**：
```bash
# 确认用户在 asterisk-users 组中
groups

# 如果不在，添加到组并重新登录
sudo usermod -aG asterisk-users <your_username>
# 然后重新登录或执行：newgrp asterisk-users
```

### 问题 2：asterisk 命令需要 sudo

**症状**：`Unable to connect to remote asterisk (does /var/run/asterisk/asterisk.ctl exist?)`

**解决方案**：
```bash
# 1. 确认用户在 asterisk 组中
groups

# 2. 检查控制套接字权限
ls -la /var/run/asterisk/asterisk.ctl
# 应该显示组有读写权限：srwxrwxr-x

# 3. 如果权限不对，重启 Asterisk 服务（systemd override 应该会自动修复）
sudo systemctl restart asterisk

# 4. 如果还是不行，手动设置
sudo chmod g+rw /var/run/asterisk/asterisk.ctl
```

### 问题 3：Asterisk 无法访问项目文件

**症状**：AGI 脚本执行失败，音频文件无法播放

**解决方案**：
```bash
# 1. 确认 asterisk 用户在 lkm 组中
groups asterisk

# 2. 检查文件权限
ls -l /home/lkm/Pictures/phone_ai/data/sounds/

# 3. 如果权限不足，设置组权限
sudo chmod -R g+rwx /home/lkm/Pictures/phone_ai
```

### 问题 4：PJSIP 端点无法注册

**症状**：电话显示已注册，但 Asterisk 显示 "Unavailable" 或没有 Contact

**可能原因**：
1. SIP 服务器地址配置错误
2. 用户名/密码不匹配
3. 端口配置错误
4. 传输协议不匹配（UDP/TCP/TLS）

**解决方案**：
1. 检查电话的 SIP 配置：
   - SIP 服务器地址：应该是 Asterisk 服务器的 IP（如 `192.168.8.108`）
   - SIP 端口：`5060`
   - 传输协议：`UDP`
   - 用户名：应该与 PJSIP endpoint 名称匹配
   - 密码：应该与 PJSIP auth 配置匹配

2. 检查 Asterisk PJSIP 配置：
   ```bash
   asterisk -rx "pjsip show endpoint <extension>"
   asterisk -rx "pjsip show contacts" | grep <extension>
   ```

3. 检查 Asterisk 日志：
   ```bash
   sudo tail -f /var/log/asterisk/full | grep <extension>
   ```

## 安全建议

1. **最小权限原则**：只给必要的组和用户必要的权限
2. **定期审计**：定期检查权限设置，确保没有过度开放
3. **日志监控**：监控 Asterisk 日志，及时发现权限相关问题
4. **备份配置**：在修改权限前，备份相关配置文件

## 权限总结

| 目录/文件 | 所有者 | 组 | 目录权限 | 文件权限 |
|----------|--------|-----|---------|---------|
| `/etc/asterisk` | asterisk | asterisk-users | 770 | 660 |
| `/var/lib/asterisk` | asterisk | asterisk-users | 770 | 660 |
| `/var/log/asterisk` | asterisk | asterisk-users | 770 | 660 |
| `/var/spool/asterisk` | asterisk | asterisk-users | 770 | 660 |
| `/var/run/asterisk` | asterisk | asterisk | 775 | - |
| `/var/run/asterisk/asterisk.ctl` | asterisk | asterisk | - | 775 (srwxrwxr-x) |
| 项目目录 | lkm | lkm | 775 或 777 | 775 或 777 |

## 参考资源

- [Asterisk 官方文档 - 安全配置](https://wiki.asterisk.org/wiki/display/AST/Securing+Asterisk)
- [Systemd Service 配置](https://www.freedesktop.org/software/systemd/man/systemd.service.html)
- [Linux 文件权限详解](https://www.linux.com/training-tutorials/understanding-linux-file-permissions/)

## 更新日志

- 2025-11-28: 初始版本，基于生产环境权限配置问题总结

