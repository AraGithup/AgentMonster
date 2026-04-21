#!/usr/bin/env python3
"""
pixel_pet_frame_generator.py - 基于现有宠物idle帧自动生成新状态帧

用法:
    python3 pixel_pet_frame_generator.py <input_json> [output_json]
    python3 pixel_pet_frame_generator.py --batch <pets_dir/>

修复版: 正确的元素位置、避免帧污染、更明显的状态指示
"""

import json
import sys
import os
import copy


def load_pet_json(path: str) -> dict:
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_pet_json(path: str, data: dict):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def clone_frame(frame: dict) -> dict:
    """深拷贝一帧，避免污染原始帧"""
    return {
        "name": frame.get("name", ""),
        "pixels": copy.deepcopy(frame["pixels"])
    }


def get_bounding_box(pixels: list, body_colors: list) -> tuple:
    """获取宠物主体包围盒 (min_x, min_y, max_x, max_y)"""
    positions = []
    for y, row in enumerate(pixels):
        for x, color in enumerate(row):
            if color in body_colors:
                positions.append((x, y))
    if not positions:
        return (0, 0, len(pixels[0])-1, len(pixels)-1)
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    return (min(xs), min(ys), max(xs), max(ys))


def find_pixels(pixels: list, target_colors: list) -> list:
    """查找指定颜色的像素位置 [(x,y), ...]"""
    positions = []
    for y, row in enumerate(pixels):
        for x, color in enumerate(row):
            if color in target_colors:
                positions.append((x, y))
    return positions


def modify_pixels(pixels: list, modifications: list) -> list:
    """批量修改像素: [(x, y, new_color), ...]"""
    new_pixels = copy.deepcopy(pixels)
    for x, y, color in modifications:
        if 0 <= y < len(new_pixels) and 0 <= x < len(new_pixels[0]):
            new_pixels[y][x] = color
    return new_pixels


def generate_thinking_frames(idle1: dict, idle2: dict, palette: dict) -> tuple:
    """思考: 头顶灯泡/问号"""
    extra_colors = {
        "think_dot": [255, 255, 150, 255],
        "think_glow": [255, 255, 200, 180],
    }
    frames = []
    
    body_colors = [k for k in palette.keys() if k not in ["bg"]]
    
    for base_frame, suffix in [(idle1, "1"), (idle2, "2")]:
        # 深拷贝，避免污染
        pixels = copy.deepcopy(base_frame["pixels"])
        bb = get_bounding_box(pixels, body_colors)
        center_x = (bb[0] + bb[2]) // 2
        top_y = bb[1]
        
        # 判断头顶是否有足够空间
        if top_y >= 6:
            # 头顶有足够空间，放灯泡
            mods = [
                (center_x, top_y - 2, "think_dot"),
                (center_x - 1, top_y - 3, "think_glow"),
                (center_x, top_y - 3, "think_dot"),
                (center_x + 1, top_y - 3, "think_glow"),
                (center_x - 1, top_y - 4, "think_glow"),
                (center_x, top_y - 4, "think_dot"),
                (center_x + 1, top_y - 4, "think_glow"),
                (center_x - 1, top_y - 5, "think_glow"),
                (center_x, top_y - 5, "think_dot"),
                (center_x + 1, top_y - 5, "think_glow"),
            ]
        else:
            # 空间不够，放身体右侧问号
            right_x = min(bb[2] + 1, len(pixels[0]) - 3)
            mods = [
                (right_x, max(0, bb[1]), "think_dot"),
                (right_x, max(0, bb[1] - 1), "think_glow"),
                (right_x, max(0, bb[1] - 2), "think_dot"),
                (right_x + 1, max(0, bb[1] - 1), "think_dot"),
                (right_x + 1, max(0, bb[1] - 3), "think_glow"),
            ]
        
        pixels = modify_pixels(pixels, mods)
        frames.append({"name": f"thinking{suffix}", "pixels": pixels})
    
    return frames, extra_colors


def generate_working_frames(idle1: dict, idle2: dict, palette: dict) -> tuple:
    """工作: 两侧齿轮/星星闪烁"""
    extra_colors = {
        "work_spark": [255, 200, 50, 255],
        "work_spark_dim": [200, 150, 30, 180],
    }
    frames = []
    
    body_colors = [k for k in palette.keys() if k not in ["bg"]]
    
    for base_frame, suffix in [(idle1, "1"), (idle2, "2")]:
        pixels = copy.deepcopy(base_frame["pixels"])
        bb = get_bounding_box(pixels, body_colors)
        center_y = (bb[1] + bb[3]) // 2
        
        # 左右交替闪烁
        if suffix == "1":
            left_x = max(0, bb[0] - 2)
            right_x = min(len(pixels[0]) - 1, bb[2] + 2)
            mods = [
                (left_x, center_y - 1, "work_spark"),
                (left_x, center_y, "work_spark_dim"),
                (left_x, center_y + 1, "work_spark"),
            ]
        else:
            left_x = max(0, bb[0] - 2)
            right_x = min(len(pixels[0]) - 1, bb[2] + 2)
            mods = [
                (right_x, center_y - 1, "work_spark"),
                (right_x, center_y, "work_spark_dim"),
                (right_x, center_y + 1, "work_spark"),
            ]
        
        pixels = modify_pixels(pixels, mods)
        frames.append({"name": f"working{suffix}", "pixels": pixels})
    
    return frames, extra_colors


