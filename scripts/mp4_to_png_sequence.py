#!/usr/bin/env python3
"""
mp4_to_png_sequence.py - MP4视频 → 透明底PNG序列（一次性处理工具）

用法:
    python3 mp4_to_png_sequence.py <input.mp4> <output_dir/> [--bg-color R G B] [--tolerance 30]

说明:
    - MP4本身不支持透明通道，此工具通过色键(Chroma Key)抠掉纯色背景
    - 最佳方案：直接从AE/Pr导出PNG序列（带透明），跳过此步骤
    - 如果视频背景是纯色（绿幕/蓝幕/黑底），可用此脚本处理

示例:
    # 绿幕抠图
    python3 mp4_to_png_sequence.py idle.mp4 idle/ --bg-color 0 255 0 --tolerance 40

    # 黑底抠图
    python3 mp4_to_png_sequence.py thinking.mp4 thinking/ --bg-color 0 0 0 --tolerance 20
"""

import sys
import os
import argparse


def parse_args():
    parser = argparse.ArgumentParser(description="MP4 → 透明PNG序列")
    parser.add_argument("input", help="输入MP4文件路径")
    parser.add_argument("output_dir", help="输出PNG序列目录")
    parser.add_argument("--bg-color", nargs=3, type=int, default=[0, 255, 0],
                        help="背景色RGB值，默认绿幕 [0,255,0]")
    parser.add_argument("--tolerance", type=int, default=30,
                        help="色键容差，越大抠得越狠，默认30")
    parser.add_argument("--feather", type=int, default=2,
                        help="边缘羽化像素，默认2")
    return parser.parse_args()


def process_video(input_path: str, output_dir: str, bg_color: tuple, tolerance: int, feather: int):
    try:
        import cv2
        import numpy as np
    except ImportError:
        print("❌ 需要OpenCV: pip install opencv-python")
        sys.exit(1)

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
    print(f"🎨 色键: RGB({bg_color[0]},{bg_color[1]},{bg_color[2]}), 容差={tolerance}")

    bg_bgr = (bg_color[2], bg_color[1], bg_color[0])  # OpenCV用BGR

    frame_idx = 0
    saved = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # 色键抠图
        # 计算每个像素与背景色的距离
        diff = np.abs(frame.astype(np.int16) - np.array(bg_bgr, dtype=np.int16))
        dist = np.sqrt(np.sum(diff ** 2, axis=2))

        # 生成mask: 距离小于容差的是背景(0)，否则是前景(255)
        mask = np.where(dist < tolerance, 0, 255).astype(np.uint8)

        # 边缘羽化（高斯模糊mask）
        if feather > 0:
            mask = cv2.GaussianBlur(mask, (feather * 2 + 1, feather * 2 + 1), 0)

        # 创建RGBA输出
        b, g, r = cv2.split(frame)
        rgba = cv2.merge([b, g, r, mask])

        # 保存
        out_name = f"{frame_idx:04d}.png"
        out_path = os.path.join(output_dir, out_name)
        cv2.imwrite(out_path, rgba)
        saved += 1

        frame_idx += 1
        if frame_idx % 30 == 0 or frame_idx == total:
            print(f"   处理中... {frame_idx}/{total} ({frame_idx*100//total}%)", end="\r")

    cap.release()
    print(f"\n✅ 完成！已保存 {saved} 帧到 {output_dir}/")
    print(f"💡 提示: 如果边缘有杂色，调低 --tolerance；如果抠不干净，调高 --tolerance")
    print(f"💡 如果背景不是纯色，此工具无效，请从源软件重新导出PNG序列")


if __name__ == "__main__":
    args = parse_args()
    process_video(
        args.input,
        args.output_dir,
        tuple(args.bg_color),
        args.tolerance,
        args.feather
    )
