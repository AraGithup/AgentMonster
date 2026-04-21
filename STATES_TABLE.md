# OpenClaw → Pixel Pet 完整状态映射表

## 一、已定义状态（当前代码中真实存在）

| # | 状态值 | 英文名 | 中文含义 | AGENTS.md触发点 | 当前宠物动画 | 当前气泡 |
|---|--------|--------|---------|----------------|-------------|---------|
| 1 | `idle` | Idle | 空闲 | 无（session空闲时） | idle | 无 |
| 2 | `thinking` | Thinking | 思考中 | 收到用户消息开始处理 | thinking | 💭 思考中... |
| 3 | `tool_call` | Tool Call | 调用工具 | web_search / web_fetch / 其他tool | 按工具细分 | 按工具细分 |
| 4 | `executing` | Executing | 执行命令 | exec命令执行 | typing | ⚡ 执行中... |
| 5 | `completed` | Completed | 任务完成 | 回复完成前 | alert | ✅ + 耗时 |
| 6 | `error` | Error | 出错 | 异常时 | sad | ❌ 错误 |

## 二、tool_call 细分映射（float_window.py 中已实现）

| tool_name | 触发场景 | 当前动画 | 当前气泡 |
|-----------|---------|---------|---------|
| `web_search` | Kimi网络搜索 | working | 🔍 搜索中... |
| `web_fetch` | 网页内容抓取 | working | 🔍 搜索中... |
| `exec` | 执行shell命令 | typing | ⚡ 执行中... |
| 含`skill-`前缀 | 技能调用 | working | ✨ 技能: xxx |
| skill_name存在 | 技能调用 | working | ✨ 技能: xxx |
| 其他任意tool | 通用工具 | working | 🛠️ 工作中... |

## 三、OpenClaw可识别但未接入宠物状态的工具

这些工具使用时**只会被归类为"工作中"**，殿下可为其分配专属动画：

| 工具名 | 触发场景 | 建议状态名 | 建议动画 |
|--------|---------|-----------|---------|
| `read` | 读取文件 | `reading` | 翻阅/查看 |
| `write` / `edit` | 写入/修改文件 | `writing` | 写作/记录 |
| `memory_search` | 搜索记忆 | `recalling` | 回忆/翻找 |
| `memory_get` | 读取记忆片段 | `recalling` | 回忆 |
| `sessions_spawn` | 启动子agent | `spawning` | 分身/多任务 |
| `subagents` | 管理子agent | `commanding` | 指挥/调度 |
| `cron` | 创建定时任务 | `scheduling` | 设置闹钟 |
| `sessions_send` | 跨会话发消息 | `messaging` | 传话/联络 |
| `image` | 分析图片 | `observing` | 看图/观察 |
| `web_search`返回后 | 搜索结束 | `thinking` | 整理搜索结果 |

## 四、可新增但代码未定义的状态

这些状态需要我扩展 `OpenClawState` 枚举才能使用：

| 建议状态值 | 英文名 | 场景 | 建议动画 |
|-----------|--------|------|---------|
| `waiting` | Waiting | 等待用户回复（比idle更"期待"）| 等待/探头 |
| `reading` | Reading | 正在读取用户上传的文件/图片 | 阅读/查看 |
| `writing` | Writing | 正在整理输出内容 | 写作/记录 |
| `coding` | Coding | 专注写代码/脚本 | 敲代码/专注 |
| `researching` | Researching | 深度搜索（多次web_search+fetch）| 钻研/深挖 |
| `planning` | Planning | 拆解复杂任务的第一步 | 思考+笔记 |
| `multi_tasking` | Multi-tasking | 同时启动多个子agent并行 | 分身/忙碌 |
| `organizing` | Organizing | 整理文件/目录/记忆 | 收拾/归档 |

## 五、完整状态→动画映射建议（供殿下替换素材）

以下是建议的映射关系，殿下可按此准备素材：

| 状态 | 建议动画名 | 帧数建议 | 循环 | 用途说明 |
|------|-----------|---------|------|---------|
| idle | `idle` | 2-4 | ✅ | 待机呼吸 |
| thinking | `thinking` | 2-3 | ✅ | 思考/发呆 |
| reading | `reading` | 2 | ✅ | 阅读文件 |
| writing | `writing` | 2-3 | ✅ | 写作/记录 |
| coding | `coding` | 2-3 | ✅ | 敲键盘 |
| tool_call(web_search) | `searching` | 2 | ✅ | 搜索/查找 |
| tool_call(其他) | `working` | 2 | ✅ | 通用工作 |
| executing | `typing` | 2-4 | ✅ | 执行命令 |
| researching | `researching` | 2-3 | ✅ | 深度钻研 |
| recalling | `recalling` | 2 | ✅ | 翻找记忆 |
| spawning | `spawning` | 2-3 | ❌ | 召唤分身 |
| messaging | `messaging` | 2 | ✅ | 发送消息 |
| observing | `observing` | 2 | ✅ | 看图观察 |
| scheduling | `scheduling` | 2 | ✅ | 设置闹钟 |
| organizing | `organizing` | 2 | ✅ | 整理归档 |
| waiting | `waiting` | 2-3 | ✅ | 等待用户 |
| planning | `planning` | 2 | ✅ | 拆解任务 |
| multi_tasking | `multi_tasking` | 2-3 | ✅ | 多任务忙碌 |
| completed | `alert` / `happy` | 2-3 | ❌ | 完成提醒 |
| error | `sad` | 2 | ✅ | 错误/失败 |
| sleepy | `sleepy` | 2 | ✅ | 等待过久休眠 |

## 六、如何接入新状态

若殿下需要新增状态，需要两步：

**1. 扩展枚举** (`core/openclaw_bridge.py`):
```python
class OpenClawState(Enum):
    # 现有状态...
    READING = "reading"
    WRITING = "writing"
    CODING = "coding"
    # ...更多
```

**2. 添加写入方法**:
```python
def set_reading(self, message=None):
    self._write(OpenClawEvent(state=OpenClawState.READING, message=message))
```

**3. AGENTS.md 注入触发点**:
```python
# read工具调用前
pet.reading("正在读取文件...")

# write/edit工具调用前  
pet.writing("正在记录...")
```

**4. 宠物侧映射** (`core/float_window.py`):
```python
elif state == OpenClawState.READING:
    self.animator.play_animation("reading")
    self._show_work_bubble("📖 阅读中...")
```

---

殿下要扩展哪些状态？我直接改代码。