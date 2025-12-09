# -*- coding: utf-8 -*-
"""
FastAGI服务器 - 主入口文件
用于与Asterisk电话系统集成，提供图导航系统的语音交互功能
"""

import os
import sys

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from handlers.asterisk_handler import AsteriskHandler
from utils.logger import get_logger

def main():
    """主函数"""
    print("FastAGI服务器 - 图导航系统Asterisk集成")
    print("=" * 50)
    
    # 检查命令行参数
    if len(sys.argv) < 3:
        print("Usage: python main.py <input_audio_path> <output_audio_path> [conversation_id]")
        print("\n其他命令:")
        print("  python main.py status    - 显示系统状态")
        print("  python main.py test      - 测试系统")
        print("  python main.py cleanup   - 清理系统")
        sys.exit(1)
    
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
    
    # 处理音频文件
    input_audio_path = sys.argv[1]
    output_audio_path = sys.argv[2]
    conversation_id = sys.argv[3] if len(sys.argv) > 3 else None
    
    handler = AsteriskHandler()
    
    # 处理音频文件
    success, result_dict, error_msg = handler.handle_audio_file(
        input_audio_path, output_audio_path, conversation_id
    )
    
    if success:
        print("处理成功！")
        action = result_dict.get('action', 'tts')
        if action == 'tts':
            print(f"输出文件: {result_dict.get('output_audio', output_audio_path)}")
        elif action == 'node_audio':
            print(f"操作: 播放节点音频")
            print(f"节点音频: {result_dict.get('node_audio_file')}")
            print(f"确认音频: {result_dict.get('reconfirm_audio_file')}")
        elif action == 'redirect':
            print(f"操作: 重定向")
            print(f"音频文件: {result_dict.get('audio_file')}")
            print(f"重定向端点: {result_dict.get('redirect_endpoint')}")
    else:
        print(f"处理失败: {error_msg}")
        sys.exit(1)

if __name__ == "__main__":
    main() 