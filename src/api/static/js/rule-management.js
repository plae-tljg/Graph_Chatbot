/**
 * 规则管理模块
 * 处理节点规则的增删改查操作
 */

import { escapeHtml } from './utils.js';
import { openModal, closeModal, showConfirmModal } from './modal.js';

// DOM 元素
const addRuleBtn = document.getElementById('add-rule-btn');
const rulesList = document.getElementById('rules-list');
const selectedNodeTitle = document.getElementById('selected-node-title');
const ruleModal = document.getElementById('rule-modal');
const ruleModalTitle = document.getElementById('rule-modal-title');
const ruleIdInput = document.getElementById('rule-id');
const ruleNodeIdInput = document.getElementById('rule-node-id');
const ruleParentNodeIdInput = document.getElementById('rule-parent-node-id');
const ruleTypeSelect = document.getElementById('rule-type-select');
const ruleParentSelectGroup = document.getElementById('rule-parent-select-group');
const ruleParentNodeSelect = document.getElementById('rule-parent-node-select');
const ruleTypeHint = document.getElementById('rule-type-hint');
const ruleContentInput = document.getElementById('rule-content');
const saveRuleBtn = document.getElementById('save-rule');

// 全局状态
let currentSelectedNodeId = null;
let currentParentNodeId = null;  // 当前父节点上下文（用于获取特定规则）

// 设置当前选中的节点ID
export function setCurrentSelectedNodeId(nodeId) {
    currentSelectedNodeId = nodeId;
}

// 设置当前父节点上下文
export function setCurrentParentNodeId(parentNodeId) {
    currentParentNodeId = parentNodeId;
}

// 选择节点并显示其规则
export function selectNode(nodeId, nodeName, parentNodeId = null) {
    currentSelectedNodeId = nodeId;
    currentParentNodeId = parentNodeId || nodeId;  // 如果没有指定父节点，使用当前节点作为父节点（通用规则）
    
    // 更新标题和启用添加规则按钮
    if (selectedNodeTitle) {
        selectedNodeTitle.textContent = `节点规则: ${nodeName} (ID: ${nodeId})`;
    }
    if (addRuleBtn) {
        addRuleBtn.disabled = false;
    }
    
    // 加载所有规则（包括通用和特定规则）
    loadAllNodeRules(nodeId);
}

// 清空规则显示
export function clearRulesDisplay() {
    currentSelectedNodeId = null;
    if (selectedNodeTitle) {
        selectedNodeTitle.textContent = '请选择节点查看规则';
    }
    if (addRuleBtn) {
        addRuleBtn.disabled = true;
    }
    if (rulesList) {
        rulesList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-info-circle"></i>
                <p>请从左侧选择一个节点以查看和编辑其规则</p>
            </div>
        `;
    }
}

// 加载节点的所有规则（包括通用和特定规则）
async function loadAllNodeRules(nodeId) {
    try {
        if (!rulesList) return;
        
        rulesList.innerHTML = `
            <div class="loading-spinner">
                <i class="fas fa-spinner fa-spin"></i> 加载规则中...
            </div>
        `;
        
        // 获取所有规则（不传 parent_node_id 参数，API 会返回所有规则）
        const response = await fetch(`/api/admin/rules/${nodeId}`);
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '获取规则失败');
        }
        
        // 确保 rules 是数组
        const rules = Array.isArray(data.rules) ? data.rules : [];
        displayRules(rules);
    } catch (error) {
        console.error('加载规则错误:', error);
        if (rulesList) {
            rulesList.innerHTML = `
                <div class="error-message">
                    <i class="fas fa-exclamation-triangle"></i> ${error.message}
                </div>
            `;
        }
    }
}

// 加载节点规则（保留此函数以兼容其他调用）
export async function loadNodeRules(nodeId, parentNodeId = null) {
    await loadAllNodeRules(nodeId);
}

// 显示规则列表
function displayRules(rules) {
    if (!rulesList) return;
    
    if (!rules || rules.length === 0) {
        rulesList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-info-circle"></i>
                <p>该节点暂无规则</p>
            </div>
        `;
        return;
    }
    
    // 清空现有内容
    rulesList.innerHTML = '';
    
    // 为每个规则创建元素并添加事件监听器
    rules.forEach((rule) => {
        const ruleItem = document.createElement('div');
        ruleItem.className = 'rule-item';
        ruleItem.dataset.ruleId = rule.rule_id;
        
        // 确保 parent_node_id 存在（可能是 null 或 undefined）
        const parentNodeId = rule.parent_node_id !== undefined && rule.parent_node_id !== null ? rule.parent_node_id : null;
        
        const ruleTypeBadge = parentNodeId 
            ? `<span class="badge badge-specific">特定规则 (父节点: ${parentNodeId})</span>`
            : `<span class="badge badge-general">通用规则</span>`;
        
        ruleItem.innerHTML = `
            <div class="rule-header">
                ${ruleTypeBadge}
            </div>
            <div class="rule-content">${escapeHtml(rule.rule || '')}</div>
            <div class="rule-actions">
                <button class="rule-edit-btn" data-rule-id="${rule.rule_id}" title="编辑">
                    <i class="fas fa-edit"></i> 编辑
                </button>
                <button class="rule-delete-btn" data-rule-id="${rule.rule_id}" title="删除">
                    <i class="fas fa-trash"></i> 删除
                </button>
            </div>
        `;
        
        // 添加编辑按钮事件
        const editBtn = ruleItem.querySelector('.rule-edit-btn');
        editBtn.addEventListener('click', () => {
            openEditRuleModal(rule.rule_id, rule.rule, parentNodeId);
        });
        
        // 添加删除按钮事件
        const deleteBtn = ruleItem.querySelector('.rule-delete-btn');
        deleteBtn.addEventListener('click', () => {
            confirmDeleteRule(rule.rule_id);
        });
        
        rulesList.appendChild(ruleItem);
    });
}

