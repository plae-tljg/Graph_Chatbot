from src.utils.load_config import load_phone_node_data
from src.DAL.db.db_factory import db_factory

def clean_tables():
    """清空所有表数据"""
    try:
        db = db_factory.db_connection
        # 先清空依赖phone_nodes的表（按依赖顺序）
        db.execute("TRUNCATE TABLE navigation_feedback CASCADE")
        db.execute("TRUNCATE TABLE llm_prompt_logs CASCADE")
        db.execute("TRUNCATE TABLE conversation_logs CASCADE")
        db.execute("TRUNCATE TABLE session_logs CASCADE")
        db.execute("TRUNCATE TABLE verbal_texts CASCADE")
        db.execute("TRUNCATE TABLE node_example_answers CASCADE")
        db.execute("TRUNCATE TABLE node_rules CASCADE")
        db.execute("TRUNCATE TABLE node_edges CASCADE")
        db.execute("TRUNCATE TABLE phone_nodes CASCADE")
        
        db.commit()
        print("表数据已清空")
        return True
    except Exception as e:
        print(f"清空表数据失败: {e}")
        return False

def drop_tables():
    """删除所有表"""
    try:
        db = db_factory.db_connection
        # 确保连接已建立
        db.connect()
        
        # 按依赖顺序删除（conversation_logs依赖session_logs，llm_prompt_logs依赖conversation_logs）
        # 使用 IF EXISTS 避免表不存在时的错误
        db.execute("DROP TABLE IF EXISTS navigation_feedback CASCADE")
        db.execute("DROP TABLE IF EXISTS llm_prompt_logs CASCADE")
        db.execute("DROP TABLE IF EXISTS conversation_logs CASCADE")
        db.execute("DROP TABLE IF EXISTS session_logs CASCADE")
        db.execute("DROP TABLE IF EXISTS verbal_texts CASCADE")
        db.execute("DROP TABLE IF EXISTS node_example_answers CASCADE")
        db.execute("DROP TABLE IF EXISTS node_rules CASCADE")
        db.execute("DROP TABLE IF EXISTS node_edges CASCADE")
        db.execute("DROP TABLE IF EXISTS phone_nodes CASCADE")
        
        db.commit()
        print("表已删除")
        return True
    except Exception as e:
        print(f"删除表失败: {e}")
        db.rollback()
        return False

