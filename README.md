# 🐾 Pixel Pet

桌面像素宠物 —— AI Agent 状态可视化伴侣

让 AI Agent 的工作状态通过可爱的像素宠物动画实时展示在你的桌面上。

## 安装

### 方式一：npx 直接运行（推荐）

```bash
npx pixel-pet start
```

### 方式二：全局安装

```bash
npm install -g pixel-pet
pixel-pet start
```

### 方式三：项目依赖

```bash
npm install pixel-pet
```

```javascript
const pet = require('pixel-pet');
pet.thinking('正在分析...');
```

## 前提条件

- **Node.js** >= 14.0.0
- **Python** >= 3.9（用于运行宠物 GUI）
- **macOS** 用户：建议使用 Homebrew Python

```bash
# macOS 安装 Python（已安装可跳过）
brew install python@3.9

# 安装 Python 依赖
pip3 install pygame Pillow
```

## 用法

### CLI 命令

```bash
# 启动宠物（macOS 请保持终端前台运行）
npx pixel-pet start

# 停止宠物
npx pixel-pet stop

# 查看状态
npx pixel-pet status

# 通知状态变化
npx pixel-pet notify thinking "正在思考..."
npx pixel-pet notify working "搜索中..."
npx pixel-pet notify completed "完成！"
npx pixel-pet notify error "出错了..."

# 测试所有状态
npx pixel-pet test
```

### JavaScript API

```javascript
const pet = require('pixel-pet');

// 状态通知
pet.thinking('正在分析数据...');
pet.toolCall('web_search', '搜索中...');
pet.executing('git commit', '执行命令...');
pet.reading('阅读文件...');
pet.writing('保存中...');
pet.completed('任务完成！');
pet.error('发生错误');
pet.idle();

// 通用通知
pet.notify('thinking', '正在分析...');
```

## 状态映射

| Agent 状态 | 宠物动画 | 说明 |
|-----------|---------|------|
| `idle` | 挖鼻 | 空闲等待 |
| `thinking` | 挠头 | 思考中 |
| `working` | 工具 | 工作中（循环） |
| `reading` | 看书 | 阅读中 |
| `writing` | 工具 | 记录中 |
| `completed` | 挠头 → 挖鼻 | 完成（播完一轮回 idle） |
| `error` | 委屈 → 挖鼻 | 错误（播完一轮回 idle） |

## 自定义宠物

在 `assets/pets/` 目录下添加新的 GIF 宠物：

```
assets/pets/
  我的宠物/
    idle.gif      # 空闲
    thinking.gif  # 思考
    working.gif   # 工作
    reading.gif   # 阅读
    error.gif     # 错误
```

然后修改 `data/users.json` 解锁宠物。

## 开发

```bash
# 克隆仓库
git clone https://github.com/AraMac/pixel-pet.git
cd pixel-pet

# 安装依赖
pip3 install pygame Pillow

# 启动开发模式
python3 main.py
```

## 技术架构

- **GUI**: tkinter + PIL（零额外依赖）
- **动画**: GIF 帧提取 + 原始帧延迟保留
- **状态桥接**: JSON 文件监听（`~/.openclaw/workspace/.pet_state.json`）
- **平台**: macOS / Windows / Linux

## 截图

[待添加]

## License

MIT License

## 致谢

- 灵感来自 OpenClaw 项目
- 动画素材由 AI 生成
