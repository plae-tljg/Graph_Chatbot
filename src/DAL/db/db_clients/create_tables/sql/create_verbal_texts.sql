-- 创建verbal_texts表 (如果不存在)
-- 用于存储口语化文本（主要用于数字转中文等TTS优化），支持节点和共享音频两种类型
-- 注意：此表依赖于phone_nodes表，需要先创建phone_nodes表
CREATE TABLE IF NOT EXISTS verbal_texts (
    id SERIAL PRIMARY KEY,
    source_type VARCHAR(20) NOT NULL CHECK (source_type IN ('node','shared')),
    node_id INTEGER REFERENCES phone_nodes(node_id) ON DELETE CASCADE,
    shared_key VARCHAR(64),
    source_text TEXT NOT NULL,
    rule_text TEXT,
    llm_text TEXT,
    final_text TEXT,
    conversion_strategy VARCHAR(50),
    last_conversion_method VARCHAR(50),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (node_id),
    UNIQUE (shared_key),
    CHECK (
        (source_type = 'node' AND node_id IS NOT NULL AND shared_key IS NULL) OR
        (source_type = 'shared' AND shared_key IS NOT NULL AND node_id IS NULL)
    )
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_verbal_texts_node_id ON verbal_texts(node_id);
CREATE INDEX IF NOT EXISTS idx_verbal_texts_shared_key ON verbal_texts(shared_key);
CREATE INDEX IF NOT EXISTS idx_verbal_texts_source_type ON verbal_texts(source_type);

