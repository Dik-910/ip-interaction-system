#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
camera_test.py - 摄像头诊断工具
用于检测板卡上可用的摄像头设备
"""

import cv2
import os
import glob


def test_camera(camera_id):
    """测试指定ID的摄像头是否可用"""
    try:
        cap = cv2.VideoCapture(camera_id)
        if cap.isOpened():
            # 尝试读取一帧
            ret, frame = cap.read()
            if ret and frame is not None:
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                cap.release()
                return True, f"分辨率: {width}x{height}, FPS: {fps:.2f}"
            else:
                cap.release()
                return False, "无法读取帧"
        else:
            cap.release()
            return False, "无法打开"
    except Exception as e:
        return False, f"错误: {str(e)}"


def check_video_devices():
    """检查系统中的视频设备文件"""
    video_devices = glob.glob('/dev/video*')
    print("\n" + "=" * 60)
    print("视频设备文件检测")
    print("=" * 60)
    
    if not video_devices:
        print("[警告] 未找到任何 /dev/video* 设备文件")
        print("\n可能的原因:")
        print("  1. 摄像头未连接或未被识别")
        print("  2. 摄像头驱动未加载")
        print("  3. 权限不足")
        print("\n建议操作:")
        print("  1. 检查USB连接: lsusb")
        print("  2. 查看内核消息: dmesg | grep -i video")
        print("  3. 加载驱动: sudo modprobe uvcvideo")
        print("  4. 检查权限: ls -la /dev/video*")
    else:
        print(f"找到 {len(video_devices)} 个视频设备:")
        for device in video_devices:
            print(f"  - {device}")
    
    return video_devices


def main():
    print("=" * 60)
    print("310B板卡摄像头诊断工具")
    print("=" * 60)
    
    # 检查视频设备文件
    video_devices = check_video_devices()
    
    # 测试常见的摄像头索引 (0-5)
    print("\n" + "=" * 60)
    print("摄像头可用性测试")
    print("=" * 60)
    
    available_cameras = []
    
    for cam_id in range(6):
        status, info = test_camera(cam_id)
        if status:
            print(f"[✓] 摄像头 {cam_id}: 可用 - {info}")
            available_cameras.append(cam_id)
        else:
            print(f"[✗] 摄像头 {cam_id}: 不可用 - {info}")
    
    # 总结
    print("\n" + "=" * 60)
    print("诊断结果")
    print("=" * 60)
    
    if available_cameras:
        print(f"\n[成功] 找到 {len(available_cameras)} 个可用摄像头:")
        for cam_id in available_cameras:
            print(f"  - 摄像头 ID: {cam_id}")
        
        print("\n使用示例:")
        print(f"  python3 board_client.py --server_ip <PC_IP> --camera {available_cameras[0]}")
        print(f"  ./start_board_client.sh <PC_IP> --camera {available_cameras[0]}")
    else:
        print("\n[失败] 未找到可用的摄像头")
        print("\n请检查:")
        print("  1. 摄像头是否正确连接")
        print("  2. 摄像头驱动是否加载 (lsmod | grep uvcvideo)")
        print("  3. 是否有足够的权限 (groups | grep video)")
        print("  4. 查看系统日志: dmesg | tail -50")


if __name__ == '__main__':
    main()