def create_tables():
    """创建所有必要的表并导入数据"""
    try:
        # 确保数据库连接已建立
        db = db_factory.db_connection
        
        # 确保数据库存在（DatabaseConnection 初始化时会自动创建，但这里再次确认）
        try:
            db.connect()
            print("数据库连接已建立")
        except Exception as e:
            print(f"数据库连接失败: {e}")
            print("请检查数据库配置和PostgreSQL服务是否运行")
            raise
        
        # 初始化数据访问对象
        phone_node_repo = db_factory.phone_node_repo
        node_edge_repo = db_factory.node_edge_repo
        node_rule_repo = db_factory.node_rule_repo
        node_example_answer_repo = db_factory.node_example_answer_repo
        verbal_repo = db_factory.verbal_text_repo
        session_log_repo = db_factory.session_log_repo
        conversation_log_repo = db_factory.conversation_log_repo
        llm_prompt_log_repo = db_factory.llm_prompt_log_repo
        navigation_feedback_repo = db_factory.navigation_feedback_repo
        
        # 创建表 - 按照依赖关系顺序创建，并检查每个表的创建结果
        print("开始创建数据表...")
        
        # 先创建phone_nodes（基础表，其他表依赖它）
        print("正在创建phone_nodes表...")
        if not phone_node_repo.create_table():
            raise Exception("创建phone_nodes表失败，无法继续创建其他表")
        
        # 验证phone_nodes表是否真的存在（查询系统表）
        try:
            result = db.fetch_one(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'phone_nodes')"
            )
            if result and result.get('exists'):
                print("✓ phone_nodes表创建成功并已验证存在")
            else:
                raise Exception("phone_nodes表创建后验证失败，表在系统表中不存在")
        except Exception as e:
            raise Exception(f"验证phone_nodes表存在性时出错: {e}")
        
        # 创建依赖phone_nodes的表
        if not node_edge_repo.create_table():
            raise Exception("创建node_edges表失败")
        print("✓ node_edges表创建成功")
        
        if not node_rule_repo.create_table():
            raise Exception("创建node_rules表失败")
        print("✓ node_rules表创建成功")
        
        if not node_example_answer_repo.create_table():
            raise Exception("创建node_example_answers表失败")
        print("✓ node_example_answers表创建成功")
        
        if not verbal_repo.create_table():
            raise Exception("创建verbal_texts表失败")
        print("✓ verbal_texts表创建成功")
        
        # 创建会话和日志表
        if not session_log_repo.create_table():
            raise Exception("创建session_logs表失败")
        print("✓ session_logs表创建成功")
        
        if not conversation_log_repo.create_table():
            raise Exception("创建conversation_logs表失败")
        print("✓ conversation_logs表创建成功")
        
        # 创建llm_prompt_logs表（依赖conversation_logs和session_logs）
        if not llm_prompt_log_repo.create_table():
            raise Exception("创建llm_prompt_logs表失败")
        print("✓ llm_prompt_logs表创建成功")
        
        if not navigation_feedback_repo.create_table():
            raise Exception("创建navigation_feedback表失败")
        print("✓ navigation_feedback表创建成功")
        
        print("数据表创建完成")
        
        # 导入数据 - 分三步进行
        print("开始导入数据...")
        
        # 加载JSON数据，避免重复加载
        json_data = load_phone_node_data()
        
        # 第一步：导入所有节点
        phone_node_repo.import_from_json(json_data)
        
        # 第二步：导入节点间的关系
        node_edge_repo.import_from_json(json_data)
        
        # 第三步：导入节点规则（如果有的话）
        # 注意：这里假设JSON数据中可能包含rules字段
        # 如果没有，这个步骤会被跳过
        # 支持两种格式：
        # 1. 旧格式（向后兼容）：["规则1", "规则2"] - 这些是通用规则
        # 2. 新格式：[{"rule": "规则1", "parent_node_id": null}, {"rule": "规则2", "parent_node_id": 6}] - 支持特定规则
        if 'node_list' in json_data:
            for node_id, node_data in json_data['node_list'].items():
                if 'rules' in node_data and node_data['rules']:
                    for rule_item in node_data['rules']:
                        # 判断是旧格式（字符串）还是新格式（字典）
                        if isinstance(rule_item, str):
                            # 旧格式：字符串，默认为通用规则
                            node_rule_repo.add_rule(int(node_id), rule_item, parent_node_id=None)
                        elif isinstance(rule_item, dict):
                            # 新格式：字典，包含 rule 和可选的 parent_node_id
                            rule_text = rule_item.get('rule', '')
                            parent_node_id = rule_item.get('parent_node_id')
                            # 如果 parent_node_id 是空字符串或无效值，转换为 None
                            if parent_node_id == '' or parent_node_id is None:
                                parent_node_id = None
                            else:
                                parent_node_id = int(parent_node_id)
                            if rule_text:
                                node_rule_repo.add_rule(int(node_id), rule_text, parent_node_id=parent_node_id)
                
                # 导入节点示例答案（如果有的话）
                if 'example_answers' in node_data and node_data['example_answers']:
                    for example_answer in node_data['example_answers']:
                        # 支持旧格式（字符串）和新格式（字典）
                        if isinstance(example_answer, dict):
                            input_text = example_answer.get('input_text', '')
                            output_text = example_answer.get('output_text', '')
                        elif isinstance(example_answer, str):
                            # 旧格式：尝试解析 "input → output" 格式
                            if '→' in example_answer:
                                parts = example_answer.split('→', 1)
                                input_text = parts[0].strip()
                                output_text = parts[1].strip()
                            else:
                                # 如果只是字符串，作为输出文本
                                input_text = ''
                                output_text = example_answer
                        else:
                            continue
                        node_example_answer_repo.add_example_answer(int(node_id), input_text, output_text)
        
        print("所有数据导入完成")
    except Exception as e:
        print(f"创建表和导入数据失败: {e}")

if __name__ == "__main__":
    # 先删除现有表
    drop_tables()
    
    # 创建表并导入数据
    create_tables() 