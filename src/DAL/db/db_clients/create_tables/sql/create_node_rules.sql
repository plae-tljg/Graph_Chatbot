-- 创建node_rules表 (如果不存在)
CREATE TABLE IF NOT EXISTS node_rules (
    rule_id SERIAL PRIMARY KEY,  -- 使用SERIAL类型自动创建序列并设为默认值
    node_id INTEGER NOT NULL REFERENCES phone_nodes(node_id) ON DELETE CASCADE,  -- 外键关联到phone_nodes表，表示规则应用的节点（用户所在的节点）
    parent_node_id INTEGER REFERENCES phone_nodes(node_id) ON DELETE CASCADE,  -- 可选，如果指定，表示这是针对特定父节点的规则；如果为NULL，则是通用规则
    rule TEXT NOT NULL,  -- 存储规则文本
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,  -- 创建时间
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP   -- 更新时间
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_node_rules_node_id ON node_rules(node_id);
CREATE INDEX IF NOT EXISTS idx_node_rules_parent_node_id ON node_rules(parent_node_id);
CREATE INDEX IF NOT EXISTS idx_node_rules_node_parent ON node_rules(node_id, parent_node_id);

-- 添加更新时间触发器
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_node_rules_updated_at
    BEFORE UPDATE ON node_rules
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column(); 