/**
 * 节点名称音频管理模块
 * 处理节点名称音频的生成、播放和管理功能
 */

import { openModal, closeModal } from './modal.js';

// DOM 元素
let nodeNameAudioModal = null;
let nodeNameAudioList = null;
let nodeNameAudioPlayer = null;
let batchGenerateBtn = null;
let batchGenerateStatus = null;
let nodeNameAudioVersionsList = null;
let currentNodeNameAudioId = null;  // 当前正在管理的节点ID（单节点模式）

// 初始化节点名称音频管理模块
export function initNodeNameAudioManagement() {
    nodeNameAudioModal = document.getElementById('node-name-audio-modal');
    nodeNameAudioList = document.getElementById('node-name-audio-list');
    nodeNameAudioPlayer = document.getElementById('node-name-audio-player');
    batchGenerateBtn = document.getElementById('batch-generate-node-name-audio-btn');
    batchGenerateStatus = document.getElementById('batch-generate-status');
    nodeNameAudioVersionsList = document.getElementById('node-name-audio-versions-list');
    
    if (batchGenerateBtn) {
        batchGenerateBtn.addEventListener('click', batchGenerateNodeNameAudio);
    }
    
    const closeBtn = document.getElementById('close-node-name-audio-modal');
    const closeManagementBtn = document.getElementById('close-node-name-audio-management');
    if (closeBtn) {
        closeBtn.addEventListener('click', closeNodeNameAudioManagement);
    }
    if (closeManagementBtn) {
        closeManagementBtn.addEventListener('click', closeNodeNameAudioManagement);
    }
}

// 打开节点名称音频管理面板（批量管理所有节点）
export function openNodeNameAudioManagement() {
    if (!nodeNameAudioModal) {
        console.error('节点名称音频管理模态框未找到');
        return;
    }
    
    // 更新模态框标题
    const modalTitle = nodeNameAudioModal.querySelector('.modal-header h3');
    if (modalTitle) {
        modalTitle.textContent = '管理节点名称音频';
    }
    
    // 显示批量操作区域和节点列表（批量模式）
    const batchGroup = nodeNameAudioModal.querySelector('.form-group');
    if (batchGroup && batchGroup.querySelector('#batch-generate-node-name-audio-btn')) {
        batchGroup.style.display = 'block';
    }
    
    // 显示节点列表表格（批量模式）
    const nodeListGroup = nodeNameAudioModal.querySelectorAll('.form-group')[1];
    if (nodeListGroup && nodeListGroup.querySelector('#node-name-audio-list')) {
        nodeListGroup.style.display = 'block';
    }
    
    // 清空版本列表（批量模式下不显示版本列表）
    if (nodeNameAudioVersionsList) {
        nodeNameAudioVersionsList.innerHTML = '';
    }
    
    // 清空状态
    if (batchGenerateStatus) {
        batchGenerateStatus.textContent = '';
        batchGenerateStatus.className = 'audio-status';
    }
    
    // 加载节点列表
    loadNodeNameAudioList();
    
    // 打开模态框
    openModal(nodeNameAudioModal);
}

// 为单个节点打开节点名称音频管理面板
export function openNodeNameAudioManagementForNode(nodeId, nodeName) {
    if (!nodeNameAudioModal) {
        console.error('节点名称音频管理模态框未找到');
        return;
    }
    
    currentNodeNameAudioId = nodeId;
    
    // 更新模态框标题
    const modalTitle = nodeNameAudioModal.querySelector('.modal-header h3');
    if (modalTitle) {
        modalTitle.textContent = `管理节点名称音频 - 节点 #${nodeId} (${nodeName || '未命名'})`;
    }
    
    // 隐藏批量操作区域和节点列表（单节点模式）
    const batchGroup = nodeNameAudioModal.querySelector('.form-group');
    if (batchGroup && batchGroup.querySelector('#batch-generate-node-name-audio-btn')) {
        batchGroup.style.display = 'none';
    }
    
    // 隐藏节点列表表格（单节点模式）
    const nodeListGroup = nodeNameAudioModal.querySelectorAll('.form-group')[1];
    if (nodeListGroup && nodeListGroup.querySelector('#node-name-audio-list')) {
        nodeListGroup.style.display = 'none';
    }
    
    // 显示TTS生成区域（单节点模式）
    const ttsSection = document.getElementById('node-name-audio-tts-section');
    const voiceSection = document.getElementById('node-name-audio-voice-section');
    const generateSection = document.getElementById('node-name-audio-generate-section');
    if (ttsSection) ttsSection.style.display = 'block';
    if (voiceSection) voiceSection.style.display = 'block';
    if (generateSection) generateSection.style.display = 'block';
    
    // 设置文字输入框（默认节点名称）
    const textInput = document.getElementById('node-name-audio-text-input');
    if (textInput) {
        textInput.value = nodeName || '';
    }
    
    // 加载音色选项
    loadNodeNameAudioVoiceOptions();
    
    // 清空状态
    if (batchGenerateStatus) {
        batchGenerateStatus.textContent = '';
        batchGenerateStatus.className = 'audio-status';
    }
    const generateStatus = document.getElementById('node-name-audio-generate-status');
    if (generateStatus) {
        generateStatus.textContent = '';
        generateStatus.className = 'audio-status';
    }
    
    // 加载单个节点的信息（只用于更新状态，不显示在列表中）
    loadSingleNodeNameAudio(nodeId, nodeName);
    
    // 加载版本列表
    loadNodeNameAudioVersions(nodeId);
    
    // 打开模态框
    openModal(nodeNameAudioModal);
}

