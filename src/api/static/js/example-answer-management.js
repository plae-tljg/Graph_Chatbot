/**
 * 示例答案管理模块
 * 处理节点示例答案的增删改查操作
 */

import { escapeHtml } from './utils.js';
import { openModal, closeModal, showConfirmModal } from './modal.js';

// DOM 元素
const addExampleAnswerBtn = document.getElementById('add-example-answer-btn');
const exampleAnswersList = document.getElementById('example-answers-list');
const exampleAnswerModal = document.getElementById('example-answer-modal');
const exampleAnswerModalTitle = document.getElementById('example-answer-modal-title');
const exampleAnswerIdInput = document.getElementById('example-answer-id');
const exampleAnswerNodeIdInput = document.getElementById('example-answer-node-id');
const exampleAnswerInputTextInput = document.getElementById('example-answer-input-text');
const exampleAnswerOutputTextInput = document.getElementById('example-answer-output-text');
const saveExampleAnswerBtn = document.getElementById('save-example-answer');
const cancelExampleAnswerBtn = document.getElementById('cancel-example-answer');
const closeExampleAnswerModalBtn = document.getElementById('close-example-answer-modal');

// 全局状态
let currentSelectedNodeIdForExampleAnswer = null;

// 设置当前选中的节点ID
export function setCurrentSelectedNodeIdForExampleAnswer(nodeId) {
    currentSelectedNodeIdForExampleAnswer = nodeId;
}

// 选择节点并显示其示例答案
export function selectNodeForExampleAnswer(nodeId) {
    currentSelectedNodeIdForExampleAnswer = nodeId;

    // 启用添加示例答案按钮
    if (addExampleAnswerBtn) {
        addExampleAnswerBtn.disabled = false;
    }

    // 加载示例答案
    loadNodeExampleAnswers(nodeId);
}

// 清空示例答案显示
export function clearExampleAnswersDisplay() {
    currentSelectedNodeIdForExampleAnswer = null;
    if (addExampleAnswerBtn) {
        addExampleAnswerBtn.disabled = true;
    }
    if (exampleAnswersList) {
        exampleAnswersList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-info-circle"></i>
                <p>请从左侧选择一个节点以查看和编辑其示例答案</p>
            </div>
        `;
    }
}

// 加载节点的示例答案
async function loadNodeExampleAnswers(nodeId) {
    if (!exampleAnswersList) return;

    try {
        exampleAnswersList.innerHTML = '<div class="loading-spinner"><i class="fas fa-spinner fa-spin"></i> 加载中...</div>';

        const response = await fetch(`/api/admin/example-answers/${nodeId}`);
        const data = await response.json();

        if (data.success) {
            renderExampleAnswers(data.example_answers);
        } else {
            exampleAnswersList.innerHTML = `
                <div class="empty-state error">
                    <i class="fas fa-exclamation-circle"></i>
                    <p>加载失败: ${escapeHtml(data.error || '未知错误')}</p>
                </div>
            `;
        }
    } catch (error) {
        exampleAnswersList.innerHTML = `
            <div class="empty-state error">
                <i class="fas fa-exclamation-circle"></i>
                <p>加载失败: ${escapeHtml(error.message)}</p>
            </div>
        `;
    }
}

// 渲染示例答案列表
function renderExampleAnswers(exampleAnswers) {
    if (!exampleAnswersList) return;

    if (exampleAnswers.length === 0) {
        exampleAnswersList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-info-circle"></i>
                <p>该节点尚无示例答案</p>
            </div>
        `;
        return;
    }

    const html = exampleAnswers.map(ea => {
        const inputText = escapeHtml(ea.input_text || '');
        const outputText = escapeHtml(ea.output_text || '');
        const displayText = inputText ? `${inputText} → ${outputText}` : outputText;
        return `
        <div class="rule-item" data-example-id="${ea.example_id}">
            <div class="rule-content">
                <p><strong>输入：</strong>${inputText || '<em>（空）</em>'}</p>
                <p><strong>输出：</strong>${outputText}</p>
            </div>
            <div class="rule-actions">
                <button class="icon-btn edit-btn" onclick="editExampleAnswer(${ea.example_id}, '${inputText.replace(/'/g, "\\'")}', '${outputText.replace(/'/g, "\\'")}', ${ea.node_id})" title="编辑">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="icon-btn delete-btn" onclick="deleteExampleAnswer(${ea.example_id})" title="删除">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `;
    }).join('');

    exampleAnswersList.innerHTML = html;
}

