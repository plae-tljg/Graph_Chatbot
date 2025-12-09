/**
 * 模态框管理模块
 */

// 打开模态框
export function openModal(modal) {
    modal.classList.add('show');
}

// 关闭模态框
export function closeModal(modal) {
    modal.classList.remove('show');
}

// 确认模态框管理
let confirmCallback = null;

// 显示确认模态框
export function showConfirmModal(message, callback) {
    const confirmModal = document.getElementById('confirm-modal');
    const confirmMessage = document.getElementById('confirm-message');
    
    if (!confirmModal || !confirmMessage) {
        console.error('确认模态框元素未找到');
        return;
    }
    
    // 如果 message 是英文，进行部分常用词汇的简体中文翻译
    let zhMessage = message;
    const zhMap = {
        "Are you sure you want to delete this?": "你确定要删除吗？",
        "Are you sure?": "你确定吗？",
        "Confirm delete": "确认删除",
        "This action cannot be undone.": "此操作无法撤销。",
        "Yes": "是",
        "No": "否",
        "Cancel": "取消",
        "OK": "确定"
        // 可以根据项目需求继续补充翻译
    };
    if (typeof message === 'string' && zhMap[message]) {
        zhMessage = zhMap[message];
    }
    
    confirmMessage.textContent = zhMessage;
    confirmCallback = callback;
    openModal(confirmModal);
}

// 设置确认模态框事件（中文注释）
export function setupConfirmModalEvents() {
    const confirmModal = document.getElementById('confirm-modal');
    const confirmActionBtn = document.getElementById('confirm-action');
    
    if (!confirmModal || !confirmActionBtn) {
        return;
    }
    
    // 关闭确认模态框
    document.getElementById('close-confirm-modal')?.addEventListener('click', () => closeModal(confirmModal));
    document.getElementById('cancel-confirm')?.addEventListener('click', () => closeModal(confirmModal));
    
    // 确认操作
    confirmActionBtn.addEventListener('click', () => {
        if (typeof confirmCallback === 'function') {
            confirmCallback();
        }
        closeModal(confirmModal);
    });
}
