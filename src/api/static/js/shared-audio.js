import { openModal, closeModal } from './modal.js';

/**
 * 共用音频管理
 * 处理列表显示、上传、播放、版本管理与TTS生成
 */

const tableBody = document.querySelector('#shared-audio-table tbody');
const fileInput = document.getElementById('shared-audio-file-input');

const sharedAudioModal = document.getElementById('shared-audio-modal');
const modalTitle = document.getElementById('shared-audio-modal-title');
const modalDesc = document.getElementById('shared-audio-modal-desc');
const textInput = document.getElementById('shared-audio-text');
const sourceTextInput = document.getElementById('shared-audio-source-text');
const voiceSelect = document.getElementById('shared-audio-voice-select');
const generateBtn = document.getElementById('shared-audio-generate-btn');
const uploadBtn = document.getElementById('shared-audio-upload-btn');
const saveTextBtn = document.getElementById('shared-audio-save-btn');
const statusSpan = document.getElementById('shared-audio-status');
const versionsContainer = document.getElementById('shared-audio-versions');
const audioPlayer = document.getElementById('shared-audio-player');
const closeModalBtn = document.getElementById('close-shared-audio-modal');
const footerCloseBtn = document.getElementById('shared-audio-close-btn');

let currentUploadKey = null;
let currentAudio = null;
let currentSharedVerbal = null;

document.addEventListener('DOMContentLoaded', () => {
    loadSharedAudio();
    loadVoiceOptions();
    setupModalEvents();
});

function setupModalEvents() {
    closeModalBtn?.addEventListener('click', closeSharedAudioModal);
    footerCloseBtn?.addEventListener('click', closeSharedAudioModal);
    generateBtn?.addEventListener('click', handleGenerateAudio);
    uploadBtn?.addEventListener('click', () => triggerUpload(currentAudio?.key));
    saveTextBtn?.addEventListener('click', handleSaveSharedText);
}

async function loadSharedAudio() {
    try {
        if (tableBody) {
            tableBody.innerHTML = `
                <tr class="loading-row">
                    <td colspan="5">
                        <div class="loading-spinner">
                            <i class="fas fa-spinner fa-spin"></i> 加载中...
                        </div>
                    </td>
                </tr>
            `;
        }

        const response = await fetch('/api/admin/shared-audio/files');
        const data = await response.json();

        if (!data.success) {
            throw new Error(data.error || '获取共用音频失败');
        }

        renderSharedAudioTable(data.audios || []);
    } catch (error) {
        console.error('加载共用音频失败:', error);
        if (tableBody) {
            tableBody.innerHTML = `
                <tr class="error-row">
                    <td colspan="5">
                        <div class="error-message">
                            <i class="fas fa-exclamation-triangle"></i> ${error.message}
                        </div>
                    </td>
                </tr>
            `;
        }
    }
}