// 关闭节点名称音频管理面板
export function closeNodeNameAudioManagement() {
    if (nodeNameAudioModal) {
        closeModal(nodeNameAudioModal);
    }
    if (nodeNameAudioPlayer) {
        nodeNameAudioPlayer.pause();
        nodeNameAudioPlayer.src = '';
    }
    // 重置批量生成按钮和批量操作区域显示状态
    if (batchGenerateBtn) {
        batchGenerateBtn.style.display = 'block';
    }
    const batchGroup = nodeNameAudioModal?.querySelector('.form-group');
    if (batchGroup && batchGroup.querySelector('#batch-generate-node-name-audio-btn')) {
        batchGroup.style.display = 'block';
    }
    // 显示节点列表表格
    const nodeListGroup = nodeNameAudioModal?.querySelectorAll('.form-group')[1];
    if (nodeListGroup && nodeListGroup.querySelector('#node-name-audio-list')) {
        nodeListGroup.style.display = 'block';
    }
    // 隐藏TTS生成区域
    const ttsSection = document.getElementById('node-name-audio-tts-section');
    const voiceSection = document.getElementById('node-name-audio-voice-section');
    const generateSection = document.getElementById('node-name-audio-generate-section');
    if (ttsSection) ttsSection.style.display = 'none';
    if (voiceSection) voiceSection.style.display = 'none';
    if (generateSection) generateSection.style.display = 'none';
    // 清空版本列表
    if (nodeNameAudioVersionsList) {
        nodeNameAudioVersionsList.innerHTML = '';
    }
    // 重置当前节点ID
    currentNodeNameAudioId = null;
}

// 加载单个节点的节点名称音频信息
async function loadSingleNodeNameAudio(nodeId, nodeName) {
    if (!nodeNameAudioList) return;
    
    try {
        // 显示加载状态
        nodeNameAudioList.innerHTML = '<tr><td colspan="4" style="text-align: center;"><i class="fas fa-spinner fa-spin"></i> 加载中...</td></tr>';
        
        // 创建单个节点的行
        const node = { node_id: nodeId, name: nodeName };
        const row = createNodeNameAudioRow(node);
        
        // 清空列表并添加单个节点
        nodeNameAudioList.innerHTML = '';
        nodeNameAudioList.appendChild(row);
        
        // 批量生成按钮已在 openNodeNameAudioManagementForNode 中隐藏
    } catch (error) {
        console.error('加载节点信息失败:', error);
        if (nodeNameAudioList) {
            nodeNameAudioList.innerHTML = `<tr><td colspan="4" style="text-align: center; color: red;">加载失败: ${error.message}</td></tr>`;
        }
    }
}

// 加载节点列表（批量管理模式）
async function loadNodeNameAudioList() {
    if (!nodeNameAudioList) return;
    
    try {
        // 显示加载状态
        nodeNameAudioList.innerHTML = '<tr><td colspan="4" style="text-align: center;"><i class="fas fa-spinner fa-spin"></i> 加载中...</td></tr>';
        
        // 获取所有节点
        const response = await fetch('/api/admin/nodes');
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '获取节点列表失败');
        }
        
        const nodes = data.nodes || [];
        
        // 清空列表
        nodeNameAudioList.innerHTML = '';
        
        // 为每个节点创建行
        for (const node of nodes) {
            const row = createNodeNameAudioRow(node);
            nodeNameAudioList.appendChild(row);
        }
        
        // 如果没有节点，显示空状态
        if (nodes.length === 0) {
            nodeNameAudioList.innerHTML = '<tr><td colspan="4" style="text-align: center;">没有节点</td></tr>';
        }
        
        // 显示批量生成按钮（批量管理模式）
        if (batchGenerateBtn) {
            batchGenerateBtn.style.display = 'block';
        }
    } catch (error) {
        console.error('加载节点列表失败:', error);
        if (nodeNameAudioList) {
            nodeNameAudioList.innerHTML = `<tr><td colspan="4" style="text-align: center; color: red;">加载失败: ${error.message}</td></tr>`;
        }
    }
}

