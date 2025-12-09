/**
 * 音频管理模块
 * 处理音频生成、版本管理和播放功能
 */

import { openModal, closeModal } from './modal.js';

// DOM 元素
let audioModal = null;
let currentNodeId = null;
let currentText = '';
let sourceTextArea = null;
let currentVerbalRecord = null;
let saveTextButton = null;

// 初始化音频管理模块
export function initAudioManagement() {
    audioModal = document.getElementById('audio-management-modal');
    sourceTextArea = document.getElementById('audio-source-text');
    saveTextButton = document.getElementById('save-audio-text-btn');

    if (saveTextButton) {
        saveTextButton.addEventListener('click', saveAudioText);
    }
}

// 加载音色选项
async function loadVoiceOptions() {
    const voiceSelect = document.getElementById('audio-voice-select');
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

// 打开音频管理面板
export function openAudioManagement(nodeId, standardResponse) {
    currentNodeId = nodeId;
    currentText = standardResponse || '';
    
    if (!audioModal) {
        console.error('音频管理模态框未找到');
        return;
    }
    
    // 填充文本
    const textInput = document.getElementById('audio-text-input');
    if (textInput) {
        textInput.value = currentText;
    }
    if (sourceTextArea) {
        sourceTextArea.value = '';
    }
    currentVerbalRecord = null;
    
    // 清空状态
    clearAudioStatus();
    
    // 加载音色选项
    loadVoiceOptions();
    
    // 加载文本与版本列表
    loadNodeVerbalText(nodeId);
    loadAudioVersions(nodeId);
    
    // 打开模态框
    openModal(audioModal);
}

async function loadNodeVerbalText(nodeId) {
    const textInput = document.getElementById('audio-text-input');
    if (!nodeId || !textInput) return;
    
    try {
        const response = await fetch(`/api/admin/nodes/${nodeId}/verbal-text`);
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '获取文字失败');
        }
        currentVerbalRecord = data.data;
        if (sourceTextArea) {
            sourceTextArea.value = currentVerbalRecord.source_text || '';
        }
        textInput.value = currentVerbalRecord.final_text || currentVerbalRecord.source_text || '';
        currentText = textInput.value;
    } catch (error) {
        console.error('加载中文文本失败:', error);
        alert(`加载文字失败: ${error.message}`);
    }
}

