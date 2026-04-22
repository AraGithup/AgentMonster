#!/usr/bin/env node
/**
 * Pixel Pet CLI
 * 
 * 用法:
 *   npx pixel-pet start              # 启动宠物
 *   npx pixel-pet stop               # 停止宠物
 *   npx pixel-pet status             # 查看状态
 *   npx pixel-pet notify <state>     # 通知状态变化
 *   npx pixel-pet install-deps       # 安装 Python 依赖
 * 
 * 状态类型:
 *   idle, thinking, working, completed, error, reading, writing, waiting
 */

const { spawn, exec } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

const PET_DIR = path.resolve(__dirname, '..');
const STATE_FILE = path.join(os.homedir(), '.pixel-pet', '.pet_state.json');
const PID_FILE = path.join(os.homedir(), '.pixel-pet', '.pet.pid');

// 确保目录存在
function ensureDir(dir) {
    if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
    }
}

// 获取 Python 路径
function getPythonPath() {
    const candidates = [
        '/opt/homebrew/bin/python3.9',
        '/opt/homebrew/bin/python3',
        '/usr/local/bin/python3.9',
        '/usr/local/bin/python3',
        'python3.9',
        'python3',
        'python'
    ];
    
    for (const python of candidates) {
        try {
            const result = require('child_process').execSync(`which ${python}`, { encoding: 'utf8', stdio: ['pipe', 'pipe', 'ignore'] });
            if (result.trim()) {
                return result.trim();
            }
        } catch (e) {
            // 继续尝试下一个
        }
    }
    
    return 'python3';
}

// 检查 Python 依赖
function checkPythonDeps() {
    const python = getPythonPath();
    try {
        require('child_process').execSync(`${python} -c "import PIL, pygame"`, { stdio: 'ignore' });
        return true;
    } catch (e) {
        return false;
    }
}

// 安装 Python 依赖
function installDeps() {
    const python = getPythonPath();
    console.log('📦 安装 Python 依赖...');
    console.log(`   Python: ${python}`);
    
    const child = spawn(python, ['-m', 'pip', 'install', 'pygame', 'Pillow'], {
        stdio: 'inherit'
    });
    
    child.on('close', (code) => {
        if (code === 0) {
            console.log('✅ Python 依赖安装完成');
        } else {
            console.log('❌ 安装失败，请手动运行: pip3 install pygame Pillow');
        }
    });
}

// 启动宠物
function startPet() {
    // 检查依赖
    if (!checkPythonDeps()) {
        console.log('⚠️  Python 依赖未安装');
        console.log('   运行: npx pixel-pet install-deps');
        return;
    }
    
    const python = getPythonPath();
    const mainPy = path.join(PET_DIR, 'main.py');
    
    if (!fs.existsSync(mainPy)) {
        console.log('❌ 未找到宠物主程序:', mainPy);
        return;
    }
    
    ensureDir(path.dirname(STATE_FILE));
    
    console.log('🐾 启动 Pixel Pet...');
    console.log(`   Python: ${python}`);
    console.log(`   主程序: ${mainPy}`);
    
    // macOS 上 GUI 必须前台运行
    if (process.platform === 'darwin') {
        console.log('');
        console.log('⚠️  macOS 注意: 宠物将在前台运行，请勿关闭此终端');
        console.log('   如需后台运行，请使用 screen/tmux');
        console.log('');
        
        const child = spawn(python, ['-u', mainPy], {
            cwd: PET_DIR,
            stdio: 'inherit'
        });
        
        ensureDir(path.dirname(PID_FILE));
        fs.writeFileSync(PID_FILE, String(child.pid));
        
        child.on('exit', (code) => {
            console.log(`\n宠物已退出 (code: ${code})`);
            try { fs.unlinkSync(PID_FILE); } catch (e) {}
        });
        
        return;
    }
    
    // Linux/Windows 可以后台运行
    const child = spawn(python, ['-u', mainPy], {
        cwd: PET_DIR,
        detached: true,
        stdio: 'ignore'
    });
    
    child.unref();
    
    ensureDir(path.dirname(PID_FILE));
    fs.writeFileSync(PID_FILE, String(child.pid));
    
    console.log(`✅ Pixel Pet 已启动 (PID: ${child.pid})`);
}