// 创建节点名称音频行
function createNodeNameAudioRow(node) {
    const row = document.createElement('tr');
    row.dataset.nodeId = node.node_id;
    
    // 检查音频是否存在（异步检查）
    checkNodeNameAudioExists(node.node_id).then(exists => {
        const statusCell = row.querySelector('.node-name-audio-status');
        const actionCell = row.querySelector('.node-name-audio-actions');
        
        if (statusCell) {
            statusCell.innerHTML = exists 
                ? '<span class="status-badge success"><i class="fas fa-check"></i> 已生成</span>'
                : '<span class="status-badge warning"><i class="fas fa-exclamation-triangle"></i> 未生成</span>';
        }
        
        if (actionCell) {
            if (exists) {
                actionCell.innerHTML = `
                    <button class="icon-btn" onclick="playNodeNameAudio(${node.node_id})" title="播放">
                        <i class="fas fa-play"></i>
                    </button>
                    <button class="icon-btn" onclick="regenerateNodeNameAudio(${node.node_id})" title="重新生成">
                        <i class="fas fa-redo"></i>
                    </button>
                `;
            } else {
                actionCell.innerHTML = `
                    <button class="icon-btn primary" onclick="generateNodeNameAudio(${node.node_id})" title="生成">
                        <i class="fas fa-magic"></i>
                    </button>
                `;
            }
        }
    });
    
    row.innerHTML = `
        <td>${node.node_id}</td>
        <td>${escapeHtml(node.name || '')}</td>
        <td class="node-name-audio-status">
            <i class="fas fa-spinner fa-spin"></i> 检查中...
        </td>
        <td class="node-name-audio-actions">
            <i class="fas fa-spinner fa-spin"></i>
        </td>
    `;
    
    return row;
}

// 检查节点名称音频是否存在
async function checkNodeNameAudioExists(nodeId) {
    try {
        const response = await fetch(`/api/admin/nodes/${nodeId}/node-name-audio/play`);
        return response.ok;
    } catch {
        return false;
    }
}

