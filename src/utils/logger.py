import logging
import os
import sys
import re
import time
import threading
from datetime import datetime
from pathlib import Path
from src.utils.load_config import load_config

# 日志目录
LOG_DIR = "logs"

# 日志级别映射表
LOG_LEVEL_MAP = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL
}

# 进程级缓存，用于存储当前进程的日志文件信息
# 格式: {'process_log_file': '日志文件路径', 'start_time': 进程启动时间}
_PROCESS_LOG_INFO = {
    'process_log_file': None,
    'start_time': None,
    'lock': threading.RLock()  # 线程安全锁，防止多线程环境下的竞争条件
}

def get_log_level_from_config():
    """
    从配置文件或环境变量中获取日志级别
    
    优先级:
    1. 环境变量 LOG_LEVEL
    2. config.json 文件中的 log_level
    3. 默认为 INFO
    """
    # 首先尝试从环境变量获取
    env_level = os.environ.get('LOG_LEVEL')
    if env_level and env_level.upper() in LOG_LEVEL_MAP:
        return LOG_LEVEL_MAP[env_level.upper()]
    
    # 然后尝试从配置文件获取
    try:
        config = load_config()
        config_level = config.get('log_level')
        if config_level and config_level.upper() in LOG_LEVEL_MAP:
            return LOG_LEVEL_MAP[config_level.upper()]
    except Exception as e:
        print(f"读取配置文件日志级别失败: {e}")
    # 默认返回 INFO 级别
    return logging.INFO

def extract_module_name(name):
    """
    从完整的模块路径中提取简短的模块名称
    
    例如:
    - 'src.api.api_server' -> 'api_server'
    - 'src.DAL.pg_dal' -> 'pg_dal'
    - '__main__' -> 'main'
    
    参数:
        name (str): 完整模块名
        
    返回:
        str: 简短的模块名
    """
    if name == '__main__':
        # 如果是直接运行的脚本
        try:
            # 尝试从sys.argv[0]获取脚本文件名
            script_path = sys.argv[0]
            # 从路径中提取文件名并去掉扩展名
            module_name = os.path.splitext(os.path.basename(script_path))[0]
            return module_name
        except:
            return 'main'
    
    # 使用正则表达式提取最后一个点后面的部分
    match = re.search(r'\.([^.]+)$', name)
    if match:
        return match.group(1)
    
    # 如果没有点，直接返回原名称
    return name

def get_process_log_file():
    """
    获取当前进程的日志文件路径
    
    如果当前进程还没有分配日志文件，则创建一个新的并保存在进程缓存中
    
    返回:
        str: 日志文件路径
    """
    with _PROCESS_LOG_INFO['lock']:
        # 如果进程级缓存中已有日志文件路径，直接返回
        if _PROCESS_LOG_INFO['process_log_file']:
            return _PROCESS_LOG_INFO['process_log_file']
        
        # 确保日志目录存在
        log_dir = Path(LOG_DIR)
        log_dir.mkdir(exist_ok=True)
        
        # 获取主模块名称
        main_module = extract_module_name('__main__')
        
        # 记录进程启动时间
        start_time = datetime.now().strftime("%Y%m%d_%H%M%S")
        _PROCESS_LOG_INFO['start_time'] = start_time
        
        # 创建日志文件路径，使用主模块名称和进程ID
        process_id = os.getpid()
        log_file = log_dir / f"log_{main_module}_{start_time}_pid{process_id}.log"
        
        # 保存日志文件路径到进程级缓存
        _PROCESS_LOG_INFO['process_log_file'] = str(log_file)
        
        # 在日志文件开头添加进程启动信息
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(f"=== 进程 {process_id} ({main_module}) 启动于 {start_time} ===\n")
            f.write(f"命令行: {' '.join(sys.argv)}\n")
            f.write(f"工作目录: {os.getcwd()}\n")
            f.write("="*50 + "\n\n")
        
        return str(log_file)

def setup_logger(name=None, level=None, log_to_console=True, log_to_file=True):
    """
    设置并返回一个日志记录器
    
    参数:
        name (str): 日志记录器的名称，如果不提供，则使用调用模块的名称
        level (int): 日志级别 (默认: 从配置中读取)
        log_to_console (bool): 是否将日志输出到控制台
        log_to_file (bool): 是否将日志写入文件
        
    返回:
        logging.Logger: 配置好的日志记录器
    """
    # 如果未提供级别，从配置获取
    if level is None:
        level = get_log_level_from_config()
    
    # 如果未提供名称，则使用调用方模块的名称
    if name is None:
        # 获取调用此函数的模块的名称
        frame = sys._getframe(1)
        name = frame.f_globals.get('__name__', 'root')
    
    # 获取或创建日志记录器
    logger = logging.getLogger(name)
    
    # 如果已经有处理器，说明已经被配置过，直接返回
    if logger.handlers:
        return logger
    
    # 设置日志级别
    logger.setLevel(level)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # 添加控制台处理器
    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # 添加文件处理器
    if log_to_file:
        # 获取当前进程的日志文件
        log_file = get_process_log_file()
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

def get_logger(name=None, level=None):
    """
    获取一个已配置的日志记录器的便捷方法
    
    参数:
        name (str): 日志记录器的名称
        level (int): 日志级别，如果不提供则从配置文件读取
        
    返回:
        logging.Logger: 配置好的日志记录器
    """
    return setup_logger(name=name, level=level)

def get_current_log_file():
    """
    获取当前进程正在使用的日志文件路径
    
    返回:
        str: 当前日志文件路径
    """
    return _PROCESS_LOG_INFO['process_log_file']

# 示例用法
if __name__ == "__main__":
    # 方式1：直接使用 setup_logger
    logger = setup_logger()
    
    # 方式2：使用 get_logger 函数获取日志记录器
    # logger = get_logger()
    
    # 输出不同级别的日志
    logger.debug("这是一条调试信息")
    logger.info("这是一条信息")
    logger.warning("这是一条警告")
    logger.error("这是一条错误信息")
    logger.critical("这是一条严重错误信息")
    
    # 测试不同模块的日志记录
    logger2 = get_logger("test.module1")
    logger3 = get_logger("test.module2")
    
    logger2.info("来自模块1的日志消息")
    logger3.info("来自模块2的日志消息")
    
    # 显示当前日志文件路径
    print(f"\n所有日志都写入到同一个进程日志文件: {get_current_log_file()}")
    
    # 测试 extract_module_name 函数
    print("\n测试 extract_module_name 函数:")
    test_cases = [
        '__main__',  # 主模块
        'src.api.api_server',  # 常规模块路径
        'src.DAL.pg_dal',  # 数据访问层模块
        'src.utils.logger',  # 当前模块
        'phone_menu_node',  # 无点的模块名
        'api_server',  # 无点的模块名
    ]
    
    for test_case in test_cases:
        module_name = extract_module_name(test_case)
        print(f"输入: {test_case:<20} -> 输出: {module_name}")
    
    # 在其他模块中的用法示例:
    """
    from src.utils.logger import get_logger
    
    # 获取日志记录器
    logger = get_logger()
    
    # 使用日志记录器
    logger.info("应用启动")
    
    try:
        # 一些操作
        result = 10 / 0
    except Exception as e:
        logger.error(f"发生错误: {e}", exc_info=True)
    """
