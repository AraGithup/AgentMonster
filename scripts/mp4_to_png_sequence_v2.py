#!/usr/bin/env python3
"""
mp4_to_png_sequence_v2.py - MP4视频 → 透明底PNG序列（泛洪填充版）

改进点：从画面边缘开始泛洪填充，只去掉与外部连通的背景区域，
保留被轮廓线隔离的内部白色内容（如眼白）。

用法:
    python3 mp4_to_png_sequence_v2.py <input.mp4> <output_dir/> [--tolerance 30]

说明:
    - 自动检测画面边缘背景色（通常是白色/黑色）
    - 从四角开始泛洪填充，只去掉与外部连通的背景
    - 被黑色轮廓线包围的内部白色区域会被保留
"""

import sys
import os
import argparse
from PIL import Image
import numpy as np


def parse_args():
    parser = argparse.ArgumentParser(description="MP4 → 透明PNG序列（泛洪填充版）")
    parser.add_argument("input", help="输入MP4文件路径")
    parser.add_argument("output_dir", help="输出PNG序列目录")
    parser.add_argument("--tolerance", type=int, default=30,
                        help="背景色容差，默认30")
    parser.add_argument("--bg-color", nargs=3, type=int, default=None,
                        help="强制指定背景色RGB，默认自动检测")
    parser.add_argument("--sample-frames", type=int, default=10,
                        help="用于检测背景色的采样帧数，默认10")
    return parser.parse_args()


def detect_background_color(video_path: str, sample_count: int = 10) -> tuple:
    """自动检测视频背景色（取边缘像素的众数）"""
    import cv2
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频: {video_path}")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    sample_indices = [int(i * total_frames / sample_count) for i in range(sample_count)]

    edge_pixels = []
    for idx in sample_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret:
            continue
        h, w = frame.shape[:2]
        # 收集边缘像素（上下左右各5像素条带）
        edge_pixels.extend(frame[0:5, :, :].reshape(-1, 3).tolist())
        edge_pixels.extend(frame[h-5:h, :, :].reshape(-1, 3).tolist())
        edge_pixels.extend(frame[:, 0:5, :].reshape(-1, 3).tolist())
        edge_pixels.extend(frame[:, w-5:w, :].reshape(-1, 3).tolist())

    cap.release()

    if not edge_pixels:
        return (255, 255, 255)  # 默认白色

    # 找众数（最常见的颜色）
    from collections import Counter
    pixel_tuples = [tuple(p) for p in edge_pixels]
    most_common = Counter(pixel_tuples).most_common(1)[0][0]
    return most_common  # BGR格式


def flood_fill_transparent(img: Image.Image, bg_color: tuple, tolerance: int) -> Image.Image:
    """泛洪填充：从边缘开始，将连通的背景区域设为透明"""
    img = img.convert("RGBA")
    pixels = np.array(img)
    h, w = pixels.shape[:2]

    bg_r, bg_g, bg_b = bg_color

    # 创建透明mask（True=透明）
    transparent = np.zeros((h, w), dtype=bool)

    # BFS泛洪填充从四角开始
    from collections import deque
    queue = deque()

    # 添加所有边缘像素作为种子点
    seeds = set()
    for x in range(w):
        seeds.add((x, 0))
        seeds.add((x, h-1))
    for y in range(h):
        seeds.add((0, y))
        seeds.add((w-1, y))

    for x, y in seeds:
        if not transparent[y, x]:
            queue.append((x, y))

    visited = np.zeros((h, w), dtype=bool)

    while queue:
        x, y = queue.popleft()
        if visited[y, x]:
            continue
        visited[y, x] = True

        # 检查当前像素是否是背景色（在容差范围内）
        r, g, b, a = pixels[y, x]
        dist = abs(int(r) - bg_r) + abs(int(g) - bg_g) + abs(int(b) - bg_b)

        if dist <= tolerance * 3:  # 容差放大3倍（RGB各通道之和）
            transparent[y, x] = True
            # 向4个方向扩展
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and not visited[ny, nx]:
                    queue.append((nx, ny))

    # 应用透明
    pixels[transparent, 3] = 0

    return Image.fromarray(pixels, "RGBA")


def process_video(input_path: str, output_dir: str, bg_color: tuple, tolerance: int):
    import cv2

    if not os.path.isfile(input_path):
        print(f"❌ 文件不存在: {input_path}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print(f"❌ 无法打开视频: {input_path}")
        sys.exit(1)

    fps = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"📹 视频信息: {w}x{h} @ {fps:.1f}fps, {total}帧")
    print(f"🎨 背景色: RGB({bg_color[0]},{bg_color[1]},{bg_color[2]}), 容差={tolerance}")
    print(f"🖼️  使用泛洪填充，保留被轮廓隔离的内部白色...")

    frame_idx = 0
    saved = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # OpenCV BGR → PIL RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb_frame)

        # 泛洪填充抠背景
        result = flood_fill_transparent(pil_img, bg_color, tolerance)

        # 保存
        out_name = f"{frame_idx:04d}.png"
        out_path = os.path.join(output_dir, out_name)
        result.save(out_path)
        saved += 1

        frame_idx += 1
        if frame_idx % 30 == 0 or frame_idx == total:
            print(f"   处理中... {frame_idx}/{total} ({frame_idx*100//total}%)", end="\r")

    cap.release()
    print(f"\n✅ 完成！已保存 {saved} 帧到 {output_dir}/")
    print(f"💡 如果边缘背景没抠干净，增加 --tolerance")
    print(f"💡 如果内部白色被误抠，减小 --tolerance")


if __name__ == "__main__":
    args = parse_args()

    # 检测或指定背景色
    if args.bg_color:
        bg = tuple(args.bg_color)
    else:
        print("🔍 自动检测背景色...")
        bg_bgr = detect_background_color(args.input, args.sample_frames)
        # BGR → RGB
        bg = (bg_bgr[2], bg_bgr[1], bg_bgr[0])
        print(f"   检测到背景色: RGB{bg}")

    process_video(args.input, args.output_dir, bg, args.tolerance)