// 更新规则类型选择
window.updateRuleTypeSelection = function() {
    if (!ruleTypeSelect || !ruleParentSelectGroup) return;
    
    const ruleType = ruleTypeSelect.value;
    if (ruleType === 'specific') {
        ruleParentSelectGroup.style.display = 'block';
        // 加载父节点列表
        loadParentNodesForRule();
    } else {
        ruleParentSelectGroup.style.display = 'none';
        if (ruleParentNodeSelect) {
            ruleParentNodeSelect.value = '';
        }
    }
    
    // 更新提示信息
    if (ruleTypeHint) {
        if (ruleType === 'general') {
            ruleTypeHint.textContent = '通用规则将应用于所有使用此节点作为子节点的父节点';
        } else {
            ruleTypeHint.textContent = '选择要为哪个父节点创建特定规则。如果该父节点已有特定规则，将优先使用特定规则而不是通用规则';
        }
    }
};

// 加载父节点列表用于规则选择
async function loadParentNodesForRule() {
    if (!currentSelectedNodeId || !ruleParentNodeSelect) return;
    
    try {
        ruleParentNodeSelect.innerHTML = '<option value="">加载中...</option>';
        ruleParentNodeSelect.disabled = true;
        
        const response = await fetch(`/api/admin/nodes/${currentSelectedNodeId}/parents`);
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '获取父节点失败');
        }
        
        // 填充父节点选项
        ruleParentNodeSelect.innerHTML = '<option value="">请选择父节点</option>';
        if (data.parents && data.parents.length > 0) {
            data.parents.forEach(parent => {
                const option = document.createElement('option');
                option.value = parent.node_id;
                option.textContent = `${parent.node_id}: ${parent.name}`;
                ruleParentNodeSelect.appendChild(option);
            });
        } else {
            ruleParentNodeSelect.innerHTML = '<option value="">此节点没有父节点</option>';
        }
        ruleParentNodeSelect.disabled = false;
    } catch (error) {
        console.error('加载父节点列表失败:', error);
        ruleParentNodeSelect.innerHTML = '<option value="">加载失败</option>';
        ruleParentNodeSelect.disabled = false;
    }
}

// 打开添加规则模态框
export function openAddRuleModal() {
    if (!currentSelectedNodeId) {
        alert('请先选择一个节点');
        return;
    }
    
    if (!ruleIdInput || !ruleNodeIdInput || !ruleContentInput || !ruleModalTitle) {
        return;
    }
    
    ruleIdInput.value = '';
    ruleNodeIdInput.value = currentSelectedNodeId;
    ruleParentNodeIdInput.value = '';
    ruleContentInput.value = '';
    ruleModalTitle.textContent = '新增规则';
    
    // 重置规则类型选择
    if (ruleTypeSelect) {
        ruleTypeSelect.value = 'general';
        ruleTypeSelect.disabled = false;  // 允许选择规则类型
    }
    if (ruleParentSelectGroup) {
        ruleParentSelectGroup.style.display = 'none';
    }
    if (ruleParentNodeSelect) {
        ruleParentNodeSelect.innerHTML = '<option value="">请选择父节点</option>';
        ruleParentNodeSelect.disabled = false;  // 允许选择父节点
    }
    if (ruleTypeHint) {
        ruleTypeHint.textContent = '通用规则将应用于所有使用此节点作为子节点的父节点';
    }
    
    if (ruleModal) {
        openModal(ruleModal);
    }
}

