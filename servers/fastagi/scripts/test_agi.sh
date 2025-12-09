#!/bin/bash
# 测试AGI脚本的bash脚本

echo "=== 测试AGI脚本 ==="

# 设置脚本路径
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGI_SCRIPT="$SCRIPT_DIR/phone_chatbot.agi"

# 创建测试音频文件
TEST_INPUT="/tmp/test_input_agi.wav"
TEST_OUTPUT="/tmp/test_output_agi.wav"
CONVERSATION_ID="test_agi_123"

echo "创建测试音频文件..."
# 使用sox创建测试音频文件（如果可用）
if command -v sox &> /dev/null; then
    sox -n -r 16000 -c 1 "$TEST_INPUT" trim 0.0 2.0
    echo "使用sox创建测试音频文件: $TEST_INPUT"
else
    # 如果没有sox，创建一个简单的WAV文件
    python3 -c "
import wave
import struct
import os

# 创建1秒的静音WAV文件
sample_rate = 16000
duration = 1
frames = sample_rate * duration

with wave.open('$TEST_INPUT', 'w') as wav_file:
    wav_file.setnchannels(1)
    wav_file.setsampwidth(2)
    wav_file.setframerate(sample_rate)
    
    # 写入静音数据
    for i in range(frames):
        wav_file.writeframes(struct.pack('<h', 0))

print(f'创建测试音频文件: $TEST_INPUT')
"
fi

# 检查AGI脚本是否存在
if [ ! -f "$AGI_SCRIPT" ]; then
    echo "错误: AGI脚本不存在: $AGI_SCRIPT"
    exit 1
fi

# 检查输入音频文件是否存在
if [ ! -f "$TEST_INPUT" ]; then
    echo "错误: 测试音频文件不存在: $TEST_INPUT"
    exit 1
fi

echo "测试参数:"
echo "  AGI脚本: $AGI_SCRIPT"
echo "  输入文件: $TEST_INPUT"
echo "  输出文件: $TEST_OUTPUT"
echo "  对话ID: $CONVERSATION_ID"

# 执行AGI脚本
echo ""
echo "执行AGI脚本..."
"$AGI_SCRIPT" "$TEST_INPUT" "$TEST_OUTPUT" "$CONVERSATION_ID"

# 检查执行结果
EXIT_CODE=$?

echo ""
echo "=== 执行结果 ==="
echo "退出码: $EXIT_CODE"

if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ AGI脚本执行成功"
    
    # 检查输出文件
    if [ -f "$TEST_OUTPUT" ]; then
        echo "✅ 输出文件已创建: $TEST_OUTPUT"
        ls -la "$TEST_OUTPUT"
    else
        echo "❌ 输出文件未创建: $TEST_OUTPUT"
    fi
else
    echo "❌ AGI脚本执行失败"
fi

# 清理测试文件
echo ""
echo "清理测试文件..."
rm -f "$TEST_INPUT" "$TEST_OUTPUT"

echo "测试完成" 