def generate_typing_frames(idle1: dict, idle2: dict, palette: dict) -> tuple:
    """打字: 底部键盘，手臂下垂"""
    extra_colors = {
        "keyboard": [80, 80, 80, 255],
        "keycap": [200, 200, 200, 255],
        "hand": [255, 200, 150, 255],
    }
    frames = []
    
    body_colors = [k for k in palette.keys() if k not in ["bg"]]
    
    for base_frame, suffix in [(idle1, "1"), (idle2, "2")]:
        pixels = copy.deepcopy(base_frame["pixels"])
        bb = get_bounding_box(pixels, body_colors)
        center_x = (bb[0] + bb[2]) // 2
        bottom_y = bb[3]
        
        # 键盘在宠物下方
        kb_y = bottom_y + 1
        if kb_y < len(pixels):
            kb_width = min(10, bb[2] - bb[0] + 4)
            kb_start_x = max(0, center_x - kb_width // 2)
            mods = []
            for i in range(kb_width):
                if kb_start_x + i < len(pixels[0]):
                    mods.append((kb_start_x + i, kb_y, "keyboard"))
                    if i % 2 == 0 and kb_y + 1 < len(pixels):
                        mods.append((kb_start_x + i, kb_y + 1, "keycap"))
            
            # 手放在键盘上（身体两侧向下）
            hand_left_x = max(0, bb[0])
            hand_right_x = min(len(pixels[0]) - 1, bb[2])
            hand_y = min(len(pixels) - 1, kb_y - 1)
            
            if suffix == "1":
                mods.extend([
                    (hand_left_x, hand_y, "hand"),
                    (max(0, hand_left_x - 1), hand_y, "hand"),
                ])
            else:
                mods.extend([
                    (hand_right_x, hand_y, "hand"),
                    (min(len(pixels[0]) - 1, hand_right_x + 1), hand_y, "hand"),
                ])
            
            pixels = modify_pixels(pixels, mods)
        
        frames.append({"name": f"typing{suffix}", "pixels": pixels})
    
    return frames, extra_colors


def generate_alert_frames(idle1: dict, idle2: dict, palette: dict) -> tuple:
    """提醒: 头顶感叹号，眼睛上方"""
    extra_colors = {
        "alert_red": [255, 50, 50, 255],
        "alert_bright": [255, 100, 100, 200],
    }
    frames = []
    
    body_colors = [k for k in palette.keys() if k not in ["bg"]]
    
    for base_frame, suffix in [(idle1, "1"), (idle2, "2")]:
        pixels = copy.deepcopy(base_frame["pixels"])
        bb = get_bounding_box(pixels, body_colors)
        center_x = (bb[0] + bb[2]) // 2
        top_y = bb[1]
        
        # 感叹号在身体上方
        if top_y >= 5:
            mods = [
                (center_x, top_y - 2, "alert_red"),
                (center_x, top_y - 3, "alert_red"),
                (center_x, top_y - 4, "alert_red"),
                (center_x, top_y - 5, "alert_bright"),
                (center_x, top_y - 6, "alert_bright"),
            ]
        else:
            # 放右侧
            right_x = min(len(pixels[0]) - 2, bb[2] + 2)
            mods = [
                (right_x, max(0, bb[1]), "alert_red"),
                (right_x, max(0, bb[1] - 1), "alert_red"),
                (right_x, max(0, bb[1] - 2), "alert_bright"),
                (right_x + 1, max(0, bb[1] - 1), "alert_red"),
                (right_x, max(0, bb[1] - 3), "alert_bright"),
            ]
        
        pixels = modify_pixels(pixels, mods)
        frames.append({"name": f"alert{suffix}", "pixels": pixels})
    
    return frames, extra_colors


def generate_happy_frames(idle1: dict, idle2: dict, palette: dict) -> tuple:
    """开心: 身体两侧星星，跳跃感"""
    extra_colors = {
        "happy_star": [255, 215, 0, 255],
        "happy_star_dim": [255, 240, 150, 180],
    }
    frames = []
    
    body_colors = [k for k in palette.keys() if k not in ["bg"]]
    
    for base_frame, suffix in [(idle1, "1"), (idle2, "2")]:
        pixels = copy.deepcopy(base_frame["pixels"])
        bb = get_bounding_box(pixels, body_colors)
        center_y = (bb[1] + bb[3]) // 2
        
        # 左右两侧星星
        left_x = max(0, bb[0] - 2)
        right_x = min(len(pixels[0]) - 1, bb[2] + 2)
        
        if suffix == "1":
            mods = [
                (left_x, bb[1], "happy_star"),
                (left_x, center_y, "happy_star_dim"),
                (left_x, bb[3], "happy_star"),
            ]
        else:
            mods = [
                (right_x, bb[1], "happy_star"),
                (right_x, center_y, "happy_star_dim"),
                (right_x, bb[3], "happy_star"),
            ]
        
        pixels = modify_pixels(pixels, mods)
        frames.append({"name": f"happy{suffix}", "pixels": pixels})
    
    return frames, extra_colors


def generate_sad_frames(idle1: dict, idle2: dict, palette: dict) -> tuple:
    """难过: 眼睛下方眼泪"""
    extra_colors = {
        "tear": [100, 150, 255, 200],
        "tear_bright": [150, 200, 255, 255],
    }
    frames = []
    
    for base_frame, suffix in [(idle1, "1"), (idle2, "2")]:
        pixels = copy.deepcopy(base_frame["pixels"])
        
        # 找到眼睛位置
        eye_positions = find_pixels(pixels, ["eye"])
        
        mods = []
        for x, y in eye_positions:
            # 眼泪在眼睛下方
            tear_y1 = y + 1
            tear_y2 = y + 2
            if tear_y1 < len(pixels):
                mods.append((x, tear_y1, "tear"))
            if tear_y2 < len(pixels):
                mods.append((x, tear_y2, "tear_bright"))
        
        pixels = modify_pixels(pixels, mods)
        frames.append({"name": f"sad{suffix}", "pixels": pixels})
    
    return frames, extra_colors


def generate_sleepy_frames(idle1: dict, idle2: dict, palette: dict) -> tuple:
    """困倦: 闭眼(灰色横线)，头顶Zzz"""
    extra_colors = {
        "zzz": [180, 180, 220, 255],
        "zzz_bright": [220, 220, 255, 255],
        "eye_closed": [120, 120, 120, 255],
    }
    frames = []
    
    body_colors = [k for k in palette.keys() if k not in ["bg"]]
    
    for base_frame, suffix in [(idle1, "1"), (idle2, "2")]:
        pixels = copy.deepcopy(base_frame["pixels"])
        bb = get_bounding_box(pixels, body_colors)
        center_x = (bb[0] + bb[2]) // 2
        top_y = bb[1]
        
        # 找到眼睛，替换为灰色横线（闭眼）
        eye_positions = find_pixels(pixels, ["eye"])
        mods = []
        for x, y in eye_positions:
            mods.append((x, y, "eye_closed"))
        
        # Zzz在头顶或右侧
        if top_y >= 4:
            mods.extend([
                (center_x + 1, top_y - 2, "zzz"),
                (center_x + 2, top_y - 3, "zzz_bright"),
                (center_x + 3, top_y - 4, "zzz"),
            ])
        else:
            right_x = min(len(pixels[0]) - 3, bb[2] + 1)
            mods.extend([
                (right_x, max(0, bb[1]), "zzz"),
                (right_x + 1, max(0, bb[1] - 1), "zzz_bright"),
                (right_x + 2, max(0, bb[1] - 2), "zzz"),
            ])
        
        pixels = modify_pixels(pixels, mods)
        frames.append({"name": f"sleepy{suffix}", "pixels": pixels})
    
    return frames, extra_colors


def generate_all_frames(input_path: str, output_path: str = None, inplace: bool = False) -> str:
    """生成完整帧集"""
    data = load_pet_json(input_path)
    palette = data.get("palette", {})
    frames = data.get("frames", [])
    
    if not frames:
        print(f"错误: {input_path} 没有帧数据")
        return None
    
    # 找到idle帧（深拷贝，避免污染原始数据）
    idle1 = None
    idle2 = None
    for fr in frames:
        name = fr.get("name", "")
        if name == "idle1":
            idle1 = clone_frame(fr)
        elif name == "idle2":
            idle2 = clone_frame(fr)
    
    if not idle1:
        idle1 = clone_frame(frames[0])
        idle1["name"] = "idle1"
    if not idle2:
        idle2 = clone_frame(idle1)
        idle2["name"] = "idle2"
    
    # 收集所有新帧
    all_extra_colors = {}
    new_frames = []
    
    # 保留原始idle帧
    new_frames.append(clone_frame(idle1))
    new_frames.append(clone_frame(idle2))
    
    generators = [
        ("thinking", generate_thinking_frames),
        ("working", generate_working_frames),
        ("typing", generate_typing_frames),
        ("alert", generate_alert_frames),
        ("happy", generate_happy_frames),
        ("sad", generate_sad_frames),
        ("sleepy", generate_sleepy_frames),
    ]
    
    for state_name, gen_func in generators:
        try:
            state_frames, extra = gen_func(idle1, idle2, palette)
            new_frames.extend(state_frames)
            all_extra_colors.update(extra)
        except Exception as e:
            print(f"  ⚠️ 生成 {state_name} 帧失败: {e}")
    
    # 合并palette
    new_palette = copy.deepcopy(palette)
    for color_name, rgba in all_extra_colors.items():
        if color_name not in new_palette:
            new_palette[color_name] = rgba
    
    output_data = {
        "size": data.get("size", [32, 32]),
        "palette": new_palette,
        "frames": new_frames
    }
    
    # 确定输出路径
    if inplace:
        output_path = input_path
    elif not output_path:
        base, ext = os.path.splitext(input_path)
        output_path = f"{base}_full{ext}"
    
    save_pet_json(output_path, output_data)
    
    frame_names = [fr.get("name", "unnamed") for fr in new_frames]
    print(f"✅ {os.path.basename(input_path)}: {len(new_frames)} 帧")
    print(f"   {', '.join(frame_names)}")
    
    return output_path


def batch_generate(pets_dir: str, inplace: bool = False):
    """批量处理目录下所有宠物JSON"""
    import glob
    
    json_files = sorted(glob.glob(os.path.join(pets_dir, "*.json")))
    
    processed = 0
    for jf in json_files:
        if "_full" in jf:
            continue
        
        name = os.path.basename(jf)
        print(f"\n🐾 {name}")
        try:
            generate_all_frames(jf, inplace=inplace)
            processed += 1
        except Exception as e:
            print(f"  ❌ 失败: {e}")
    
    print(f"\n🎉 共处理 {processed} 个宠物")


def make_preview_image(json_path: str, output_png: str = None):
    """生成帧预览图"""
    from PIL import Image, ImageDraw, ImageFont
    
    data = load_pet_json(json_path)
    palette = data["palette"]
    frames = data["frames"]
    w, h = data["size"]
    
    frames_per_row = 8
    rows = (len(frames) + frames_per_row - 1) // frames_per_row
    scale = 4
    
    preview_w = w * frames_per_row * scale
    preview_h = h * rows * scale + rows * 15  # 额外空间给标签
    
    img = Image.new('RGBA', (preview_w, preview_h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 10)
    except:
        font = ImageFont.load_default()
    
    for i, fr in enumerate(frames):
        px = fr["pixels"]
        row = i // frames_per_row
        col = i % frames_per_row
        base_x = col * w * scale
        base_y = row * (h * scale + 15)
        
        # 绘制帧
        for y, line in enumerate(px):
            for x, color_name in enumerate(line):
                rgba = palette.get(color_name, [0, 0, 0, 0])
                for sy in range(scale):
                    for sx in range(scale):
                        img.putpixel((base_x + x * scale + sx, base_y + y * scale + sy), tuple(rgba))
        
        # 标签
        label = fr.get("name", "")
        draw.rectangle([base_x, base_y + h * scale, base_x + w * scale, base_y + h * scale + 12], fill=(0, 0, 0, 200))
        draw.text((base_x + 2, base_y + h * scale + 1), label, fill=(255, 255, 255, 255), font=font)
    
    if not output_png:
        base = os.path.splitext(json_path)[0]
        output_png = f"{base}_preview.png"
    
    img.save(output_png)
    print(f"🖼️ 预览图: {output_png}")
    return output_png


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法:")
        print("  单文件: python3 pixel_pet_frame_generator.py <input.json> [output.json]")
        print("  单文件(原地): python3 pixel_pet_frame_generator.py --inplace <input.json>")
        print("  批量:   python3 pixel_pet_frame_generator.py --batch <pets_dir/> [--inplace]")
        print("  预览:   python3 pixel_pet_frame_generator.py --preview <json_file>")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "--batch":
        pets_dir = sys.argv[2] if len(sys.argv) > 2 else "assets/pets"
        inplace = "--inplace" in sys.argv
        batch_generate(pets_dir, inplace=inplace)
    elif cmd == "--preview":
        json_path = sys.argv[2]
        make_preview_image(json_path)
    elif cmd == "--inplace":
        input_path = sys.argv[2]
        generate_all_frames(input_path, inplace=True)
    else:
        input_path = sys.argv[1]
        output_path = sys.argv[2] if len(sys.argv) > 2 else None
        generate_all_frames(input_path, output_path)
