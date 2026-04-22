/**
 * Pixel Pet - AI Agent 状态通知库
 * 
 * 用法:
 *   const pet = require('pixel-pet');
 *   pet.thinking('正在分析...');
 *   pet.toolCall('web_search', '搜索中...');
 *   pet.completed('完成！');
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

const PET_DIR = path.resolve(__dirname, '..');

// 获取 Python 路径
function getPythonPath() {
    const brewPython = '/opt/homebrew/bin/python3.9';
    if (fs.existsSync(brewPython)) {
        return brewPython;
    }
    return 'python3';
}

// 执行 Python 通知
function pyNotify(method, ...args) {
    const python = getPythonPath();
    const argStr = args.map(a => `'${a}'`).join(', ');
    const script = `
import sys
sys.path.insert(0, '${PET_DIR}')
from tools.pet_notifier import pet
pet.${method}(${argStr})
`;
    
    const child = spawn(python, ['-c', script], {
        cwd: PET_DIR,
        stdio: 'ignore'
    });
    
    child.on('error', (err) => {
        console.error('[PixelPet] 通知失败:', err.message);
    });
}

// 快捷 API
const pet = {
    thinking: (message = '思考中...') => pyNotify('thinking', message),
    toolCall: (tool, message) => pyNotify('tool_call', tool, message),
    executing: (cmd, message) => pyNotify('executing', cmd, message),
    reading: (message = '阅读中...') => pyNotify('reading', message),
    writing: (message = '记录中...') => pyNotify('writing', message),
    completed: (message = '任务完成！') => pyNotify('completed', message),
    error: (message = '出错了...') => pyNotify('error', message),
    idle: (message) => pyNotify('idle', message),
    waiting: (message = '等待中...') => pyNotify('waiting', message),
    
    // 通用状态通知
    notify: (state, message) => {
        const methodMap = {
            'idle': 'idle',
            'thinking': 'thinking',
            'tool_call': 'tool_call',
            'working': 'tool_call',
            'executing': 'executing',
            'reading': 'reading',
            'writing': 'writing',
            'completed': 'completed',
            'error': 'error',
            'waiting': 'waiting'
        };
        
        const method = methodMap[state];
        if (method) {
            pyNotify(method, message || '');
        }
    }
};

module.exports = pet;
