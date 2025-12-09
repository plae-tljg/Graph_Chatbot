#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能电话导航系统 - Web API 模块

该模块提供 Web API 界面，用于与电话导航系统交互。
"""

import os
import uuid
import json
import sys
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, session, render_template, redirect, url_for
from flask_session import Session
from src.domain.services.phone_menu_ai import AIPhoneNavigator
# 使用模块化的路由
from src.api.routes import admin_bp
from typing import TypedDict, List, Dict, Any, Optional, Tuple
from src.utils.load_config import get_llm_provider, get_logging_config
from src.models.llm.llm_factory import LLMAdapterFactory
from src.utils.logger import get_logger
from src.services.asr_correction import get_asr_correction_service
from src.DAL.db.db_factory import db_factory

# 创建日志记录器
logger = get_logger(__name__)

# 创建 Flask 应用
app = Flask(__name__, 
            static_folder='static',
            template_folder='templates')

# 配置 Session
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'phone_menu_secret_key')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = 'sessions'
app.config['SESSION_PERMANENT'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=6)  # 会话有效期：6小时
app.config['SESSION_USE_SIGNER'] = True
Session(app)

# 注册管理路由蓝图
app.register_blueprint(admin_bp)

# 创建目录以存储会话
os.makedirs(app.config['SESSION_FILE_DIR'], exist_ok=True)

# 全局会话存储 - 使用扁平结构，直接以 session_id 为键
# 这样不依赖 Flask session，适合电话系统等无状态客户端
all_sessions: Dict[str, 'SessionData'] = {}

# 初始化ASR校正服务（全局单例）
asr_correction_service = None
try:
    asr_correction_service = get_asr_correction_service(enabled=True)
    logger.info("ASR校正服务已初始化")
except Exception as e:
    logger.warning(f"ASR校正服务初始化失败，将禁用ASR校正: {e}")
    asr_correction_service = None

# 获取日志配置
logging_config = get_logging_config()
logging_enabled = logging_config.get("enabled", False)
log_sessions = logging_config.get("log_sessions", True)
log_conversations = logging_config.get("log_conversations", True)
log_llm_prompts = logging_config.get("log_llm_prompts", True)

# 初始化LLM模型
def initialize_llm():
    """初始化LLM模型"""
    try:
        # 获取配置的LLM提供者
        provider = get_llm_provider()
        logger.info(f"正在初始化LLM模型: {provider}")
        
        # 创建LLM适配器实例（非延迟加载）
        llm_adapter = LLMAdapterFactory.get_llm_adapter(provider, lazy_load=False)
        logger.info(f"LLM模型初始化成功: {provider}")
        
        return llm_adapter
    except Exception as e:
        logger.error(f"LLM模型初始化失败: {str(e)}", exc_info=True)
        raise

# 在第一个请求时初始化LLM
@app.before_request
def before_request():
    """在每个请求之前检查LLM是否已初始化"""
    if not hasattr(app, '_llm_initialized'):
        try:
            initialize_llm()
            app._llm_initialized = True
        except Exception as e:
            logger.error(f"请求处理时LLM初始化失败: {str(e)}", exc_info=True)
            # 继续处理请求，让下一个请求再次尝试初始化

class Message(TypedDict):
    role: str
    content: str
    timestamp: str
    node_info: Optional[Dict[str, Any]]

class SessionData(TypedDict):
    id: str
    navigator: 'AIPhoneNavigator'
    created_at: str
    updated_at: str
    messages: List[Message]
    title: str

def get_user_id() -> str:
    """获取用户ID，用于区分不同用户的会话（仅用于Web界面）"""
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    return session['user_id']

def get_user_sessions() -> Dict[str, SessionData]:
    """获取用户所有会话（仅用于Web界面）"""
    user_id = get_user_id()
    # 从全局会话中筛选出属于该用户的会话（通过检查会话ID是否在用户会话列表中）
    # 为了兼容性，这里返回所有会话（因为电话系统不需要用户区分）
    return all_sessions

def create_new_session() -> Tuple[str, SessionData]:
    """创建新会话"""
    session_id = str(uuid.uuid4())
    
    navigator = AIPhoneNavigator(debug=False)
    navigator.set_session_id(session_id)
    navigator.set_llm_prompt_logging_enabled(log_llm_prompts)
    
    all_sessions[session_id] = {
        'id': session_id,
        'navigator': navigator,
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat(),
        'messages': [],
        'title': f"新会话 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    }
    
    # 记录会话日志
    if logging_enabled and log_sessions:
        try:
            session_repo = db_factory.session_log_repo
            session_repo.create_session(
                session_id=session_id,
                llm_provider=navigator.llm_provider,
                training_mode=navigator.training_mode
            )
            logger.debug(f"已记录会话日志: {session_id}")
        except Exception as e:
            logger.warning(f"记录会话日志失败: {e}")
    
    return session_id, all_sessions[session_id]

def get_session(session_id: str) -> Optional[SessionData]:
    """获取指定会话 - 直接从全局存储中查找，不依赖 Flask session"""
    return all_sessions.get(session_id)

def update_session(session_id: str) -> Optional[SessionData]:
    """更新会话时间戳"""
    session_data = get_session(session_id)
    if session_data:
        session_data['updated_at'] = datetime.now().isoformat()
    return session_data

# 管理页面路由
@app.route('/admin')
def admin_page():
    """管理页面入口"""
    return redirect('/api/admin/panel')

@app.route('/')
def index():
    """主页路由"""
    return render_template('index.html')

@app.route('/test-sip-phone')
def test_sip_phone_page():
    """SIP电话测试页面"""
    return render_template('test_sip_phone.html')

@app.route('/api/sessions', methods=['GET'])
def list_sessions():
    """获取用户所有会话"""
    user_sessions_data = get_user_sessions()
    
    # 格式化会话列表，按更新时间倒序排序
    sessions_list = []
    for session_id, session_data in user_sessions_data.items():
        # 不返回导航器对象
        session_info = {k: v for k, v in session_data.items() if k != 'navigator'}
        sessions_list.append(session_info)
    
    # 按更新时间排序
    sessions_list.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
    
    return jsonify({'sessions': sessions_list})

@app.route('/api/sessions/new', methods=['POST'])
def new_session():
    """创建新会话"""
    session_id, session_data = create_new_session()
    
    # 设置会话标题
    session_data['title'] = f"新会话 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    
    return jsonify({
        'success': True, 
        'session_id': session_id,
        'session': {k: v for k, v in session_data.items() if k != 'navigator'}
    })

@app.route('/api/sessions/<session_id>', methods=['GET'])
def get_session_data(session_id):
    """获取会话详情"""
    session_data = get_session(session_id)
    
    if not session_data:
        return jsonify({'error': '会话不存在'}), 404
    
    # 更新会话时间戳
    update_session(session_id)
    
    # 获取导航信息
    navigator = session_data['navigator']
    current_info = navigator.get_current_info()
    
    response_data = {
        'id': session_id,
        'title': session_data.get('title', '未命名会话'),
        'created_at': session_data.get('created_at'),
        'updated_at': datetime.now().isoformat(),
        'messages': session_data.get('messages', []),
        'current_node': current_info,
        'awaiting_contact_confirmation': navigator.awaiting_contact_confirmation,
        'contact_redirect_ready': navigator.contact_redirect_ready,
        'contact_phone': navigator.contact_redirect_phone
    }
    
    # 打印最终发送给前端的JSON响应
    print(f"[最终响应JSON /sessions/<id>] {json.dumps(response_data, ensure_ascii=False, indent=2)}")
    logger.info(f"[最终响应JSON /sessions/<id>] {json.dumps(response_data, ensure_ascii=False, indent=2)}")
    
    return jsonify(response_data)

@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session(session_id):
    """删除会话"""
    if session_id in all_sessions:
        # 如果启用了日志记录，也删除数据库中的会话记录（级联删除对话记录）
        if logging_enabled and log_sessions:
            try:
                session_repo = db_factory.session_log_repo
                session_repo.delete_session(session_id)
                logger.debug(f"已删除会话日志: {session_id}")
            except Exception as e:
                logger.warning(f"删除会话日志失败: {e}")
        
        del all_sessions[session_id]
        return jsonify({'success': True})
    
    return jsonify({'error': '会话不存在'}), 404

@app.route('/api/sessions/<session_id>/chat', methods=['POST'])
def session_chat(session_id: str) -> Tuple[Dict[str, Any], int]:
    """处理会话内聊天请求
    
    Args:
        session_id: 会话ID
        
    Returns:
        Tuple[Dict[str, Any], int]: 响应数据和状态码
    """
    session_data = get_session(session_id)
    
    if not session_data:
        return jsonify({'error': '会话不存在'}), 404
    
    data = request.json
    
    if not data or 'message' not in data:
        return jsonify({'error': '无效的请求数据'}), 400
    
    query: str = data['message']
    navigator: 'AIPhoneNavigator' = session_data['navigator']
    
    # ASR文本校正（在處理之前）
    original_query = query
    asr_suggestions = []
    if asr_correction_service:
        query, asr_suggestions = asr_correction_service.correct_text(query)
        if query != original_query:
            logger.info(f"ASR校正: '{original_query}' -> '{query}'")
        elif asr_suggestions:
            logger.info(f"ASR校正未找到完全匹配，但提供了候选建议: {asr_suggestions}")
    
    # 保存用户消息（保存校正后的文本）
    user_message: Message = {
        'role': 'user',
        'content': query,
        'timestamp': datetime.now().isoformat(),
        'node_info': None
    }
    session_data['messages'].append(user_message)
    
    # 获取处理前的节点信息（用于记录）
    current_node_before = navigator.current_node
    current_node_id_before = current_node_before.node_id if current_node_before else None
    
    # 处理查询并获取响应（传递原始查询、校正后的查询和ASR候选建议）
    success: bool
    message: str
    success, message = navigator.process_query(
        query, 
        original_query=original_query if original_query != query else None,
        asr_suggestions=asr_suggestions if asr_suggestions else None
    )
    
    # 获取当前节点信息，用于额外展示
    current_info: Dict[str, Any] = navigator.get_current_info()
    current_node_after = navigator.current_node
    current_node_id_after = current_node_after.node_id if current_node_after else None
    
    # 获取导航结果信息（从navigation_strategy中获取）
    navigation_status = None
    navigation_strategy = None
    llm_result = None
    
    if hasattr(navigator.phone_menu, 'last_navigation_result') and navigator.phone_menu.last_navigation_result:
        nav_result = navigator.phone_menu.last_navigation_result
        if len(nav_result) >= 3:
            navigation_status = nav_result[1]  # status
            navigation_strategy = nav_result[2]  # strategy
            # 尝试获取LLM结果（如果有）
            if hasattr(navigator.phone_menu, 'navigation_strategy') and navigator.phone_menu.navigation_strategy:
                # 可以从navigation_strategy中获取更多信息
                pass
    
    # 保存系统消息
    assistant_message: Message = {
        'role': 'assistant',
        'content': message,
        'timestamp': datetime.now().isoformat(),
        'node_info': current_info
    }
    session_data['messages'].append(assistant_message)
    
    # 如果是第一条用户消息，使用内容作为会话标题
    if len(session_data['messages']) == 2 and session_data['messages'][0]['role'] == 'user':
        first_message = session_data['messages'][0]['content']
        session_data['title'] = first_message[:30] + ('...' if len(first_message) > 30 else '')
    
    # 更新会话时间戳
    update_session(session_id)
    
    # 记录对话日志
    conversation_log_id = None
    if logging_enabled and log_conversations:
        try:
            conversation_repo = db_factory.conversation_log_repo
            session_repo = db_factory.session_log_repo
            
            # 记录对话
            raw_user_input = original_query
            conversation_log_id = conversation_repo.create_log(
                session_id=session_id,
                user_input=raw_user_input,
                asr_corrected_input=query,
                system_response=message,
                current_node_id=current_node_id_before,
                next_node_id=current_node_id_after,
                navigation_status=navigation_status,
                navigation_strategy=navigation_strategy,
                llm_result=llm_result
            )
            
            # 更新会话的消息计数
            session_repo.update_session(session_id, total_messages=len(session_data['messages']))

            if log_llm_prompts and conversation_log_id:
                llm_prompt_repo = db_factory.llm_prompt_log_repo
                prompt_entries = navigator.consume_llm_prompt_entries()
                for entry in prompt_entries:
                    llm_prompt_repo.create_log(
                        session_id=session_id,
                        conversation_log_id=conversation_log_id,
                        prompt=entry.get("prompt", ""),
                        system_prompt=entry.get("system_prompt"),
                        grammar=entry.get("grammar"),
                        llm_provider=entry.get("llm_provider"),
                        response=entry.get("response"),
                        prompt_type=entry.get("prompt_type"),
                        prompt_sent_at=entry.get("prompt_sent_at"),
                        response_received_at=entry.get("response_received_at")
                    )
            
            logger.debug(f"已记录对话日志: session={session_id}, nodes={current_node_id_before}->{current_node_id_after}")
        except Exception as e:
            logger.warning(f"记录对话日志失败: {e}")
    
    # 构建响应对象
    response = {
        'success': success,
        'message': message,
        'node_info': current_info,
        'awaiting_contact_confirmation': navigator.awaiting_contact_confirmation,
        'contact_redirect_ready': navigator.contact_redirect_ready,
        'contact_phone': navigator.contact_redirect_phone,
        'conversation_id': conversation_log_id,  # 添加conversation_id供FastAGI使用
        'session_id': session_id  # 也添加session_id以便FastAGI确认
    }
    
    # 打印最终发送给前端的JSON响应
    print(f"[最终响应JSON] {json.dumps(response, ensure_ascii=False, indent=2)}")
    logger.info(f"[最终响应JSON] {json.dumps(response, ensure_ascii=False, indent=2)}")
    
    return jsonify(response)

@app.route('/api/sessions/<session_id>/reset', methods=['POST'])
def reset_session_data(session_id):
    """重置会话"""
    session_data = get_session(session_id)
    
    if not session_data:
        return jsonify({'error': '会话不存在'}), 404
    
    # 重置导航器
    navigator = session_data['navigator']
    navigator.reset()
    
    # 清空消息历史
    session_data['messages'] = []
    
    # 更新会话标题和时间戳
    session_data['title'] = f"新会话 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    update_session(session_id)
    
    return jsonify({'success': True, 'message': '会话已重置'})

@app.route('/api/sessions/<session_id>/info', methods=['GET'])
def get_session_info(session_id):
    """获取会话系统信息"""
    session_data = get_session(session_id)
    
    if not session_data:
        return jsonify({'error': '会话不存在'}), 404
    
    navigator = session_data['navigator']
    
    # 获取最新的conversation_log_id（如果启用了日志记录）
    latest_conversation_id = None
    if logging_enabled and log_conversations:
        try:
            conversation_repo = db_factory.conversation_log_repo
            # 获取该会话最新的对话记录
            recent_logs = conversation_repo.get_by_session_id(
                session_id=session_id,
                limit=1,
                order_by="created_at DESC"
            )
            if recent_logs:
                latest_conversation_id = recent_logs[0].id
        except Exception as e:
            logger.warning(f"获取最新对话ID失败: {e}")
    
    info = {
        'current_node': navigator.get_current_info(),
        'awaiting_contact_confirmation': navigator.awaiting_contact_confirmation,
        'contact_redirect_ready': navigator.contact_redirect_ready,
        'contact_phone': navigator.contact_redirect_phone,
        'conversation_id': latest_conversation_id,  # 添加最新的conversation_id
        'session_id': session_id  # 也添加session_id以便FastAGI确认
    }
    
    # 如果处于确认状态，也返回下一个节点信息
    if navigator.awaiting_contact_confirmation:
        info['next_node'] = navigator.get_next_node_info()
    
    # 打印最终发送给前端的JSON响应
    print(f"[最终响应JSON /info] {json.dumps(info, ensure_ascii=False, indent=2)}")
    logger.info(f"[最终响应JSON /info] {json.dumps(info, ensure_ascii=False, indent=2)}")
    
    return jsonify(info)

@app.route('/api/sessions/<session_id>/rename', methods=['POST'])
def rename_session(session_id):
    """重命名会话"""
    session_data = get_session(session_id)
    
    if not session_data:
        return jsonify({'error': '会话不存在'}), 404
    
    data = request.json
    
    if not data or 'title' not in data or not data['title']:
        return jsonify({'error': '无效的标题'}), 400
    
    session_data['title'] = data['title']
    update_session(session_id)
    
    return jsonify({'success': True, 'title': session_data['title']})

# 防止过期会话积累，定期清理
def cleanup_expired_sessions():
    """清理过期会话"""
    now = datetime.now()
    expired_time = now - timedelta(hours=24)  # 24小时未活动的会话将被清理
    
    for session_id, session_data in list(all_sessions.items()):
        updated_at = datetime.fromisoformat(session_data.get('updated_at', session_data.get('created_at')))
        if updated_at < expired_time:
            del all_sessions[session_id]

# 兼容旧API路由，重定向到新路由
@app.route('/api/chat', methods=['POST'])
def chat_redirect():
    """兼容旧API，创建新会话并处理请求"""
    # 确保有一个当前会话
    user_sessions_data = get_user_sessions()
    
    # 如果没有会话，创建一个
    if not user_sessions_data:
        session_id, _ = create_new_session()
    else:
        # 使用最新的会话
        sessions_list = list(user_sessions_data.items())
        sessions_list.sort(key=lambda x: x[1].get('updated_at', ''), reverse=True)
        session_id = sessions_list[0][0]
    
    # 重定向到新API
    return session_chat(session_id)

@app.route('/api/session/reset', methods=['POST'])
def reset_redirect():
    """兼容旧API，重置当前会话"""
    user_sessions_data = get_user_sessions()
    
    if not user_sessions_data:
        return jsonify({'error': '没有活动会话'}), 404
    
    # 获取最新会话
    sessions_list = list(user_sessions_data.items())
    sessions_list.sort(key=lambda x: x[1].get('updated_at', ''), reverse=True)
    session_id = sessions_list[0][0]
    
    return reset_session_data(session_id)

@app.route('/api/session/history', methods=['GET'])
def history_redirect():
    """兼容旧API，获取当前会话历史"""
    user_sessions_data = get_user_sessions()
    
    if not user_sessions_data:
        return jsonify({'messages': []})
    
    # 获取最新会话
    sessions_list = list(user_sessions_data.items())
    sessions_list.sort(key=lambda x: x[1].get('updated_at', ''), reverse=True)
    session_id = sessions_list[0][0]
    session_data = sessions_list[0][1]
    
    return jsonify({'messages': session_data.get('messages', [])})

@app.route('/api/system/info', methods=['GET'])
def system_info_redirect():
    """兼容旧API，获取系统信息"""
    user_sessions_data = get_user_sessions()
    
    if not user_sessions_data:
        return jsonify({'current_node': {}, 'awaiting_contact_confirmation': False})
    
    # 获取最新会话
    sessions_list = list(user_sessions_data.items())
    sessions_list.sort(key=lambda x: x[1].get('updated_at', ''), reverse=True)
    session_id = sessions_list[0][0]
    
    return get_session_info(session_id)

if __name__ == '__main__':
    # 禁用 Flask 调试模式，但保持日志级别
    debug_mode = False  # 禁用 Flask 调试模式
    
    # 在启动时初始化LLM
    with app.app_context():
        try:
            initialize_llm()
            app._llm_initialized = True
        except Exception as e:
            logger.error(f"应用启动时LLM初始化失败: {str(e)}", exc_info=True)
            # 继续启动应用，让before_request再次尝试初始化
    
    app.run(host='0.0.0.0', port=8003, debug=debug_mode) 