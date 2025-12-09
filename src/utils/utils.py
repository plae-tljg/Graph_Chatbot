import os, hashlib
from datetime import datetime

def generate_id() -> str:
    # 使用更强的随机性
    random_data = os.urandom(16)
    timestamp = str(datetime.now().timestamp()).encode()
    # 混合随机数据和时间戳以确保唯一性
    unique_id = hashlib.sha256(random_data + timestamp).hexdigest()
    return str(unique_id)