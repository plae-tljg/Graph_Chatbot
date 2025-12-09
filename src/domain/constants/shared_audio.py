"""
共享音频定义
集中维护共享音频的键值、文件名以及默认文案
"""

from typing import List, Dict

SHARED_AUDIO_FILES: List[Dict[str, str]] = [
    {
        'key': 'node_start',
        'label': '开始提示音',
        'description': '进线欢迎/开场提示，在呼叫开始播放',
        'filename': 'node_start.wav',
        'default_text': '您好，欢迎致电，我是智能语音助理，随时准备为您服务。'
    },
    {
        'key': 'node_beep',
        'label': '提示音（Beep）',
        'description': '通用短提示音（录音前后、场景切换、错误返回等）',
        'filename': 'node_beep.wav',
        'default_text': '嘟——'  # 可由使用者替换为自定义提示
    },
    {
        'key': 'node_processing',
        'label': '处理中提示',
        'description': '提示"正在处理，请稍候"，在 AGI 执行前播放',
        'filename': 'load_node_processing.wav',
        'custom_path': 'musiconhold',
        'default_text': '系统正在处理您的请求，请稍等片刻。'
    },
    {
        'key': 'node_error_continue',
        'label': '错误提示音',
        'description': '错误路由时播放（原"如继续对话请提问"）',
        'filename': 'node_error_continue.wav',
        'default_text': '不好意思，刚才未能听清楚，请再说一次。'
    },
    {
        'key': 'node_reconfirm',
        'label': '联系人确认提示',
        'description': '联系人确认流程中播放（contact_request类型节点，play_reconfirm=true时）',
        'filename': 'node_reconfirm.wav',
        'default_text': '为了确认资料正确，请再说一次联系人的名字。'
    },
    {
        'key': 'node_help',
        'label': '帮助提示',
        'description': '非contact_request类型节点播放的帮助提示（询问用户需要什么帮助）',
        'filename': 'node_help.wav',
        'default_text': '请问我们可以怎样帮到您？'
    },
    {
        'key': 'node_thanks1',
        'label': '重定向感谢语（第一部分）',
        'description': '重定向前播放的第一部分感谢语音（action=redirect时）',
        'filename': 'node_thanks1.wav',
        'default_text': '我们会帮您转接到'
    },
    {
        'key': 'node_thanks2',
        'label': '重定向感谢语（第二部分）',
        'description': '重定向前播放的第二部分感谢语音（action=redirect时）',
        'filename': 'node_thanks2.wav',
        'default_text': '我们的工作人员会尽快与您联系。'
    }
]

SHARED_AUDIO_MAP: Dict[str, Dict[str, str]] = {item['key']: item for item in SHARED_AUDIO_FILES}

