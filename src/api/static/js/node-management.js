/**
 * 节点管理模块
 * 处理节点的增删改查操作
 */

import { formatNodeType, truncateText, createLoadingRow, showError } from './utils.js';
import { openModal, closeModal, showConfirmModal } from './modal.js';

// DOM 元素
const nodesTable = document.getElementById('nodes-table');
const nodeSearchInput = document.getElementById('node-search');
const nodeModal = document.getElementById('node-modal');
const nodeForm = document.getElementById('node-form');
const modalTitle = document.getElementById('modal-title');
const saveNodeBtn = document.getElementById('save-node');

// 全局状态
let allNodes = [];
let currentSelectedNodeId = null;
let onNodeSelectCallback = null;

// 设置节点选择回调
export function setNodeSelectCallback(callback) {
    onNodeSelectCallback = callback;
}

// 获取所有节点数据
export function getAllNodes() {
    return allNodes;
}

// 获取当前选中的节点ID
export function getCurrentSelectedNodeId() {
    return currentSelectedNodeId;
}

// 设置当前选中的节点ID
export function setCurrentSelectedNodeId(nodeId) {
    currentSelectedNodeId = nodeId;
}

// 加载节点列表
export async function loadNodes() {
    try {
        const nodesTableBody = nodesTable.querySelector('tbody');
        nodesTableBody.innerHTML = createLoadingRow();
        
        const response = await fetch('/api/admin/nodes');
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '获取节点失败');
        }
        
        renderNodesTable(data.nodes);
    } catch (error) {
        console.error('加载节点错误:', error);
        const nodesTableBody = nodesTable.querySelector('tbody');
        nodesTableBody.innerHTML = showError(error.message);
    }
}

// 渲染节点表格
function renderNodesTable(nodes) {
    const nodesTableBody = nodesTable.querySelector('tbody');
    
    // 保存节点数据到全局变量
    allNodes = nodes || [];
    
    if (!nodes || nodes.length === 0) {
        nodesTableBody.innerHTML = `
            <tr class="empty-row">
                <td colspan="6">
                    <div class="empty-message">
                        <i class="fas fa-info-circle"></i> 没有节点数据
                    </div>
                </td>
            </tr>
        `;
        return;
    }
    
    // 按ID排序
    nodes.sort((a, b) => a.node_id - b.node_id);
    
    // 生成表格行
    nodesTableBody.innerHTML = nodes.map(node => `
        <tr data-id="${node.node_id}" class="${currentSelectedNodeId === node.node_id ? 'selected' : ''}">
            <td>${node.node_id}</td>
            <td>${node.name}</td>
            <td title="${node.description}">${truncateText(node.description, 50)}</td>
            <td>${formatNodeType(node.node_type)}</td>
            <td>${node.phone || '-'}</td>
            <td class="actions">
                <button class="edit-btn" data-id="${node.node_id}" title="编辑">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="delete-btn" data-id="${node.node_id}" title="删除">
                    <i class="fas fa-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
    
    // 添加事件监听器
    addTableActionListeners();
    
    // 添加行点击事件（选中节点并显示规则）
    nodesTableBody.querySelectorAll('tr[data-id]').forEach(row => {
        row.addEventListener('click', (e) => {
            // 如果点击的是操作按钮，不触发选中
            if (e.target.closest('.actions')) {
                return;
            }
            const nodeId = parseInt(row.dataset.id);
            selectNode(nodeId);
        });
    });
}

// 选择节点
function selectNode(nodeId) {
    currentSelectedNodeId = nodeId;
    
    // 更新表格选中状态
    nodesTable.querySelectorAll('tbody tr').forEach(row => {
        if (parseInt(row.dataset.id) === nodeId) {
            row.classList.add('selected');
        } else {
            row.classList.remove('selected');
        }
    });
    
    // 触发回调
    if (onNodeSelectCallback) {
        onNodeSelectCallback(nodeId);
    }
}

// 添加表格操作监听器
function addTableActionListeners() {
    // 编辑按钮
    document.querySelectorAll('.edit-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const nodeId = btn.dataset.id;
            openEditNodeModal(nodeId);
        });
    });
    
    // 删除按钮
    document.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const nodeId = btn.dataset.id;
            confirmDeleteNode(nodeId);
        });
    });
}

// 搜索节点
export function searchNodes() {
    const searchValue = nodeSearchInput.value.toLowerCase().trim();
    const rows = nodesTable.querySelectorAll('tbody tr:not(.loading-row):not(.error-row):not(.empty-row)');
    
    if (!searchValue) {
        rows.forEach(row => row.style.display = '');
        return;
    }
    
    rows.forEach(row => {
        const name = row.cells[1].textContent.toLowerCase();
        const description = row.cells[2].textContent.toLowerCase();
        const type = row.cells[3].textContent.toLowerCase();
        const phone = row.cells[4].textContent.toLowerCase();
        
        if (name.includes(searchValue) || description.includes(searchValue) || 
            type.includes(searchValue) || phone.includes(searchValue)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

// 打开添加节点模态框
export function openAddNodeModal() {
    // 重置表单
    nodeForm.reset();
    document.getElementById('node-id').value = '';
    
    // 隐藏音频生成区域（添加模式下不显示）
    const audioGroup = document.getElementById('audio-generation-group');
    if (audioGroup) {
        audioGroup.style.display = 'none';
    }
    
    // 设置标题
    modalTitle.textContent = '添加新节点';
    
    // 打开模态框
    openModal(nodeModal);
}

// 打开编辑节点模态框
export async function openEditNodeModal(nodeId) {
    try {
        // 显示加载状态
        modalTitle.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 加载中...';
        
        // 打开模态框
        openModal(nodeModal);
        
        // 获取节点数据
        const response = await fetch(`/api/admin/nodes/${nodeId}`);
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '获取节点失败');
        }
        
        const node = data.node;
        
        // 填充表单
        document.getElementById('node-id').value = node.node_id;
        document.getElementById('node-name').value = node.name;
        document.getElementById('node-description').value = node.description;
        document.getElementById('node-type').value = node.node_type || 'ordinary';
        document.getElementById('node-phone').value = node.phone || '';
        document.getElementById('node-keywords').value = (node.keywords || []).join(', ');
        document.getElementById('node-standard-response').value = node.standard_response;
        document.getElementById('node-additional-response').value = node.additional_response || '';
        document.getElementById('node-confirmation-response').value = node.confirmation_response || '';
        
        // 显示音频生成区域（仅在编辑模式下）
        const audioGroup = document.getElementById('audio-generation-group');
        if (audioGroup) {
            audioGroup.style.display = 'block';
        }
        
        // 设置标题
        modalTitle.textContent = `编辑节点 #${node.node_id}`;
    } catch (error) {
        console.error('加载节点错误:', error);
        modalTitle.textContent = '错误';
        document.getElementById('node-form').innerHTML = `
            <div class="error-message">
                <i class="fas fa-exclamation-triangle"></i> ${error.message}
            </div>
        `;
        saveNodeBtn.disabled = true;
    }
}

