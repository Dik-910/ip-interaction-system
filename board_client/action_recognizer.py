#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
action_recognizer.py - 动作识别逻辑
功能：
1. 基于姿态关键点识别常见动作
2. 支持的动作：wave (挥手), cheer (欢呼), heart (比心), clap (鼓掌), none
"""

import numpy as np
import time


class ActionRecognizer:
    """基于规则的动作识别器"""
    
    def __init__(self):
        # 状态历史，用于检测动态动作
        self.history = []
        self.max_history = 10  # 保留最近10帧
        self.last_action = 'none'
        self.last_action_time = 0
        
    def update(self, keypoints):
        """
        更新关键点并识别动作
        
        Args:
            keypoints: 字典，包含关键点名称和坐标 {name: (x, y, score)}
        
        Returns:
            action: 识别到的动作字符串
            confidence: 置信度 (0.0 - 1.0)
        """
        if not keypoints:
            return 'none', 0.0
        
        # 记录当前帧的关键点信息
        frame_data = {
            'time': time.time(),
            'keypoints': keypoints
        }
        self.history.append(frame_data)
        
        # 保持历史记录长度
        if len(self.history) > self.max_history:
            self.history.pop(0)
        
        # 如果历史记录不足，暂不识别动态动作
        if len(self.history) < 5:
            return 'none', 0.0
        
        # 识别动作
        action, confidence = self._recognize()
        
        # 简单的去抖动逻辑
        current_time = time.time()
        if action != 'none':
            if action == self.last_action and (current_time - self.last_action_time) < 1.0:
                # 如果是同一动作且间隔很短，保持之前的状态或降低置信度
                pass 
            else:
                self.last_action = action
                self.last_action_time = current_time
        
        return action, confidence
    
    def _recognize(self):
        """
        执行具体的动作识别逻辑
        
        Returns:
            action, confidence
        """
        # 获取最近几帧的平均关键点或最后一帧关键点
        # 这里主要使用最后一帧进行静态姿势判断，结合历史进行动态判断
        
        latest_kp = self.history[-1]['keypoints']
        
        # 检查关键点是否齐全
        required_parts = ['left_wrist', 'right_wrist', 'left_shoulder', 'right_shoulder', 'nose']
        if not all(part in latest_kp for part in required_parts):
            return 'none', 0.0
        
        lw = latest_kp['left_wrist']
        rw = latest_kp['right_wrist']
        ls = latest_kp['left_shoulder']
        rs = latest_kp['right_shoulder']
        nose = latest_kp['nose']
        
        # 1. 检测比心 (Heart)
        # 逻辑：双手手腕靠近，且位于脸部附近
        heart_conf = self._check_heart(lw, rw, nose)
        if heart_conf > 0.7:
            return 'heart', heart_conf
        
        # 2. 检测鼓掌 (Clap)
        # 逻辑：双手手腕非常靠近，且在胸前
        clap_conf = self._check_clap(lw, rw, ls, rs)
        if clap_conf > 0.7:
            return 'clap', clap_conf
        
        # 3. 检测欢呼 (Cheer)
        # 逻辑：双手举过头顶
        cheer_conf = self._check_cheer(lw, rw, nose)
        if cheer_conf > 0.7:
            return 'cheer', cheer_conf
        
        # 4. 检测挥手 (Wave)
        # 逻辑：一只手在头部侧面，且有横向移动趋势（简化为位置判断）
        wave_conf = self._check_wave(lw, rw, nose, ls, rs)
        if wave_conf > 0.6:
            return 'wave', wave_conf
        
        return 'none', 0.0
    
    def _distance(self, p1, p2):
        """计算两点间欧氏距离"""
        return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
    
    def _check_heart(self, lw, rw, nose):
        """检测比心"""
        # 手腕之间的距离
        dist_wrists = self._distance(lw, rw)
        # 手腕到鼻子的平均距离
        dist_to_nose_l = self._distance(lw, nose)
        dist_to_nose_r = self._distance(rw, nose)
        avg_dist_to_nose = (dist_to_nose_l + dist_to_nose_r) / 2
        
        # 如果手腕很近，且靠近脸部
        if dist_wrists < 50 and avg_dist_to_nose < 100:
            # 简单置信度计算
            conf = 1.0 - (dist_wrists / 50.0)
            return max(0.0, min(1.0, conf))
        return 0.0
    
    def _check_clap(self, lw, rw, ls, rs):
        """检测鼓掌"""
        dist_wrists = self._distance(lw, rw)
        # 肩膀宽度作为参考
        shoulder_width = self._distance(ls, rs)
        
        # 手腕距离小于肩膀宽度的 1/3，且高度在肩膀附近
        if dist_wrists < shoulder_width * 0.4:
            # 检查高度是否在肩膀和鼻子之间
            avg_shoulder_y = (ls[1] + rs[1]) / 2
            if abs(lw[1] - avg_shoulder_y) < shoulder_width * 0.5:
                conf = 1.0 - (dist_wrists / (shoulder_width * 0.4))
                return max(0.0, min(1.0, conf))
        return 0.0
    
    def _check_cheer(self, lw, rw, nose):
        """检测欢呼"""
        # 手腕Y坐标小于鼻子Y坐标（即手在头上方）
        if lw[1] < nose[1] and rw[1] < nose[1]:
            # 双手张开
            dist_wrists = self._distance(lw, rw)
            if dist_wrists > 100:  # 阈值可根据实际情况调整
                return 0.8
        return 0.0
    
    def _check_wave(self, lw, rw, nose, ls, rs):
        """检测挥手"""
        # 检查是否有一只手在头部侧面且高于肩膀
        head_center_x = nose[0]
        shoulder_y = (ls[1] + rs[1]) / 2
        
        # 左手挥手
        left_wave = False
        if lw[1] < shoulder_y and abs(lw[0] - head_center_x) < 150 and lw[0] < head_center_x:
            left_wave = True
            
        # 右手挥手
        right_wave = False
        if rw[1] < shoulder_y and abs(rw[0] - head_center_x) < 150 and rw[0] > head_center_x:
            right_wave = True
            
        if left_wave or right_wave:
            return 0.7
        return 0.0