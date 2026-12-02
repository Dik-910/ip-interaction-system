#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
board_client.py - 板卡端客户端程序（310B）- 优化版
功能：
1. 从摄像头捕获视频帧
2. 使用YOLO检测人体并进行姿态估计
3. 识别动作和表情
4. 通过TCP将识别结果发送到PC端
依赖：yolo26n-pose.om, det_utils.py
"""

import cv2
import numpy as np
import sys
import os
import time
import socket
import json
import argparse

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ais_bench.infer.interface import InferSession
from det_utils import letterbox, scale_coords


class NetworkSender:
    """网络发送器 - 负责与PC端通信（长连接模式）"""
    
    def __init__(self, server_ip, server_port=8888):
        self.server_ip = server_ip
        self.server_port = server_port
        self.sock = None
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_delay = 30
        
        print(f"[NetworkSender] 初始化完成，目标服务器: {self.server_ip}:{self.server_port}")
        self.connect()
    
    def connect(self):
        """连接到PC服务器（带退避策略）"""
        if self.connected and self.sock:
            return True
        
        try:
            if self.sock:
                try:
                    self.sock.close()
                except:
                    pass
                self.sock = None
            
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect((self.server_ip, self.server_port))
            self.connected = True
            self.reconnect_attempts = 0
            print(f"[✓] 成功连接到PC服务器")
            return True
            
        except Exception as e:
            self.connected = False
            if self.sock:
                try:
                    self.sock.close()
                except:
                    pass
                self.sock = None
            
            delay = min(2 ** self.reconnect_attempts, self.max_reconnect_delay)
            self.reconnect_attempts += 1
            
            if self.reconnect_attempts <= 3:
                print(f"[✗] 连接失败 (尝试 {self.reconnect_attempts}): {e}")
                print(f"将在 {delay} 秒后重试...")
            
            time.sleep(delay)
            return False
    
    def send_action(self, action, confidence=0.0, details=None):
        """发送动作到PC端"""
        if not self.connected:
            if not self.connect():
                return False
        
        try:
            message = {
                'timestamp': time.time(),
                'action': action,
                'confidence': float(confidence),
                'details': details or {}
            }
            
            json_data = json.dumps(message, ensure_ascii=False).encode('utf-8')
            length = len(json_data)
            
            self.sock.sendall(length.to_bytes(4, byteorder='big'))
            self.sock.sendall(json_data)
            
            return True
            
        except Exception as e:
            self.connected = False
            if self.sock:
                try:
                    self.sock.close()
                except:
                    pass
                self.sock = None
            return False
    
    def close(self):
        """关闭连接"""
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        self.connected = False


class ActionDetector:
    """动作检测器 - 基于人体关键点识别动作"""
    
    def __init__(self):
        self.action_history = []
        self.cooldowns = {
            'wave': 0,
            'cheer': 0,
            'heart': 0,
            'clap': 0
        }
        self.cooldown_time = 2.0  # 动作冷却时间2秒
    
    def detect_from_keypoints(self, keypoints, frame_width, frame_height):
        """
        从关键点检测动作
        
        Args:
            keypoints: 关键点字典 {joint_name: [x, y, conf]}
            frame_width: 图像宽度
            frame_height: 图像高度
        
        Returns:
            action: 动作名称
            confidence: 置信度
        """
        if not keypoints:
            return 'none', 0.0
        
        current_time = time.time()
        
        # 提取关键点坐标
        def get_joint(name):
            if name in keypoints:
                return keypoints[name]
            return None
        
        # 获取关键关节点
        left_wrist = get_joint('left_wrist')
        right_wrist = get_joint('right_wrist')
        left_elbow = get_joint('left_elbow')
        right_elbow = get_joint('right_elbow')
        left_shoulder = get_joint('left_shoulder')
        right_shoulder = get_joint('right_shoulder')
        nose = get_joint('nose')
        
        if not all([left_wrist, right_wrist, left_shoulder, right_shoulder]):
            return 'none', 0.0
        
        action = 'none'
        confidence = 0.0
        
        # 检测挥手（单手高举过头顶并左右摆动）
        if current_time > self.cooldowns['wave']:
            wrist_y = min(left_wrist[1], right_wrist[1])
            shoulder_y = max(left_shoulder[1], right_shoulder[1])
            
            # 手腕高于肩膀一定距离
            if wrist_y < shoulder_y - 50:
                # 检查左右摆动（记录历史位置）
                self.action_history.append({
                    'time': current_time,
                    'wrist_x': (left_wrist[0] + right_wrist[0]) / 2
                })
                
                # 保留最近1秒的历史
                self.action_history = [h for h in self.action_history 
                                      if current_time - h['time'] < 1.0]
                
                if len(self.action_history) >= 5:
                    x_positions = [h['wrist_x'] for h in self.action_history]
                    x_variance = np.var(x_positions)
                    
                    if x_variance > 200:  # 明显的左右摆动
                        action = 'wave'
                        confidence = min(0.95, 0.7 + x_variance / 2000)
                        self.cooldowns['wave'] = current_time + self.cooldown_time
                        self.action_history.clear()
        
        # 检测欢呼（双手高举）
        if current_time > self.cooldowns['cheer'] and action == 'none':
            wrist_avg_y = (left_wrist[1] + right_wrist[1]) / 2
            shoulder_avg_y = (left_shoulder[1] + right_shoulder[1]) / 2
            
            if wrist_avg_y < shoulder_avg_y - 80:
                action = 'cheer'
                confidence = 0.85
                self.cooldowns['cheer'] = current_time + self.cooldown_time
        
        # 检测比心（双手靠近胸前）
        if current_time > self.cooldowns['heart'] and action == 'none':
            wrist_distance = np.sqrt(
                (left_wrist[0] - right_wrist[0])**2 + 
                (left_wrist[1] - right_wrist[1])**2
            )
            
            chest_y = (left_shoulder[1] + right_shoulder[1]) / 2 + 50
            
            if wrist_distance < 60 and abs(left_wrist[1] - chest_y) < 40:
                action = 'heart'
                confidence = 0.80
                self.cooldowns['heart'] = current_time + self.cooldown_time
        
        # 检测鼓掌（双手在胸前快速开合）
        if current_time > self.cooldowns['clap'] and action == 'none':
            wrist_distance = np.sqrt(
                (left_wrist[0] - right_wrist[0])**2 + 
                (left_wrist[1] - right_wrist[1])**2
            )
            
            chest_y = (left_shoulder[1] + right_shoulder[1]) / 2 + 30
            
            if 30 < wrist_distance < 80 and abs(left_wrist[1] - chest_y) < 50:
                # 记录手部距离变化
                self.action_history.append({
                    'time': current_time,
                    'distance': wrist_distance
                })
                
                self.action_history = [h for h in self.action_history 
                                      if current_time - h['time'] < 0.5]
                
                if len(self.action_history) >= 3:
                    distances = [h['distance'] for h in self.action_history]
                    if max(distances) - min(distances) > 30:  # 有明显的开合动作
                        action = 'clap'
                        confidence = 0.75
                        self.cooldowns['clap'] = current_time + self.cooldown_time
                        self.action_history.clear()
        
        return action, confidence


class BoardClient:
    """板卡端主程序"""
    
    def __init__(self, models_dir='./models', server_ip='127.0.0.1', server_port=8888, camera_id=0):
        print("=" * 60)
        print("310B板卡端客户端 - 启动中...")
        print("=" * 60)
        
        self.models_dir = models_dir
        self.camera_id = camera_id
        
        # YOLO模型配置
        self.cfg = {
            'conf_thres': 0.2,  # 降低置信度阈值以提高检测灵敏度
            'iou_thres': 0.5,
            'input_shape': [640, 640]  # 必须与模型训练时一致
        }
        
        # 加载YOLO姿态模型
        yolo_path = os.path.join(models_dir, 'yolo26n-pose.om')
        if os.path.exists(yolo_path):
            try:
                self.yolo = InferSession(0, yolo_path)
                print(f"[OK] 加载YOLO姿态模型: {yolo_path}")
            except Exception as e:
                print(f"[错误] YOLO模型加载失败: {e}")
                self.yolo = None
        else:
            print(f"[错误] YOLO模型不存在: {yolo_path}")
            self.yolo = None
        
        # 动作检测器
        self.action_detector = ActionDetector()
        
        # 网络发送器
        self.sender = NetworkSender(server_ip, server_port)
        
        # 统计信息
        self.frame_count = 0
        self.fps = 0
        self.last_fps_time = time.time()
        
        # 动作发送控制
        self.last_sent_action = 'none'
        self.last_sent_time = 0
        self.action_cooldown = 2.0
        
        # 调试信息控制
        self.last_debug_persons = 0
        self.debug_interval = 30  # 每30帧输出一次调试信息
        self.debug_frame_count = 0
        
        print("=" * 60)
        print("系统初始化完成！")
        print("=" * 60)
    
    def detect_persons_with_pose(self, image):
        """
        检测人体并提取关键点
        
        Args:
            image: 输入图像 (BGR)
        
        Returns:
            persons: 列表，每个元素为 {bbox: [x1,y1,x2,y2], keypoints: dict, conf: float}
        """
        if self.yolo is None:
            return []
        
        orig_height, orig_width = image.shape[:2]
        
        # 预处理：letterbox resize
        img, ratio, pad = letterbox(image, new_shape=self.cfg['input_shape'])
        
        # BGR -> RGB, HWC -> CHW
        img_rgb = img[:, :, ::-1].transpose(2, 0, 1)
        img_float = np.ascontiguousarray(img_rgb, dtype=np.float32)
        
        # 归一化到 [0, 1]
        img_normalized = img_float / 255.0
        
        # 推理
        try:
            outputs = self.yolo.infer([img_normalized])
            output = outputs[0]
            output = np.array(output)
            
        except Exception as e:
            print(f"[错误] YOLO推理失败: {e}")
            return []
        
        # 解析输出
        # yolo26n-pose 输出格式: [batch, num_detections, 56]
        # 其中56 = 4(bbox) + 1(conf) + 1(class) + 51(keypoints: 17*3)
        
        persons = []
        
        if output.ndim == 3:
            # [1, N, 56] 格式
            detections = output[0]  # [N, 56]
        elif output.ndim == 2:
            # [N, 56] 格式
            detections = output
        else:
            print(f"[错误] 不支持的输出维度: {output.ndim}")
            return []
        
        valid_detections = 0
        for det in detections:
            if len(det) < 56:
                continue
            
            # 提取边界框和置信度
            bbox_coords = det[0:4]
            confidence = det[4]
            class_id = int(det[5])
            
            # 只处理person类别 (COCO中person是类别0)
            if class_id != 0 or confidence < self.cfg['conf_thres']:
                continue
            
            valid_detections += 1
            
            # 智能判断坐标格式：如果坐标值都在0-1之间，可能是归一化的xc_yc_wh格式
            # 如果坐标值在0-640之间，可能是xyxy格式
            coords_range = bbox_coords.max() - bbox_coords.min()
            
            if bbox_coords.max() <= 1.0 and bbox_coords.min() >= 0.0:
                # 归一化的 xc, yc, w, h 格式
                x_center, y_center, width, height = bbox_coords
                # 转换为 xyxy 格式（相对于640x640）
                x1_input = (x_center - width/2) * self.cfg['input_shape'][0]
                y1_input = (y_center - height/2) * self.cfg['input_shape'][1]
                x2_input = (x_center + width/2) * self.cfg['input_shape'][0]
                y2_input = (y_center + height/2) * self.cfg['input_shape'][1]
            else:
                # xyxy 格式（直接使用）
                x1_input, y1_input, x2_input, y2_input = bbox_coords
            
            # 确保坐标在640x640范围内
            x1_input = max(0, min(int(x1_input), self.cfg['input_shape'][0]-1))
            y1_input = max(0, min(int(y1_input), self.cfg['input_shape'][1]-1))
            x2_input = max(0, min(int(x2_input), self.cfg['input_shape'][0]-1))
            y2_input = max(0, min(int(y2_input), self.cfg['input_shape'][1]-1))
            
            if x2_input <= x1_input or y2_input <= y1_input:
                continue
            
            # 使用letterbox的反变换映射回原始图像坐标
            x1_orig = (x1_input - pad[0]) / ratio[0]
            y1_orig = (y1_input - pad[1]) / ratio[1]
            x2_orig = (x2_input - pad[0]) / ratio[0]
            y2_orig = (y2_input - pad[1]) / ratio[1]
            
            # 确保坐标在原始图像范围内
            x1_orig = max(0, min(int(x1_orig), orig_width-1))
            y1_orig = max(0, min(int(y1_orig), orig_height-1))
            x2_orig = max(0, min(int(x2_orig), orig_width-1))
            y2_orig = max(0, min(int(y2_orig), orig_height-1))
            
            if x2_orig <= x1_orig or y2_orig <= y1_orig:
                continue
            
            # 提取关键点 (17个关键点，每个3个值: x, y, visibility)
            keypoints_raw = det[6:57].reshape(17, 3)
            
            # COCO关键点索引映射
            coco_keypoints = [
                'nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear',
                'left_shoulder', 'right_shoulder', 'left_elbow', 'right_elbow',
                'left_wrist', 'right_wrist', 'left_hip', 'right_hip',
                'left_knee', 'right_knee', 'left_ankle', 'right_ankle'
            ]
            
            # 转换关键点到原始图像坐标
            keypoints = {}
            valid_keypoints = 0
            for i, kp_name in enumerate(coco_keypoints):
                kp_x_input = keypoints_raw[i][0]
                kp_y_input = keypoints_raw[i][1]
                kp_conf = keypoints_raw[i][2]
                
                # 判断关键点坐标格式
                if kp_x_input <= 1.0 and kp_y_input <= 1.0:
                    # 归一化坐标
                    kp_x_input = kp_x_input * self.cfg['input_shape'][0]
                    kp_y_input = kp_y_input * self.cfg['input_shape'][1]
                
                # 关键点坐标也是相对于640x640输入的，需要反变换
                kp_x_orig = (kp_x_input - pad[0]) / ratio[0]
                kp_y_orig = (kp_y_input - pad[1]) / ratio[1]
                
                if kp_conf > 0.3 and 0 <= kp_x_orig < orig_width and 0 <= kp_y_orig < orig_height:
                    keypoints[kp_name] = [float(kp_x_orig), float(kp_y_orig), float(kp_conf)]
                    valid_keypoints += 1
            
            persons.append({
                'bbox': [x1_orig, y1_orig, x2_orig, y2_orig],
                'keypoints': keypoints,
                'confidence': float(confidence)
            })
        
        # 只在有有效检测时输出调试信息
        if valid_detections > 0:
            print(f"[调试] 检测到 {len(persons)} 个人，最高置信度: {max(p['confidence'] for p in persons):.3f}")
        
        return persons
    
    def process_frame(self, frame):
        """
        处理单帧图像（包含检测框和关键点绘制）
        """
        self.frame_count += 1
        self.debug_frame_count += 1
        
        # 计算FPS
        current_time = time.time()
        if current_time - self.last_fps_time >= 1.0:
            self.fps = self.frame_count / (current_time - self.last_fps_time)
            self.frame_count = 0
            self.last_fps_time = current_time
        
        # 1. 检测人体和关键点
        persons = self.detect_persons_with_pose(frame)
        
        detected_action = 'none'
        detected_confidence = 0.0
        
        # 创建显示帧（在原始帧上绘制）
        display_frame = frame.copy()
        
        if persons:
            # 选择置信度最高的人体
            best_person = max(persons, key=lambda x: x['confidence'])
            bbox = best_person['bbox']
            keypoints = best_person['keypoints']
            
            x1, y1, x2, y2 = map(int, bbox)
            
            # 绘制人体检测框（绿色）
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(display_frame, f"Person {best_person['confidence']:.2f}", 
                       (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 绘制关键点（黄色）
            for kp_name, kp_data in keypoints.items():
                kp_x, kp_y, kp_conf = kp_data
                # 关键点圆圈
                cv2.circle(display_frame, (int(kp_x), int(kp_y)), 4, (0, 255, 255), -1)
                # 关键点标签（简写）
                cv2.putText(display_frame, kp_name[:2], (int(kp_x)+5, int(kp_y)),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
            
            # 调试信息：只在人数变化或达到间隔时输出
            if (len(persons) != self.last_debug_persons or 
                self.debug_frame_count >= self.debug_interval):
                print(f"[调试] 检测到 {len(persons)} 个人，最高置信度: {best_person['confidence']:.3f}")
                self.last_debug_persons = len(persons)
                self.debug_frame_count = 0
            
            # 2. 动作识别
            detected_action, detected_confidence = self.action_detector.detect_from_keypoints(
                keypoints, frame.shape[1], frame.shape[0]
            )
        else:
            # 没有检测到人时重置调试计数
            if self.last_debug_persons > 0:
                print(f"[调试] 未检测到人员")
                self.last_debug_persons = 0
                self.debug_frame_count = 0
        
        # 3. 发送动作到PC端
        current_time = time.time()
        if detected_action != 'none':
            if (detected_action != self.last_sent_action or 
                current_time - self.last_sent_time > self.action_cooldown):
                
                success = self.sender.send_action(
                    detected_action, 
                    detected_confidence,
                    {'num_persons': len(persons)}
                )
                
                if success:
                    self.last_sent_action = detected_action
                    self.last_sent_time = current_time
                    
                    # ✅ 只在识别到动作时显示信息
                    print(f"[识别] 检测到动作: {detected_action} (置信度: {detected_confidence:.2f})")
                    print(f"[发送] 已发送结果到PC端")
        
        return display_frame
    
    def run_no_display(self):
        """运行主循环（无显示模式 - 节省资源，只进行检测和发送）"""
        cap = cv2.VideoCapture(self.camera_id)
        if not cap.isOpened():
            print(f"[错误] 无法打开摄像头 {self.camera_id}")
            return
        
        # 设置摄像头参数
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        print("\n" + "=" * 60)
        print("系统运行中... (无显示模式 - 节省资源)")
        print("可识别动作: 挥手(wave)、欢呼(cheer)、比心(heart)、鼓掌(clap)")
        print("按 Ctrl+C 退出")
        print("=" * 60 + "\n")
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                self.frame_count += 1
                
                # 计算FPS
                current_time = time.time()
                if current_time - self.last_fps_time >= 1.0:
                    self.fps = self.frame_count / (current_time - self.last_fps_time)
                    self.frame_count = 0
                    self.last_fps_time = current_time
                
                # 1. 检测人体和关键点
                persons = self.detect_persons_with_pose(frame)
                
                detected_action = 'none'
                detected_confidence = 0.0
                
                if persons:
                    # 选择置信度最高的人体进行动作识别
                    best_person = max(persons, key=lambda x: x['confidence'])
                    keypoints = best_person['keypoints']
                    
                    # 2. 动作识别
                    detected_action, detected_confidence = self.action_detector.detect_from_keypoints(
                        keypoints, frame.shape[1], frame.shape[0]
                    )
                
                # 3. 发送动作到PC端
                if detected_action != 'none':
                    if (detected_action != self.last_sent_action or 
                        current_time - self.last_sent_time > self.action_cooldown):
                        
                        success = self.sender.send_action(
                            detected_action, 
                            detected_confidence,
                            {'num_persons': len(persons)}
                        )
                        
                        if success:
                            self.last_sent_action = detected_action
                            self.last_sent_time = current_time
                            
                            print(f"[识别] 检测到动作: {detected_action} (置信度: {detected_confidence:.2f})")
                            print(f"[发送] 已发送结果到PC端 (人数: {len(persons)})")
                
                # 添加简单的状态输出（每5秒一次）
                if self.frame_count % 150 == 0:  # 约每5秒（30fps）
                    conn_status = "已连接" if self.sender.connected else "未连接"
                    print(f"[状态] FPS: {self.fps:.1f}, 连接状态: {conn_status}")
                    
        except KeyboardInterrupt:
            print("\n[中断] 用户终止程序")
        finally:
            cap.release()
            self.sender.close()
            print("\n系统已退出")

    def run(self):
        """运行主循环（显示模式 - 包含检测框和关键点）"""
        cap = cv2.VideoCapture(self.camera_id)
        if not cap.isOpened():
            print(f"[错误] 无法打开摄像头 {self.camera_id}")
            return
        
        # 设置摄像头参数
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        print("\n" + "=" * 60)
        print("系统运行中... (显示模式 - 含检测框)")
        print("可识别动作: 挥手(wave)、欢呼(cheer)、比心(heart)、鼓掌(clap)")
        print("按 'q' 键退出")
        print("=" * 60 + "\n")
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # 处理帧并获取带标注的显示帧
                display_frame = self.process_frame(frame)
                
                # 添加状态信息到画面角落
                cv2.putText(display_frame, f"FPS: {self.fps:.1f}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                conn_status = "Connected" if self.sender.connected else "Disconnected"
                color = (0, 255, 0) if self.sender.connected else (0, 0, 255)
                cv2.putText(display_frame, f"PC: {conn_status}", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                
                if self.last_sent_action != 'none':
                    action_text = f"Action: {self.last_sent_action}"
                    cv2.putText(display_frame, action_text, (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                cv2.imshow('Board Client - 310B', display_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                    
        except KeyboardInterrupt:
            print("\n[中断] 用户终止程序")
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.sender.close()
            print("\n系统已退出")


def main():
    parser = argparse.ArgumentParser(description='310B板卡端客户端 - 动作识别系统')
    parser.add_argument('--models', type=str, default='./models', help='模型文件目录')
    parser.add_argument('--server_ip', type=str, required=True, help='PC端服务器IP地址')
    parser.add_argument('--server_port', type=int, default=8888, help='服务器端口')
    parser.add_argument('--camera', type=int, default=0, help='摄像头ID')
    parser.add_argument('--no-display', action='store_true', help='不显示摄像头画面（节省资源）')
    parser.add_argument('--debug', action='store_true', help='启用详细调试输出')
    args = parser.parse_args()
    
    client = BoardClient(
        models_dir=args.models,
        server_ip=args.server_ip,
        server_port=args.server_port,
        camera_id=args.camera
    )
    
    if client.yolo is not None:
        if args.no_display:
            # 无显示模式：不显示画面，节省资源
            client.run_no_display()
        else:
            # 默认模式：显示摄像头画面（包含检测框）
            client.run()
    else:
        print("[错误] YOLO模型未加载，无法启动")


if __name__ == '__main__':
    main()
