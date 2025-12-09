-- 创建 llm_prompt_logs 表，用于记录每次发送给LLM的提示
CREATE TABLE IF NOT EXISTS llm_prompt_logs (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    conversation_log_id INTEGER,
    llm_provider VARCHAR(50),
    prompt TEXT NOT NULL,
    system_prompt TEXT,
    grammar TEXT,
    response TEXT,
    prompt_type VARCHAR(50),
    prompt_sent_at TIMESTAMPTZ,
    response_received_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES session_logs(session_id) ON DELETE CASCADE,
    FOREIGN KEY (conversation_log_id) REFERENCES conversation_logs(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_llm_prompt_logs_session_id ON llm_prompt_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_llm_prompt_logs_conversation_id ON llm_prompt_logs(conversation_log_id);

