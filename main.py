import tkinter as tk
from core.data_manager import DataManager
from core.runtime_tracker import RuntimeTracker
from core.float_window import FloatWindow


class SimplePetApp:
    """简化版桌面宠物入口：无登录、无主页，直接启动浮窗"""

    DEFAULT_USER = "user"
    DEFAULT_PET = "像素小狗"

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()  # 隐藏主窗口
        self.root.title("Desktop Pixel Pet")

        # 核心服务
        self.dm = DataManager()
        self.tracker = RuntimeTracker(self.dm)

        # 确保默认用户存在
        self._ensure_default_user()

        # 获取第一个可用宠物
        pets_cfg = self.dm.get_pets()
        pet_name = self._pick_default_pet(pets_cfg)

        if not pet_name:
            print("错误：没有可用宠物")
            self.root.destroy()
            return

        frames_path = pets_cfg[pet_name].get("frames", "")

        # 直接启动悬浮窗（内部会自动启动 tracker）
        self.float_window = FloatWindow(
            root=self.root,
            username=self.DEFAULT_USER,
            pet_frames_path=frames_path,
            tracker=self.tracker,
            data_manager=self.dm,
            on_back_home=None,
            on_change_pet=None,
            on_switched_pet=None,
        )

        # 绑定关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _ensure_default_user(self) -> None:
        """创建默认用户（如果不存在），解锁默认宠物"""
        user = self.dm.get_user(self.DEFAULT_USER)
        if user is not None:
            return

        pets_cfg = self.dm.get_pets()
        default_pet = self._pick_default_pet(pets_cfg)
        unlocked = [default_pet] if default_pet else []

        self.dm.upsert_user(self.DEFAULT_USER, {
            "password_hash": "",
            "unlocked_pets": unlocked,
            "inventory": {},
            "total_run_time": 0,
            "pet_run_time": {},
            "settings": {}
        })

    def _pick_default_pet(self, pets_cfg: dict) -> str:
        """选择默认宠物：优先默认，否则第一个"""
        if self.DEFAULT_PET in pets_cfg:
            return self.DEFAULT_PET
        if pets_cfg:
            return list(pets_cfg.keys())[0]
        return ""

    def _on_close(self) -> None:
        """退出清理"""
        if self.float_window:
            try:
                self.float_window.close()
            except Exception:
                pass
        try:
            self.tracker.stop()
        except Exception:
            pass
        try:
            self.dm.stop()
        except Exception:
            pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    app = SimplePetApp()
    app.run()


if __name__ == "__main__":
    main()