function renderSharedAudioTable(audios) {
    if (!tableBody) return;

    if (!audios.length) {
        tableBody.innerHTML = `
            <tr class="empty-row">
                <td colspan="5">
                    <div class="empty-message">
                        <i class="fas fa-info-circle"></i> 尚无共用音频设置
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = audios.map(audio => `
        <tr data-key="${audio.key}">
            <td>
                <strong>${audio.label}</strong>
            </td>
            <td>${audio.description || '-'}</td>
            <td>${audio.filename}</td>
            <td>
                ${audio.exists ? `
                    <span class="status success">已上传</span>
                    <div class="status-detail">${formatSize(audio.size)} · ${formatTime(audio.updated_time)}</div>
                ` : '<span class="status warning">未上传</span>'}
            </td>
            <td class="actions wide">
                <button class="action-btn play-btn" data-key="${audio.key}" ${audio.exists ? '' : 'disabled'} title="播放当前版本">
                    <i class="fas fa-play"></i>
                </button>
                <button class="primary-btn manage-btn" data-key="${audio.key}">
                    <i class="fas fa-sliders-h"></i> 管理
                </button>
            </td>
        </tr>
    `).join('');

    tableBody.querySelectorAll('.play-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const key = btn.dataset.key;
            playSharedAudio(key);
        });
    });

    tableBody.querySelectorAll('.manage-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const key = btn.dataset.key;
            const audio = audios.find(a => a.key === key);
            openSharedAudioModal(audio);
        });
    });
}

function formatSize(size) {
    if (!size) return '0 KB';
    const kb = size / 1024;
    if (kb < 1024) return `${kb.toFixed(1)} KB`;
    return `${(kb / 1024).toFixed(1)} MB`;
}

function formatTime(timestamp) {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleString('zh-CN');
}

function playSharedAudio(key) {
    if (!audioPlayer) return;
    const url = `/api/admin/shared-audio/play/${key}?t=${Date.now()}`;
    audioPlayer.src = url;
    audioPlayer.play().catch(error => {
        console.error('播放音频失败:', error);
        alert('播放失败，请确认音频是否存在。');
    });
}

function triggerUpload(key) {
    if (!key) {
        alert('请先选择要管理的音频');
        return;
    }
    currentUploadKey = key;
    if (fileInput) {
        fileInput.value = '';
        fileInput.click();
    }
}

if (fileInput) {
    fileInput.addEventListener('change', async (event) => {
        const file = event.target.files?.[0];
        if (!file || !currentUploadKey) return;
        await uploadSharedAudio(currentUploadKey, file);
        currentUploadKey = null;
        fileInput.value = '';
    });
}

async function uploadSharedAudio(key, file) {
    try {
        const formData = new FormData();
        formData.append('key', key);
        formData.append('file', file);

        const response = await fetch('/api/admin/shared-audio/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '上传失败');
        }

        alert('上传成功，已完成转换且覆盖。');
        await Promise.all([
            loadSharedAudio(),
            currentAudio && key === currentAudio.key ? loadSharedAudioVersions(key) : Promise.resolve()
        ]);
    } catch (error) {
        console.error('上传共用音频失败:', error);
        alert(`上传失败: ${error.message}`);
    }
}

function openSharedAudioModal(audio) {
    if (!audio || !sharedAudioModal) return;
    currentAudio = audio;
    modalTitle.textContent = audio.label;
    modalDesc.textContent = audio.description || '';
    if (textInput) {
        textInput.value = '';
        textInput.placeholder = `请输入要生成“${audio.label}”的文本…`;
    }
    if (sourceTextInput) {
        sourceTextInput.value = '';
    }
    currentSharedVerbal = null;
    setStatus('', '');
    versionsContainer.innerHTML = `
        <div class="loading-spinner">
            <i class="fas fa-spinner fa-spin"></i> 加载版本中...
        </div>
    `;
    openModal(sharedAudioModal);
    loadSharedVerbalText(audio.key);
    loadSharedAudioVersions(audio.key);
}

async function loadSharedVerbalText(key) {
    if (!key) return;
    try {
        const response = await fetch(`/api/admin/shared-audio/${key}/verbal-text`);
        if (!response.ok) {
            throw new Error(`API错误: ${response.status}`);
        }
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '获取文本失败');
        }
        currentSharedVerbal = data.data;
        if (sourceTextInput) {
            sourceTextInput.value = currentSharedVerbal.source_text || '';
        }
        if (textInput) {
            textInput.value = currentSharedVerbal.final_text || currentSharedVerbal.source_text || '';
        }
    } catch (error) {
        console.error('加载共用音频文本失败:', error);
        setStatus(`✗ ${error.message}`, 'error');
    }
}

async function handleSaveSharedText() {
    if (!currentAudio) {
        alert('请先选择要管理的音频');
        return;
    }
    const text = textInput?.value?.trim();
    if (!text) {
        alert('请输入要保存的文本');
        return;
    }
    try {
        setStatus('正在保存文本...', 'loading');
        const response = await fetch(`/api/admin/shared-audio/${currentAudio.key}/verbal-text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                final_text: text,
                source_text: sourceTextInput ? sourceTextInput.value : undefined
            })
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
            throw new Error(data.error || `API错误: ${response.status}`);
        }
        currentSharedVerbal = data.data;
        setStatus('✓ 文本已保存', 'success');
    } catch (error) {
        console.error('保存共用音频文本失败:', error);
        setStatus(`✗ 保存失败：${error.message}`, 'error');
        alert(`保存失败：${error.message}`);
    }
}

function closeSharedAudioModal() {
    if (!sharedAudioModal) return;
    closeModal(sharedAudioModal);
    currentAudio = null;
    currentSharedVerbal = null;
    if (sourceTextInput) {
        sourceTextInput.value = '';
    }
}