// 保存节点
export async function saveNode() {
    try {
        // 禁用保存按钮
        saveNodeBtn.disabled = true;
        saveNodeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 保存中...';
        
        // 获取表单数据
        const nodeId = document.getElementById('node-id').value;
        const name = document.getElementById('node-name').value;
        const description = document.getElementById('node-description').value;
        const nodeType = document.getElementById('node-type').value;
        const phone = document.getElementById('node-phone').value;
        const keywords = document.getElementById('node-keywords').value.split(',')
            .map(keyword => keyword.trim())
            .filter(keyword => keyword);
        const standardResponse = document.getElementById('node-standard-response').value;
        const additionalResponse = document.getElementById('node-additional-response').value;
        const confirmationResponse = document.getElementById('node-confirmation-response').value;
        
        // 构建请求数据
        const nodeData = {
            name,
            description,
            standard_response: standardResponse,
            additional_response: additionalResponse || null,
            confirmation_response: confirmationResponse || null,
            phone: phone || null,
            keywords,
            node_type: nodeType
        };
        
        // 构建请求URL和方法
        const url = nodeId ? `/api/admin/nodes/${nodeId}` : '/api/admin/nodes';
        const method = nodeId ? 'PUT' : 'POST';
        
        // 发送API请求
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(nodeData)
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '保存节点失败');
        }
        
        // 关闭模态框
        closeModal(nodeModal);
        
        // 重新加载节点列表
        await loadNodes();
        
        // 如果更新的是当前选中的节点，触发重新加载规则
        if (nodeId && parseInt(nodeId) === currentSelectedNodeId && onNodeSelectCallback) {
            onNodeSelectCallback(currentSelectedNodeId);
        }
    } catch (error) {
        console.error('保存节点错误:', error);
        alert(`保存失败: ${error.message}`);
    } finally {
        // 恢复保存按钮
        saveNodeBtn.disabled = false;
        saveNodeBtn.innerHTML = '保存';
    }
}

// 确认删除节点
function confirmDeleteNode(nodeId) {
    showConfirmModal(`确定要删除 ID 为 ${nodeId} 的节点吗？`, () => {
        deleteNode(nodeId);
    });
}

// 删除节点
export async function deleteNode(nodeId) {
    try {
        const response = await fetch(`/api/admin/nodes/${nodeId}`, {
            method: 'DELETE'
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        // 如果删除的是当前选中的节点，触发清空规则显示
        const nodeIdNum = parseInt(nodeId);
        if (nodeIdNum === currentSelectedNodeId && onNodeSelectCallback) {
            currentSelectedNodeId = null;
            onNodeSelectCallback(null);
        }
        
        // 刷新节点列表
        await loadNodes();
    } catch (error) {
        console.error('删除节点错误:', error);
        alert(`删除失败: ${error.message}`);
    }
}


// 设置节点模态框事件
export function setupNodeModalEvents() {
    // 关闭模态框按钮
    document.getElementById('close-modal')?.addEventListener('click', () => closeModal(nodeModal));
    document.getElementById('cancel-node')?.addEventListener('click', () => closeModal(nodeModal));
    
    // 保存节点按钮
    saveNodeBtn?.addEventListener('click', saveNode);
    
    // 打开节点文本音频管理按钮
    const openAudioBtn = document.getElementById('open-audio-management-btn');
    if (openAudioBtn) {
        openAudioBtn.addEventListener('click', () => {
            const nodeId = document.getElementById('node-id')?.value;
            const standardResponse = document.getElementById('node-standard-response')?.value;
            if (nodeId) {
                // 导入音频管理模块并打开
                import('./audio-management.js').then(module => {
                    module.openAudioManagement(parseInt(nodeId), standardResponse);
                });
            }
        });
    }
    
    // 打开节点名称音频管理按钮
    const openNodeNameAudioBtn = document.getElementById('open-node-name-audio-management-btn');
    if (openNodeNameAudioBtn) {
        openNodeNameAudioBtn.addEventListener('click', () => {
            const nodeId = document.getElementById('node-id')?.value;
            const nodeName = document.getElementById('node-name')?.value;
            if (nodeId) {
                // 导入节点名称音频管理模块并打开
                import('./node-name-audio-management.js').then(module => {
                    module.openNodeNameAudioManagementForNode(parseInt(nodeId), nodeName);
                });
            }
        });
    }
}