// 打开编辑规则模态框
function openEditRuleModal(ruleId, ruleContent, parentNodeId = null) {
    if (!ruleIdInput || !ruleNodeIdInput || !ruleContentInput || !ruleModalTitle) {
        return;
    }
    
    ruleIdInput.value = ruleId;
    ruleNodeIdInput.value = currentSelectedNodeId;
    ruleParentNodeIdInput.value = parentNodeId || '';
    ruleContentInput.value = ruleContent;
    ruleModalTitle.textContent = '编辑规则';
    
    // 设置规则类型
    if (ruleTypeSelect) {
        if (parentNodeId) {
            ruleTypeSelect.value = 'specific';
            ruleParentSelectGroup.style.display = 'block';
            // 加载父节点并选中当前父节点
            loadParentNodesForRule().then(() => {
                if (ruleParentNodeSelect) {
                    ruleParentNodeSelect.value = parentNodeId;
                    ruleParentNodeSelect.disabled = false;  // 允许修改父节点
                }
            });
        } else {
            ruleTypeSelect.value = 'general';
            ruleParentSelectGroup.style.display = 'none';
        }
        ruleTypeSelect.disabled = false;  // 允许修改规则类型
    }
    
    if (ruleModal) {
        openModal(ruleModal);
    }
}

// 保存规则
export async function saveRule() {
    try {
        if (!ruleIdInput || !ruleNodeIdInput || !ruleContentInput || !saveRuleBtn) {
            return;
        }
        
        const ruleId = ruleIdInput.value;
        const nodeId = ruleNodeIdInput.value;
        const ruleContent = ruleContentInput.value.trim();
        
        if (!ruleContent) {
            alert('规则内容不能为空');
            return;
        }
        
        // 确定 parent_node_id
        let parentNodeId = null;
        if (ruleTypeSelect && ruleTypeSelect.value === 'specific') {
            if (!ruleParentNodeSelect || !ruleParentNodeSelect.value) {
                alert('请选择父节点');
                return;
            }
            parentNodeId = parseInt(ruleParentNodeSelect.value);
        }
        
        // 禁用保存按钮
        saveRuleBtn.disabled = true;
        saveRuleBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 保存中...';
        
        const url = ruleId ? `/api/admin/rules/${ruleId}` : '/api/admin/rules';
        const method = ruleId ? 'PUT' : 'POST';
        
        const requestBody = {
            node_id: parseInt(nodeId),
            rule: ruleContent
        };
        
        // 根据规则类型设置 parent_node_id
        // 如果是通用规则，parent_node_id 为 null
        // 如果是特定规则，parent_node_id 为用户选择的父节点ID
        if (ruleTypeSelect && ruleTypeSelect.value === 'specific' && parentNodeId !== null) {
            requestBody.parent_node_id = parentNodeId;
        } else {
            // 通用规则：parent_node_id 为 null
            requestBody.parent_node_id = null;
        }
        
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '保存规则失败');
        }
        
        // 关闭模态框
        if (ruleModal) {
            closeModal(ruleModal);
        }
        
        // 重置编辑时的禁用状态
        if (ruleTypeSelect) {
            ruleTypeSelect.disabled = false;
        }
        if (ruleParentNodeSelect) {
            ruleParentNodeSelect.disabled = false;
        }
        
        // 重新加载规则
        await loadNodeRules(currentSelectedNodeId, currentParentNodeId);
        
        // 显示成功消息（简单实现）
        console.log(ruleId ? '规则更新成功' : '规则添加成功');
    } catch (error) {
        console.error('保存规则错误:', error);
        alert(`保存失败: ${error.message}`);
    } finally {
        // 恢复保存按钮
        if (saveRuleBtn) {
            saveRuleBtn.disabled = false;
            saveRuleBtn.innerHTML = '保存';
        }
    }
}

// 确认删除规则
function confirmDeleteRule(ruleId) {
    showConfirmModal('确定要删除这条规则吗？', () => {
        deleteRule(ruleId);
    });
}

// 删除规则
async function deleteRule(ruleId) {
    try {
        const response = await fetch(`/api/admin/rules/${ruleId}`, {
            method: 'DELETE'
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '删除规则失败');
        }
        
        // 重新加载规则
        await loadNodeRules(currentSelectedNodeId);
        
        console.log('规则删除成功');
    } catch (error) {
        console.error('删除规则错误:', error);
        alert(`删除失败: ${error.message}`);
    }
}

// 设置规则模态框事件
export function setupRuleModalEvents() {
    const closeRuleModalBtn = document.getElementById('close-rule-modal');
    const cancelRuleBtn = document.getElementById('cancel-rule');
    
    if (closeRuleModalBtn && ruleModal) {
        closeRuleModalBtn.addEventListener('click', () => closeModal(ruleModal));
    }
    if (cancelRuleBtn && ruleModal) {
        cancelRuleBtn.addEventListener('click', () => closeModal(ruleModal));
    }
    if (saveRuleBtn) {
        saveRuleBtn.addEventListener('click', saveRule);
    }
}
