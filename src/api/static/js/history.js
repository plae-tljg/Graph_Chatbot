import { TextParser } from './utils/textParser.js';
import { ResizablePanels } from './utils/resizablePanels.js';

const API_ENDPOINTS = {
    summary: '/api/admin/history/summary',
    sessions: '/api/admin/history/session-logs',
    conversations: '/api/admin/history/conversation-logs',
    prompts: '/api/admin/history/llm-prompts'
};

const DEFAULT_LIMIT = 20;

class HistoryDashboard {
    constructor() {
        this.state = {
            sessions: { limit: DEFAULT_LIMIT, offset: 0, keyword: '', hideEmpty: false },
            conversations: { limit: DEFAULT_LIMIT, offset: 0, keyword: '', hasFeedback: false },
            prompts: { limit: DEFAULT_LIMIT, offset: 0, keyword: '' }
        };
        this.selection = {
            sessionId: null,
            conversationId: null
        };

        this.resizablePanels = null;
        this.cacheDom();
        this.bindEvents();
        this.initialize();
    }

    cacheDom() {
        this.summaryBtn = document.getElementById('refresh-summary-btn');
        this.summaryCards = {
            sessions: {
                value: document.getElementById('summary-sessions'),
                updated: document.getElementById('summary-sessions-updated')
            },
            conversations: {
                value: document.getElementById('summary-conversations'),
                updated: document.getElementById('summary-conversations-updated')
            },
            prompts: {
                value: document.getElementById('summary-prompts'),
                updated: document.getElementById('summary-prompts-updated')
            }
        };

        this.sessionTableBody = document.querySelector('#session-logs-table tbody');
        this.conversationTableBody = document.querySelector('#conversation-logs-table tbody');
        this.promptTableBody = document.querySelector('#prompt-logs-table tbody');

        this.sessionSearchInput = document.getElementById('session-search');
        this.conversationSearchInput = document.getElementById('conversation-search');
        this.promptSearchInput = document.getElementById('prompt-search');

        this.sessionSearchBtn = document.getElementById('session-search-btn');
        this.conversationSearchBtn = document.getElementById('conversation-search-btn');
        this.promptSearchBtn = document.getElementById('prompt-search-btn');

        this.sessionHideEmptyCheckbox = document.getElementById('session-hide-empty');
        this.conversationHasFeedbackCheckbox = document.getElementById('conversation-has-feedback');

        this.sessionPagination = document.getElementById('session-pagination');
        this.conversationPagination = document.getElementById('conversation-pagination');
        this.promptPagination = document.getElementById('prompt-pagination');

        this.detailContent = document.getElementById('history-detail-content');
        this.copyDetailBtn = document.getElementById('copy-detail-btn');
    }

