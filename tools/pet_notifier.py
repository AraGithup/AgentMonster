#!/usr/bin/env python3
"""
OpenClaw → Pixel Pet 状态同步工具

使用方法（在OpenClaw session中）:
    from tools.pet_notifier import pet
    pet.thinking("正在分析数据...")
    pet.tool_call("web_search", "搜索股票信息")
    pet.completed("分析完成！")

或者直接命令行:
    python tools/pet_notifier.py thinking "正在思考..."
    python tools/pet_notifier.py completed "任务完成！"
"""

import sys
import os

# 确保能导入core模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.openclaw_bridge import OpenClawStateWriter, notify_pet_state


class PetNotifier:
    """便捷的宠物状态通知器"""
    
    def __init__(self):
        self._writer = OpenClawStateWriter()
        
    def thinking(self, message: str = "思考中..."):
        """通知宠物：大模型正在思考"""
        self._writer.set_thinking(message)
        
    def tool_call(self, tool_name: str, message: str = None):
        """通知宠物：正在调用工具"""
        self._writer.set_tool_call(tool_name, message)
        
    def skill(self, skill_name: str, message: str = None):
        """通知宠物：正在使用技能"""
        self._writer.set_skill(skill_name, message)
        
    def executing(self, command: str, message: str = None):
        """通知宠物：正在执行命令"""
        self._writer.set_executing(command, message)
        
    def reading(self, message: str = "阅读中..."):
        """通知宠物：正在读取文件/图片"""
        self._writer.set_reading(message)
        
    def writing(self, message: str = "记录中..."):
        """通知宠物：正在写入/编辑文件"""
        self._writer.set_writing(message)
        
    def waiting(self, message: str = "等待中..."):
        """通知宠物：等待用户回复"""
        self._writer.set_waiting(message)
        
    def completed(self, message: str = "任务完成！"):
        """通知宠物：任务完成"""
        self._writer.set_completed(message)
        
    def error(self, message: str = "发生错误"):
        """通知宠物：出错了"""
        self._writer.set_error(message)
        
    def idle(self, message: str = None):
        """通知宠物：空闲状态"""
        self._writer.set_idle(message)


# 全局单例
pet = PetNotifier()


if __name__ == "__main__":
    # 命令行模式
    if len(sys.argv) < 2:
        print("用法: python pet_notifier.py <state> [message]")
        print("  state: thinking | tool_call | skill | executing | completed | error | idle")
        sys.exit(1)
        
    state = sys.argv[1]
    message = sys.argv[2] if len(sys.argv) > 2 else None
    
    if state == "thinking":
        pet.thinking(message or "思考中...")
    elif state == "tool_call":
        pet.tool_call(sys.argv[2] if len(sys.argv) > 2 else "tool", 
                     sys.argv[3] if len(sys.argv) > 3 else None)
    elif state == "skill":
        pet.skill(sys.argv[2] if len(sys.argv) > 2 else "skill",
                 sys.argv[3] if len(sys.argv) > 3 else None)
    elif state == "executing":
        pet.executing(sys.argv[2] if len(sys.argv) > 2 else "command",
                     sys.argv[3] if len(sys.argv) > 3 else None)
    elif state == "completed":
        pet.completed(message or "任务完成！")
    elif state == "error":
        pet.error(message or "发生错误")
    elif state == "idle":
        pet.idle(message)
    elif state == "reading":
        pet.reading(message or "阅读中...")
    elif state == "writing":
        pet.writing(message or "记录中...")
    elif state == "waiting":
        pet.waiting(message or "等待中...")
    else:
        print(f"未知状态: {state}")
        sys.exit(1)
        
    print(f"✅ 已通知宠物: {state}")