// 停止宠物
function stopPet() {
    if (!fs.existsSync(PID_FILE)) {
        console.log('❌ Pixel Pet 未运行');
        return;
    }
    
    const pid = fs.readFileSync(PID_FILE, 'utf8').trim();
    
    try {
        process.kill(Number(pid), 'SIGTERM');
        try { fs.unlinkSync(PID_FILE); } catch (e) {}
        console.log('✅ Pixel Pet 已停止');
    } catch (e) {
        console.log('❌ 停止失败:', e.message);
    }
}

// 查看状态
function checkStatus() {
    let running = false;
    let pid = null;
    
    if (fs.existsSync(PID_FILE)) {
        pid = fs.readFileSync(PID_FILE, 'utf8').trim();
        try {
            process.kill(Number(pid), 0);
            running = true;
        } catch (e) {
            running = false;
        }
    }
    
    if (running) {
        console.log('✅ Pixel Pet 运行中 (PID:', pid + ')');
    } else {
        console.log('❌ Pixel Pet 未运行');
    }
    
    if (fs.existsSync(STATE_FILE)) {
        try {
            const state = JSON.parse(fs.readFileSync(STATE_FILE, 'utf8'));
            console.log('📊 当前状态:', state.state);
            if (state.message) {
                console.log('   消息:', state.message);
            }
        } catch (e) {
            // 忽略
        }
    }
}

// 通知宠物状态
function notifyPet(state, message = '') {
    const python = getPythonPath();
    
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
    if (!method) {
        console.log('❌ 未知状态:', state);
        console.log('   可用状态:', Object.keys(methodMap).join(', '));
        return;
    }
    
    // 写入状态文件
    ensureDir(path.dirname(STATE_FILE));
    const stateData = {
        state: state,
        tool_name: null,
        skill_name: null,
        duration_ms: 0,
        message: message || state,
        timestamp: Date.now() / 1000
    };
    fs.writeFileSync(STATE_FILE, JSON.stringify(stateData, null, 2));
    
    console.log(`📢 通知状态: ${state}`, message ? `(${message})` : '');
}

// 测试
function testPet() {
    console.log('🧪 测试 Pixel Pet 状态切换...');
    
    const states = [
        ['idle', '空闲'],
        ['thinking', '思考中...'],
        ['working', '工作中...'],
        ['reading', '阅读中...'],
        ['completed', '完成！'],
        ['error', '出错了...'],
        ['idle', '回到空闲']
    ];
    
    let i = 0;
    function next() {
        if (i >= states.length) {
            console.log('✅ 测试完成');
            return;
        }
        const [state, msg] = states[i];
        notifyPet(state, msg);
        i++;
        setTimeout(next, 4000);
    }
    
    next();
}

// CLI 入口
const command = process.argv[2];
const args = process.argv.slice(3);

switch (command) {
    case 'start':
        startPet();
        break;
    case 'stop':
        stopPet();
        break;
    case 'status':
        checkStatus();
        break;
    case 'notify':
        if (!args[0]) {
            console.log('用法: npx pixel-pet notify <state> [message]');
            console.log('状态: idle, thinking, working, completed, error, reading, writing');
            process.exit(1);
        }
        notifyPet(args[0], args[1] || '');
        break;
    case 'install-deps':
        installDeps();
        break;
    case 'test':
        testPet();
        break;
    default:
        console.log('🐾 Pixel Pet - AI Agent 桌面宠物');
        console.log('');
        console.log('用法:');
        console.log('  npx pixel-pet start              启动宠物');
        console.log('  npx pixel-pet stop               停止宠物');
        console.log('  npx pixel-pet status             查看状态');
        console.log('  npx pixel-pet notify <state>     通知状态');
        console.log('  npx pixel-pet install-deps       安装依赖');
        console.log('  npx pixel-pet test               运行测试');
        console.log('');
        console.log('状态类型:');
        console.log('  idle, thinking, working, completed, error, reading, writing');
}