async function loadSharedAudioVersions(key) {
    if (!versionsContainer) return;
    try {
        versionsContainer.innerHTML = `
            <div class="loading-spinner">
                <i class="fas fa-spinner fa-spin"></i> 加载版本中...
            </div>
        `;
        const response = await fetch(`/api/admin/shared-audio/${key}/versions`);
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '获取版本列表失败');
        }
        renderSharedAudioVersions(data.versions || []);
    } catch (error) {
        console.error('加载版本失败:', error);
        versionsContainer.innerHTML = `
            <div class="error-message">
                <i class="fas fa-exclamation-triangle"></i> ${error.message}
            </div>
        `;
    }
}

function renderSharedAudioVersions(versions) {
    if (!versionsContainer) return;
    if (!versions.length) {
        versionsContainer.innerHTML = '<div class="empty-message">尚无历史版本</div>';
        return;
    }
    versionsContainer.innerHTML = versions.map(ver => `
        <div class="audio-version-item ${ver.is_current ? 'current' : ''}" data-version="${ver.version}">
            <div class="version-info">
                <div class="version-header">
                    <span class="version-label">${ver.version === 'current' ? '当前版本' : ver.version}</span>
                    ${ver.is_current ? '<span class="current-badge">当前使用</span>' : ''}
                </div>
                <div class="version-details">
                    <span>${formatTime(ver.created_time)}</span>
                    <span>${formatSize(ver.size)}</span>
                </div>
            </div>
            <div class="version-actions">
                <button class="play-version-btn" data-version="${ver.version}" title="播放">
                    <i class="fas fa-play"></i>
                </button>
                ${!ver.is_current ? `
                    <button class="confirm-version-btn" data-version="${ver.version}" title="设为当前版本">
                        <i class="fas fa-check"></i>
                    </button>
                ` : ''}
            </div>
        </div>
    `).join('');

    versionsContainer.querySelectorAll('.play-version-btn').forEach(btn => {
        btn.addEventListener('click', () => playVersion(btn.dataset.version));
    });
    versionsContainer.querySelectorAll('.confirm-version-btn').forEach(btn => {
        btn.addEventListener('click', () => confirmVersion(btn.dataset.version));
    });
}

function playVersion(version) {
    if (!currentAudio || !audioPlayer) return;
    const encoded = encodeURIComponent(version);
    const url = `/api/admin/shared-audio/play-version/${currentAudio.key}/${encoded}?t=${Date.now()}`;
    audioPlayer.src = url;
    audioPlayer.play().catch(error => {
        console.error('播放版本失败:', error);
        alert('播放失败，请确认版本是否存在。');
    });
}

async function confirmVersion(version) {
    if (!currentAudio) return;
    if (!confirm('确定要将此版本设为当前使用的音频吗？')) return;
    try {
        const response = await fetch(`/api/admin/shared-audio/${currentAudio.key}/confirm`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ version })
        });
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '确认版本失败');
        }
        alert('音频版本已更新');
        await Promise.all([loadSharedAudio(), loadSharedAudioVersions(currentAudio.key)]);
    } catch (error) {
        console.error('确认版本失败:', error);
        alert(`确认失败: ${error.message}`);
    }
}

async function loadVoiceOptions() {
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

async function handleGenerateAudio() {
    if (!currentAudio) return;
    const text = textInput?.value?.trim();
    if (!text) {
        alert('请输入要生成的文本');
        return;
    }
    try {
        setStatus('正在调用TTS生成...', 'loading');
        generateBtn.disabled = true;
        
        const voiceId = voiceSelect?.value || '';
        const requestBody = { 
            text,
            auto_replace: false  // 不自动替换，让用户确认后再使用
        };
        if (voiceId) {
            requestBody.voice_id = voiceId;
        }
        
        const response = await fetch(`/api/admin/shared-audio/${currentAudio.key}/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestBody)
        });
        const data = await response.json();
        if (!data.success) {
            throw new Error(data.error || '生成音频失败');
        }
        
        if (data.needs_confirm) {
            setStatus(`✓ 生成成功，版本：${data.version}（请在版本列表中确认使用）`, 'success');
            alert('音频已生成并保存到备份目录。请在版本列表中试听并确认是否设为当前版本。');
        } else {
            setStatus(`✓ 生成成功，版本：${data.version}`, 'success');
        }
        
        await Promise.all([loadSharedAudio(), loadSharedAudioVersions(currentAudio.key)]);
    } catch (error) {
        console.error('生成共用音频失败:', error);
        setStatus(`✗ 生成失败：${error.message}`, 'error');
    } finally {
        generateBtn.disabled = false;
    }
}

function setStatus(message, type) {
    if (!statusSpan) return;
    statusSpan.textContent = message || '';
    statusSpan.className = `audio-status ${type || ''}`;
}

