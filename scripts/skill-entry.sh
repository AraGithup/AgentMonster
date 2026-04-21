#!/usr/bin/env bash
# pixel-pet skill entry point for OpenClaw
# Usage: openclaw skill pixel-pet <command>

set -e

PET_DIR="${HOME}/.openclaw/workspace/pixel-pet"
VENV_PYTHON="${PET_DIR}/venv/bin/python"

# Default to venv python if available, else system python3
if [ -f "$VENV_PYTHON" ]; then
    PYTHON="$VENV_PYTHON"
else
    PYTHON="python3"
fi

show_help() {
    cat << 'EOF'
Desktop Pixel Pet - 桌面像素宠物控制器

用法: openclaw skill pixel-pet <command> [args]

命令:
  start              启动桌面宠物GUI
  notify <state>     发送状态通知
  status             查看当前宠物状态
  stop               停止宠物进程
  python             进入Python交互模式（可import pet_notifier）

示例:
  openclaw skill pixel-pet start
  openclaw skill pixel-pet notify thinking "正在分析..."
  openclaw skill pixel-pet notify completed "搞定！"
  openclaw skill pixel-pet status

或者直接使用 npx:
  npx openclaw-pet start
  npx openclaw-pet notify thinking "..."
EOF
}

cmd="${1:-}"
shift || true

case "$cmd" in
    start)
        echo "🐱 启动桌面宠物..."
        cd "$PET_DIR"
        exec "$PYTHON" main.py
        ;;
    
    notify)
        state="${1:-}"
        message="${2:-}"
        
        if [ -z "$state" ]; then
            echo "❌ 需要指定状态: thinking | tool_call | skill | executing | completed | error | idle"
            exit 1
        fi
        
        cd "$PET_DIR"
        exec "$PYTHON" tools/pet_notifier.py "$state" "$message"
        ;;
    
    status)
        state_file="${HOME}/.openclaw/workspace/.pet_state.json"
        if [ ! -f "$state_file" ]; then
            echo "😐 宠物状态: 未初始化"
            exit 0
        fi
        
        # Parse JSON with Python
        "$PYTHON" -c "
import json
import sys

try:
    with open('$state_file') as f:
        data = json.load(f)
    
    emoji = {
        'idle': '😴',
        'thinking': '🤔',
        'tool_call': '🛠️',
        'executing': '⚡',
        'completed': '✅',
        'error': '❌'
    }.get(data.get('state'), '❓')
    
    print(f'{emoji} 状态: {data.get(\"state\", \"unknown\")}')
    if data.get('tool_name'):
        print(f'   工具: {data[\"tool_name\"]}')
    if data.get('skill_name'):
        print(f'   技能: {data[\"skill_name\"]}')
    if data.get('message'):
        print(f'   消息: {data[\"message\"]}')
    if data.get('duration_ms'):
        print(f'   持续: {data[\"duration_ms\"]/1000:.1f}s')
except Exception as e:
    print(f'读取状态失败: {e}')
    sys.exit(1)
"
        ;;
    
    stop)
        # Kill all pixel-pet Python processes
        pids=$(pgrep -f "python.*main.py" | grep -v "grep" || true)
        if [ -n "$pids" ]; then
            echo "🛑 停止宠物进程: $pids"
            kill $pids 2>/dev/null || true
            sleep 1
            # Force kill if still running
            pgrep -f "python.*main.py" | xargs kill -9 2>/dev/null || true
            echo "✅ 已停止"
        else
            echo "😐 宠物未运行"
        fi
        ;;
    
    python)
        # Interactive Python with pet_notifier pre-imported
        cd "$PET_DIR"
        exec "$PYTHON" -c "
import sys
sys.path.insert(0, '$PET_DIR')
from tools.pet_notifier import pet
print('🐱 Pixel Pet Python Shell')
print('pet 对象已加载，可用方法:')
print('  pet.thinking(msg)')
print('  pet.tool_call(name, msg)')
print('  pet.skill(name, msg)')
print('  pet.executing(cmd, msg)')
print('  pet.completed(msg)')
print('  pet.error(msg)')
print('  pet.idle(msg)')
print()
import code
code.interact(local={'pet': pet})
"
        ;;
    
    *)
        show_help
        exit 1
        ;;
esac
