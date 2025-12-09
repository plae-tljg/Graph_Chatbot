/**
 * TTS测试模块
 * 用于测试TTS模型和音色
 */

// DOM 元素
const textInput = document.getElementById('tts-test-text');
const voiceSelect = document.getElementById('tts-test-voice-select');
const generateBtn = document.getElementById('tts-test-generate-btn');
const statusSpan = document.getElementById('tts-test-status');
const audioPlayer = document.getElementById('tts-test-player');

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    loadVoiceOptions();
    
    if (generateBtn) {
        generateBtn.addEventListener('click', handleGenerate);
    }
});

// 加载音色选项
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

// 生成音频
async function handleGenerate() {
    if (!textInput || !textInput.value.trim()) {
        alert('请输入要测试的文字');
        return;
    }
    
    const text = textInput.value.trim();
    const voiceId = voiceSelect?.value || '';
    
    try {
        generateBtn.disabled = true;
        setStatus('正在生成音频...', 'loading');
        
        // 调用后端API来生成音频
        const response = await fetch('/api/admin/tts/test', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                text: text,
                voice_id: voiceId || undefined
            })
        });
        
        if (!response.ok) {
            // 尝试解析错误消息
            let errorMessage = `API错误: ${response.status}`;
            try {
                const errorData = await response.json();
                errorMessage = errorData.error || errorMessage;
            } catch {
                // 如果不是JSON，使用默认错误消息
            }
            throw new Error(errorMessage);
        }
        
        const blob = await response.blob();
        const audioUrl = URL.createObjectURL(blob);
        
        if (audioPlayer) {
            // 清理旧的URL对象
            if (audioPlayer.src && audioPlayer.src.startsWith('blob:')) {
                URL.revokeObjectURL(audioPlayer.src);
            }
            audioPlayer.src = audioUrl;
            await audioPlayer.play();
        }
        
        setStatus('✓ 音频生成成功', 'success');
    } catch (error) {
        console.error('生成音频失败:', error);
        setStatus(`✗ 生成失败：${error.message}`, 'error');
        alert(`生成失败：${error.message}`);
    } finally {
        generateBtn.disabled = false;
    }
}

// 设置状态
function setStatus(message, type) {
    if (!statusSpan) return;
    statusSpan.textContent = message || '';
    statusSpan.className = `audio-status ${type || ''}`;
}
