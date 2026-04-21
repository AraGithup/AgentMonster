"""OpenClaw状态桥接器 - 让宠物感知AI工作状态"""
import json
import os
import time
import threading
from typing import Callable, Optional, Dict, Any
from dataclasses import dataclass, asdict
from enum import Enum


class OpenClawState(Enum):
    """OpenClaw工作状态"""
    IDLE = "idle"           # 空闲
    THINKING = "thinking"   # 大模型生成中
    TOOL_CALL = "tool_call" # 调用工具/技能
    EXECUTING = "executing" # 执行命令
    COMPLETED = "completed" # 完成提醒
    ERROR = "error"         # 错误状态
    READING = "reading"     # 读取文件/图片
    WRITING = "writing"     # 写入/编辑文件
    WAITING = "waiting"     # 等待用户回复


@dataclass
class OpenClawEvent:
    """OpenClaw状态事件"""
    state: OpenClawState
    tool_name: Optional[str] = None   # 具体工具/技能名
    skill_name: Optional[str] = None  # 技能名
    duration_ms: int = 0              # 已持续时间
    message: Optional[str] = None     # 附加信息
    timestamp: float = 0.0            # 事件时间戳
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "state": self.state.value,
            "tool_name": self.tool_name,
            "skill_name": self.skill_name,
            "duration_ms": self.duration_ms,
            "message": self.message,
            "timestamp": self.timestamp
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OpenClawEvent":
        return cls(
            state=OpenClawState(data.get("state", "idle")),
            tool_name=data.get("tool_name"),
            skill_name=data.get("skill_name"),
            duration_ms=data.get("duration_ms", 0),
            message=data.get("message"),
            timestamp=data.get("timestamp", time.time())
        )


class OpenClawStateListener:
    """
    OpenClaw状态监听器
    
    监听 ~/.openclaw/workspace/.pet_state.json 文件变化
    将OpenClaw的工作状态同步给桌面宠物
    """
    
    DEFAULT_STATE_FILE = os.path.expanduser("~/.openclaw/workspace/.pet_state.json")
    POLL_INTERVAL_MS = 150  # 轮询间隔，毫秒
    
    def __init__(self, state_file: Optional[str] = None):
        self.state_file = state_file or self.DEFAULT_STATE_FILE
        self.last_mtime: float = 0
        self.last_state: Optional[OpenClawEvent] = None
        self.callbacks: list[Callable[[OpenClawEvent], None]] = []
        self._running: bool = False
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()
        
        # 确保状态文件目录存在
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        
    def on_state_change(self, callback: Callable[[OpenClawEvent], None]):
        """注册状态变化回调"""
        self.callbacks.append(callback)
        
    def remove_callback(self, callback: Callable[[OpenClawEvent], None]):
        """移除回调"""
        if callback in self.callbacks:
            self.callbacks.remove(callback)
            
    def start(self):
        """开始监听"""
        with self._lock:
            if self._running:
                return
            self._running = True
        self._schedule_poll()
        
    def stop(self):
        """停止监听"""
        with self._lock:
            self._running = False
            if self._timer:
                self._timer.cancel()
                self._timer = None
                
    def _schedule_poll(self):
        """调度下一次轮询"""
        if not self._running:
            return
        self._poll()
        self._timer = threading.Timer(
            self.POLL_INTERVAL_MS / 1000.0, 
            self._schedule_poll
        )
        self._timer.daemon = True
        self._timer.start()
        
    def _poll(self):
        """轮询检查状态文件"""
        try:
            if not os.path.exists(self.state_file):
                return
                
            mtime = os.path.getmtime(self.state_file)
            
            # 文件有更新
            if mtime > self.last_mtime:
                self.last_mtime = mtime
                
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                event = OpenClawEvent.from_dict(data)
                
                # 状态确实变化了才通知
                if (self.last_state is None or 
                    self.last_state.state != event.state or
                    self.last_state.tool_name != event.tool_name):
                    
                    self.last_state = event
                    self._notify(event)
                    
        except json.JSONDecodeError:
            # JSON解析错误，忽略
            pass
        except Exception as e:
            # 其他错误，打印但不中断
            print(f"[OpenClawBridge] 读取状态失败: {e}")
            
    def _notify(self, event: OpenClawEvent):
        """通知所有回调"""
        for cb in self.callbacks:
            try:
                cb(event)
            except Exception as e:
                print(f"[OpenClawBridge] 回调执行失败: {e}")
                
    def get_current_state(self) -> Optional[OpenClawEvent]:
        """获取当前状态"""
        return self.last_state


