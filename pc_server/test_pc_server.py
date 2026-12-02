#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_pc_server.py - PC端服务器功能测试脚本
用于验证UI渲染、性能监控、客流检测等功能
"""

import sys
import os
import time
import cv2
import numpy as np

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pc_server import PerformanceMonitor, CrowdDensityDetector, ThemeUIRenderer


def test_performance_monitor():
    """测试性能监控模块"""
    print("=" * 60)
    print("测试1: PerformanceMonitor")
    print("=" * 60)
    
    monitor = PerformanceMonitor()
    
    # 模拟记录延迟
    for i in range(50):
        latency = np.random.uniform(10, 100)
        monitor.record_latency(latency)
        
        # 模拟动作识别
        action = ['wave', 'cheer', 'heart', 'clap'][i % 4]
        is_correct = np.random.random() > 0.1  # 90%准确率
        monitor.record_action(action, is_correct)
    
    stats = monitor.get_stats()
    
    # 格式化运行时长
    uptime = stats['uptime']
    hours = int(uptime // 3600)
    minutes = int((uptime % 3600) // 60)
    secs = int(uptime % 60)
    uptime_str = f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    print(f"✓ 平均延迟: {stats['avg_latency']:.2f} ms")
    print(f"✓ 最小延迟: {stats['min_latency']:.2f} ms")
    print(f"✓ 最大延迟: {stats['max_latency']:.2f} ms")
    print(f"✓ 识别准确率: {stats['accuracy']:.2f}%")
    print(f"✓ 总动作数: {stats['total_actions']}")
    print(f"✓ 运行时长: {uptime_str}")
    print()


def test_crowd_density_detector():
    """测试客流密度检测模块"""
    print("=" * 60)
    print("测试2: CrowdDensityDetector")
    print("=" * 60)
    
    detector = CrowdDensityDetector()
    
    # 模拟不同密度场景
    test_scenarios = [
        (2, "正常"),
        (3, "较拥挤"),
        (5, "拥挤"),
        (1, "正常"),
    ]
    
    for count, expected_level in test_scenarios:
        detector.update_density(count)
        level, color = detector.get_density_level()
        
        color_name = {
            (0, 255, 0): "绿色",
            (0, 165, 255): "橙色",
            (0, 0, 255): "红色"
        }.get(color, "未知")
        
        status = "✓" if level == expected_level else "✗"
        print(f"{status} 人数: {count}, 等级: {level} ({color_name})")
    
    stats = detector.get_stats()
    print(f"✓ 当前人数: {stats['current_density']}")
    print(f"✓ 平均人数: {stats['average_density']:.2f}")
    print()


def test_ui_renderer():
    """测试UI渲染器"""
    print("=" * 60)
    print("测试3: ThemeUIRenderer")
    print("=" * 60)
    
    renderer = ThemeUIRenderer()
    
    # 创建模拟数据
    stats = {
        'avg_latency': 45.2,
        'max_latency': 89.7,
        'min_latency': 12.3,
        'accuracy': 92.5,
        'total_actions': 23,
        'uptime': 930.5
    }
    
    crowd_stats = {
        'current_density': 2,
        'average_density': 2.3,
        'level': 'normal',
        'color': (0, 255, 0),
        'abnormal_behavior': False
    }
    
    recent_actions = [
        {'action': 'wave', 'confidence': 0.89, 'time': time.time() - 60},
        {'action': 'heart', 'confidence': 0.92, 'time': time.time() - 45},
        {'action': 'cheer', 'confidence': 0.85, 'time': time.time() - 30},
    ]
    
    response_text = "熊大：你好呀，欢迎来到方特！"
    
    # 渲染界面
    interface = renderer.create_main_interface(
        stats, crowd_stats, recent_actions, response_text,
        is_playing=False, client_count=1
    )
    
    print(f"✓ 界面尺寸: {interface.shape[1]}x{interface.shape[0]}")
    print(f"✓ 界面类型: {type(interface)}")
    print(f"✓ 数据类型: {interface.dtype}")
    
    # 显示界面（可选，注释掉以避免阻塞）
    # print("\n显示测试界面... (按任意键关闭)")
    # cv2.namedWindow('Test UI', cv2.WINDOW_NORMAL)
    # cv2.resizeWindow('Test UI', 1280, 720)
    # cv2.imshow('Test UI', interface)
    # cv2.waitKey(0)
    # cv2.destroyAllWindows()
    
    print("✓ UI渲染成功（已跳过显示）")
    print()


def test_video_player():
    """测试视频播放器"""
    print("=" * 60)
    print("测试4: VideoPlayer")
    print("=" * 60)
    
    from pc_server import VideoPlayer
    
    player = VideoPlayer()
    
    # 查找测试视频
    video_dir = '/home/dikl/JCDL_test/viedio'
    if os.path.exists(video_dir):
        videos = [f for f in os.listdir(video_dir) if f.endswith('.mp4')]
        if videos:
            test_video = os.path.join(video_dir, videos[0])
            print(f"✓ 找到测试视频: {videos[0]}")
            
            # 准备播放
            if player.play(test_video):
                print(f"✓ 视频加载成功")
                print(f"✓ 帧率: {player.frame_rate:.2f} fps")
                print(f"✓ 时长: {player.display_duration:.2f} 秒")
                
                # 播放1秒后停止（缩短测试时间）
                print("\n播放1秒测试...")
                start_time = time.time()
                while time.time() - start_time < 1:
                    if not player.update():
                        break
                
                player.stop()
                print("✓ 视频播放测试完成")
            else:
                print("✗ 视频加载失败")
        else:
            print("⚠ 未找到MP4视频文件，跳过测试")
    else:
        print(f"⚠ 视频目录不存在: {video_dir}")
    print()


def main():
    """运行所有测试"""
    print("\n")
    print("🎢 方特乐园IP互动系统 - 功能测试")
    print("=" * 60)
    print()
    
    try:
        test_performance_monitor()
        test_crowd_density_detector()
        test_ui_renderer()
        test_video_player()
        
        print("=" * 60)
        print("✅ 所有测试完成！")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