    bindEvents() {
        this.summaryBtn.addEventListener('click', () => this.loadSummary(true));
        this.sessionSearchBtn.addEventListener('click', () => this.handleSearch('sessions'));
        this.conversationSearchBtn.addEventListener('click', () => this.handleSearch('conversations'));
        this.promptSearchBtn.addEventListener('click', () => this.handleSearch('prompts'));

        this.sessionSearchInput.addEventListener('keydown', (e) => this.handleEnterSearch(e, 'sessions'));
        this.conversationSearchInput.addEventListener('keydown', (e) => this.handleEnterSearch(e, 'conversations'));
        this.promptSearchInput.addEventListener('keydown', (e) => this.handleEnterSearch(e, 'prompts'));

        // 绑定隐藏空 Session 的复选框
        if (this.sessionHideEmptyCheckbox) {
            this.sessionHideEmptyCheckbox.addEventListener('change', () => {
                this.state.sessions.hideEmpty = this.sessionHideEmptyCheckbox.checked;
                this.applySessionFilter();
            });
        }

        // 绑定仅显示有反馈的复选框
        if (this.conversationHasFeedbackCheckbox) {
            this.conversationHasFeedbackCheckbox.addEventListener('change', () => {
                this.state.conversations.hasFeedback = this.conversationHasFeedbackCheckbox.checked;
                this.state.conversations.offset = 0;
                this.loadConversations();
            });
        }

        this.sessionPagination.addEventListener('click', (e) => this.handlePageChange(e, 'sessions'));
        this.conversationPagination.addEventListener('click', (e) => this.handlePageChange(e, 'conversations'));
        this.promptPagination.addEventListener('click', (e) => this.handlePageChange(e, 'prompts'));

        this.copyDetailBtn.addEventListener('click', () => this.copyDetail());
        
        // 绑定面板隐藏/显示按钮（在控制栏中）
        document.querySelectorAll('.panel-controls .toggle-panel-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                const panelIndex = parseInt(btn.dataset.panel);
                if (!isNaN(panelIndex)) {
                    this.togglePanel(panelIndex);
                }
            });
        });
    }

    initialize() {
        this.loadSummary();
        this.loadSessions();
        // 初始化切换按钮状态
        this.updateToggleButtons();
        // 初始化过滤选项状态
        if (this.sessionHideEmptyCheckbox) {
            this.sessionHideEmptyCheckbox.checked = this.state.sessions.hideEmpty;
        }
        if (this.conversationHasFeedbackCheckbox) {
            this.conversationHasFeedbackCheckbox.checked = this.state.conversations.hasFeedback;
        }
        // 延迟初始化可调整大小的面板，确保 DOM 完全加载
        setTimeout(() => {
            this.initResizablePanels();
        }, 100);
    }

    async fetchJSON(url) {
        const response = await fetch(url);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        return response.json();
    }

    buildQuery(params) {
        const query = new URLSearchParams();
        Object.entries(params).forEach(([key, value]) => {
            if (value !== undefined && value !== null && value !== '') {
                query.append(key, value);
            }
        });
        return query.toString() ? `?${query.toString()}` : '';
    }

    async loadSummary(showToast = false) {
        try {
            const result = await this.fetchJSON(API_ENDPOINTS.summary);
            if (!result.success) {
                throw new Error(result.error || '无法获取总览');
            }
            const { summary } = result;
            this.updateSummaryCard('sessions', summary.total_sessions, summary.latest_session_at);
            this.updateSummaryCard('conversations', summary.total_conversations, summary.latest_conversation_at);
            this.updateSummaryCard('prompts', summary.total_prompts, summary.latest_prompt_at);

            if (showToast) {
                this.showTemporaryStatus(this.summaryBtn, '已更新');
            }
        } catch (error) {
            console.error('加载总览失败', error);
            alert(`加载总览失败：${error.message}`);
        }
    }

    updateSummaryCard(key, total, updatedAt) {
        if (!this.summaryCards[key]) {
            return;
        }
        this.summaryCards[key].value.textContent = typeof total === 'number' ? total.toLocaleString() : '-';
        this.summaryCards[key].updated.textContent = updatedAt ? this.formatDate(updatedAt) : '-';
    }

    async loadSessions() {
        await this.loadTable('sessions', {
            keyword: this.state.sessions.keyword,
            limit: this.state.sessions.limit,
            offset: this.state.sessions.offset
        });
    }

    async loadConversations() {
        if (!this.selection.sessionId) {
            this.renderEmptyConversationTable();
            return;
        }

        const params = {
            session_id: this.selection.sessionId,
            keyword: this.state.conversations.keyword,
            limit: this.state.conversations.limit,
            offset: this.state.conversations.offset
        };
        
        // 如启用仅显示有反馈的过滤
        if (this.state.conversations.hasFeedback) {
            params.has_feedback = 'true';
        }

        await this.loadTable('conversations', params);
    }

    async loadPrompts() {
        if (!this.selection.conversationId) {
            this.renderEmptyPromptTable();
            return;
        }

        await this.loadTable('prompts', {
            session_id: this.selection.sessionId,
            conversation_log_id: this.selection.conversationId,
            keyword: this.state.prompts.keyword,
            limit: this.state.prompts.limit,
            offset: this.state.prompts.offset
        });
    }

    async loadTable(type, params) {
        const endpoint = API_ENDPOINTS[type === 'sessions'
            ? 'sessions'
            : type === 'conversations'
                ? 'conversations'
                : 'prompts'];

        try {
            const result = await this.fetchJSON(`${endpoint}${this.buildQuery(params)}`);
            if (!result.success) {
                throw new Error(result.error || '数据加载失败');
            }
            this.updateTable(type, result.data || []);
            this.updatePagination(type, result.pagination);
        } catch (error) {
            console.error(`加载${type}失败`, error);
            alert(`加载${type}失败：${error.message}`);
        }
    }

    updateTable(type, rows) {
        if (type === 'sessions') {
            this.renderSessionRows(rows);
            // 如果过滤选项已启用，应用过滤
            if (this.state.sessions.hideEmpty) {
                this.applySessionFilter();
            }
        } else if (type === 'conversations') {
            this.renderConversationRows(rows);
        } else {
            this.renderPromptRows(rows);
        }
    }

    renderSessionRows(rows) {
        this.sessionTableBody.innerHTML = '';
        if (!rows.length) {
            this.sessionTableBody.appendChild(this.buildEmptyRow(6, '暂无 Session 记录'));
            return;
        }

        // 存储原始数据用于过滤
        this.allSessionRows = rows;

        // 应用过滤
        this.applySessionFilter();
    }

    applySessionFilter() {
        if (!this.allSessionRows) {
            return;
        }

        this.sessionTableBody.innerHTML = '';

        // 过滤行
        let filteredRows = this.allSessionRows;
        if (this.state.sessions.hideEmpty) {
            filteredRows = this.allSessionRows.filter(row => {
                const messageCount = row.total_messages ?? 0;
                return messageCount > 0;
            });
        }

        if (!filteredRows.length) {
            const message = this.state.sessions.hideEmpty 
                ? '没有包含对话记录的 Session'
                : '暂无 Session 记录';
            this.sessionTableBody.appendChild(this.buildEmptyRow(6, message));
            return;
        }

        // 渲染过滤后的行
        filteredRows.forEach((row) => {
            const tr = document.createElement('tr');
            tr.dataset.sessionId = row.session_id;
            if (row.session_id === this.selection.sessionId) {
                tr.classList.add('selected');
            }
            tr.innerHTML = `
                <td>${this.escapeHTML(row.session_id)}</td>
                <td>${this.escapeHTML(row.llm_provider || '-')}</td>
                <td>${row.total_messages ?? 0}</td>
                <td>${row.training_mode ? '是' : '否'}</td>
                <td>${this.formatDate(row.created_at)}</td>
                <td>${this.formatDate(row.updated_at)}</td>
            `;
            tr.addEventListener('click', () => this.handleSessionSelect(row));
            this.sessionTableBody.appendChild(tr);
        });
    }

    renderConversationRows(rows) {
        this.conversationTableBody.innerHTML = '';

        if (!rows.length) {
            const message = this.state.conversations.hasFeedback 
                ? '暂无有反馈的对话记录'
                : (this.selection.sessionId ? '暂无对话记录' : '请先选择 Session');
            this.conversationTableBody.appendChild(
                this.buildEmptyRow(6, message)
            );
            return;
        }

        rows.forEach((row) => {
            const tr = document.createElement('tr');
            tr.dataset.conversationId = row.id;
            if (row.id === this.selection.conversationId) {
                tr.classList.add('selected');
            }
            
            // 如果有反馈，添加特殊样式
            if (row.has_feedback && row.feedbacks && row.feedbacks.length > 0) {
                tr.classList.add('has-feedback');
            }
            
            const currentNode = row.current_node_id ?? '-';
            const nextNode = row.next_node_id ?? '-';
            
            // 构建反馈显示
            let feedbackCell = '<span style="color: #999;">-</span>';
            if (row.has_feedback && row.feedbacks && row.feedbacks.length > 0) {
                const feedbackTypes = {
                    'node_audio': '节点音频',
                    'phone_redirecting': '电话转接',
                    'unrelated_prompt': '无关提示'
                };
                const feedbackCount = row.feedbacks.length;
                const feedbackTypesList = [...new Set(row.feedbacks.map(f => feedbackTypes[f.feedback_type] || f.feedback_type))];
                const feedbackTitle = row.feedbacks.map(f => {
                    const typeName = feedbackTypes[f.feedback_type] || f.feedback_type;
                    return `${typeName} (DTMF: ${f.dtmf_input})`;
                }).join('; ');
                feedbackCell = `<span style="color: #e74c3c; font-weight: bold;" title="${this.escapeHTML(feedbackTitle)}">
                    <i class="fas fa-exclamation-triangle"></i> ${feedbackCount}个反馈
                </span>`;
            }
            
            tr.innerHTML = `
                <td>${row.id}</td>
                <td title="${this.escapeHTML(row.user_input || '')}">
                    ${this.truncate(row.user_input, 40)}
                </td>
                <td>${this.escapeHTML(row.navigation_status || '-')}</td>
                <td>${currentNode} → ${nextNode}</td>
                <td>${feedbackCell}</td>
                <td>${this.formatDate(row.created_at)}</td>
            `;
            tr.addEventListener('click', () => this.handleConversationSelect(row));
            this.conversationTableBody.appendChild(tr);
        });
    }

    renderPromptRows(rows) {
        this.promptTableBody.innerHTML = '';
        if (!rows.length) {
            this.promptTableBody.appendChild(
                this.buildEmptyRow(8, this.selection.conversationId ? '暂无 LLM Prompt' : '请先选择对话记录')
            );
            return;
        }

        rows.forEach((row) => {
            const tr = document.createElement('tr');
            tr.dataset.promptId = row.id;
            const copyBtn = document.createElement('button');
            copyBtn.className = 'icon-btn copy-prompt-btn';
            copyBtn.innerHTML = '<i class="fas fa-copy"></i>';
            copyBtn.title = '复制 Prompt';
            copyBtn.onclick = (e) => {
                e.stopPropagation();
                this.copyPrompt(row);
            };
            const copyTd = document.createElement('td');
            copyTd.appendChild(copyBtn);
            
            tr.innerHTML = `
                <td>${row.id}</td>
                <td>${this.escapeHTML(row.prompt_type || '-')}</td>
                <td>${this.escapeHTML(row.llm_provider || '-')}</td>
                <td title="${this.escapeHTML(row.prompt || '')}">
                    ${this.truncate(row.prompt, 32)}
                </td>
                <td>${this.formatDate(row.prompt_sent_at) || '-'}</td>
                <td>${this.formatDate(row.response_received_at) || '-'}</td>
                <td>${this.formatDate(row.created_at)}</td>
            `;
            tr.appendChild(copyTd);
            tr.addEventListener('click', () => this.updateDetail(row, 'LLM Prompt'));
            this.promptTableBody.appendChild(tr);
        });
    }

    async copyPrompt(row) {
        if (!row || !row.prompt) {
            return;
        }
        try {
            await navigator.clipboard.writeText(row.prompt);
            // 找到对应的按钮并显示临时状态
            const rows = this.promptTableBody.querySelectorAll('tr');
            rows.forEach((tr) => {
                if (tr.dataset.promptId === String(row.id)) {
                    const btn = tr.querySelector('.copy-prompt-btn');
                    if (btn) {
                        this.showTemporaryStatus(btn, '已复制');
                    }
                }
            });
        } catch (error) {
            console.warn('复制 Prompt 失败', error);
            alert('复制失败，请手动选取内容。');
        }
    }

    renderEmptyConversationTable() {
        this.conversationTableBody.innerHTML = '';
        this.conversationTableBody.appendChild(this.buildEmptyRow(6, '请先选择 Session'));
        this.updatePagination('conversations', { limit: this.state.conversations.limit, offset: 0, total: 0 });
    }

    renderEmptyPromptTable() {
        this.promptTableBody.innerHTML = '';
        this.promptTableBody.appendChild(this.buildEmptyRow(5, '请先选择对话记录'));
        this.updatePagination('prompts', { limit: this.state.prompts.limit, offset: 0, total: 0 });
    }

    buildEmptyRow(colspan, message) {
        const tr = document.createElement('tr');
        const td = document.createElement('td');
        td.colSpan = colspan;
        td.classList.add('empty-state-cell');
        td.innerHTML = `
            <div class="empty-state small">
                <i class="fas fa-info-circle"></i>
                <p>${this.escapeHTML(message)}</p>
            </div>
        `;
        tr.appendChild(td);
        return tr;
    }

    updatePagination(type, pagination = { limit: DEFAULT_LIMIT, offset: 0, total: 0 }) {
        const wrapper = type === 'sessions'
            ? this.sessionPagination
            : type === 'conversations'
                ? this.conversationPagination
                : this.promptPagination;
        if (!wrapper) return;

        const prevBtn = wrapper.querySelector('button[data-action="prev"]');
        const nextBtn = wrapper.querySelector('button[data-action="next"]');
        const info = wrapper.querySelector('.page-info');

        const total = pagination.total || 0;
        const limit = pagination.limit || DEFAULT_LIMIT;
        const offset = pagination.offset || 0;

        const currentPage = Math.floor(offset / limit) + 1;
        const totalPages = total ? Math.ceil(total / limit) : 1;

        info.textContent = total ? `${currentPage} / ${totalPages}` : '-';
        prevBtn.disabled = offset === 0;
        nextBtn.disabled = offset + limit >= total;

        this.state[type].limit = limit;
        this.state[type].offset = offset;
    }

    handleSearch(type) {
        if (type === 'sessions') {
            this.state.sessions.keyword = this.sessionSearchInput.value.trim();
            this.state.sessions.offset = 0;
            this.loadSessions();
        } else if (type === 'conversations') {
            this.state.conversations.keyword = this.conversationSearchInput.value.trim();
            this.state.conversations.offset = 0;
            this.loadConversations();
        } else if (type === 'prompts') {
            this.state.prompts.keyword = this.promptSearchInput.value.trim();
            this.state.prompts.offset = 0;
            this.loadPrompts();
        }
    }

    handleEnterSearch(event, type) {
        if (event.key === 'Enter') {
            event.preventDefault();
            this.handleSearch(type);
        }
    }

    handlePageChange(event, type) {
        if (!(event.target instanceof HTMLElement)) {
            return;
        }
        const button = event.target.closest('button');
        if (!button || button.disabled) {
            return;
        }
        const action = button.dataset.action;
        if (!action) return;

        const state = this.state[type];
        if (action === 'prev') {
            state.offset = Math.max(0, state.offset - state.limit);
        } else if (action === 'next') {
            state.offset += state.limit;
        }

        if (type === 'sessions') {
            this.loadSessions();
        } else if (type === 'conversations') {
            this.loadConversations();
        } else {
            this.loadPrompts();
        }
    }

    handleSessionSelect(record) {
        if (record.session_id === this.selection.sessionId) {
            return;
        }
        this.selection.sessionId = record.session_id;
        this.selection.conversationId = null;
        this.state.conversations.offset = 0;
        this.state.prompts.offset = 0;

        this.highlightSelectedRow(this.sessionTableBody, record.session_id, 'sessionId');
        this.clearTableSelection(this.conversationTableBody);
        this.clearTableSelection(this.promptTableBody);
        this.updateDetail(record, 'Session 日志');

        this.loadConversations();
        this.renderEmptyPromptTable();
    }

    handleConversationSelect(record) {
        if (record.id === this.selection.conversationId) {
            return;
        }
        this.selection.conversationId = record.id;
        this.state.prompts.offset = 0;

        this.highlightSelectedRow(this.conversationTableBody, record.id, 'conversationId');
        this.updateDetail(record, 'Conversation 日志');
        this.loadPrompts();
    }

    highlightSelectedRow(tbody, id, key) {
        Array.from(tbody.querySelectorAll('tr')).forEach((tr) => {
            const match = key === 'sessionId'
                ? tr.dataset.sessionId === id
                : tr.dataset.conversationId === String(id);
            tr.classList.toggle('selected', match);
        });
    }

    clearTableSelection(tbody) {
        Array.from(tbody.querySelectorAll('tr')).forEach((tr) => tr.classList.remove('selected'));
    }

    initResizablePanels() {
        // 初始化可调整大小的面板系统
        const panelsContainer = document.querySelector('.history-layout');
        if (panelsContainer) {
            // 确保面板有 resizable-panel 类
            const panels = panelsContainer.querySelectorAll('.history-panel');
            panels.forEach(panel => {
                if (!panel.classList.contains('resizable-panel')) {
                    panel.classList.add('resizable-panel');
                }
            });
            
            // 创建可调整大小的容器
            if (!panelsContainer.classList.contains('resizable-horizontal')) {
                panelsContainer.classList.add('resizable-horizontal');
            }
            
            this.resizablePanels = new ResizablePanels('.history-layout', {
                minSize: 200,
                handleWidth: 4,
                storageKey: 'history-panels-sizes'
            });
        }
    }

    togglePanel(panelIndex) {
        const panels = document.querySelectorAll('.history-panel');
        if (panelIndex >= 0 && panelIndex < panels.length) {
            const panel = panels[panelIndex];
            const isHidden = panel.classList.contains('panel-hidden');
            
            if (isHidden) {
                // 显示面板
                panel.classList.remove('panel-hidden');
                // 重新初始化可调整大小系统
                if (this.resizablePanels) {
                    this.resizablePanels.init();
                }
            } else {
                // 隐藏面板
                panel.classList.add('panel-hidden');
            }
            
            // 更新所有切换按钮的图标
            this.updateToggleButtons();
        }
    }

    updateToggleButtons() {
        const panels = document.querySelectorAll('.history-panel');
        panels.forEach((panel, index) => {
            const isHidden = panel.classList.contains('panel-hidden');
            const btn = document.querySelector(`.toggle-panel-btn[data-panel="${index}"]`);
            if (btn) {
                const icon = btn.querySelector('i');
                if (icon) {
                    icon.className = isHidden ? 'fas fa-eye-slash' : 'fas fa-eye';
                }
                // 更新按钮状态
                btn.classList.toggle('panel-hidden-btn', isHidden);
            }
        });
    }

    updateDetail(record, label) {
        // 使用 TextParser 格式化内容
        const formattedContent = TextParser.formatDetailForDisplay(record, label);
        
        // 直接设置文本内容，让浏览器正确显示换行等字符
        this.detailContent.textContent = formattedContent;
        this.copyDetailBtn.disabled = false;
        
        // 如果是 LLM Prompt，显示更明确的复制提示
        if (label === 'LLM Prompt') {
            this.copyDetailBtn.textContent = `复制 Prompt`;
            this.copyDetailBtn.dataset.copyType = 'prompt';
            this.copyDetailBtn.dataset.originalRecord = JSON.stringify(record);
        } else {
            this.copyDetailBtn.textContent = `复制${label}`;
            this.copyDetailBtn.dataset.copyType = 'full';
            delete this.copyDetailBtn.dataset.originalRecord;
        }
    }

    async copyDetail() {
        if (!this.detailContent.textContent || this.copyDetailBtn.disabled) {
            return;
        }
        try {
            let textToCopy = this.detailContent.textContent;
            
            // 如果是 LLM Prompt 且用户想要复制 prompt 字段
            if (this.copyDetailBtn.dataset.copyType === 'prompt' && this.copyDetailBtn.dataset.originalRecord) {
                const originalRecord = JSON.parse(this.copyDetailBtn.dataset.originalRecord);
                if (originalRecord.prompt) {
                    // 复制原始 prompt（未解析转义字符的原始内容）
                    textToCopy = originalRecord.prompt;
                }
            }
            
            await navigator.clipboard.writeText(textToCopy);
            this.showTemporaryStatus(this.copyDetailBtn, '已复制');
        } catch (error) {
            console.warn('复制失败', error);
            alert('复制失败，请手动选取内容。');
        }
    }

    showTemporaryStatus(element, text) {
        const original = element.textContent;
        element.textContent = text;
        element.disabled = true;
        setTimeout(() => {
            element.textContent = original;
            element.disabled = false;
        }, 1200);
    }

    truncate(value, length = 40) {
        if (!value) return '-';
        return value.length > length ? `${value.slice(0, length)}…` : value;
    }

    escapeHTML(value) {
        if (value === null || value === undefined) return '';
        return value
            .toString()
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    formatDate(value) {
        if (!value) return '-';
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) {
            return value;
        }
        return date.toLocaleString('zh-CN', {
            hour12: false
        });
    }
}

document.addEventListener('DOMContentLoaded', () => new HistoryDashboard());

