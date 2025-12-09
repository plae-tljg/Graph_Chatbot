#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
训练数据编辑器 - Flask Web应用

提供一个Web界面来编辑训练数据中的助手回复
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
import json
import os
import re
from typing import List, Dict, Tuple
from src.utils.logger import get_logger

app = Flask(__name__)
logger = get_logger(__name__)

# 全局变量存储训练数据
GENERATED_DATA_FILE = "data/training/generated_training_data.jsonl"
EDITED_DATA_FILE = "data/training/edited_training_data.jsonl"
training_data = []
current_index = 0

def parse_system_prompt(system_prompt: str) -> List[Tuple[str, str]]:
    """解析系统提示词，提取分类选项
    
    Args:
        system_prompt: 系统提示词文本
        
    Returns:
        List[Tuple[str, str]]: 选项列表，每个选项为 (编号, 名称) 的元组
    """
    try:
        # 使用正则表达式匹配分类选项
        # 匹配形如 "1. 选项名称" 或 "1: 选项名称" 的文本
        pattern = r'(\d+)[\.:]\s*([^\n]+)'
        matches = re.findall(pattern, system_prompt)
        
        # 过滤掉"无关上述"选项
        options = [(num, name.strip()) for num, name in matches if "無關上述" not in name]
        
        # 添加"无关上述"选项到最后
        unrelated_match = re.search(r'無關上述', system_prompt)
        if unrelated_match:
            # 找到"无关上述"前面的编号
            unrelated_num = None
            for num, name in matches:
                if "無關上述" in name:
                    unrelated_num = num
                    break
            if unrelated_num:
                options.append((unrelated_num, "無關上述"))
        
        return options
    except Exception as e:
        logger.error(f"解析系统提示词失败: {e}", exc_info=True)
        return []

def load_training_data() -> List[Dict]:
    """加载训练数据，优先使用已编辑的文件
    
    Returns:
        List[Dict]: 训练数据列表
    """
    try:
        # 首先尝试加载已编辑的文件
        if os.path.exists(EDITED_DATA_FILE):
            logger.info(f"加载已编辑的训练数据: {EDITED_DATA_FILE}")
            return load_jsonl_file(EDITED_DATA_FILE)
        
        # 如果已编辑的文件不存在，则加载生成的文件
        if os.path.exists(GENERATED_DATA_FILE):
            logger.info(f"加载生成的训练数据: {GENERATED_DATA_FILE}")
            return load_jsonl_file(GENERATED_DATA_FILE)
        
        logger.error("未找到任何训练数据文件")
        return []
        
    except Exception as e:
        logger.error(f"加载训练数据失败: {e}", exc_info=True)
        return []

def load_jsonl_file(file_path: str) -> List[Dict]:
    """加载JSONL文件
    
    Args:
        file_path: JSONL文件路径
        
    Returns:
        List[Dict]: 数据列表
    """
    try:
        data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    data.append(json.loads(line))
        return data
    except Exception as e:
        logger.error(f"加载文件失败 {file_path}: {e}", exc_info=True)
        return []

def save_training_data(data: List[Dict]) -> None:
    """保存训练数据到已编辑的文件
    
    Args:
        data: 训练数据列表
    """
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(EDITED_DATA_FILE), exist_ok=True)
        
        # 保存到已编辑的文件
        with open(EDITED_DATA_FILE, 'w', encoding='utf-8') as f:
            for item in data:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')
        logger.info(f"训练数据已保存到: {EDITED_DATA_FILE}")
        
    except Exception as e:
        logger.error(f"保存训练数据失败: {e}", exc_info=True)
        raise

def backup_training_data() -> None:
    """备份已编辑的训练数据文件"""
    if not os.path.exists(EDITED_DATA_FILE):
        return
        
    try:
        backup_file = f"{EDITED_DATA_FILE}.bak"
        with open(EDITED_DATA_FILE, 'r', encoding='utf-8') as src:
            with open(backup_file, 'w', encoding='utf-8') as dst:
                dst.write(src.read())
        logger.info(f"已创建训练数据备份: {backup_file}")
    except Exception as e:
        logger.error(f"备份训练数据失败: {e}", exc_info=True)

