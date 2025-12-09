from .create_tables import create_tables, drop_tables

if __name__ == "__main__":
    # 先删除现有表
    drop_tables()
    
    # 创建表并导入数据
    create_tables() 