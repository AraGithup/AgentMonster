import os
import random
import json
from typing import List, Tuple, Dict, Optional

from PIL import Image, ImageTk, ImageDraw, ImageSequence

try:
    import pygame
except Exception:
    pygame = None


class PetAnimator:
    """桌宠动画器：支持 PNG序列 / GIF / JSON帧，统一播放接口，零额外依赖

    用法（PNG序列目录）：
        pa = PetAnimator("assets/pets/my_pet/")   # 目录含 idle/, thinking/ 子目录

    用法（GIF文件）：
        pa = PetAnimator("assets/pets/my_pet/")   # 目录含 idle.gif, thinking.gif...

    用法（JSON回退）：
        pa = PetAnimator("assets/pets/pixel_dog.json", scale=4)

    统一接口：
        pa.play_animation("thinking")
        pa.next_frame()
        img = pa.get_tk_image()
    """

    # ---- 初始化 ----

    def __init__(self, source_path: str, scale: int = 4) -> None:
        self.scale = scale
        self._source_path = source_path

        self.raw_w, self.raw_h = 32, 32

        self._current_anim = "idle"
        self._anim_frame_idx = 0
        self._frame_counter = 0
        self._state = "idle"
        self._interact_ticks = 0
        self._alert_ticks = 0
        self._once_mode = False  # 一次性播放模式
        self._once_then_anim = None

        self.animations: Dict[str, Dict] = {}

        # 视频模式（PNG序列/GIF）
        self._is_video_mode = False
        self._video_frames: Dict[str, List[Image.Image]] = {}
        self._video_durations: Dict[str, List[int]] = {}  # 每帧原始延迟(ms)

        # JSON回退
        self._json_frames: List = []
        self._frame_names: Dict[str, int] = {}

        if not self._try_load_videos(source_path):
            self._load_json_frames(source_path)

    # ---- 视频加载（PNG序列 / GIF）----

    def _try_load_videos(self, path: str) -> bool:
        """尝试加载 PNG序列/GIF。成功返回True，失败回退JSON"""
        videos: Dict[str, str] = {}   # anim_name -> file_or_dir_path
        anim_cfg: Dict[str, Dict] = {}
        base_dir = ""

        # 情况1：JSON配置含 "videos" 字段
        if path.endswith(".json") and os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                return False

            video_map = data.get("videos", {})
            anim_cfg = data.get("animations", {})
            size = data.get("size", [32, 32])
            self.raw_w, self.raw_h = int(size[0]), int(size[1])
            base_dir = os.path.dirname(path) or "."
            for name, video_path in video_map.items():
                full = os.path.join(base_dir, video_path) if not os.path.isabs(video_path) else video_path
                if os.path.exists(full):
                    videos[name] = full

        # 情况2：目录，扫描子目录（PNG序列）或GIF文件
        elif os.path.isdir(path):
            base_dir = path
            for anim_name in ["idle", "thinking", "working", "typing",
                              "alert", "happy", "sad", "sleepy", "reading", "error"]:
                # 优先找GIF
                gif_path = os.path.join(base_dir, f"{anim_name}.gif")
                if os.path.isfile(gif_path):
                    videos[anim_name] = gif_path
                    continue
                # 再找子目录（PNG序列）
                seq_dir = os.path.join(base_dir, anim_name)
                if os.path.isdir(seq_dir):
                    pngs = sorted([f for f in os.listdir(seq_dir) if f.lower().endswith(".png")])
                    if pngs:
                        videos[anim_name] = seq_dir

            # 从首个素材推断尺寸
            if videos:
                first = list(videos.values())[0]
                self._infer_size_from_file(first)

        if not videos:
            return False

        self._is_video_mode = True
        for name, filepath in videos.items():
            frames, durations = self._preload_media(filepath)
            if frames:
                self._video_frames[name] = frames
                self._video_durations[name] = durations
                if self.raw_w == 32 and self.raw_h == 32:
                    self.raw_w, self.raw_h = frames[0].width, frames[0].height

        if not self._video_frames:
            self._is_video_mode = False
            return False

        for name in self._video_frames:
            fcount = len(self._video_frames[name])
            durations = self._video_durations.get(name, [])
            cfg = anim_cfg.get(name, {})
            # 用实际帧延迟计算fps，或使用配置值
            avg_dur = sum(durations) / len(durations) if durations else 100
            inferred_fps = max(1, int(1000 / avg_dur))
            self.animations[name] = {
                "frames": list(range(fcount)),
                "fps": cfg.get("fps", inferred_fps),
                "loop": cfg.get("loop", True),
                "on_complete": cfg.get("on_complete", None),
            }
        return True

    def _infer_size_from_file(self, filepath: str) -> None:
        """从GIF或PNG序列首帧推断尺寸"""
        if filepath.endswith(".gif"):
            try:
                img = Image.open(filepath)
                self.raw_w, self.raw_h = img.width, img.height
            except Exception:
                pass
        elif os.path.isdir(filepath):
            pngs = sorted([f for f in os.listdir(filepath) if f.lower().endswith(".png")])
            if pngs:
                try:
                    img = Image.open(os.path.join(filepath, pngs[0]))
                    self.raw_w, self.raw_h = img.width, img.height
                except Exception:
                    pass

    def _preload_media(self, filepath: str) -> Tuple[List[Image.Image], List[int]]:
        """预加载：GIF逐帧或PNG序列目录，返回(帧列表, 延迟列表)"""
        if filepath.endswith(".gif"):
            return self._preload_gif(filepath)
        elif os.path.isdir(filepath):
            return self._preload_png_sequence(filepath)
        return [], []

    def _preload_gif(self, filepath: str) -> Tuple[List[Image.Image], List[int]]:
        """PIL读取GIF全部帧，保留原始帧延迟(ms)"""
        frames = []
        durations = []
        try:
            with Image.open(filepath) as gif:
                for frame in ImageSequence.Iterator(gif):
                    frames.append(frame.copy().convert("RGBA"))
                    # 保留原始帧延迟，默认100ms兜底
                    dur = frame.info.get('duration', 100)
                    durations.append(max(20, dur))  # 最低20ms避免过快
        except Exception as e:
            print(f"[PetAnimator] GIF加载失败: {e}")
        return frames, durations

    def _preload_png_sequence(self, dirpath: str) -> Tuple[List[Image.Image], List[int]]:
        """读取目录下所有PNG，按文件名排序，使用默认延迟"""
        frames = []
        durations = []
        pngs = sorted([f for f in os.listdir(dirpath) if f.lower().endswith(".png")])
        for name in pngs:
            try:
                img = Image.open(os.path.join(dirpath, name)).convert("RGBA")
                frames.append(img)
                durations.append(100)  # PNG默认100ms
            except Exception as e:
                print(f"[PetAnimator] PNG加载失败 {name}: {e}")
        return frames, durations

    # ---- JSON回退 ----

    def _load_json_frames(self, path: str) -> None:
        if pygame is None:
            raise RuntimeError("未检测到 pygame，请先安装：pip install pygame")
        pygame.init()

        from .assets_loader import AssetsLoader
        self.loader = AssetsLoader()
        self.raw_w, self.raw_h, frames_rgba = self.loader.load_frames(path)
        self._json_frames = self.loader.to_surfaces(frames_rgba)

        self._load_frame_names(path)
        self.animations = self._build_default_animations()

    def _load_frame_names(self, path: str) -> None:
        if not os.path.isfile(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for i, fr in enumerate(data.get("frames", [])):
                self._frame_names[fr.get("name", f"frame_{i}")] = i
        except Exception:
            pass

    def _build_default_animations(self) -> Dict[str, Dict]:
        anim_defs = {}
        default_names = {
            "idle": ["idle1", "idle2"],
            "thinking": ["thinking1", "thinking2", "thinking3"],
            "working": ["working1", "working2"],
            "typing": ["typing1", "typing2", "typing3"],
            "alert": ["alert1", "alert2"],
            "happy": ["happy1", "happy2"],
            "sad": ["sad1", "sad2"],
            "sleepy": ["sleepy1", "sleepy2"],
        }
        for name, candidates in default_names.items():
            frames = [c for c in candidates if c in self._frame_names]
            if not frames:
                frames = list(range(min(len(self._json_frames), len(candidates))))
            anim_defs[name] = {
                "frames": frames,
                "fps": {"idle": 4, "thinking": 3, "working": 6, "typing": 8,
                        "alert": 8, "happy": 6, "sad": 3, "sleepy": 2}[name],
                "loop": name not in ("alert", "happy"),
                "on_complete": "idle" if name in ("alert", "happy") else None,
            }
        return anim_defs

    # ---- 公共接口 ----

    def load_animations(self, animations: Dict[str, Dict]) -> None:
        self.animations.update(animations)

    def play_animation(self, anim_name: str) -> bool:
        if anim_name in self.animations:
            self._current_anim = anim_name
            self._anim_frame_idx = 0
            self._frame_counter = 0
            self._alert_ticks = 0
            return True
        return False

    def play_once_then(self, anim_name: str, then_anim: str = "idle") -> bool:
        """播放一次指定动画，播完自动切换到 then_anim（不循环）"""
        if anim_name not in self.animations:
            return False
        # 修改当前动画为 non-loop，播完回 then_anim
        self._current_anim = anim_name
        self._anim_frame_idx = 0
        self._frame_counter = 0
        self._alert_ticks = 0
        # 标记为非循环，播完后回 then_anim
        self._once_mode = True
        self._once_then_anim = then_anim
        return True

    def is_once_mode(self) -> bool:
        return getattr(self, '_once_mode', False)

    def next_frame(self) -> int:
        """推进到下一帧，返回下一帧应该等待的毫秒数"""
        if not self.animations:
            return 120

        anim = self.animations.get(self._current_anim, self.animations.get("idle", {}))
        frame_list = anim.get("frames", [0])
        loop = anim.get("loop", True)

        # 推进帧索引
        self._anim_frame_idx += 1
        if self._anim_frame_idx >= len(frame_list):
            if getattr(self, '_once_mode', False):
                # 一次性模式：播完最后一帧后切换到目标动画
                next_anim = self._once_then_anim
                self._current_anim = next_anim
                self._anim_frame_idx = 0
                self._once_mode = False
                self._once_then_anim = None
                # 递归计算新动画的延迟
                return self.next_frame()
            elif loop:
                self._anim_frame_idx = 0
            else:
                self._anim_frame_idx = len(frame_list) - 1

        if self._interact_ticks > 0:
            self._interact_ticks -= 1

        # 计算下一帧延迟
        if self._is_video_mode:
            durations = self._video_durations.get(self._current_anim, [])
            idx = min(self._anim_frame_idx, len(durations) - 1)
            return durations[idx] if durations else 100
        else:
            # JSON 像素帧使用 fps
            fps = anim.get("fps", 4)
            return max(16, int(1000 / fps))

    def get_current_animation(self) -> str:
        return self._current_anim

    @property
    def w(self) -> int:
        return int(self.raw_w * self.scale)

    @property
    def h(self) -> int:
        return int(self.raw_h * self.scale)

    def _resolve_frame_index(self, frame_ref) -> int:
        if isinstance(frame_ref, int):
            return frame_ref % max(len(self._json_frames), 1)
        if isinstance(frame_ref, str) and frame_ref in self._frame_names:
            return self._frame_names[frame_ref]
        return 0

    def interact_random(self) -> None:
        self._state = random.choice(["wag", "jump", "blink"])
        self._interact_ticks = random.randint(5, 12)

    # ---- 图像输出 ----

    def get_tk_image(self, outline_color: Optional[Tuple[int, int, int]] = None, master=None) -> "ImageTk.PhotoImage":
        img = self._get_current_pil_image()
        if outline_color:
            img = self._apply_outline(img, outline_color)
        if self.scale != 1 and img.size != (self.w, self.h):
            img = img.resize((self.w, self.h), Image.NEAREST)
        return ImageTk.PhotoImage(img, master=master)

    def _get_current_pil_image(self) -> Image.Image:
        anim = self.animations.get(self._current_anim, self.animations.get("idle", {}))
        frame_list = anim.get("frames", [0])
        if not frame_list:
            return Image.new("RGBA", (self.raw_w, self.raw_h), (0, 0, 0, 0))

        idx = min(self._anim_frame_idx, len(frame_list) - 1)
        actual = frame_list[idx]

        if self._is_video_mode:
            video_frames = self._video_frames.get(self._current_anim, [])
            if isinstance(actual, int) and actual < len(video_frames):
                return video_frames[actual].copy()
            return Image.new("RGBA", (self.raw_w, self.raw_h), (0, 0, 0, 0))

        frame_idx = self._resolve_frame_index(actual)
        if 0 <= frame_idx < len(self._json_frames):
            surf = self._json_frames[frame_idx]
            raw_str = pygame.image.tostring(surf, "RGBA", False)
            return Image.frombytes("RGBA", (self.raw_w, self.raw_h), raw_str)

        return Image.new("RGBA", (self.raw_w, self.raw_h), (0, 0, 0, 0))

    def _apply_outline(self, img: Image.Image, color: Tuple[int, int, int]) -> Image.Image:
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        r, g, b, a = img.split()
        mask = a.point(lambda x: 255 if x > 10 else 0)
        w, h = img.size
        outline = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(outline)
        cr, cg, cb = color
        for y in range(h):
            for x in range(w):
                if mask.getpixel((x, y)) > 0:
                    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and mask.getpixel((nx, ny)) == 0:
                            dr.point((nx, ny), fill=(cr, cg, cb, 255))
        return Image.alpha_composite(outline, img)

    @property
    def is_video_mode(self) -> bool:
        return self._is_video_mode