// 生成节点名称音频
window.generateNodeNameAudio = async function(nodeId) {
    try {
        const row = document.querySelector(`tr[data-node-id="${nodeId}"]`);
        const statusCell = row?.querySelector('.node-name-audio-status');
        const actionCell = row?.querySelector('.node-name-audio-actions');
        
        if (statusCell) {
            statusCell.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 生成中...';
        }
        if (actionCell) {
            actionCell.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        }
        
        const response = await fetch(`/api/admin/nodes/${nodeId}/node-name-audio/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '生成失败');
        }
        
        // 更新行状态
        if (statusCell) {
            statusCell.innerHTML = '<span class="status-badge success"><i class="fas fa-check"></i> 已生成</span>';
        }
        if (actionCell) {
            actionCell.innerHTML = `
                <button class="icon-btn" onclick="playNodeNameAudio(${nodeId})" title="播放">
                    <i class="fas fa-play"></i>
                </button>
                <button class="icon-btn" onclick="regenerateNodeNameAudio(${nodeId})" title="重新生成">
                    <i class="fas fa-redo"></i>
                </button>
            `;
        }
        
        alert('节点名称音频生成成功！');
        
        // 如果在单节点模式下，重新加载版本列表
        if (currentNodeNameAudioId === nodeId) {
            await loadNodeNameAudioVersions(nodeId);
        }
    } catch (error) {
        console.error('生成节点名称音频失败:', error);
        alert(`生成失败: ${error.message}`);
        
        const row = document.querySelector(`tr[data-node-id="${nodeId}"]`);
        const statusCell = row?.querySelector('.node-name-audio-status');
        if (statusCell) {
            statusCell.innerHTML = '<span class="status-badge error"><i class="fas fa-times"></i> 生成失败</span>';
        }
    }
};

// 重新生成节点名称音频
window.regenerateNodeNameAudio = async function(nodeId) {
    if (!confirm('确定要重新生成此节点的名称音频吗？')) {
        return;
    }
    await window.generateNodeNameAudio(nodeId);
};

// 播放节点名称音频
window.playNodeNameAudio = async function(nodeId) {
    if (!nodeNameAudioPlayer) return;
    
    try {
        const audioUrl = `/api/admin/nodes/${nodeId}/node-name-audio/play`;
        nodeNameAudioPlayer.src = audioUrl;
        await nodeNameAudioPlayer.play();
    } catch (error) {
        console.error('播放音频失败:', error);
        alert(`播放失败: ${error.message}`);
    }
};

// 批量生成所有节点名称音频
async function batchGenerateNodeNameAudio() {
    if (!confirm('确定要批量生成所有节点的名称音频吗？这可能需要一些时间。')) {
        return;
    }
    
    if (!batchGenerateBtn || !batchGenerateStatus) return;
    
    try {
        batchGenerateBtn.disabled = true;
        batchGenerateStatus.textContent = '正在批量生成...';
        batchGenerateStatus.className = 'audio-status loading';
        
        const response = await fetch('/api/admin/nodes/node-name-audio/batch-generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '批量生成失败');
        }
        
        batchGenerateStatus.textContent = `批量生成完成：成功 ${data.generated} 个，跳过 ${data.skipped} 个，失败 ${data.failed.length} 个`;
        batchGenerateStatus.className = 'audio-status success';
        
        // 重新加载节点列表
        await loadNodeNameAudioList();
        
        if (data.failed.length > 0) {
            console.warn('部分节点生成失败:', data.failed);
        }
    } catch (error) {
        console.error('批量生成失败:', error);
        batchGenerateStatus.textContent = `批量生成失败: ${error.message}`;
        batchGenerateStatus.className = 'audio-status error';
    } finally {
        batchGenerateBtn.disabled = false;
    }
}

// 加载节点名称音频版本列表
async function loadNodeNameAudioVersions(nodeId) {
    if (!nodeNameAudioVersionsList || !nodeId) return;
    
    try {
        // 显示加载状态
        nodeNameAudioVersionsList.innerHTML = '<div class="empty-message"><i class="fas fa-spinner fa-spin"></i> 加载中...</div>';
        
        const response = await fetch(`/api/admin/nodes/${nodeId}/node-name-audio/versions`);
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '获取版本列表失败');
        }
        
        const versions = data.versions || [];
        renderNodeNameAudioVersions(versions);
    } catch (error) {
        console.error('加载版本列表失败:', error);
        if (nodeNameAudioVersionsList) {
            nodeNameAudioVersionsList.innerHTML = `<div class="empty-message" style="color: red;">加载失败: ${error.message}</div>`;
        }
    }
}

// 渲染节点名称音频版本列表
function renderNodeNameAudioVersions(versions) {
    if (!nodeNameAudioVersionsList) return;
    
    if (!versions.length) {
        nodeNameAudioVersionsList.innerHTML = '<div class="empty-message">暂无历史版本</div>';
        return;
    }
    
    nodeNameAudioVersionsList.innerHTML = versions.map(version => {
        const isCurrent = version.is_current;
        const versionLabel = version.version === 'current' ? '当前版本' : version.version;
        const date = new Date(version.created_time).toLocaleString('zh-CN');
        const sizeKB = (version.size / 1024).toFixed(2);
        
        return `
            <div class="audio-version-item ${isCurrent ? 'current' : ''}" data-version="${version.version}">
                <div class="version-info">
                    <div class="version-header">
                        <span class="version-label">${escapeHtml(versionLabel)}</span>
                        ${isCurrent ? '<span class="current-badge">当前使用</span>' : ''}
                    </div>
                    <div class="version-details">
                        <span class="version-date">${escapeHtml(date)}</span>
                        <span class="version-size">${sizeKB} KB</span>
                    </div>
                </div>
                <div class="version-actions">
                    <button class="play-version-btn icon-btn" data-version="${version.version}" title="播放">
                        <i class="fas fa-play"></i>
                    </button>
                    ${!isCurrent ? `
                        <button class="confirm-version-btn icon-btn" data-version="${version.version}" title="设为当前版本">
                            <i class="fas fa-check"></i>
                        </button>
                    ` : ''}
                </div>
            </div>
        `;
    }).join('');
    
    // 添加事件监听器
    nodeNameAudioVersionsList.querySelectorAll('.play-version-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const version = btn.dataset.version;
            playNodeNameAudioVersion(version);
        });
    });
    
    nodeNameAudioVersionsList.querySelectorAll('.confirm-version-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const version = btn.dataset.version;
            confirmNodeNameAudioVersion(version);
        });
    });
}

// 播放节点名称音频版本
async function playNodeNameAudioVersion(version) {
    if (!nodeNameAudioPlayer || !currentNodeNameAudioId) return;
    
    try {
        const encodedVersion = encodeURIComponent(version);
        const audioUrl = `/api/admin/nodes/${currentNodeNameAudioId}/node-name-audio/play/${encodedVersion}`;
        nodeNameAudioPlayer.src = audioUrl;
        await nodeNameAudioPlayer.play();
    } catch (error) {
        console.error('播放音频失败:', error);
        alert(`播放失败: ${error.message}`);
    }
}

// 确认节点名称音频版本（设为当前版本）
async function confirmNodeNameAudioVersion(version) {
    if (!currentNodeNameAudioId) return;
    
    if (!confirm('确定要将此版本设为当前使用的音频吗？')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/admin/nodes/${currentNodeNameAudioId}/node-name-audio/confirm`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ version })
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '确认版本失败');
        }
        
        alert('音频版本已确认，已设为当前版本');
        
        // 重新加载版本列表
        await loadNodeNameAudioVersions(currentNodeNameAudioId);
        
        // 更新节点列表中的状态（如果在批量模式下）
        if (nodeNameAudioList) {
            const row = nodeNameAudioList.querySelector(`tr[data-node-id="${currentNodeNameAudioId}"]`);
            if (row) {
                const statusCell = row.querySelector('.node-name-audio-status');
                if (statusCell) {
                    statusCell.innerHTML = '<span class="status-badge success"><i class="fas fa-check"></i> 已生成</span>';
                }
            }
        }
    } catch (error) {
        console.error('确认版本错误:', error);
        alert(`确认版本失败: ${error.message}`);
    }
}

