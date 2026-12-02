#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
face_emotion.py - 表情识别封装类
功能：
1. 加载表情识别 OM 模型
2. 对输入的人脸图像进行表情分类
"""

import numpy as np
import cv2
from ais_bench.infer.interface import InferSession


class FaceEmotionRecognizer:
    """表情识别器"""
    
    # 表情类别映射，根据实际模型训练时的标签顺序调整
    # 常见顺序: Angry, Disgust, Fear, Happy, Sad, Surprise, Neutral
    EMOTION_LABELS = [
        'angry', 'disgust', 'fear', 'happy', 'sad', 'surprise', 'neutral'
    ]
    
    def __init__(self, model_path, input_shape=[64, 64]):
        """
        初始化表情识别器
        
        Args:
            model_path: 表情识别 OM 模型路径
            input_shape: 模型输入尺寸 [H, W]
        """
        self.input_shape = input_shape
        self.model = InferSession(0, model_path)
        print(f"[FaceEmotionRecognizer] 模型加载成功: {model_path}")
    
    def predict(self, face_image):
        """
        预测人脸表情
        
        Args:
            face_image: 裁剪后的人脸图像 (BGR)
        
        Returns:
            emotion: 表情标签字符串
            confidence: 置信度
        """
        if face_image is None or face_image.size == 0:
            return 'neutral', 0.0
        
        # 预处理
        # 1. Resize
        input_img = cv2.resize(face_image, (self.input_shape[1], self.input_shape[0]))
        
        # 2. 转换为灰度图 (如果模型是灰度输入) 或保持RGB
        # 大多数轻量级表情模型使用灰度图，这里假设是灰度
        if len(input_img.shape) == 3:
            gray_img = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY)
        else:
            gray_img = input_img
            
        # 3. 归一化到 0-1 或 -1-1，取决于模型训练时的预处理
        # 这里假设是 0-255 转 float32 并归一化到 0-1
        input_data = gray_img.astype(np.float32) / 255.0
        
        # 4. 增加批次维度 [H, W] -> [1, H, W] 或 [1, 1, H, W]
        # 假设模型输入为 [1, 1, H, W]
        input_data = np.expand_dims(input_data, axis=0)  # [1, H, W]
        input_data = np.expand_dims(input_data, axis=0)  # [1, 1, H, W]
        
        # 推理
        outputs = self.model.infer([input_data])
        output = outputs[0]
        
        # 解析输出
        # 假设输出为 [1, 7] (7个类别的概率)
        probabilities = np.squeeze(output)
        
        # 如果输出已经是概率分布，直接取最大值
        # 如果输出是 logits，需要 softmax
        # 这里假设输出已经是 softmax 后的概率，或者模型内部做了处理
        # 为了保险，可以手动做 softmax
        if np.sum(probabilities) > 1.1: # 粗略判断是否是 logits
            exp_probs = np.exp(probabilities - np.max(probabilities))
            probabilities = exp_probs / np.sum(exp_probs)
        
        # 获取最大概率的索引
        predicted_index = np.argmax(probabilities)
        confidence = probabilities[predicted_index]
        
        # 映射到标签
        if predicted_index < len(self.EMOTION_LABELS):
            emotion = self.EMOTION_LABELS[predicted_index]
        else:
            emotion = 'neutral'
            
        return emotion, float(confidence)