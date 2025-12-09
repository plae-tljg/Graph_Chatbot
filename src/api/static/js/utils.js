/**
 * 工具函数模块
 */

// 格式化节点类型
export function formatNodeType(type) {
    const typeMap = {
        'ordinary': '普通节点',
        'contact_request': '联系请求节点'
    };
    
    return typeMap[type] || type;
}

// 截断文本
export function truncateText(text, maxLength) {
    if (!text) return '-';
    
    if (text.length <= maxLength) {
        return text;
    }
    
    return text.substring(0, maxLength) + '...';
}

// HTML转义函数
export function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 创建加载行
export function createLoadingRow(colspan = 6) {
    return `
        <tr class="loading-row">
            <td colspan="${colspan}">
                <div class="loading-spinner">
                    <i class="fas fa-spinner fa-spin"></i> 加载中...
                </div>
            </td>
        </tr>
    `;
}

// 显示错误信息
export function showError(message) {
    return `
        <tr class="error-row">
            <td colspan="6">
                <div class="error-message">
                    <i class="fas fa-exclamation-triangle"></i> ${message}
                </div>
            </td>
        </tr>
    `;
}