// 加载音色选项
async function loadNodeNameAudioVoiceOptions() {
    const voiceSelect = document.getElementById('node-name-audio-voice-select');
    if (!voiceSelect) return;
    
    try {
        const response = await fetch('/api/admin/tts/voices');
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '加载音色列表失败');
        }
        
        voiceSelect.innerHTML = '';
        const defaultVoiceId = data.default_voice_id || 'default';
        
        data.voices.forEach(voice => {
            const option = document.createElement('option');
            option.value = voice.id;
            option.textContent = voice.name;
            if (voice.id === defaultVoiceId) {
                option.selected = true;
            }
            voiceSelect.appendChild(option);
        });
    } catch (error) {
        console.error('加载音色列表失败:', error);
        voiceSelect.innerHTML = '<option value="">加载失败</option>';
    }
}

// 设置生成按钮事件
const generateNodeNameAudioBtn = document.getElementById('generate-node-name-audio-btn');
if (generateNodeNameAudioBtn) {
    generateNodeNameAudioBtn.addEventListener('click', async () => {
        if (!currentNodeNameAudioId) return;
        
        const textInput = document.getElementById('node-name-audio-text-input');
        const voiceSelect = document.getElementById('node-name-audio-voice-select');
        const generateStatus = document.getElementById('node-name-audio-generate-status');
        
        if (!textInput || !textInput.value.trim()) {
            alert('请输入要生成音频的文字');
            return;
        }
        
        const text = textInput.value.trim();
        const voiceId = voiceSelect?.value || '';
        
        try {
            generateNodeNameAudioBtn.disabled = true;
            if (generateStatus) {
                generateStatus.textContent = '正在生成...';
                generateStatus.className = 'audio-status loading';
            }
            
            const response = await fetch(`/api/admin/nodes/${currentNodeNameAudioId}/node-name-audio/generate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    voice_id: voiceId || undefined
                })
            });
            
            if (!response.ok) {
                throw new Error(`API错误: ${response.status}`);
            }
            
            const data = await response.json();
            if (!data.success) {
                throw new Error(data.error || '生成失败');
            }
            
            if (generateStatus) {
                generateStatus.textContent = '生成成功！';
                generateStatus.className = 'audio-status success';
            }
            
            // 重新加载版本列表
            await loadNodeNameAudioVersions(currentNodeNameAudioId);
            
            // 播放新生成的音频
            if (nodeNameAudioPlayer) {
                const audioUrl = `/api/admin/nodes/${currentNodeNameAudioId}/node-name-audio/play`;
                nodeNameAudioPlayer.src = audioUrl;
            }
            
            alert('节点名称音频生成成功！');
        } catch (error) {
            console.error('生成节点名称音频失败:', error);
            if (generateStatus) {
                generateStatus.textContent = `生成失败: ${error.message}`;
                generateStatus.className = 'audio-status error';
            }
            alert(`生成失败: ${error.message}`);
        } finally {
            generateNodeNameAudioBtn.disabled = false;
        }
    });
}

// HTML 转义函数
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

