import random
from typing import List, Tuple, Dict, Optional

from PIL import Image, ImageTk

try:
    import pygame
except Exception as e:  # pragma: no cover
    pygame = None

from .assets_loader import AssetsLoader


class PetAnimator:
    """桌宠动画器：管理帧动画、交互动作与 Tkinter 图像转换
    
    支持多动画序列（idle/thinking/working/alert等）
    
    使用：
        pa = PetAnimator(frames_path)
        pa.play_animation("thinking")  # 切换到思考动画
        img = pa.get_tk_image()        # 当前帧转 Tk Image
        pa.next_frame()                # 切换到下一帧
        pa.interact_random()           # 触发随机互动动作
    """

    def __init__(self, frames_path: str, scale: int = 4) -> None:
        if pygame is None:
            raise RuntimeError("未检测到 pygame，请先安装：pip install pygame")
        pygame.init()
        self.scale = scale
        self.loader = AssetsLoader()
        self.raw_w, self.raw_h, frames_rgba = self.loader.load_frames(frames_path)
        self.frames: List["pygame.Surface"] = self.loader.to_surfaces(frames_rgba)
        
        # 帧名到索引的映射
        self._frame_names: Dict[str, int] = {}
        # 从JSON读取帧名（如果存在）
        self._load_frame_names(frames_path)
        
        # 动画序列定义
        self.animations: Dict[str, Dict] = self._build_default_animations()
        
        # 当前动画状态
        self._current_anim = "idle"
        self._anim_frame_idx = 0  # 当前动画序列中的帧索引
        self._frame_counter = 0   # 帧计数器，控制播放速度
        self._state = "idle"
        
        # 互动叠加效果
        self._interact_ticks = 0
        
        # 完成提醒的特殊计时
        self._alert_ticks = 0

    def _load_frame_names(self, frames_path: str):
        """从JSON文件加载帧名称映射"""
        import json
        import os
        if os.path.exists(frames_path):
            try:
                with open(frames_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                frames_def = data.get("frames", [])
                for i, fr in enumerate(frames_def):
                    name = fr.get("name", f"frame_{i}")
                    self._frame_names[name] = i
            except Exception:
                pass
                
    def _build_default_animations(self) -> Dict[str, Dict]:
        """构建默认动画序列"""
        # 如果有命名帧，使用它们；否则按索引
        anim_defs = {
            "idle": {
                "frames": ["idle1", "idle2"] if "idle1" in self._frame_names else [0, 1],
                "fps": 4,
                "loop": True
            },
            "thinking": {
                "frames": ["thinking1", "thinking2", "thinking3"] if "thinking1" in self._frame_names else [0, 1, 0],
                "fps": 3,
                "loop": True
            },
            "working": {
                "frames": ["working1", "working2"] if "working1" in self._frame_names else [0, 1, 0, 1],
                "fps": 6,
                "loop": True
            },
            "typing": {
                "frames": ["typing1", "typing2", "typing3"] if "typing1" in self._frame_names else [0, 1, 0, 1],
                "fps": 8,
                "loop": True
            },
            "alert": {
                "frames": ["alert1", "alert2"] if "alert1" in self._frame_names else [0, 1, 0, 1, 0, 1],
                "fps": 8,
                "loop": False,
                "on_complete": "idle"
            },
            "happy": {
                "frames": ["happy1", "happy2"] if "happy1" in self._frame_names else [0, 1, 0],
                "fps": 6,
                "loop": False,
                "on_complete": "idle"
            },
            "sad": {
                "frames": ["sad1", "sad2"] if "sad1" in self._frame_names else [0, 1],
                "fps": 3,
                "loop": True
            },
            "sleepy": {
                "frames": ["sleepy1", "sleepy2"] if "sleepy1" in self._frame_names else [0, 1, 1, 1],
                "fps": 2,
                "loop": True
            }
        }
        return anim_defs
        
    def load_animations(self, animations: Dict[str, Dict]):
        """从外部加载动画定义（覆盖默认）"""
        self.animations.update(animations)
        
    def play_animation(self, anim_name: str) -> bool:
        """切换到指定动画序列"""
        if anim_name in self.animations:
            self._current_anim = anim_name
            self._anim_frame_idx = 0
            self._frame_counter = 0
            self._alert_ticks = 0
            return True
        return False
        
    def get_current_animation(self) -> str:
        """获取当前动画名"""
        return self._current_anim

    @property
    def w(self) -> int:
        return self.raw_w * self.scale

    @property
    def h(self) -> int:
        return self.raw_h * self.scale

    def next_frame(self) -> None:
        """前进到下一帧，支持动画序列"""
        if not self.frames:
            return
            
        anim = self.animations.get(self._current_anim, self.animations.get("idle", {}))
        frame_list = anim.get("frames", [0, 1])
        fps = anim.get("fps", 4)
        loop = anim.get("loop", True)
        
        # 计算帧间隔（主循环120ms，fps=4表示每30ms一帧，即每0.25tick换帧）
        frame_interval = max(1, int(8 / fps))  # 120ms tick下的间隔
        
        self._frame_counter += 1
        if self._frame_counter < frame_interval:
            # 还不到切换帧的时候，只做互动叠加
            if self._interact_ticks > 0:
                idx = self._resolve_frame_index(frame_list[self._anim_frame_idx])
                self._apply_interact_overlay(self.frames[idx])
                self._interact_ticks -= 1
            return
            
        self._frame_counter = 0
        
        # 前进动画序列
        self._anim_frame_idx += 1
        if self._anim_frame_idx >= len(frame_list):
            if loop:
                self._anim_frame_idx = 0
            else:
                # 非循环动画结束，检查是否有后续动画
                self._anim_frame_idx = len(frame_list) - 1
                on_complete = anim.get("on_complete")
                if on_complete and on_complete in self.animations:
                    self._current_anim = on_complete
                    self._anim_frame_idx = 0
                    
        # 应用互动叠加
        if self._interact_ticks > 0:
            idx = self._resolve_frame_index(frame_list[self._anim_frame_idx])
            self._apply_interact_overlay(self.frames[idx])
            self._interact_ticks -= 1
            
    def _resolve_frame_index(self, frame_ref) -> int:
        """解析帧引用为实际索引"""
        if isinstance(frame_ref, int):
            return frame_ref % len(self.frames)
        if isinstance(frame_ref, str) and frame_ref in self._frame_names:
            return self._frame_names[frame_ref]
        return 0

    def interact_random(self) -> None:
        """随机互动：摇尾、跳动、眨眼（以叠加像素效果实现）"""
        self._state = random.choice(["wag", "jump", "blink"])
        self._interact_ticks = random.randint(5, 12)

    def get_tk_image(self, outline_color: Tuple[int, int, int] = None) -> "ImageTk.PhotoImage":
        """将当前 Pygame Surface 转为 Tkinter 可用的 PhotoImage
        
        Args:
            outline_color: 可选 (R, G, B)，若提供则绘制像素轮廓
        """
        if not self.frames:
            img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
            return ImageTk.PhotoImage(img)
            
        # 获取当前动画帧
        anim = self.animations.get(self._current_anim, self.animations.get("idle", {}))
        frame_list = anim.get("frames", [0, 1])
        frame_idx = self._resolve_frame_index(frame_list[min(self._anim_frame_idx, len(frame_list)-1)])
        
        surf = self.frames[frame_idx]

        # 如果需要绘制轮廓
        if outline_color:
            # 创建 mask 并生成纯色图
            mask = pygame.mask.from_surface(surf)
            # 注意：setcolor 需要 (R, G, B, A)
            solid_surf = mask.to_surface(setcolor=(*outline_color, 255), unsetcolor=(0, 0, 0, 0))
            
            # 创建合成用的临时 Surface
            w, h = surf.get_size()
            temp_surf = pygame.Surface((w, h), pygame.SRCALPHA)
            
            # 上下左右偏移绘制纯色底（模拟膨胀效果）
            temp_surf.blit(solid_surf, (-1, 0))
            temp_surf.blit(solid_surf, (1, 0))
            temp_surf.blit(solid_surf, (0, -1))
            temp_surf.blit(solid_surf, (0, 1))
            
            # 叠加原图
            temp_surf.blit(surf, (0, 0))
            surf = temp_surf

        raw_str = pygame.image.tostring(surf, "RGBA", False)
        img = Image.frombytes("RGBA", (self.raw_w, self.raw_h), raw_str)
        
        if self.scale != 1:
            img = img.resize((self.w, self.h), Image.NEAREST)
            
        return ImageTk.PhotoImage(img)

    def _apply_interact_overlay(self, surf: "pygame.Surface") -> None:
        """在当前帧上应用互动叠加（示例：随机若干像素加亮）"""
        w, h = self.raw_w, self.raw_h
        for _ in range(30):
            x = random.randint(0, w - 1)
            y = random.randint(0, h - 1)
            r, g, b, a = surf.get_at((x, y))
            surf.set_at((x, y), (min(r + 10, 255), min(g + 10, 255), min(b + 10, 255), a))
