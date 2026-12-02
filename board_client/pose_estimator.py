#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pose_estimator.py - 姿态估计封装类
功能：
1. 加载 MoveNet OM 模型
2. 对输入图像中的人体区域进行姿态估计
3. 将关键点坐标映射回原图
"""

import numpy as np
import cv2
from ais_bench.infer.interface import InferSession


class PoseEstimator:
    """MoveNet 姿态估计器"""
    
    # MoveNet 关键点定义 (17个点)
    KEYPOINT_NAMES = [
        'nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear',
        'left_shoulder', 'right_shoulder', 'left_elbow', 'right_elbow',
        'left_wrist', 'right_wrist', 'left_hip', 'right_hip',
        'left_knee', 'right_knee', 'left_ankle', 'right_ankle'
    ]
    
    # 用于绘制的连接关系 (骨架)
    SKELETON = [
        (0, 1), (0, 2), (1, 3), (2, 4),  # 头部
        (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),  # 上半身和手臂
        (5, 11), (6, 12), (11, 12),  # 躯干
        (11, 13), (13, 15), (12, 14), (14, 16)  # 腿部
    ]
    
    def __init__(self, model_path, input_shape=[1280, 1280]):
        """
        初始化姿态估计器
        
        Args:
            model_path: MoveNet OM 模型路径
            input_shape: 模型输入尺寸 [H, W]
        """
        self.input_shape = input_shape
        self.model = InferSession(0, model_path)
        print(f"[PoseEstimator] 模型加载成功: {model_path}")
    
    def infer(self, image, bbox):
        """
        对指定边界框内的人体进行姿态估计
        
        Args:
            image: 原始图像 (BGR)
            bbox: 人体边界框 [x1, y1, x2, y2]
        
        Returns:
            keypoints: 字典，包含关键点名称和其在原图中的坐标 {name: (x, y, score)}
        """
        x1, y1, x2, y2 = map(int, bbox)
        h, w = image.shape[:2]
        
        # 裁剪人体区域并增加少量边距
        margin = 20
        x1_crop = max(0, x1 - margin)
        y1_crop = max(0, y1 - margin)
        x2_crop = min(w, x2 + margin)
        y2_crop = min(h, y2 + margin)
        
        crop_img = image[y1_crop:y2_crop, x1_crop:x2_crop]
        
        if crop_img.size == 0:
            return {}
        
        # 预处理：Resize 到模型输入尺寸
        input_img = cv2.resize(crop_img, (self.input_shape[1], self.input_shape[0]))
        input_img = input_img[:, :, ::-1].transpose(2, 0, 1)  # BGR -> RGB, HWC -> CHW
        input_img = np.ascontiguousarray(input_img, dtype=np.float32)
        
        # 推理
        # MoveNet 输出通常为 [1, 1, 17, 3] 或 [1, 17, 3]，具体取决于模型版本
        # 这里假设输出为 [1, 1, 17, 3] (batch, height, width, keypoints) 或类似结构
        # 需要根据实际模型调整解析逻辑，通常 MoveNet Lightning/Thunder 输出格式较为固定
        outputs = self.model.infer([input_img])
        output = outputs[0]
        
        # 解析关键点
        # 假设输出形状为 [1, 1, 17, 3] -> squeeze 后为 [17, 3]
        # 如果形状不同，需要调整 squeeze 的轴
        try:
            keypoints_raw = np.squeeze(output)  # 尝试去除所有维度为1的轴
            if keypoints_raw.ndim != 2 or keypoints_raw.shape[0] != 17:
                # 如果 squeeze 后不是 [17, 3]，可能需要特定处理
                # 例如某些模型输出 [1, 17, 3]
                if keypoints_raw.shape == (1, 17, 3):
                    keypoints_raw = keypoints_raw[0]
                else:
                    print(f"[警告] 意外的关键点输出形状: {keypoints_raw.shape}")
                    return {}
        except Exception as e:
            print(f"[错误] 关键点解析失败: {e}")
            return {}
        
        # 关键点格式: [y, x, score] (归一化坐标 0-1)
        # 注意：MoveNet 输出通常是 y, x, score
        keypoints_dict = {}
        crop_h, crop_w = crop_img.shape[:2]
        
        for i, name in enumerate(self.KEYPOINT_NAMES):
            ky, kx, score = keypoints_raw[i]
            
            # 过滤低置信度关键点
            if score < 0.3:
                continue
            
            # 将归一化坐标转换为裁剪图中的像素坐标
            px = kx * crop_w
            py = ky * crop_h
            
            # 转换回原图坐标
            orig_x = px + x1_crop
            orig_y = py + y1_crop
            
            keypoints_dict[name] = (orig_x, orig_y, score)
        
        return keypoints_dict
    
    def draw_keypoints(self, image, keypoints):
        """
        在图像上绘制关键点和骨架
        
        Args:
            image: 原始图像
            keypoints: 关键点字典
        
        Returns:
            image: 绘制后的图像
        """
        img_copy = image.copy()
        
        # 绘制关键点
        for name, (x, y, score) in keypoints.items():
            x, y = int(x), int(y)
            color = (0, 255, 0) if score > 0.5 else (0, 255, 255)
            cv2.circle(img_copy, (x, y), 4, color, -1)
            cv2.putText(img_copy, name[:2], (x+5, y-5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        # 绘制骨架
        for idx1, idx2 in self.SKELETON:
            name1 = self.KEYPOINT_NAMES[idx1]
            name2 = self.KEYPOINT_NAMES[idx2]
            
            if name1 in keypoints and name2 in keypoints:
                x1, y1, _ = keypoints[name1]
                x2, y2, _ = keypoints[name2]
                cv2.line(img_copy, (int(x1), int(y1)), (int(x2), int(y2)), (255, 0, 0), 2)
        
        return img_copy