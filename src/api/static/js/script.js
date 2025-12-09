/**
 * 智能电话导航系统 - 前端交互脚本
 */

// DOM元素
const chatInput = document.getElementById('chat-input');
const chatMessages = document.getElementById('chat-messages');
const resetButton = document.getElementById('reset-chat');
const newChatButton = document.getElementById('new-chat');
const sendButton = document.querySelector('.send-button');
const historyContainer = document.querySelector('.history-container');
const menuToggle = document.getElementById('menu-toggle');
const sidebar = document.getElementById('sidebar');
const emptyChatState = document.getElementById('empty-chat-state');

// 节点信息显示
const nodeNameDisplay = document.getElementById('node-name');
const infoName = document.getElementById('info-name');
const infoDescription = document.getElementById('info-description');
const infoPhone = document.getElementById('info-phone');
const infoType = document.getElementById('info-type');
const confirmationState = document.getElementById('confirmation-state');

// 状态变量
let isWaitingForResponse = false;
let currentSessionId = null;
let sessions = [];
let isMobileMenuVisible = false;

// 中文翻译映射
const zhCN = {
    'No session history': '暂无会话历史',
    'Delete session': '删除会话',
    'New Session': '新会话',
    'Welcome to Smart Phone Navigation System. You can enter your needs, and the system will help you find the right contact or information.': '欢迎使用智能电话导航系统。您可以输入您的需求，系统将帮助您找到合适的联系方式或信息。',
    'An error occurred while loading the session, please refresh and try again.': '加载会话时出现错误，请刷新页面重试。',
    'An error occurred while creating the new session, please refresh and try again.': '创建新会话时出现错误，请刷新页面重试。',
    'An error occurred while deleting the session, please refresh and try again.': '删除会话时出现错误，请刷新页面重试。',
    'Sorry, there was a problem with the system. Please try again later.': '抱歉，系统遇到了问题。请稍后再试。',
    'Waiting for contact confirmation': '等待联络确认',
    'Transfer available': '可转接',
    'Unknown': '未知',
    'No pending confirmation': '无待确认',
    'An error occurred while resetting the chat, please refresh and try again.': '重置聊天时出现错误，请刷新页面重试。',
    'An error occurred while loading system information': '加载系统信息错误'
};

// 初始化函数
document.addEventListener('DOMContentLoaded', () => {
    // 自动调整文本框高度
    setupTextareaAutoResize();

    // 监听发送按钮点击
    sendButton.addEventListener('click', () => {
        if (!isWaitingForResponse) {
            handleChatSubmit();
        }
    });

    // 监听Enter键发送消息
    chatInput.addEventListener('keydown', handleInputKeydown);

    // 重置按钮事件
    resetButton.addEventListener('click', resetCurrentChat);

    // 新对话按钮事件
    newChatButton.addEventListener('click', createNewChat);

    // 加载系统信息
    loadSystemInfo();

    // 加载会话列表
    loadSessionList();

    // 设置移动端菜单切换
    setupMobileMenu();

    // 窗口大小改变时调整界面
    window.addEventListener('resize', adjustLayout);
    adjustLayout();
});

// 设置移动端菜单
function setupMobileMenu() {
    if (menuToggle) {
        menuToggle.addEventListener('click', toggleMobileMenu);

        // 点击主内容区域关闭菜单
        document.querySelector('.chat-container').addEventListener('click', () => {
            if (isMobileMenuVisible && window.innerWidth <= 768) {
                toggleMobileMenu();
            }
        });

        // 点击叠加层关闭菜单
        const overlay = document.getElementById('overlay');
        if (overlay) {
            overlay.addEventListener('click', () => {
                if (isMobileMenuVisible) {
                    toggleMobileMenu();
                }
            });
        }
    }
}

// 切换移动端菜单
function toggleMobileMenu() {
    if (sidebar) {
        isMobileMenuVisible = !isMobileMenuVisible;
        sidebar.classList.toggle('visible', isMobileMenuVisible);

        // 更新菜单图标
        if (menuToggle) {
            menuToggle.innerHTML = isMobileMenuVisible
                ? '<i class="fas fa-times"></i>'
                : '<i class="fas fa-bars"></i>';
        }
    }
}

