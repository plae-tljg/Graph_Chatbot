-- 创建node_example_answers表 (如果不存在)
CREATE TABLE IF NOT EXISTS node_example_answers (
    example_id SERIAL PRIMARY KEY,  -- 使用SERIAL类型自动创建序列并设为默认值
    node_id INTEGER NOT NULL REFERENCES phone_nodes(node_id) ON DELETE CASCADE,  -- 外键关联到phone_nodes表
    input_text TEXT NOT NULL,  -- 存储输入/查询文本（如："苹果手机"）
    output_text TEXT NOT NULL,  -- 存储输出/答案文本（如："查询苹果手机价格"）
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,  -- 创建时间
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP   -- 更新时间
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_node_example_answers_node_id ON node_example_answers(node_id);

-- 添加更新时间触发器
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_node_example_answers_updated_at
    BEFORE UPDATE ON node_example_answers
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

