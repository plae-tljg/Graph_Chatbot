# -*- coding: utf-8 -*-
"""
系统启动脚本 - 启动和监控电话聊天机器人系统
"""

import os
import sys
import time
import signal
import threading
from typing import Dict, Any

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from core.config import Config
from utils.logger import get_logger
from handlers.asterisk_handler import AsteriskHandler

class SystemMonitor:
    """系统监控器"""
    
    def __init__(self):
        self.logger = get_logger("SystemMonitor")
        self.handler = AsteriskHandler()
        self.running = False
        self.monitor_thread = None
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        self.logger.info(f"收到信号 {signum}，正在关闭系统...")
        self.stop()
    
    def start(self):
        """启动系统"""
        self.logger.info("正在启动电话聊天机器人系统...")
        
        # 检查系统状态
        self._check_system_status()
        
        # 启动监控线程
        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
        self.logger.info("系统启动完成，开始监控...")
        
        try:
            # 主循环
            while self.running:
                time.sleep(60)  # 每分钟检查一次
                self._periodic_check()
                
        except KeyboardInterrupt:
            self.logger.info("收到键盘中断，正在关闭系统...")
            self.stop()
    
    def stop(self):
        """停止系统"""
        self.logger.info("正在停止系统...")
        self.running = False
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        # 清理资源
        self._cleanup()
        self.logger.info("系统已停止")
    
    def _check_system_status(self):
        """检查系统状态"""
        self.logger.info("检查系统状态...")
        
        # 检查配置
        self.logger.info(f"临时目录: {Config.TEMP_DIR}")
        self.logger.info(f"ASR服务: {Config.ASR_SERVER_URL}")
        self.logger.info(f"LLM服务: {Config.LLM_SERVER_URL}")
        self.logger.info(f"TTS服务: {Config.TTS_SERVER_URL}")
        
        # 检查服务连接
        service_status = self.handler.test_services()
        self.logger.info(f"服务状态: {service_status}")
        
        # 检查临时目录
        if not os.path.exists(Config.TEMP_DIR):
            os.makedirs(Config.TEMP_DIR)
            self.logger.info(f"创建临时目录: {Config.TEMP_DIR}")
        
        # 获取系统状态
        system_status = self.handler.get_system_status()
        self.logger.info(f"系统状态: {system_status}")
    
    def _monitor_loop(self):
        """监控循环"""
        while self.running:
            try:
                # 检查服务状态
                service_status = self.handler.test_services()
                
                # 检查是否有服务不可用
                for service, status in service_status.items():
                    if not status:
                        self.logger.warning(f"服务 {service} 不可用")
                
                # 清理旧文件
                self.handler.cleanup_old_files(24)  # 清理24小时前的文件
                
                time.sleep(300)  # 每5分钟检查一次
                
            except Exception as e:
                self.logger.error(f"监控循环错误: {str(e)}")
                time.sleep(60)
    
    def _periodic_check(self):
        """定期检查"""
        try:
            # 获取系统状态
            system_status = self.handler.get_system_status()
            
            # 记录状态信息
            self.logger.info(f"活跃会话: {system_status['sessions']['active']}")
            self.logger.info(f"总请求数: {system_status['sessions']['total_requests']}")
            self.logger.info(f"临时文件数: {system_status['storage']['temp_files']}")
            
        except Exception as e:
            self.logger.error(f"定期检查错误: {str(e)}")
    
    def _cleanup(self):
        """清理资源"""
        try:
            # 清理临时文件
            self.handler.cleanup_old_files(0)  # 清理所有文件
            
            # 清除所有会话
            system_status = self.handler.get_system_status()
            for session_id in list(system_status.get('sessions', {}).keys()):
                self.handler.clear_conversation(session_id)
            
            self.logger.info("资源清理完成")
            
        except Exception as e:
            self.logger.error(f"清理资源时出错: {str(e)}")

def main():
    """主函数"""
    print("电话聊天机器人系统启动器")
    print("=" * 50)
    
    # 检查命令行参数
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "status":
            # 显示系统状态
            handler = AsteriskHandler()
            status = handler.get_system_status()
            print("系统状态:")
            print(f"  活跃会话: {status['sessions']['active']}")
            print(f"  总请求数: {status['sessions']['total_requests']}")
            print(f"  临时文件: {status['storage']['temp_files']}")
            print(f"  服务状态: {status['services']}")
            return
        
        elif command == "test":
            # 测试系统
            print("测试系统...")
            handler = AsteriskHandler()
            service_status = handler.test_services()
            print(f"服务测试结果: {service_status}")
            return
        
        elif command == "cleanup":
            # 清理系统
            print("清理系统...")
            handler = AsteriskHandler()
            handler.cleanup_old_files(0)
            print("清理完成")
            return
    
    # 启动系统监控
    monitor = SystemMonitor()
    
    try:
        monitor.start()
    except Exception as e:
        print(f"系统启动失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main() 