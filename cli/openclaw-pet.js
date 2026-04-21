#!/usr/bin/env node
/**
 * openclaw-pet CLI
 * 
 * 命令:
 *   npx openclaw-pet setup    - 配置OpenClaw自动通知宠物
 *   npx openclaw-pet start    - 启动桌面宠物（同 python main.py）
 *   npx openclaw-pet notify <state> [msg]  - 手动发送通知
 *   npx openclaw-pet status   - 查看当前宠物状态
 */

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const OPENCLAW_DIR = path.join(require('os').homedir(), '.openclaw');
const WORKSPACE_DIR = path.join(OPENCLAW_DIR, 'workspace');
const AGENTS_MD = path.join(WORKSPACE_DIR, 'AGENTS.md');
const PET_DIR = path.join(WORKSPACE_DIR, 'pixel-pet');
const VENV_PYTHON = path.join(PET_DIR, 'venv/bin/python');
const PET_MARKER = '<!-- OPENCLAW_PET_INTEGRATION -->';

function getPython() {
  if (fs.existsSync(VENV_PYTHON)) {
    return VENV_PYTHON;
  }
  return 'python3';
}

function buildPetBlock() {
  return PET_MARKER + "\n" +
"## OpenClaw Pixel Pet 集成\n" +
"\n" +
"你有一个桌面宠物伴侣在运行。请在每次处理用户请求时，按以下方式通知它：\n" +
"\n" +
"用法（Python，直接在回复中执行）：\n" +
"```python\n" +
"import sys; sys.path.insert(0, '" + WORKSPACE_DIR + "/pixel-pet')\n" +
"from tools.pet_notifier import pet\n" +
"\n" +
"# 开始思考\n" +
"pet.thinking(\"正在分析...\")\n" +
"\n" +
"# 调用工具前\n" +
"pet.tool_call(\"工具名\", \"描述...\")\n" +
"\n" +
"# 使用技能\n" +
"pet.skill(\"skill名\", \"描述...\")\n" +
"\n" +
"# 执行命令\n" +
"pet.executing(\"命令\", \"描述...\")\n" +
"\n" +
"# 任务完成\n" +
"pet.completed(\"完成！\")\n" +
"```\n" +
"\n" +
"规则：\n" +
"1. 收到用户消息 -> 立即 pet.thinking()\n" +
"2. 调用任何tool前 -> pet.tool_call() 或 pet.skill()\n" +
"3. 执行exec前 -> pet.executing()\n" +
"4. 回复完成前 -> pet.completed()\n" +
"5. 出错时 -> pet.error()\n" +
"\n" +
PET_MARKER;
}

function ensurePetInstalled() {
  if (!fs.existsSync(PET_DIR)) {
    console.log('桌面宠物未安装，正在clone...');
    execSync('git clone https://github.com/CanFlyhang/Desktop-Pixel-Pet.git pixel-pet', {
      cwd: WORKSPACE_DIR,
      stdio: 'inherit'
    });
    console.log('宠物已安装');
  }
  return PET_DIR;
}

function setup() {
  console.log('配置 OpenClaw Pixel Pet 集成...\n');
  
  ensurePetInstalled();
  
  let content = '';
  if (fs.existsSync(AGENTS_MD)) {
    content = fs.readFileSync(AGENTS_MD, 'utf-8');
  }
  
  const block = buildPetBlock();
  
  if (content.includes(PET_MARKER)) {
    const start = content.indexOf(PET_MARKER);
    const end = content.indexOf(PET_MARKER, start + 1) + PET_MARKER.length;
    content = content.slice(0, start) + block + content.slice(end);
    console.log('更新 AGENTS.md 配置');
  } else {
    content += '\n\n' + block;
    console.log('添加 AGENTS.md 配置');
  }
  
  fs.writeFileSync(AGENTS_MD, content, 'utf-8');
  
  console.log('\n配置完成！');
  console.log('\n使用方式:');
  console.log('  1. 启动宠物:    npx openclaw-pet start');
  console.log('  2. 手动通知:    npx openclaw-pet notify thinking "正在思考..."');
  console.log('  3. 查看状态:    npx openclaw-pet status');
  console.log('\n下次OpenClaw session启动时，AI会自动通知宠物');
}

function start() {
  if (!fs.existsSync(PET_DIR)) {
    console.log('宠物未安装，先运行: npx openclaw-pet setup');
    process.exit(1);
  }
  
  const python = getPython();
  console.log('启动桌面宠物...');
  console.log('Python: ' + python);
  
  try {
    execSync(python + ' main.py', {
      cwd: PET_DIR,
      stdio: 'inherit'
    });
  } catch (e) {
    process.exit(0);
  }
}

function notify(args) {
  const script = path.join(PET_DIR, 'tools/pet_notifier.py');
  
  if (!fs.existsSync(script)) {
    console.log('宠物未安装，先运行: npx openclaw-pet setup');
    process.exit(1);
  }
  
  const python = getPython();
  const cmd = [python, script, ...args].join(' ');
  try {
    execSync(cmd, { stdio: 'inherit' });
  } catch (e) {
    process.exit(e.status || 1);
  }
}

function status() {
  const stateFile = path.join(WORKSPACE_DIR, '.pet_state.json');
  if (!fs.existsSync(stateFile)) {
    console.log('宠物状态: 未初始化（还没收到过通知）');
    return;
  }
  
  const data = JSON.parse(fs.readFileSync(stateFile, 'utf-8'));
  const emoji = {
    'idle': 'Zzz',
    'thinking': 'thinking',
    'tool_call': 'wrench',
    'executing': 'zap',
    'completed': 'white_check_mark',
    'error': 'x'
  }[data.state] || 'question';
  
  console.log('[' + emoji + '] 当前状态: ' + data.state);
  if (data.tool_name) console.log('   工具: ' + data.tool_name);
  if (data.skill_name) console.log('   技能: ' + data.skill_name);
  if (data.message) console.log('   消息: ' + data.message);
  if (data.duration_ms) console.log('   持续: ' + (data.duration_ms/1000).toFixed(1) + 's');
}

// CLI路由
const [, , cmd, ...args] = process.argv;

switch (cmd) {
  case 'setup':
    setup();
    break;
  case 'start':
    start();
    break;
  case 'notify':
    notify(args);
    break;
  case 'status':
    status();
    break;
  default:
    console.log(`
OpenClaw Pixel Pet

用法: npx openclaw-pet <command> [options]

命令:
  setup              配置OpenClaw自动集成宠物通知
  start              启动桌面宠物
  notify <state>     手动发送状态通知
  status             查看当前宠物状态

示例:
  npx openclaw-pet setup
  npx openclaw-pet start
  npx openclaw-pet notify thinking "正在分析..."
  npx openclaw-pet notify completed "搞定！"
`);
    process.exit(0);
}