@app.route('/')
def index():
    """主页"""
    global training_data, current_index
    
    # 加载训练数据
    if not training_data:
        training_data = load_training_data()
        if not training_data:
            return "没有找到训练数据，请先生成训练数据。", 404
    
    # 获取当前数据
    current_data = training_data[current_index]
    system_prompt = current_data['messages'][0]['content']
    user_query = current_data['messages'][1]['content']
    assistant_response = current_data['messages'][2]['content']
    
    # 解析系统提示词，获取选项列表
    options = parse_system_prompt(system_prompt)
    
    # 获取当前选中的选项
    selected_option = None
    if assistant_response and assistant_response.strip():
        try:
            response_json = json.loads(assistant_response)
            selected_option = response_json.get('type', '').strip()
            # 验证选项是否在有效选项中
            valid_options = [name for _, name in options]
            if selected_option not in valid_options:
                selected_option = None
                logger.warning(f"无效的选项: {selected_option}, 有效选项: {valid_options}")
        except json.JSONDecodeError as e:
            logger.error(f"解析助手回复失败: {e}, 回复内容: {assistant_response}")
            selected_option = None
        except Exception as e:
            logger.error(f"处理助手回复时发生错误: {e}", exc_info=True)
            selected_option = None
    
    # 计算进度
    progress = {
        'current': current_index + 1,
        'total': len(training_data),
        'percentage': round((current_index + 1) / len(training_data) * 100, 1)
    }
    
    return render_template('editor.html',
                         system_prompt=system_prompt,
                         user_query=user_query,
                         options=options,
                         selected_option=selected_option,
                         progress=progress,
                         current_index=current_index)

@app.route('/save', methods=['POST'])
def save():
    """保存当前回复"""
    global training_data, current_index
    
    try:
        # 获取选中的选项
        selected_option = request.json.get('option', '').strip()
        if not selected_option:
            return jsonify({
                'success': False,
                'message': '请选择一个选项'
            })
        
        # 备份当前数据
        backup_training_data()
        
        # 构建JSON响应
        response = json.dumps({"type": selected_option}, ensure_ascii=False)
        
        # 更新当前数据的助手回复
        training_data[current_index]['messages'][2]['content'] = response
        
        # 保存到文件
        save_training_data(training_data)
        
        return jsonify({
            'success': True,
            'message': '保存成功'
        })
        
    except Exception as e:
        logger.error(f"保存回复失败: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'message': f'保存失败: {str(e)}'
        })

@app.route('/next')
def next_item():
    """下一个数据"""
    global current_index
    if current_index < len(training_data) - 1:
        current_index += 1
    return redirect(url_for('index'))

@app.route('/prev')
def prev_item():
    """上一个数据"""
    global current_index
    if current_index > 0:
        current_index -= 1
    return redirect(url_for('index'))

@app.route('/jump/<int:index>')
def jump_to(index: int):
    """跳转到指定索引"""
    global current_index
    if 0 <= index < len(training_data):
        current_index = index
    return redirect(url_for('index'))