// 调整界面布局
function adjustLayout() {
    const isMobile = window.innerWidth <= 768;

    // 设置移动端样式
    if (isMobile) {
        document.body.classList.add('mobile');
        if (menuToggle) menuToggle.style.display = 'flex';
        if (sidebar) sidebar.classList.remove('visible');
        isMobileMenuVisible = false;
    } else {
        document.body.classList.remove('mobile');
        if (menuToggle) menuToggle.style.display = 'none';
        if (sidebar) sidebar.classList.remove('visible');
    }
}

// 自动调整文本框高度
function setupTextareaAutoResize() {
    chatInput.addEventListener('input', () => {
        chatInput.style.height = 'auto';
        chatInput.style.height = (chatInput.scrollHeight) + 'px';
    });
}

// 会话管理
async function loadSessionList(autoLoad = true) {
    try {
        // 获取会话列表
        const response = await fetch('/api/sessions');

        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }

        const data = await response.json();
        sessions = data.sessions || [];

        // 渲染会话列表
        renderSessionList();

        // 如果有当前会话ID且在列表中存在，加载该会话
        if (currentSessionId && sessions.find(s => s.id === currentSessionId)) {
            if (autoLoad) {
                await loadSession(currentSessionId);
            }
        } else if (sessions.length > 0 && autoLoad) {
            // 否则加载第一个会话
            await loadSession(sessions[0].id);
        } else if (sessions.length === 0 && autoLoad) {
            // 如果没有会话，创建一个新会话
            await createNewChat();
        }
    } catch (error) {
        console.error('加载会话列表错误:', error);
        // 如果加载失败，创建一个新会话
        if (autoLoad) {
            await createNewChat();
        }
    }
}

