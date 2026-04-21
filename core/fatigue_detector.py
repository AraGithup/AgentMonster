"""疲劳检测器占位模块 - macOS兼容性适配

原项目包含疲劳检测功能（摄像头+CV），macOS上可能依赖复杂。
此占位模块保持接口兼容，但功能禁用。
"""


class FatigueDetector:
    """疲劳检测器（占位实现）"""
    
    STATUS_NORMAL = "normal"
    STATUS_FATIGUE = "fatigue"
    STATUS_NO_FACE = "no_face"
    
    def __init__(self):
        self._running = False
        self._status = self.STATUS_NORMAL
        
    def start(self):
        """启动检测（占位）"""
        self._running = True
        
    def stop(self):
        """停止检测"""
        self._running = False
        
    def get_status(self):
        """获取当前状态"""
        return self._status
