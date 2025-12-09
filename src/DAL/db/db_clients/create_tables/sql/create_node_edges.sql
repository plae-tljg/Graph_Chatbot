-- 创建node_edges表 (如果不存在)
CREATE TABLE IF NOT EXISTS node_edges (
    id SERIAL PRIMARY KEY,
    parent_node_id INTEGER NOT NULL,
    child_node_id INTEGER NOT NULL,
    FOREIGN KEY (parent_node_id) REFERENCES phone_nodes (node_id),
    FOREIGN KEY (child_node_id) REFERENCES phone_nodes (node_id),
    CONSTRAINT unique_parent_child UNIQUE (parent_node_id, child_node_id)
); 