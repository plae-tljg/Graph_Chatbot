-- 创建navigation_feedback表 (如果不存在)
-- 用于记录用户通过DTMF键反馈的导航错误信息
-- 注意：此表依赖于session_logs和conversation_logs表，需要先创建这两个表
CREATE TABLE IF NOT EXISTS navigation_feedback (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    feedback_type VARCHAR(50) NOT NULL,
    dtmf_input VARCHAR(10) NOT NULL,
    current_node_id INTEGER,
    conversation_log_id INTEGER,
    user_comment TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES session_logs(session_id) ON DELETE CASCADE,
    FOREIGN KEY (conversation_log_id) REFERENCES conversation_logs(id) ON DELETE SET NULL
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_navigation_feedback_session_id ON navigation_feedback(session_id);
CREATE INDEX IF NOT EXISTS idx_navigation_feedback_conversation_log_id ON navigation_feedback(conversation_log_id);
CREATE INDEX IF NOT EXISTS idx_navigation_feedback_feedback_type ON navigation_feedback(feedback_type);
CREATE INDEX IF NOT EXISTS idx_navigation_feedback_created_at ON navigation_feedback(created_at);