class OpenClawStateWriter:
    """
    OpenClaw状态写入器
    
    供OpenClaw侧调用，将工作状态写入文件
    使用示例:
        writer = OpenClawStateWriter()
        writer.set_thinking("正在分析股票数据...")
        writer.set_tool_call("web_search", "搜索贵州茅台")
        writer.set_completed("分析完成！")
    """
    
    DEFAULT_STATE_FILE = os.path.expanduser("~/.openclaw/workspace/.pet_state.json")
    
    def __init__(self, state_file: Optional[str] = None):
        self.state_file = state_file or self.DEFAULT_STATE_FILE
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        self._start_time: Optional[float] = None
        
    def _write(self, event: OpenClawEvent):
        """写入状态文件"""
        try:
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(event.to_dict(), f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[OpenClawBridge] 写入状态失败: {e}")
            
    def _calc_duration(self) -> int:
        """计算持续时间（毫秒）"""
        if self._start_time is None:
            return 0
        return int((time.time() - self._start_time) * 1000)
        
    def set_idle(self, message: Optional[str] = None):
        """设置空闲状态"""
        self._start_time = None
        self._write(OpenClawEvent(
            state=OpenClawState.IDLE,
            message=message
        ))
        
    def set_thinking(self, message: Optional[str] = None):
        """设置思考状态（大模型生成中）"""
        if self._start_time is None:
            self._start_time = time.time()
        self._write(OpenClawEvent(
            state=OpenClawState.THINKING,
            message=message,
            duration_ms=self._calc_duration()
        ))
        
    def set_tool_call(self, tool_name: str, message: Optional[str] = None):
        """设置工具调用状态"""
        if self._start_time is None:
            self._start_time = time.time()
        self._write(OpenClawEvent(
            state=OpenClawState.TOOL_CALL,
            tool_name=tool_name,
            message=message,
            duration_ms=self._calc_duration()
        ))
        
    def set_skill(self, skill_name: str, message: Optional[str] = None):
        """设置技能调用状态"""
        if self._start_time is None:
            self._start_time = time.time()
        self._write(OpenClawEvent(
            state=OpenClawState.TOOL_CALL,
            skill_name=skill_name,
            message=message,
            duration_ms=self._calc_duration()
        ))
        
    def set_executing(self, command: str, message: Optional[str] = None):
        """设置命令执行状态"""
        if self._start_time is None:
            self._start_time = time.time()
        self._write(OpenClawEvent(
            state=OpenClawState.EXECUTING,
            tool_name="exec",
            message=message or f"执行: {command}",
            duration_ms=self._calc_duration()
        ))
        
    def set_completed(self, message: Optional[str] = "任务完成！"):
        """设置完成状态"""
        duration = self._calc_duration()
        self._start_time = None
        self._write(OpenClawEvent(
            state=OpenClawState.COMPLETED,
            message=message,
            duration_ms=duration
        ))
        
    def set_error(self, error_message: str):
        """设置错误状态"""
        self._start_time = None
        self._write(OpenClawEvent(
            state=OpenClawState.ERROR,
            message=error_message
        ))
        
    def set_reading(self, message: Optional[str] = None):
        """设置阅读状态（读取文件/图片）"""
        if self._start_time is None:
            self._start_time = time.time()
        self._write(OpenClawEvent(
            state=OpenClawState.READING,
            message=message,
            duration_ms=self._calc_duration()
        ))
        
    def set_writing(self, message: Optional[str] = None):
        """设置写作状态（写入/编辑文件）"""
        if self._start_time is None:
            self._start_time = time.time()
        self._write(OpenClawEvent(
            state=OpenClawState.WRITING,
            message=message,
            duration_ms=self._calc_duration()
        ))
        
    def set_waiting(self, message: Optional[str] = None):
        """设置等待状态（等待用户回复）"""
        self._start_time = None
        self._write(OpenClawEvent(
            state=OpenClawState.WAITING,
            message=message
        ))


# 快捷函数，供OpenClaw直接调用
def notify_pet_state(state: str, **kwargs):
    """
    快捷函数：通知宠物状态变化
    
    使用:
        from core.openclaw_bridge import notify_pet_state
        notify_pet_state("thinking", message="正在思考...")
        notify_pet_state("tool_call", tool_name="web_search")
        notify_pet_state("completed", message="完成！")
    """
    writer = OpenClawStateWriter()
    
    if state == "idle":
        writer.set_idle(kwargs.get("message"))
    elif state == "thinking":
        writer.set_thinking(kwargs.get("message"))
    elif state == "tool_call":
        writer.set_tool_call(kwargs.get("tool_name", ""), kwargs.get("message"))
    elif state == "skill":
        writer.set_skill(kwargs.get("skill_name", ""), kwargs.get("message"))
    elif state == "executing":
        writer.set_executing(kwargs.get("command", ""), kwargs.get("message"))
    elif state == "completed":
        writer.set_completed(kwargs.get("message"))
    elif state == "error":
        writer.set_error(kwargs.get("message", "发生错误"))
    elif state == "reading":
        writer.set_reading(kwargs.get("message"))
    elif state == "writing":
        writer.set_writing(kwargs.get("message"))
    elif state == "waiting":
        writer.set_waiting(kwargs.get("message"))
