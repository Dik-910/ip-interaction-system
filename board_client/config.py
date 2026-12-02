#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
config.py - 系统配置文件
在此文件中修改系统配置参数
"""

# ========== 板卡端配置 ==========
BOARD_CONFIG = {
    # 模型配置
    'model_dir': './models',
    'yolo_model': 'yolo.om',
    'movenet_model': 'movenet.om',
    
    # 检测配置
    'conf_thres': 0.4,        # YOLOv5置信度阈值
    'iou_thres': 0.5,         # IOU阈值
    'input_shape': [640, 640], # 模型输入尺寸
    
    # 姿态估计配置
    'use_pose': True,         # 是否使用MoveNet姿态估计
    'pose_input_size': (192, 192),  # MoveNet输入尺寸
    
    # 动作识别配置
    'action_cooldown': 3.0,   # 动作冷却时间（秒）
    'history_length': 30,     # 历史帧数
    'pose_threshold': 0.3,    # 关键点置信度阈值
    
    # 摄像头配置
    'camera_id': 0,           # 摄像头ID
    'camera_width': 640,      # 摄像头宽度
    'camera_height': 480,     # 摄像头高度
    
    # 网络配置
    'server_ip': '192.168.1.100',  # PC端服务器IP（需要修改）
    'server_port': 8888,           # PC端服务器端口
    'connect_timeout': 5,          # 连接超时时间（秒）
}

# ========== PC端配置 ==========
PC_CONFIG = {
    # 服务器配置
    'host': '0.0.0.0',       # 监听地址（0.0.0.0表示所有接口）
    'port': 8888,            # 监听端口
    
    # 素材配置
    'assets_dir': './assets',
    'videos_dir': './assets/videos',
    
    # 联动配置
    'interaction_cooldown': 5.0,  # 联动冷却时间（秒）
    'video_display_time': 10.0,   # 响应文本显示时间（秒）
    
    # 视频播放配置
    'video_fps': 30,        # 视频默认帧率
    'video_fullscreen': True,    # 全屏播放
}

# ========== 动作-视频映射配置 ==========
INTERACTION_CONFIG = {
    'wave': {
        'videos': [
            'xiongda_hello.mp4',
            'xionger_welcome.mp4'
        ],
        'texts': [
            '熊大：你好呀，欢迎来到方特！',
            '熊二：嘿，朋友，今天玩得开心吗？',
            '欢迎光临！'
        ]
    },
    'cheer': {
        'videos': [
            'celebration.mp4'
        ],
        'texts': [
            '太棒了！',
            '切换到欢乐剧情！',
            '大家一起欢呼吧！'
        ]
    },
    'heart': {
        'videos': [
            'xiongda_heart.mp4',
            'xionger_love.mp4'
        ],
        'texts': [
            '熊大：哇，谢谢你的爱心！',
            '熊二：我也爱你！',
            '爱心满满！'
        ]
    },
    'clap': {
        'videos': [
            'clap_response.mp4'
        ],
        'texts': [
            '鼓掌太棒了！',
            '太精彩了！'
        ]
    }
}

# ========== 动作识别阈值配置 ==========
ACTION_THRESHOLDS = {
    'wave': {
        'min_oscillations': 2,      # 最小振荡次数
        'confidence': 0.6            # 置信度阈值
    },
    'cheer': {
        'hands_above_head': True,    # 双手必须在头部上方
        'confidence': 0.8            # 置信度阈值
    },
    'heart': {
        'hand_distance': 100,        # 双手最大距离（像素）
        'chest_position': 0.5,      # 相对于人体的位置（0-1）
        'confidence': 0.7            # 置信度阈值
    },
    'clap': {
        'min_claps': 2,             # 最小鼓掌次数
        'confidence': 0.6           # 置信度阈值
    }
}

# ========== 日志配置 ==========
LOG_CONFIG = {
    'log_to_file': False,        # 是否记录到文件
    'log_file': './interaction.log',
    'log_level': 'INFO',         # DEBUG, INFO, WARNING, ERROR
    'console_output': True       # 是否输出到控制台
}

# ========== 性能优化配置 ==========
PERFORMANCE_CONFIG = {
    # 板卡端
    'threaded_inference': True,      # 使用多线程推理
    'async_network': True,           # 异步网络发送
    'max_queue_size': 10,            # 消息队列最大大小
    
    # PC端
    'async_video_play': True,        # 异步视频播放
    'max_video_threads': 2,          # 最大视频播放线程数
}

# ========== 调试配置 ==========
DEBUG_CONFIG = {
    'show_keypoints': True,          # 显示关键点
    'show_bbox': True,               # 显示检测框
    'show_confidence': True,         # 显示置信度
    'show_fps': True,                # 显示FPS
    'save_frames': False,            # 保存视频帧（用于调试）
    'save_dir': './debug_frames',    # 保存目录
}

# ========== 功能开关 ==========
FEATURES = {
    'enable_wave': True,              # 启用挥手识别
    'enable_cheer': True,            # 启用欢呼识别
    'enable_heart': True,            # 启用比心识别
    'enable_clap': True,             # 启用鼓掌识别
    'enable_video_response': True,   # 启用视频响应
    'enable_text_response': True,    # 启用文本响应
}
