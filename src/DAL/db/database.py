import psycopg2
from psycopg2.extras import RealDictCursor
import logging
from src.utils.load_config import load_db_config
from psycopg2 import pool
import time
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

class DatabaseConnection:
    _instance = None
    _pool = None
    
    def __new__(cls, config_path: str = 'data/config.json'):
        if cls._instance is None:
            cls._instance = super(DatabaseConnection, cls).__new__(cls)
            cls._instance.conn = None
            cls._instance.cursor = None
            
            # 加载数据库配置
            try:
                cls._instance.db_config = load_db_config(config_path)
                cls._instance.logger = logging.getLogger('database')
                
                # 初始化连接池
                cls._initialize_pool()
            except Exception as e:
                cls._instance.logger.error(f"初始化数据库连接失败: {e}")
                raise
        
        return cls._instance
    
    @classmethod
    def _ensure_database_exists(cls):
        """确保数据库存在，如果不存在则创建"""
        db_config = cls._instance.db_config
        dbname = db_config['dbname']
        
        try:
            # 先尝试连接到目标数据库
            test_conn = psycopg2.connect(
                dbname=dbname,
                user=db_config['user'],
                password=db_config['password'],
                host=db_config['host'],
                port=db_config['port'],
                connect_timeout=5
            )
            test_conn.close()
            cls._instance.logger.info(f"数据库 '{dbname}' 已存在")
            return
        except psycopg2.OperationalError as e:
            # 如果数据库不存在，错误信息通常包含 "does not exist"
            if 'does not exist' in str(e) or 'database' in str(e).lower():
                cls._instance.logger.info(f"数据库 '{dbname}' 不存在，正在创建...")
            else:
                # 其他连接错误，可能是权限或网络问题
                cls._instance.logger.warning(f"无法连接到数据库 '{dbname}'，但将继续尝试: {e}")
                return
        
        # 连接到默认的 postgres 数据库来创建新数据库
        try:
            admin_conn = psycopg2.connect(
                dbname='postgres',  # 连接到默认数据库
                user=db_config['user'],
                password=db_config['password'],
                host=db_config['host'],
                port=db_config['port'],
                connect_timeout=10
            )
            admin_conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
            admin_cursor = admin_conn.cursor()
            
            # 检查数据库是否已存在（可能在其他连接中已创建）
            admin_cursor.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (dbname,)
            )
            exists = admin_cursor.fetchone()
            
            if not exists:
                # 创建数据库
                admin_cursor.execute(f'CREATE DATABASE "{dbname}"')
                cls._instance.logger.info(f"数据库 '{dbname}' 创建成功")
            else:
                cls._instance.logger.info(f"数据库 '{dbname}' 已存在（在其他连接中创建）")
            
            admin_cursor.close()
            admin_conn.close()
        except psycopg2.Error as e:
            cls._instance.logger.error(f"创建数据库 '{dbname}' 失败: {e}")
            raise
    
    @classmethod
    def _initialize_pool(cls):
        """初始化数据库连接池"""
        if cls._pool is None:
            try:
                # 使用已加载的配置
                db_config = cls._instance.db_config
                
                # 确保数据库存在
                cls._ensure_database_exists()
                
                # 创建连接池
                cls._pool = pool.ThreadedConnectionPool(
                    minconn=1,  # 最小连接数
                    maxconn=10,  # 最大连接数
                    dbname=db_config['dbname'],
                    user=db_config['user'],
                    password=db_config['password'],
                    host=db_config['host'],
                    port=db_config['port'],
                    # 添加连接超时设置
                    connect_timeout=10,  # 连接超时时间（秒）
                    keepalives=1,  # 启用keepalive
                    keepalives_idle=30,  # 空闲连接保持时间（秒）
                    keepalives_interval=10,  # keepalive检查间隔（秒）
                    keepalives_count=5  # keepalive重试次数
                )
                cls._instance.logger.info("数据库连接池初始化成功")
            except Exception as e:
                cls._instance.logger.error(f"初始化数据库连接池失败: {e}")
                raise
    
    def connect(self):
        """从连接池获取数据库连接"""
        if self.conn is None or self.conn.closed:
            try:
                # 从连接池获取连接
                self.conn = self._pool.getconn()
                self.cursor = self.conn.cursor(cursor_factory=RealDictCursor)
                self.logger.info("从连接池获取数据库连接成功")
            except Exception as e:
                self.logger.error(f"获取数据库连接失败: {e}")
                # 尝试重新初始化连接池
                self._reinitialize_pool()
                raise
    
    def _reinitialize_pool(self, max_retries=3, retry_delay=1):
        """重新初始化连接池
        
        Args:
            max_retries: 最大重试次数
            retry_delay: 重试间隔（秒）
        """
        for attempt in range(max_retries):
            try:
                if self._pool:
                    self._pool.closeall()
                self._initialize_pool()
                self.logger.info("重新初始化连接池成功")
                return
            except Exception as e:
                self.logger.error(f"重新初始化连接池失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                else:
                    raise
    
    def disconnect(self):
        """将连接归还到连接池"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self._pool.putconn(self.conn)
        self.cursor = None
        self.conn = None
        self.logger.info("数据库连接已归还到连接池")
    
    def get_cursor(self):
        """获取数据库游标，如果连接已关闭则重新连接"""
        try:
            if self.conn is None or self.conn.closed:
                self.connect()
            return self.cursor
        except Exception as e:
            self.logger.error(f"获取游标失败: {e}")
            # 尝试重新连接
            self.connect()
            return self.cursor
    
    def execute(self, query, params=None, debug=False):
        """执行SQL查询，包含重试机制
        
        Args:
            query (str): SQL查询语句
            params (tuple, optional): 查询参数
            debug (bool, optional): 是否打印SQL语句，默认为False
        """
        max_retries = 3
        retry_delay = 1
        
        for attempt in range(max_retries):
            try:
                cursor = self.get_cursor()
                if debug:
                    actual_sql = cursor.mogrify(query, params).decode('utf-8')
                    print(f"实际执行的SQL: {actual_sql}")
                cursor.execute(query, params)
                return cursor
            except (psycopg2.OperationalError, psycopg2.InterfaceError) as e:
                self.logger.error(f"执行SQL失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    # 如果是连接问题，尝试重新连接
                    self.disconnect()
                    time.sleep(retry_delay)
                    self.connect()
                else:
                    self.rollback()
                    raise
            except Exception as e:
                self.logger.error(f"执行SQL时发生其他错误: {e}")
                self.rollback()
                raise
    
    def commit(self):
        """提交事务"""
        if self.conn:
            self.conn.commit()
    
    def rollback(self):
        """回滚事务"""
        if self.conn:
            self.conn.rollback()
    
    def fetch_one(self, query, params=None, debug=False):
        """执行查询并返回单个结果"""
        cursor = self.execute(query, params, debug)
        try:
            return cursor.fetchone()
        except psycopg2.ProgrammingError as e:
            # 如果没有结果可获取，返回 None
            if 'no results to fetch' in str(e).lower():
                return None
            raise
    
    def fetch_all(self, query, params=None, debug=False):
        """执行查询并返回所有结果"""
        cursor = self.execute(query, params, debug)
        try:
            return cursor.fetchall()
        except psycopg2.ProgrammingError as e:
            # 如果没有结果可获取（比如表不存在或查询无结果），返回空列表
            if 'no results to fetch' in str(e).lower():
                return []
            raise
    
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.rollback()
        else:
            self.commit()
        # 不关闭连接，保持连接池 

if __name__ == "__main__":
   
    table_name = "phone_nodes"
    try:
        # 创建数据库连接实例
        db = DatabaseConnection()
        
        # 测试连接
        db.connect()
        print("数据库连接测试成功")
        
        # 测试基本查询
        print("\n测试查询用户表:")
        result = db.fetch_all(f"SELECT * FROM {table_name} LIMIT 5", debug=True)
        for row in result:
            print(row)
        
        # 测试参数化查询
        print("\n测试参数化查询:")
        user_id = 1
        user = db.fetch_one(f"SELECT * FROM {table_name} WHERE node_id = %s", (user_id,), debug=True)
        print(f"用户ID {user_id} 的信息:", user)
        
        # 测试事务操作
        print("\n测试事务操作:")
        try:
            with db:
                # 使用序列生成ID，不再需要显式提供ID值
                db.execute(f"INSERT INTO {table_name} (name) VALUES (%s)", ("测试数据",), debug=True)
                print("插入测试数据成功")
                # 如果需要测试回滚，可以取消下面的注释
                # raise Exception("测试回滚")
        except Exception as e:
            print(f"事务测试异常: {e}")
        
        # 关闭连接
        db.disconnect()
        print("测试完成")
        
    except Exception as e:
        print(f"测试过程中发生错误: {e}") 