---
name: pixel-pet
description: 桌面像素宠物控制器 - 通过OpenClaw控制Desktop Pixel Pet，启动宠物、查看状态、发送状态通知
triggers:
  - "启动桌面宠物"
  - "打开宠物"
  - "查看宠物状态"
  - "通知宠物"
  - "pixel pet"
  - "桌宠"
  - "pixel-pet"
  - "让宠物显示"
---

# Desktop Pixel Pet Skill

通过OpenClaw控制桌面像素宠物。

## 命令

### 1. 启动宠物
启动桌面宠物应用（独立的GUI窗口）：

```bash
npx openclaw-pet start
```

或者直接在Python中：
```python
import sys; sys.path.insert(0, '/Users/aramac/.openclaw/workspace/pixel-pet')
from tools.pet_notifier import pet
# 宠物已启动，可以发送通知
```

### 2. 发送状态通知
让宠物显示特定状态和气泡：

```python
from tools.pet_notifier import pet

pet.thinking("正在思考...")      # 思考动画 + 💭气泡
pet.tool_call("web_search")       # 工作动画 + 🔍气泡  
pet.executing("git clone")        # 打字动画 + ⚡气泡
pet.completed("任务完成！")       # 提醒动画 + ✅气泡
pet.error("出错了...")            # 悲伤动画 + ❌气泡
pet.idle()                        # 回到待机
```

### 3. 查看状态
```bash
npx openclaw-pet status
```

## 自动集成（AGENTS.md已配置）

当前workspace的AGENTS.md已包含宠物集成指令：

```python
# OpenClaw会自动在适当时候调用:
pet.thinking("...")
pet.tool_call("...") 
pet.completed("...")
```

## 动画系统

### 支持的动画状态

宠物支持 8 种工作状态动画：

| 状态 | 帧数 | FPS | 循环 | 视觉指示 |
|------|------|-----|------|----------|
| idle | 2 | 4 | ✅ | 待机 |
| thinking | 2 | 3 | ✅ | 头顶灯泡/问号 |
| working | 2 | 6 | ✅ | 两侧闪烁 |
| typing | 2 | 8 | ✅ | 底部键盘+手 |
| alert | 2 | 8 | ❌→idle | 头顶感叹号 |
| happy | 2 | 6 | ❌→idle | 两侧星星 |
| sad | 2 | 3 | ✅ | 眼睛下方眼泪 |
| sleepy | 2 | 2 | ✅ | 闭眼+Zzz |

### 帧数据来源

所有 24 个宠物均已生成完整 16 帧动画（基于原始 idle 帧程序化生成）：
- 脚本: `scripts/generate_frames.py`
- 输入: 原始 `idle1`/`idle2` 帧
- 输出: 16 帧完整 JSON（包含 thinking/working/typing/alert/happy/sad/sleepy）

### 批量生成
```bash
# 为单个宠物生成
python3 scripts/generate_frames.py assets/pets/pixel_dog.json

# 批量为所有宠物生成
python3 scripts/generate_frames.py --batch assets/pets/

# 生成预览图
python3 scripts/generate_frames.py --preview assets/pets/pixel_dog.json
```

## 依赖
- Python 3.12 (Homebrew)
- pygame, pillow
- venv环境已配置

## macOS运行
```bash
cd ~/.openclaw/workspace/pixel-pet
source venv/bin/activate
python main.py
```