async function saveAudioText() {
    if (!currentNodeId) {
        alert('节点ID不存在');
        return;
    }
    const textInput = document.getElementById('audio-text-input');
    const statusDiv = document.getElementById('audio-generate-status');
    const finalText = textInput ? textInput.value.trim() : '';
    if (!finalText) {
        alert('请先输入要保存的文字');
        return;
    }
    try {
        if (statusDiv) {
            statusDiv.textContent = '正在保存文字...';
            statusDiv.className = 'audio-status loading';
        }
        const response = await fetch(`/api/admin/nodes/${currentNodeId}/verbal-text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                final_text: finalText,
                source_text: sourceTextArea ? sourceTextArea.value : undefined
            })
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
            throw new Error(data.error || `API错误: ${response.status}`);
        }
        currentVerbalRecord = data.data;
        if (statusDiv) {
            statusDiv.textContent = '✓ 文字已保存';
            statusDiv.className = 'audio-status success';
        }
    } catch (error) {
        console.error('保存文字失败:', error);
        if (statusDiv) {
            statusDiv.textContent = `✗ 保存失败: ${error.message}`;
            statusDiv.className = 'audio-status error';
        }
        alert(`保存失败: ${error.message}`);
    }
}

// 关闭音频管理面板
export function closeAudioManagement() {
    if (audioModal) {
        closeModal(audioModal);
    }
    currentNodeId = null;
    currentText = '';
    currentVerbalRecord = null;
    if (sourceTextArea) {
        sourceTextArea.value = '';
    }
}

// 生成音频
export async function generateAudio() {
    if (!currentNodeId) {
        alert('节点ID未设置');
        return;
    }
    
    const textInput = document.getElementById('audio-text-input');
    const text = textInput ? textInput.value.trim() : currentText;
    
    if (!text) {
        alert('请输入要生成音频的文本');
        return;
    }
    
    const generateBtn = document.getElementById('generate-audio-btn');
    const statusDiv = document.getElementById('audio-generate-status');
    
    try {
        // 显示加载状态
        if (generateBtn) {
            generateBtn.disabled = true;
            generateBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 生成中...';
        }
        if (statusDiv) {
            statusDiv.textContent = '正在生成音频...';
            statusDiv.className = 'audio-status loading';
        }
        
        const voiceSelect = document.getElementById('audio-voice-select');
        const voiceId = voiceSelect?.value || '';
        const requestBody = { text };
        if (voiceId) {
            requestBody.voice_id = voiceId;
        }
        
        const response = await fetch(`/api/admin/nodes/${currentNodeId}/generate-audio`, {
            method: 'POST',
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
            throw new Error(data.error || '生成音频失败');
        }
        
        // 显示成功消息
        if (statusDiv) {
            statusDiv.textContent = `✓ 音频生成成功！版本: ${data.version}`;
            statusDiv.className = 'audio-status success';
        }
        
        // 重新加载版本列表
        await loadAudioVersions(currentNodeId);
        
    } catch (error) {
        console.error('生成音频错误:', error);
        if (statusDiv) {
            statusDiv.textContent = `✗ 生成失败: ${error.message}`;
            statusDiv.className = 'audio-status error';
        }
        alert(`生成音频失败: ${error.message}`);
    } finally {
        // 恢复按钮状态
        if (generateBtn) {
            generateBtn.disabled = false;
            generateBtn.innerHTML = '<i class="fas fa-volume-up"></i> 生成音频';
        }
    }
}

// 加载音频版本列表
export async function loadAudioVersions(nodeId) {
    const versionsList = document.getElementById('audio-versions-list');
    if (!versionsList) return;
    
    try {
        versionsList.innerHTML = '<div class="loading-spinner"><i class="fas fa-spinner fa-spin"></i> 加载中...</div>';
        
        const response = await fetch(`/api/admin/nodes/${nodeId}/audio-versions`);
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '获取版本列表失败');
        }
        
        displayAudioVersions(data.versions);
        
    } catch (error) {
        console.error('加载版本列表错误:', error);
        versionsList.innerHTML = `<div class="error-message">加载失败: ${error.message}</div>`;
    }
}

// 显示音频版本列表
function displayAudioVersions(versions) {
    const versionsList = document.getElementById('audio-versions-list');
    if (!versionsList) return;
    
    if (!versions || versions.length === 0) {
        versionsList.innerHTML = '<div class="empty-message">暂无音频版本</div>';
        return;
    }
    
    versionsList.innerHTML = versions.map(version => {
        const isCurrent = version.is_current;
        const versionLabel = version.version === 'current' ? '当前版本' : version.version;
        const date = new Date(version.created_time).toLocaleString('zh-CN');
        const sizeKB = (version.size / 1024).toFixed(2);
        
        return `
            <div class="audio-version-item ${isCurrent ? 'current' : ''}" data-version="${version.version}">
                <div class="version-info">
                    <div class="version-header">
                        <span class="version-label">${versionLabel}</span>
                        ${isCurrent ? '<span class="current-badge">当前使用</span>' : ''}
                    </div>
                    <div class="version-details">
                        <span class="version-date">${date}</span>
                        <span class="version-size">${sizeKB} KB</span>
                    </div>
                </div>
                <div class="version-actions">
                    <button class="play-audio-btn" data-version="${version.version}" title="播放">
                        <i class="fas fa-play"></i>
                    </button>
                    ${!isCurrent ? `
                        <button class="confirm-version-btn" data-version="${version.version}" title="设为当前版本">
                            <i class="fas fa-check"></i>
                        </button>
                        <button class="delete-version-btn" data-version="${version.version}" title="删除">
                            <i class="fas fa-trash"></i>
                        </button>
                    ` : ''}
                </div>
            </div>
        `;
    }).join('');
    
    // 添加事件监听器
    addVersionEventListeners();
}

// 添加版本操作事件监听器
function addVersionEventListeners() {
    // 播放按钮
    document.querySelectorAll('.play-audio-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const version = btn.dataset.version;
            playAudioVersion(version);
        });
    });
    
    // 确认版本按钮
    document.querySelectorAll('.confirm-version-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const version = btn.dataset.version;
            confirmAudioVersion(version);
        });
    });
    
    // 删除版本按钮
    document.querySelectorAll('.delete-version-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const version = btn.dataset.version;
            deleteAudioVersion(version);
        });
    });
}

// 播放音频版本
function playAudioVersion(version) {
    if (!currentNodeId) return;
    
    const audioPlayer = document.getElementById('audio-player');
    if (!audioPlayer) {
        console.error('音频播放器未找到');
        return;
    }
    
    // 设置音频源（对版本号进行URL编码）
    const encodedVersion = encodeURIComponent(version);
    const audioUrl = `/api/admin/nodes/${currentNodeId}/audio/play/${encodedVersion}`;
    
    console.log('播放音频:', { version, encodedVersion, audioUrl });
    
    audioPlayer.src = audioUrl;
    
    // 添加错误处理
    audioPlayer.onerror = function(e) {
        console.error('音频播放错误:', e);
        alert(`播放音频失败: 无法加载音频文件。版本: ${version}`);
    };
    
    // 播放
    audioPlayer.play().catch(error => {
        console.error('播放音频失败:', error);
        alert(`播放音频失败: ${error.message}`);
    });
}

// 确认音频版本（设为当前版本）
async function confirmAudioVersion(version) {
    if (!currentNodeId) return;
    
    if (!confirm(`确定要将此版本设为当前使用的音频吗？`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/admin/nodes/${currentNodeId}/audio/confirm`, {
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
        await loadAudioVersions(currentNodeId);
        
    } catch (error) {
        console.error('确认版本错误:', error);
        alert(`确认版本失败: ${error.message}`);
    }
}

// 删除音频版本
async function deleteAudioVersion(version) {
    if (!currentNodeId) return;
    
    if (!confirm(`确定要删除此音频版本吗？此操作不可恢复。`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/admin/nodes/${currentNodeId}/audio/delete/${version}`, {
            method: 'DELETE'
        });
        
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.error || '删除版本失败');
        }
        
        // 重新加载版本列表
        await loadAudioVersions(currentNodeId);
        
    } catch (error) {
        console.error('删除版本错误:', error);
        alert(`删除版本失败: ${error.message}`);
    }
}

// 清空状态
function clearAudioStatus() {
    const statusDiv = document.getElementById('audio-generate-status');
    if (statusDiv) {
        statusDiv.textContent = '';
        statusDiv.className = 'audio-status';
    }
}