// 编辑示例答案
window.editExampleAnswer = function(exampleId, inputText, outputText, nodeId) {
    if (!exampleAnswerModal) return;

    exampleAnswerIdInput.value = exampleId;
    exampleAnswerNodeIdInput.value = nodeId;
    exampleAnswerInputTextInput.value = inputText || '';
    exampleAnswerOutputTextInput.value = outputText || '';
    exampleAnswerModalTitle.textContent = '编辑示例答案';

    openModal(exampleAnswerModal);
};

// 删除示例答案
window.deleteExampleAnswer = function(exampleId) {
    showConfirmModal('确定要删除此示例答案吗？', async () => {
        try {
            const response = await fetch(`/api/admin/example-answers/${exampleId}`, {
                method: 'DELETE'
            });
            const data = await response.json();

            if (data.success) {
                if (currentSelectedNodeIdForExampleAnswer) {
                    loadNodeExampleAnswers(currentSelectedNodeIdForExampleAnswer);
                }
            } else {
                alert(`删除失败: ${data.error || '未知错误'}`);
            }
        } catch (error) {
            alert(`删除失败: ${error.message}`);
        }
    });
};

// 添加新示例答案
if (addExampleAnswerBtn) {
    addExampleAnswerBtn.addEventListener('click', () => {
        if (!currentSelectedNodeIdForExampleAnswer) return;

        exampleAnswerIdInput.value = '';
        exampleAnswerNodeIdInput.value = currentSelectedNodeIdForExampleAnswer;
        exampleAnswerInputTextInput.value = '';
        exampleAnswerOutputTextInput.value = '';
        exampleAnswerModalTitle.textContent = '新增示例答案';

        openModal(exampleAnswerModal);
    });
}

// 保存示例答案
if (saveExampleAnswerBtn) {
    saveExampleAnswerBtn.addEventListener('click', async () => {
        const exampleId = exampleAnswerIdInput.value;
        const nodeId = exampleAnswerNodeIdInput.value;
        const inputText = exampleAnswerInputTextInput.value.trim();
        const outputText = exampleAnswerOutputTextInput.value.trim();

        if (!outputText) {
            alert('请输入输出文本');
            return;
        }

        try {
            const url = exampleId
                ? `/api/admin/example-answers/${exampleId}`
                : '/api/admin/example-answers';
            const method = exampleId ? 'PUT' : 'POST';

            const requestBody = {
                input_text: inputText,
                output_text: outputText
            };

            if (!exampleId) {
                requestBody.node_id = parseInt(nodeId);
            }

            const response = await fetch(url, {
                method: method,
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestBody)
            });

            const data = await response.json();

            if (data.success) {
                closeModal(exampleAnswerModal);
                if (currentSelectedNodeIdForExampleAnswer) {
                    loadNodeExampleAnswers(currentSelectedNodeIdForExampleAnswer);
                }
            } else {
                alert(`保存失败: ${data.error || '未知错误'}`);
            }
        } catch (error) {
            alert(`保存失败: ${error.message}`);
        }
    });
}

// 取消按钮
if (cancelExampleAnswerBtn) {
    cancelExampleAnswerBtn.addEventListener('click', () => {
        closeModal(exampleAnswerModal);
    });
}

// 关闭按钮
if (closeExampleAnswerModalBtn) {
    closeExampleAnswerModalBtn.addEventListener('click', () => {
        closeModal(exampleAnswerModal);
    });
}