def create_templates():
    """创建模板目录和文件"""
    template_dir = os.path.join(os.path.dirname(__file__), 'templates')
    os.makedirs(template_dir, exist_ok=True)
    
    # 创建编辑器模板
    editor_template = """<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>训练数据编辑器</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #f5f5f5;
            height: 100vh;
            display: flex;
            flex-direction: column;
        }
        .container {
            max-width: 100%;
            margin: 0;
            padding: 10px;
            background-color: white;
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            padding: 0 10px;
        }
        .main-content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            padding: 0 10px;
            height: calc(100vh - 80px);
        }
        .left-panel {
            display: grid;
            grid-template-rows: auto 1fr;
            gap: 10px;
            height: 100%;
        }
        .right-panel {
            display: grid;
            grid-template-rows: 1fr auto;
            gap: 10px;
            height: 100%;
        }
        .section {
            background-color: white;
            border: 1px solid #ddd;
            border-radius: 4px;
            display: flex;
            flex-direction: column;
        }
        .section-header {
            padding: 8px 12px;
            background-color: #f8f9fa;
            border-bottom: 1px solid #ddd;
        }
        .section-title {
            font-weight: bold;
            color: #333;
            margin: 0;
            font-size: 14px;
        }
        .section-content {
            padding: 10px;
            flex: 1;
            display: flex;
            flex-direction: column;
            min-height: 0;
        }
        .system-prompt-box {
            flex: 1;
            background-color: #f8f9fa;
            border: 1px solid #ddd;
            border-radius: 4px;
            padding: 10px;
            font-family: monospace;
            font-size: 13px;
            line-height: 1.4;
            white-space: pre-wrap;
            overflow-y: auto;
            resize: none;
            min-height: 200px;
        }
        .user-query-box {
            background-color: #f8f9fa;
            border: 1px solid #ddd;
            border-radius: 4px;
            padding: 10px;
            font-family: monospace;
            font-size: 14px;
            white-space: pre-wrap;
            min-height: 60px;
            max-height: 100px;
            overflow-y: auto;
        }
        .select-container {
            margin: 0;
        }
        select {
            width: 100%;
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
            background-color: white;
        }
        .preview {
            margin-top: 8px;
            padding: 8px;
            background-color: #f8f9fa;
            border-radius: 4px;
            font-family: monospace;
            font-size: 13px;
            white-space: pre-wrap;
            min-height: 60px;
        }
        .progress {
            padding: 8px;
            background-color: #e9ecef;
            border-radius: 4px;
            margin: 0;
            width: 200px;
        }
        .progress-bar {
            height: 16px;
            background-color: #28a745;
            border-radius: 4px;
            transition: width 0.3s ease;
        }
        .progress-text {
            font-size: 13px;
            margin-top: 4px;
            text-align: center;
        }
        .button-group {
            display: flex;
            gap: 8px;
            margin: 0;
            padding: 8px;
            background-color: #f8f9fa;
            border-top: 1px solid #ddd;
        }
        button {
            padding: 6px 12px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            background-color: #007bff;
            color: white;
            font-size: 14px;
            flex: 1;
        }
        button:hover {
            background-color: #0056b3;
        }
        button:disabled {
            background-color: #ccc;
            cursor: not-allowed;
        }
        .message {
            padding: 8px;
            margin: 8px 0 0 0;
            border-radius: 4px;
            font-size: 13px;
        }
        .success {
            background-color: #d4edda;
            color: #155724;
        }
        .error {
            background-color: #f8d7da;
            color: #721c24;
        }
        .option-number {
            color: #666;
            margin-right: 8px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 style="margin: 0; font-size: 20px;">训练数据编辑器</h1>
            <div class="progress">
                <div class="progress-bar" style="width: {{ progress.percentage }}%"></div>
                <div class="progress-text">{{ progress.current }}/{{ progress.total }} ({{ progress.percentage }}%)</div>
            </div>
        </div>
        
        <div class="main-content">
            <div class="left-panel">
                <!-- 系统提示词 -->
                <div class="section">
                    <div class="section-header">
                        <h2 class="section-title">系统提示词</h2>
                    </div>
                    <div class="section-content">
                        <div class="system-prompt-box" readonly>{{ system_prompt }}</div>
                    </div>
                </div>
                
                <!-- 用户查询 -->
                <div class="section">
                    <div class="section-header">
                        <h2 class="section-title">用户查询</h2>
                    </div>
                    <div class="section-content">
                        <div class="user-query-box" readonly>{{ user_query }}</div>
                    </div>
                </div>
            </div>
            
            <div class="right-panel">
                <!-- 分类选择 -->
                <div class="section">
                    <div class="section-header">
                        <h2 class="section-title">选择分类</h2>
                    </div>
                    <div class="section-content">
                        <div class="select-container">
                            <select id="option" onchange="updatePreview()">
                                <option value="">请选择...</option>
                                {% for num, name in options %}
                                <option value="{{ name }}" {% if name == selected_option %}selected="selected"{% endif %}>
                                    <span class="option-number">{{ num }}.</span> {{ name }}
                                </option>
                                {% endfor %}
                            </select>
                        </div>
                        <div id="preview" class="preview">{% if selected_option %}{{ {"type": selected_option}|tojson(indent=2) }}{% endif %}</div>
                        <div id="message"></div>
                    </div>
                    <div class="button-group">
                        <button onclick="window.location.href='/prev'" {% if current_index == 0 %}disabled{% endif %}>上一个</button>
                        <button onclick="saveResponse()">保存</button>
                        <button onclick="window.location.href='/next'" {% if current_index == progress.total - 1 %}disabled{% endif %}>下一个</button>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        // 页面加载时初始化预览
        document.addEventListener('DOMContentLoaded', function() {
            const select = document.getElementById('option');
            const preview = document.getElementById('preview');
            const selectedOption = select.value;
            
            if (selectedOption) {
                preview.textContent = JSON.stringify({type: selectedOption}, null, 2);
            }
        });
        
        function updatePreview() {
            const select = document.getElementById('option');
            const preview = document.getElementById('preview');
            const selectedOption = select.value;
            
            if (selectedOption) {
                preview.textContent = JSON.stringify({type: selectedOption}, null, 2);
            } else {
                preview.textContent = '';
            }
        }
        
        function saveResponse() {
            const select = document.getElementById('option');
            const messageDiv = document.getElementById('message');
            const selectedOption = select.value;
            
            if (!selectedOption) {
                messageDiv.className = 'message error';
                messageDiv.textContent = '请选择一个选项';
                return;
            }
            
            fetch('/save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ option: selectedOption })
            })
            .then(response => response.json())
            .then(data => {
                messageDiv.className = 'message ' + (data.success ? 'success' : 'error');
                messageDiv.textContent = data.message;
                
                if (data.success) {
                    // 3秒后自动跳转到下一个
                    setTimeout(() => {
                        window.location.href = '/next';
                    }, 3000);
                }
            })
            .catch(error => {
                messageDiv.className = 'message error';
                messageDiv.textContent = '保存失败: ' + error;
            });
        }
    </script>
</body>
</html>"""
    
    with open(os.path.join(template_dir, 'editor.html'), 'w', encoding='utf-8') as f:
        f.write(editor_template)

def main():
    """主函数"""
    try:
        # 创建模板文件
        create_templates()
        
        # 启动Flask应用
        app.run(host='0.0.0.0', port=5000, debug=True)
        
    except Exception as e:
        logger.error(f"启动编辑器失败: {e}", exc_info=True)
        print(f"启动编辑器失败: {e}")

if __name__ == "__main__":
    main() 