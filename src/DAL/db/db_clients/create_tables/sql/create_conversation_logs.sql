-- 创建conversation_logs表 (如果不存在)
-- 用于记录详细的通信记录，包括用户输入、系统回复和导航结果
-- 注意：此表依赖于session_logs表，需要先创建session_logs表
CREATE TABLE IF NOT EXISTS conversation_logs (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    user_input TEXT NOT NULL,
    asr_corrected_input TEXT,
    system_response TEXT NOT NULL,
    current_node_id INTEGER,
    next_node_id INTEGER,
    navigation_status VARCHAR(50),
    navigation_strategy VARCHAR(50),
    llm_result TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES session_logs(session_id) ON DELETE CASCADE
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_conversation_logs_session_id ON conversation_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_conversation_logs_created_at ON conversation_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_conversation_logs_current_node_id ON conversation_logs(current_node_id);

