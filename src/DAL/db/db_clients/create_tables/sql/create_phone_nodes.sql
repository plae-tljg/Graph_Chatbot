-- 创建phone_nodes表 (如果不存在)
CREATE TABLE IF NOT EXISTS phone_nodes (
    node_id SERIAL PRIMARY KEY,  -- 使用SERIAL类型自动创建序列并设为默认值
    name VARCHAR(255) NOT NULL,
    description TEXT,
    standard_response TEXT,
    additional_response TEXT,
    confirmation_response TEXT,
    phone VARCHAR(20),
    keywords TEXT[],
    node_type VARCHAR(50)
); 