function renderSessionList() {
    // 清空会话列表
    historyContainer.innerHTML = '';

    // 如果没有会话，显示空状态
    if (sessions.length === 0) {
        historyContainer.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-comments"></i>
                <p>${zhCN['No session history']}</p>
            </div>
        `;
        return;
    }

    // 为每个会话创建一个条目
    sessions.forEach(session => {
        const sessionItem = document.createElement('div');
        sessionItem.className = 'session-item';
        if (session.id === currentSessionId) {
            sessionItem.classList.add('active');
        }

        // 会话标题使用时间和第一条消息内容截断
        const title = session.title || formatSessionTitle(session);

        sessionItem.innerHTML = `
            <div class="session-title">${title}</div>
            <div class="session-actions">
                <button class="delete-session" data-id="${session.id}" title="${zhCN['Delete session']}">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        `;

        // 添加点击事件，加载对应会话
        sessionItem.addEventListener('click', (e) => {
            // 如果点击的是删除按钮，则不加载会话
            if (e.target.closest('.delete-session')) {
                e.stopPropagation();
                deleteSession(session.id);
                return;
            }

            loadSession(session.id);

            // 移动端关闭侧边栏
            if (window.innerWidth <= 768 && isMobileMenuVisible) {
                toggleMobileMenu();
            }
        });

        historyContainer.appendChild(sessionItem);
    });
}

function formatSessionTitle(session) {
    // 获取会话的第一条消息或默认标题
    if (session.messages && session.messages.length > 0) {
        const firstUserMsg = session.messages.find(m => m.role === 'user');
        if (firstUserMsg) {
            // 截断消息内容
            const content = firstUserMsg.content;
            return content.length > 25 ? content.substring(0, 25) + '...' : content;
        }
    }

    // 返回默认标题
    return `${zhCN['New Session']} (${new Date(session.created_at).toLocaleString()})`;
}

async function loadSession(sessionId, force = false) {
    if (!sessionId) return;
    const wasWaiting = isWaitingForResponse;
    if (wasWaiting && !force) return;

    if (!wasWaiting) {
        setLoadingState(true);
    }

    try {

        // 更新当前会话ID
        currentSessionId = sessionId;

        // 渲染会话列表，更新活动状态
        renderSessionList();

        // 获取会话内容
        const response = await fetch(`/api/sessions/${sessionId}`);

        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }

        const data = await response.json();

        // 清空聊天界面
        chatMessages.innerHTML = '';

        // 隐藏空状态
        if (emptyChatState) {
            emptyChatState.style.display = 'none';
        }

        // 加载消息历史
        if (data.messages && data.messages.length > 0) {
            data.messages.forEach(message => {
                addMessageToChat(message.role, message.content);
            });
        } else {
            // 显示空状态
            if (emptyChatState) {
                emptyChatState.style.display = 'flex';
            } else {
                // 添加欢迎消息
                addMessageToChat('system', zhCN['Welcome to Smart Phone Navigation System. You can enter your needs, and the system will help you find the right contact or information.']);
            }
        }

        // 更新系统信息
        if (data.current_node) {
            updateSystemInfo(
                data.current_node,
                data.awaiting_contact_confirmation,
                data.contact_redirect_ready,
                data.contact_phone
            );
        }

        // 滚动到最新消息
        scrollToBottom();
    } catch (error) {
        console.error('加载会话错误:', error);
        addMessageToChat('system', zhCN['An error occurred while loading the session, please refresh and try again.']);
    } finally {
        if (!wasWaiting) {
            setLoadingState(false);
        }
    }
}

async function createNewChat() {
    if (isWaitingForResponse) return;

    try {
        setLoadingState(true);

        // 创建新会话
        const response = await fetch('/api/sessions/new', {
            method: 'POST'
        });

        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }

        const data = await response.json();

        // 更新会话列表但不自动载入
        await loadSessionList(false);

        // 加载新创建的会话
        await loadSession(data.session_id, true);

        // 移动端关闭侧边栏
        if (window.innerWidth <= 768 && isMobileMenuVisible) {
            toggleMobileMenu();
        }
    } catch (error) {
        console.error('创建新会话错误:', error);
        addMessageToChat('system', zhCN['An error occurred while creating the new session, please refresh and try again.']);
    } finally {
        setLoadingState(false);
    }
}

async function deleteSession(sessionId) {
    if (isWaitingForResponse) return;

    try {
        setLoadingState(true);

        // 删除会话
        const response = await fetch(`/api/sessions/${sessionId}`, {
            method: 'DELETE'
        });

        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }

        // 更新会话列表
        await loadSessionList();
    } catch (error) {
        console.error('删除会话错误:', error);
        addMessageToChat('system', zhCN['An error occurred while deleting the session, please refresh and try again.']);
    } finally {
        setLoadingState(false);
    }
}

// 设置界面加载状态
function setLoadingState(isLoading) {
    // 禁用/启用输入框和发送按钮
    chatInput.disabled = isLoading;
    sendButton.disabled = isLoading;

    // 修改发送按钮样式
    if (isLoading) {
        sendButton.classList.add('disabled');
        sendButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    } else {
        sendButton.classList.remove('disabled');
        sendButton.innerHTML = '<i class="fas fa-paper-plane"></i>';
    }

    // 修改重置按钮状态
    resetButton.disabled = isLoading;
    newChatButton.disabled = isLoading;

    // 更新全局状态
    isWaitingForResponse = isLoading;
}

// 处理聊天提交
async function handleChatSubmit() {
    const message = chatInput.value.trim();
    if (!message || isWaitingForResponse || !currentSessionId) return;

    // 设置加载状态
    setLoadingState(true);

    // 添加用户消息到界面
    addMessageToChat('user', message);

    // 清空输入框并重置高度
    chatInput.value = '';
    chatInput.style.height = 'auto';

    // 隐藏空状态
    if (emptyChatState) {
        emptyChatState.style.display = 'none';
    }

    // 添加加载状态气泡
    const loadingMessage = addLoadingMessage();

    try {
        // 发送API请求
        const response = await fetch(`/api/sessions/${currentSessionId}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message })
        });

        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }

        const data = await response.json();

        // 移除加载状态气泡
        loadingMessage.remove();

        // 处理响应
        handleChatResponse(data);

        // 更新系统信息
        updateSystemInfo(
            data.node_info,
            data.awaiting_contact_confirmation,
            data.contact_redirect_ready,
            data.contact_phone
        );

        // 更新会话列表（标题可能更新）
        loadSessionList();
    } catch (error) {
        console.error('聊天请求错误:', error);

        // 移除加载状态
        loadingMessage.remove();

        // 添加错误消息
        addMessageToChat('system', zhCN['Sorry, there was a problem with the system. Please try again later.']);
    } finally {
        // 重置加载状态
        setLoadingState(false);
    }
}

// 处理输入框按键事件
function handleInputKeydown(event) {
    // 如果按下Enter键且没有按Shift键，且不在等待响应
    if (event.key === 'Enter' && !event.shiftKey && !isWaitingForResponse) {
        event.preventDefault();
        handleChatSubmit();
    }
}

// 添加消息到聊天界面
function addMessageToChat(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    // 处理消息内容，支持换行
    const formattedContent = content.replace(/\n/g, '<br>');
    contentDiv.innerHTML = `<p>${formattedContent}</p>`;

    // 添加时间戳
    const timestampDiv = document.createElement('div');
    timestampDiv.className = 'message-timestamp';

    const now = new Date();
    const timeString = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    timestampDiv.textContent = timeString;

    contentDiv.appendChild(timestampDiv);
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);

    // 滚动到最新消息
    scrollToBottom();

    return messageDiv;
}

// 添加加载中状态
function addLoadingMessage() {
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'message loading assistant';

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    const dotsDiv = document.createElement('div');
    dotsDiv.className = 'loading-dots';
    dotsDiv.innerHTML = '<span></span><span></span><span></span>';

    contentDiv.appendChild(dotsDiv);
    loadingDiv.appendChild(contentDiv);
    chatMessages.appendChild(loadingDiv);

    // 滚动到最新消息
    scrollToBottom();

    return loadingDiv;
}

// 滚动到底部
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// 处理聊天响应
function handleChatResponse(response) {
    // 添加助手消息到界面
    addMessageToChat('assistant', response.message);

    // 更新界面状态
    updateUIState(response);
}

// 更新界面状态
function updateUIState(response) {
    // 更新联络确认 / 转接状态
    if (response.awaiting_contact_confirmation) {
        confirmationState.textContent = zhCN['Waiting for contact confirmation'];
        confirmationState.style.color = '#e67e22';
    } else if (response.contact_redirect_ready) {
        confirmationState.textContent = `${zhCN['Transfer available']} (${response.contact_phone || zhCN['Unknown']})`;
        confirmationState.style.color = '#27ae60';
    } else {
        confirmationState.textContent = zhCN['No pending confirmation'];
        confirmationState.style.color = '';
    }
}

// 更新系统信息
function updateSystemInfo(nodeInfo, awaitingContact, contactReady, contactPhone) {
    // 更新节点名称
    if (nodeInfo && nodeInfo.name) {
        nodeNameDisplay.textContent = nodeInfo.name;
        infoName.textContent = nodeInfo.name;
        infoDescription.textContent = nodeInfo.description || '-';
        infoPhone.textContent = nodeInfo.phone || '-';
        infoType.textContent = nodeInfo.node_type || '-';
    }

    // 更新确认状态
    if (awaitingContact) {
        confirmationState.textContent = zhCN['Waiting for contact confirmation'];
        confirmationState.style.color = '#e67e22';
    } else if (contactReady) {
        confirmationState.textContent = `${zhCN['Transfer available']} (${contactPhone || zhCN['Unknown']})`;
        confirmationState.style.color = '#27ae60';
    } else {
        confirmationState.textContent = zhCN['No pending confirmation'];
        confirmationState.style.color = '';
    }
}

// 重置当前聊天
async function resetCurrentChat() {
    // 如果正在等待响应或没有当前会话，则不执行重置
    if (isWaitingForResponse || !currentSessionId) return;

    try {
        // 设置加载状态
        setLoadingState(true);

        // 显示加载状态
        const loadingMessage = addLoadingMessage();

        // 发送重置请求
        const response = await fetch(`/api/sessions/${currentSessionId}/reset`, {
            method: 'POST'
        });

        // 移除加载状态
        loadingMessage.remove();

        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }

        // 清空聊天界面
        chatMessages.innerHTML = '';

        // 显示空状态
        if (emptyChatState) {
            emptyChatState.style.display = 'flex';
        } else {
            // 添加欢迎消息
            addMessageToChat('system', zhCN['Welcome to Smart Phone Navigation System. You can enter your needs, and the system will help you find the right contact or information.']);
        }

        // 刷新系统信息
        loadSystemInfo();

        // 更新会话列表
        loadSessionList();
    } catch (error) {
        console.error('重置聊天错误:', error);
        addMessageToChat('system', zhCN['An error occurred while resetting the chat, please refresh and try again.']);
    } finally {
        // 重置加载状态
        setLoadingState(false);
    }
}

// 加载系统信息
async function loadSystemInfo() {
    try {
        // 如果没有当前会话，不加载系统信息
        if (!currentSessionId) return;

        const response = await fetch(`/api/sessions/${currentSessionId}/info`);

        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }

        const data = await response.json();

        // 更新界面
        if (data.current_node) {
            updateSystemInfo(
                data.current_node,
                data.awaiting_contact_confirmation,
                data.contact_redirect_ready,
                data.contact_phone
            );
        }
    } catch (error) {
        console.error(zhCN['An error occurred while loading system information'] + ':', error);
    }
} 