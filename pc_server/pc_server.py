#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pc_server.py - PC端服务器程序 (方特乐园IP互动系统)
功能：
1. 监听TCP端口，接收来自310B板卡的动作/表情消息
2. 根据识别结果播放对应的《熊出没》IP互动视频
3. 提供美观的可视化界面显示状态、性能指标和客流信息
4. 支持多种IP联动形式：虚拟角色对话、动作互动、剧情分支
5. 创新功能：客流密度检测、异常行为预警

依赖：cv2, PIL, numpy, socket, json
"""

import cv2
import numpy as np
import sys
import os
import socket
import json
import time
import threading
import argparse
from collections import deque
import queue
from threading import Thread
from PIL import Image, ImageDraw, ImageFont
import random


class PerformanceMonitor:
    """性能监控类 - 统计延迟、准确率等指标"""
    
    def __init__(self, window_size=100):
        self.window_size = window_size
        self.latencies = deque(maxlen=window_size)  # 延迟记录
        self.actions_received = deque(maxlen=window_size)  # 接收的动作
        self.actions_correct = deque(maxlen=window_size)  # 正确识别的动作
        self.start_time = time.time()
        
    def record_latency(self, latency_ms):
        """记录响应延迟（毫秒）"""
        self.latencies.append(latency_ms)
    
    def record_action(self, action, is_correct=True):
        """记录动作识别结果"""
        self.actions_received.append(action)
        if is_correct:
            self.actions_correct.append(action)
    
    def get_avg_latency(self):
        """获取平均延迟"""
        if not self.latencies:
            return 0.0
        return sum(self.latencies) / len(self.latencies)
    
    def get_max_latency(self):
        """获取最大延迟"""
        if not self.latencies:
            return 0.0
        return max(self.latencies)
    
    def get_min_latency(self):
        """获取最小延迟"""
        if not self.latencies:
            return 0.0
        return min(self.latencies)
    
    def get_accuracy(self):
        """获取识别准确率"""
        if not self.actions_received:
            return 0.0
        return len(self.actions_correct) / len(self.actions_received) * 100
    
    def get_total_actions(self):
        """获取总动作数"""
        return len(self.actions_received)
    
    def get_uptime(self):
        """获取运行时长（秒）"""
        return time.time() - self.start_time
    
    def get_stats(self):
        """获取完整统计信息"""
        return {
            'avg_latency': self.get_avg_latency(),
            'max_latency': self.get_max_latency(),
            'min_latency': self.get_min_latency(),
            'accuracy': self.get_accuracy(),
            'total_actions': self.get_total_actions(),
            'uptime': self.get_uptime()
        }


class CrowdDensityDetector:
    """客流密度检测器（创新功能）"""
    
    def __init__(self):
        self.current_density = 0  # 当前人数
        self.density_history = deque(maxlen=60)  # 60秒历史
        self.alert_threshold = 5  # 拥挤阈值
        self.warning_threshold = 3  # 警告阈值
        self.abnormal_behavior_detected = False
        self.last_alert_time = 0
        self.alert_cooldown = 10  # 警报冷却时间（秒）
        
    def update_density(self, person_count):
        """更新客流密度"""
        self.current_density = person_count
        self.density_history.append({
            'count': person_count,
            'timestamp': time.time()
        })
        
    def check_abnormal_behavior(self, behavior_type=None):
        """检测异常行为"""
        if behavior_type:
            self.abnormal_behavior_detected = True
            return True
        return False
    
    def get_density_level(self):
        """获取密度等级"""
        if self.current_density >= self.alert_threshold:
            return 'crowded', (0, 0, 255)  # 红色
        elif self.current_density >= self.warning_threshold:
            return 'warning', (0, 165, 255)  # 橙色
        else:
            return 'normal', (0, 255, 0)  # 绿色
    
    def should_alert(self):
        """是否应该发出警报"""
        level, _ = self.get_density_level()
        current_time = time.time()
        
        if level in ['crowded', 'warning'] and \
           (current_time - self.last_alert_time) > self.alert_cooldown:
            self.last_alert_time = current_time
            return True
        return False
    
    def get_stats(self):
        """获取统计信息"""
        level, color = self.get_density_level()
        avg_density = 0
        if self.density_history:
            avg_density = sum(d['count'] for d in self.density_history) / len(self.density_history)
        
        return {
            'current_density': self.current_density,
            'average_density': avg_density,
            'level': level,
            'color': color,
            'abnormal_behavior': self.abnormal_behavior_detected
        }


class VideoPlayer:
    """视频播放器类 - 集成到主界面中"""
    
    def __init__(self):
        self.playing = False
        self.cap = None
        self.video_path = None
        self.current_frame = None
        self.frame_rate = 0
        self.last_frame_time = 0
        self.display_duration = 0
        self.start_time = 0
        self.frame_delay = 0
        # 使用主窗口名称，虽然不再直接imshow，但保持兼容性或用于调试
        self.window_name = 'Fantawild IP Interaction System' 
        
    def play(self, video_path):
        """准备播放视频"""
        if not os.path.exists(video_path):
            print(f"[警告] 视频文件不存在: {video_path}")
            return False
        
        if self.cap:
            self.cap.release()
        
        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            print(f"[错误] 无法打开视频: {video_path}")
            return False
        
        self.frame_rate = self.cap.get(cv2.CAP_PROP_FPS)
        if self.frame_rate <= 0 or self.frame_rate > 120:
            self.frame_rate = 30.0
        
        self.frame_delay = max(1, int(1000.0 / self.frame_rate))
        total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.display_duration = total_frames / self.frame_rate if self.frame_rate > 0 else 0
        
        self.video_path = video_path
        self.playing = True
        self.start_time = time.time()
        self.last_frame_time = time.time()
        self.current_frame = None
        
        print(f"[播放] 开始播放: {os.path.basename(video_path)}")
        print(f"       时长: {self.display_duration:.1f}秒, 帧率: {self.frame_rate:.1f}fps")
        
        return True
    
    def get_current_frame(self):
        """获取当前视频帧（不显示）"""
        if not self.playing or not self.cap:
            return None
        
        current_time = time.time()
        elapsed_since_last_frame = (current_time - self.last_frame_time) * 1000
        
        # 如果还没到下一帧的时间，返回上一帧
        if elapsed_since_last_frame < self.frame_delay:
            return self.current_frame
        
        ret, frame = self.cap.read()
        if not ret:
            # 视频结束
            return None
        
        if frame is not None and frame.size != 0:
            self.last_frame_time = time.time()
            self.current_frame = frame
            return frame
        
        return None
    
    def update(self):
        """主循环中调用，检查视频是否还在播放并预取帧"""
        if not self.playing or not self.cap:
            return False
        
        # 尝试获取新帧，这会更新 internal state
        frame = self.get_current_frame()
        
        # 如果 get_current_frame 返回 None 且是因为视频读完(ret=False)，则停止
        # 注意：get_current_frame 在 ret=False 时没有立即 stop，我们需要在这里处理
        # 简单的做法是检查 cap 的位置或者重新读取一次判断，但这里简化处理：
        # 如果 playing 为真，但连续多次拿不到帧且时间远超 delay，可能已结束。
        # 更严谨的方式是在 get_current_frame 里处理 stop，或者这里判断：
        
        if frame is None:
             # 再次检查是否是因为读取失败导致的None
             # 由于 get_current_frame 内部如果 ret=False 并没有立即 stop，我们需要在这里处理
             # 实际上，如果 ret=False, cap 已经到了末尾。
             # 让我们修正 get_current_frame 的行为或者在这里判断
             
             # 简单判断：如果当前时间远超最后一帧时间 + 缓冲，且没拿到帧，可能结束了
             # 但最可靠的是看 get_current_frame 里的 ret。
             # 修改策略：让 get_current_frame 在 ret=False 时触发 stop 标记或者返回特定值？
             # 不，我们在 update 里显式读取一次来判断状态更清晰，或者依赖 get_current_frame 的副作用。
             
             # 为了保持简洁，我们假设如果 get_current_frame 返回 None 且不是因为时间未到，那就是结束了。
             # 但由于 get_current_frame 封装了时间判断，外部很难知道原因。
             
             # 改进：直接在 update 里执行读取逻辑，或者让 get_current_frame 暴露更多状态。
             # 这里采用参考方案：update 只负责推进状态，渲染由 render_to_canvas 或主循环调用 get_current_frame 完成。
             
             # 如果 get_current_frame 返回 None，我们需要确认是否该停止。
             # 检查 cap 属性
             if self.cap.get(cv2.CAP_PROP_POS_FRAMES) >= self.cap.get(cv2.CAP_PROP_FRAME_COUNT) and self.cap.get(cv2.CAP_PROP_FRAME_COUNT) > 0:
                 self.stop()
                 return False
                 
        return True
    
    def stop(self):
        """停止播放"""
        if self.cap:
            self.cap.release()
            self.cap = None
        
        self.playing = False
        self.video_path = None
        self.current_frame = None
        print(f"[播放] 视频播放结束")
    
    def is_playing(self):
        """检查是否正在播放"""
        return self.playing

    def render_to_canvas(self, canvas, x, y, width, height):
        """将当前视频帧渲染到画布指定区域"""
        if not self.playing or self.current_frame is None:
            return canvas
        
        # 调整视频帧大小以适应显示区域
        try:
            frame_resized = cv2.resize(self.current_frame, (width, height))
            
            # 确保区域在画布范围内
            h, w, _ = canvas.shape
            if y + height > h or x + width > w:
                # 简单的裁剪逻辑，或者报错，这里假设传入参数合法
                pass
            
            # 将视频帧复制到画布的指定区域
            canvas[y:y+height, x:x+width] = frame_resized
            
            # 添加播放状态提示
            cv2.putText(canvas, "▶ 正在播放", (x+10, y+30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        except Exception as e:
            print(f"[渲染错误] {e}")
            
        return canvas


class TCPServer:
    """TCP服务器 - 接收来自板卡的连接和消息"""
    
    def __init__(self, host='0.0.0.0', port=8888):
        self.host = host
        self.port = port
        self.sock = None
        self.clients = []
        self.message_queue = queue.Queue()
        
        self.server_thread = Thread(target=self._server_loop, daemon=True)
        self.server_thread.start()
        
        print(f"[TCPServer] 服务器已启动，监听 {host}:{port}")
    
    def _server_loop(self):
        """服务器主循环"""
        while True:
            try:
                if self.sock is None:
                    self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    self.sock.bind((self.host, self.port))
                    self.sock.listen(5)
                    print(f"[TCPServer] 等待客户端连接...")
                
                client_sock, client_addr = self.sock.accept()
                print(f"[TCPServer] 新客户端连接: {client_addr}")
                
                self.clients.append(client_sock)
                
                recv_thread = Thread(
                    target=self._recv_loop,
                    args=(client_sock, client_addr),
                    daemon=True
                )
                recv_thread.start()
                
            except Exception as e:
                print(f"[TCPServer] 服务器错误: {e}")
                if self.sock:
                    try:
                        self.sock.close()
                    except:
                        pass
                    self.sock = None
                time.sleep(1)
    
    def _recv_loop(self, client_sock, client_addr):
        """客户端接收循环"""
        try:
            while True:
                length_data = self._recv_all(client_sock, 4)
                if not length_data:
                    break
                
                length = int.from_bytes(length_data, byteorder='big')
                json_data = self._recv_all(client_sock, length)
                if not json_data:
                    break
                
                try:
                    message = json.loads(json_data.decode('utf-8'))
                    print(f"[TCPServer] 收到消息: {message.get('action', 'unknown')}")
                    self.message_queue.put(message)
                    
                except json.JSONDecodeError as e:
                    print(f"[TCPServer] JSON解析失败: {e}")
                
        except Exception as e:
            print(f"[TCPServer] 客户端 {client_addr} 断开: {e}")
        finally:
            if client_sock in self.clients:
                self.clients.remove(client_sock)
            try:
                client_sock.close()
            except:
                pass
    
    def _recv_all(self, sock, size):
        """接收指定大小的数据"""
        data = b''
        while len(data) < size:
            chunk = sock.recv(size - len(data))
            if not chunk:
                return None
            data += chunk
        return data
    
    def get_message(self):
        """从队列获取消息（非阻塞）"""
        try:
            return self.message_queue.get_nowait()
        except queue.Empty:
            return None
    
    def close(self):
        """关闭服务器"""
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
            self.sock = None
        
        # 关闭所有客户端连接
        for client in self.clients[:]:
            try:
                client.close()
            except:
                pass
        self.clients.clear()
        
        print("[TCPServer] 服务器已关闭")


class ThemeUIRenderer:
    """方特主题UI渲染器 - 创建美观的界面"""
    
    def __init__(self):
        # 方特主题配色方案
        self.colors = {
            'background': (255, 248, 220),  # 米黄色背景
            'primary': (255, 140, 0),       # 方特橙色
            'secondary': (255, 215, 0),     # 金色
            'accent': (255, 99, 71),        # 番茄红
            'text_dark': (50, 50, 50),      # 深灰色文字
            'text_light': (255, 255, 255),  # 白色文字
            'success': (0, 200, 0),         # 绿色
            'warning': (255, 165, 0),       # 橙色
            'danger': (255, 0, 0),          # 红色
            'info': (30, 144, 255),         # 蓝色
        }
        
        # 加载中文字体
        self.font_large = self._load_chinese_font(32)
        self.font_medium = self._load_chinese_font(24)
        self.font_small = self._load_chinese_font(18)
        self.font_tiny = self._load_chinese_font(14)
        
        # 缓存背景图片（避免重复加载）
        self.background_image = None
        self._load_background_cache()
        
    def _load_background_cache(self):
        """在初始化时加载并缓存背景图片"""
        width, height = 1280, 720
        bg_path = '/home/dikl/JCDL_test/assets/background.png'
        
        if os.path.exists(bg_path):
            try:
                # 加载图片
                bg_img = cv2.imread(bg_path, cv2.IMREAD_COLOR)
                
                if bg_img is not None:
                    # 调整大小到1280x720
                    bg_img = cv2.resize(bg_img, (width, height))
                    self.background_image = bg_img
                    print(f"[背景] 已加载并缓存真实背景图片: {bg_path}")
                    print(f"[背景] 图片尺寸: {bg_img.shape[1]}x{bg_img.shape[0]}")
                    return
                else:
                    print(f"[警告] 无法读取背景图片: {bg_path}")
            except Exception as e:
                print(f"[警告] 加载背景图片失败: {e}")
        
        # 如果图片不存在或加载失败，使用代码绘制的森林背景
        print("[背景] 使用代码绘制的森林背景")
        self.background_image = self._draw_forest_background(width, height)
    
    def _load_chinese_font(self, size):
        """加载中文字体"""
        try:
            font_paths = [
                '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
                '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
                '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            ]
            
            for font_path in font_paths:
                if os.path.exists(font_path):
                    return ImageFont.truetype(font_path, size)
            
            return ImageFont.load_default()
        except:
            return ImageFont.load_default()
    
    def create_main_interface(self, stats, crowd_stats, recent_actions, response_text, 
                             is_playing=False, client_count=0, video_frame=None):
        """创建主界面"""
        width, height = 1280, 720
        
        # 使用缓存的背景图片（避免重复加载）
        img = self.background_image.copy()  # 复制一份，避免修改原始缓存
        
        # 转换为PIL图像
        img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        
        # 注意：背景图片已有标题栏，无需绘制
        
        # 根据背景图片位置调整面板坐标
        # 左上角木屋：系统状态
        self._draw_status_panel(draw, stats, client_count, is_playing, offset_x=30, offset_y=120)
        
        # 右上角卷轴：性能监控
        self._draw_performance_panel(draw, stats, offset_x=970, offset_y=120)
        
        # 如果有视频帧，渲染到中间区域（在两个熊之间）
        if video_frame is not None:
            # 将OpenCV格式转换为PIL格式
            video_rgb = cv2.cvtColor(video_frame, cv2.COLOR_BGR2RGB)
            video_pil = Image.fromarray(video_rgb)
            
            # 视频显示区域（中间偏上，两个熊的上方）
            video_x, video_y = 450, 150
            video_width, video_height = 380, 220
            
            # 调整视频大小
            video_pil_resized = video_pil.resize((video_width, video_height), Image.LANCZOS)
            
            # 粘贴到主界面
            img_pil.paste(video_pil_resized, (video_x, video_y))
            
            # 添加边框
            draw.rectangle([video_x-2, video_y-2, video_x+video_width+2, video_y+video_height+2], 
                          outline=(255, 200, 100), width=3)
            
            # 添加播放状态提示
            try:
                font_small = self._load_chinese_font(16)
                draw.text((video_x+10, video_y+25), "▶ 正在播放", fill=(0, 255, 0), font=font_small)
            except:
                pass
        
        # 中下部：最近动作和IP回应（右下角两个公告板）
        self._draw_center_content(draw, recent_actions, response_text, offset_y=430)
        
        # 左下角：客流密度（蜂蜜罐）
        self._draw_crowd_panel(draw, crowd_stats, offset_x=30, offset_y=520, panel_width=320, panel_height=180)
        
        # 转换回OpenCV格式
        img_cv = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        
        return img_cv
    
    def _draw_forest_background(self, width, height):
        """绘制森林主题背景"""
        # 创建深绿色渐变背景
        img = np.zeros((height, width, 3), dtype=np.uint8)
        
        # 从上到下的渐变（深绿到浅绿）
        for y in range(height):
            ratio = y / height
            # 深绿色调
            r = int(34 + (100 - 34) * ratio)
            g = int(139 + (180 - 139) * ratio)
            b = int(34 + (80 - 34) * ratio)
            img[y, :] = [b, g, r]  # OpenCV使用BGR顺序
        
        # 添加一些装饰元素（简化的树木和花草）
        # 底部草地
        grass_height = 80
        for y in range(height - grass_height, height):
            ratio = (y - (height - grass_height)) / grass_height
            r = int(34 + 50 * ratio)
            g = int(139 + 80 * ratio)
            b = int(34 + 30 * ratio)
            img[y, :] = [b, g, r]
        
        # 绘制简化的树木轮廓（左侧和右侧）
        self._draw_tree_silhouette(img, x=50, y=height-200, height=180, color=(20, 80, 20))
        self._draw_tree_silhouette(img, x=1150, y=height-220, height=200, color=(25, 85, 25))
        self._draw_tree_silhouette(img, x=150, y=height-180, height=160, color=(15, 70, 15))
        
        # 添加一些小花点缀
        self._draw_flower(img, x=200, y=height-60, color=(255, 100, 150))
        self._draw_flower(img, x=800, y=height-50, color=(255, 200, 100))
        self._draw_flower(img, x=1000, y=height-70, color=(200, 100, 255))
        
        return img
    
    def _draw_tree_silhouette(self, img, x, y, height, color):
        """绘制简化的树木轮廓"""
        # 树干
        trunk_width = 15
        trunk_height = height // 3
        cv2.rectangle(img, 
                     (x - trunk_width//2, y - trunk_height),
                     (x + trunk_width//2, y),
                     color, -1)
        
        # 树冠（三角形）
        crown_points = np.array([
            [x, y - height],
            [x - height//3, y - trunk_height],
            [x + height//3, y - trunk_height]
        ], np.int32)
        cv2.fillPoly(img, [crown_points], color)
    
    def _draw_flower(self, img, x, y, color):
        """绘制简化的花朵"""
        # 花茎
        cv2.line(img, (x, y), (x, y+20), (34, 100, 34), 2)
        
        # 花瓣（小圆）
        for angle in range(0, 360, 60):
            import math
            px = int(x + 5 * math.cos(math.radians(angle)))
            py = int(y + 5 * math.sin(math.radians(angle)))
            cv2.circle(img, (px, py), 3, color, -1)
        
        # 花心
        cv2.circle(img, (x, y), 3, (255, 255, 0), -1)
    
    def _draw_header(self, draw, width):
        """绘制顶部标题栏（背景图片已有，此方法保留但不绘制背景，只添加熊掌装饰）"""
        # 背景图片已经包含标题栏，这里只添加一些额外装饰
        try:
            font_emoji = self._load_chinese_font(30)
            # 左侧熊掌
            draw.text((15, 5), "🐾", fill=(255, 220, 150), font=font_emoji)
            # 右侧熊掌
            draw.text((width-50, 5), "🐾", fill=(255, 220, 150), font=font_emoji)
        except:
            pass
    
    def _draw_status_panel(self, draw, stats, client_count=0, is_playing=False, offset_x=20, offset_y=100):
        """绘制左侧状态面板（木屋形状）"""
        x, y = offset_x, offset_y
        # 根据背景图片木屋大小调整
        panel_width, panel_height = 300, 200
        
        # 绘制木屋边框效果
        self._draw_wooden_cabin_frame(draw, x, y, panel_width, panel_height)
        
        # 标题（小一点，适应木屋）
        draw.text((x+20, y+12), "系统状态", fill=(80, 50, 20), font=self.font_small)
        
        # 内容（紧凑布局）
        content_y = y + 45
        line_height = 35
        
        status_items = [
            ("连接客户端:", f"{client_count} 个", (180, 120, 50)),
            ("视频播放:", "播放中" if is_playing else "空闲", (200, 150, 50)),
            ("运行时长:", self._format_uptime(stats['uptime']), (180, 120, 50)),
            ("总交互次数:", str(stats['total_actions']), (150, 180, 50)),
        ]
        
        for label, value, color in status_items:
            draw.text((x+15, content_y), label, fill=(60, 40, 20), font=self.font_tiny)
            draw.text((x+130, content_y), value, fill=color, font=self.font_tiny)
            content_y += line_height
    
    def _draw_wooden_cabin_frame(self, draw, x, y, width, height):
        """绘制木屋边框效果"""
        # 外框（深棕色）
        draw.rounded_rectangle([x, y, x+width, y+height], radius=10,
                              fill=(210, 180, 140), outline=(120, 80, 40), width=5)
        
        # 内框（浅木色）
        margin = 8
        draw.rounded_rectangle([x+margin, y+margin, x+width-margin, y+height-margin], 
                              radius=8, fill=(235, 210, 170), outline=(160, 120, 60), width=3)
        
        # 木纹效果（横向线条）
        for i in range(3):
            line_y = y + margin + 20 + i * 80
            draw.line([(x+margin+5, line_y), (x+width-margin-5, line_y)], 
                     fill=(190, 160, 120), width=2)
        
        # 顶部装饰（蜂蜜滴落效果）
        for i in range(5):
            drip_x = x + 30 + i * 70
            draw.ellipse([drip_x-8, y-5, drip_x+8, y+10], fill=(255, 200, 50))
    
    def _draw_performance_panel(self, draw, stats, offset_x=960, offset_y=100):
        """绘制右侧性能监控面板（卷轴形状）"""
        x, y = offset_x, offset_y
        # 根据背景图片卷轴大小调整
        panel_width, panel_height = 260, 280
        
        # 绘制卷轴边框效果
        self._draw_scroll_frame(draw, x, y, panel_width, panel_height)
        
        # 标题
        draw.text((x+20, y+15), "性能监控", fill=(100, 60, 30), font=self.font_medium)
        
        # 内容
        content_y = y + 55
        line_height = 40
        
        # 延迟统计
        avg_lat = stats['avg_latency']
        lat_color = (0, 150, 0) if avg_lat < 100 else \
                   (200, 150, 0) if avg_lat < 300 else (200, 50, 0)
        
        perf_items = [
            ("平均延迟:", f"{avg_lat:.1f} ms", lat_color),
            ("最小延迟:", f"{stats['min_latency']:.1f} ms", (50, 100, 180)),
            ("最大延迟:", f"{stats['max_latency']:.1f} ms", (180, 100, 50)),
            ("识别准确率:", f"{stats['accuracy']:.1f}%", (0, 150, 0)),
        ]
        
        for label, value, color in perf_items:
            draw.text((x+15, content_y), label, fill=(80, 50, 30), font=self.font_small)
            draw.text((x+120, content_y), value, fill=color, font=self.font_small)
            content_y += line_height
    
    def _draw_scroll_frame(self, draw, x, y, width, height):
        """绘制卷轴边框效果"""
        # 卷轴主体（米黄色）
        draw.rounded_rectangle([x, y, x+width, y+height], radius=5,
                              fill=(245, 225, 190), outline=(160, 120, 70), width=4)
        
        # 顶部卷轴杆
        draw.rectangle([x-5, y-8, x+width+5, y+8], fill=(140, 100, 50), outline=(100, 70, 30), width=2)
        draw.ellipse([x-12, y-10, x+8, y+10], fill=(160, 120, 60))
        draw.ellipse([x+width-8, y-10, x+width+12, y+10], fill=(160, 120, 60))
        
        # 底部卷轴杆
        draw.rectangle([x-5, y+height-8, x+width+5, y+height+8], fill=(140, 100, 50), outline=(100, 70, 30), width=2)
        draw.ellipse([x-12, y+height-10, x+8, y+height+10], fill=(160, 120, 60))
        draw.ellipse([x+width-8, y+height-10, x+width+12, y+height+10], fill=(160, 120, 60))
        
        # 卷轴纹理（纵向线条）
        for i in range(4):
            line_x = x + 30 + i * 65
            draw.line([(line_x, y+15), (line_x, y+height-15)], 
                     fill=(220, 200, 170), width=1)
    
    def _draw_crowd_panel(self, draw, crowd_stats, offset_x=20, offset_y=560, panel_width=350, panel_height=150):
        """绘制左下角客流密度面板（棕色木板风格）"""
        x, y = offset_x, offset_y
        
        # 绘制棕色木板边框效果
        self._draw_wooden_board_frame(draw, x, y, panel_width, panel_height)
        
        # 标题
        draw.text((x+20, y+15), "客流监测", fill=(80, 50, 20), font=self.font_medium)
        
        # 内容 - 所有数字都显示为整数
        content_y = y + 55
        line_height = 40
        
        # 当前人数
        current_count = int(crowd_stats['current_density']) if crowd_stats else 0
        draw.text((x+20, content_y), f"当前人数: {current_count}人", fill=(60, 40, 20), font=self.font_small)
        content_y += line_height
        
        # 平均人数（四舍五入为整数）
        avg_count = int(round(crowd_stats['average_density'])) if crowd_stats else 0
        draw.text((x+20, content_y), f"平均人数: {avg_count}人", fill=(60, 40, 20), font=self.font_small)
        content_y += line_height
        
        # 密度等级
        level_text = {
            'normal': '正常 🟢',
            'warning': '较拥挤 🟠', 
            'crowded': '拥挤 🔴'
        }.get(crowd_stats['level'] if crowd_stats else 'normal', '未知')
        draw.text((x+20, content_y), f"密度等级: {level_text}", fill=(60, 40, 20), font=self.font_small)
    
    def _draw_wooden_board_frame(self, draw, x, y, width, height):
        """绘制棕色木板边框效果"""
        # 木板主体（深棕色）
        draw.rounded_rectangle([x, y, x+width, y+height], radius=8,
                              fill=(160, 120, 80), outline=(100, 70, 40), width=3)
        
        # 内部稍亮的区域
        margin = 6
        draw.rounded_rectangle([x+margin, y+margin, x+width-margin, y+height-margin], 
                              radius=6, fill=(190, 150, 110), outline=(130, 90, 60), width=2)
        
        # 木纹效果（横向线条）
        for i in range(4):
            line_y = y + margin + 20 + i * 30
            draw.line([(x+margin+10, line_y), (x+width-margin-10, line_y)], 
                     fill=(140, 100, 70), width=1)
    
    def _draw_center_content(self, draw, recent_actions, response_text, offset_y=400):
        """绘制中间内容区域（公告板形状）"""
        # 根据背景图片调整：右下角两个公告板
        left_x, left_y = 730, offset_y  # 右移
        right_x, right_y = 970, offset_y
        panel_width, panel_height = 220, 200
        
        # 左侧公告板：最近动作历史
        self._draw_notice_board(draw, left_x, left_y, panel_width, panel_height, "最近动作")
        
        action_y = left_y + 45
        if recent_actions:
            for i, action_record in enumerate(recent_actions[-4:]):  # 显示最近4条
                action = action_record['action']
                conf = action_record['confidence']
                time_str = time.strftime('%H:%M:%S', time.localtime(action_record['time']))
                
                action_text = f"• {action} ({conf:.2f})"
                draw.text((left_x+15, action_y), action_text, fill=(60, 40, 20), font=self.font_tiny)
                action_y += 35
        else:
            draw.text((left_x+15, action_y), "暂无动作记录", fill=(150, 120, 80), font=self.font_tiny)
        
        # 右侧公告板：响应文本
        self._draw_notice_board(draw, right_x, right_y, panel_width, panel_height, "IP回应")
        
        if response_text:
            # 自动换行
            max_chars = 12
            lines = [response_text[i:i+max_chars] for i in range(0, len(response_text), max_chars)]
            
            resp_y = right_y + 45
            for line in lines[:5]:
                draw.text((right_x+15, resp_y), line, fill=(180, 80, 50), font=self.font_small)
                resp_y += 35
        else:
            draw.text((right_x+15, right_y+45), "等待互动...", fill=(150, 120, 80), font=self.font_tiny)
    
    def _draw_notice_board(self, draw, x, y, width, height, title):
        """绘制公告板边框效果"""
        # 根据背景图片调整：简化公告板样式
        # 木板背景（浅棕色）
        draw.rounded_rectangle([x, y, x+width, y+height], radius=6,
                              fill=(230, 200, 150), outline=(160, 120, 60), width=3)
        
        # 内框（米白色）
        margin = 8
        draw.rounded_rectangle([x+margin, y+margin, x+width-margin, y+height-margin], 
                              radius=4, fill=(250, 240, 220), outline=(200, 170, 120), width=2)
        
        # 标题（小一点）
        draw.text((x+margin+10, y+margin+5), title, fill=(100, 60, 20), font=self.font_small)
        
        # 分隔线
        line_y = y + margin + 30
        draw.line([(x+margin+5, line_y), (x+width-margin-5, line_y)], fill=(180, 150, 100), width=2)
    
    def _format_uptime(self, seconds):
        """格式化运行时长"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"


class PCServer:
    """PC端主程序 - 方特乐园IP互动系统"""
    
    def __init__(self, assets_dir='/home/dikl/JCDL_test/video', port=8888, simulate_mode=False):
        """初始化PC服务器"""
        os.environ["QT_QPA_PLATFORM"] = "xcb"
        os.environ["GDK_BACKEND"] = "x11"
        
        print("=" * 80)
        print("🎢 方特乐园 IP智能互动系统 - 启动中...")
        print("=" * 80)
        
        self.assets_dir = assets_dir
        self.port = port
        self.simulate_mode = simulate_mode  # 模拟模式标志
        
        # 视频播放器
        self.video_player = VideoPlayer()
        
        # TCP服务器
        self.server = TCPServer(host='0.0.0.0', port=port)
        
        # 性能监控
        self.perf_monitor = PerformanceMonitor()
        
        # 客流密度检测
        self.crowd_detector = CrowdDensityDetector()
        
        # UI渲染器
        self.ui_renderer = ThemeUIRenderer()
        
        # IP联动配置 - 实现3种联动形式
        self.interaction_config = {
            # 形式1: 虚拟角色对话
            'wave': {
                'type': 'dialogue',
                'videos': ['xiongda-hello.mp4'],
                'texts': ['熊大：你好呀，欢迎来到方特！', '熊二：嘿嘿，一起玩吧！'],
                'ar_effects': ['欢迎特效']
            },
            'heart': {
                'type': 'dialogue',
                'videos': ['hello.mp4'],
                'texts': ['熊大：哇，谢谢你的爱心！', '熊二：我也爱你哟！'],
                'ar_effects': ['爱心特效']
            },
            
            # 形式2: 动作互动
            'cheer': {
                'type': 'action_interaction',
                'videos': ['xiongda_watermark.mp4'],
                'texts': ['太棒了！让我们一起欢呼！', '熊二：好开心啊！'],
                'ar_effects': ['庆祝特效', '彩带飘落']
            },
            'clap': {
                'type': 'action_interaction',
                'videos': ['hello.mp4'],
                'texts': ['鼓掌太棒了！精彩精彩！', '熊大：再来一个！'],
                'ar_effects': ['掌声特效']
            },
            
            # 形式3: 剧情分支切换
            'scenario': {
                'type': 'story_branch',
                'branches': {
                    'happy_wave': {
                        'videos': ['xiongda-hello.mp4'],
                        'texts': ['熊大：你看起来很开心呢！', '让我们开始快乐之旅吧！'],
                    },
                    'excited_cheer': {
                        'videos': ['xiongda_watermark.mp4'],
                        'texts': ['熊二：哇哦！太令人兴奋了！', '一起庆祝这个美好时刻！'],
                    },
                    'loving_heart': {
                        'videos': ['xiongda_cheer.mp4'],
                        'texts': ['熊大：好温暖的心意！', '我也爱你！'],
                    },
                }
            },
            
            # 表情互动
            'emotion': {
                'type': 'emotion_response',
                'emotions': {
                    'happy': {
                        'videos': ['xiongda-hello.mp4'],
                        'texts': ['看到你开心的笑容，我也很高兴！'],
                    },
                    'surprised': {
                        'videos': ['xiongda_cheer.mp4'],
                        'texts': ['哇！有什么惊喜吗？'],
                    },
                }
            }
        }
        
        # 冷却时间
        self.cooldown_time = 3.0
        self.last_interaction_time = 0
        
        # 响应文本显示历史
        self.response_text = ''
        self.response_time = 0
        
        # 状态显示
        self.action_history = deque(maxlen=10)
        
        # 检查素材
        self._check_assets()
        
        print("=" * 80)
        print("✅ 系统初始化完成！")
        print("=" * 80)
    
    def _check_assets(self):
        """检查素材文件"""
        abs_assets_dir = os.path.abspath(self.assets_dir)
        print(f"[素材] 正在检查目录: {abs_assets_dir}")
        
        if not os.path.exists(abs_assets_dir):
            print(f"[错误] 视频目录不存在: {abs_assets_dir}")
            return

        all_files = os.listdir(abs_assets_dir)
        videos = [f for f in all_files if f.lower().endswith('.mp4')]
        
        print(f"[素材] 视频文件数量: {len(videos)}")
        
        if videos:
            for v in videos:
                full_path = os.path.join(abs_assets_dir, v)
                print(f"       ✓ {v} ({os.path.getsize(full_path)//1024} KB)")
        else:
            print(f"[警告] 未发现 .mp4 视频文件")
    
    def handle_message(self, message):
        """处理来自板卡的消息"""
        receive_time = time.time()
        action = message.get('action', 'none')
        confidence = message.get('confidence', 0.0)
        timestamp = message.get('timestamp', receive_time)
        details = message.get('details', {})
        
        # 计算延迟
        latency_ms = (receive_time - timestamp) * 1000
        self.perf_monitor.record_latency(latency_ms)
        
        # 记录历史
        self.action_history.append({
            'action': action,
            'confidence': confidence,
            'time': receive_time
        })
        
        # 记录性能
        self.perf_monitor.record_action(action, confidence > 0.7)
        
        print(f"[处理] 动作: {action}, 置信度: {confidence:.2f}, 延迟: {latency_ms:.1f}ms")
        
        # ✅ 关键修复：从details中获取当前检测人数并更新客流密度
        num_persons = details.get('num_persons', 0)
        self.crowd_detector.update_density(num_persons)
        
        # 检查冷却时间
        current_time = time.time()
        if current_time - self.last_interaction_time < self.cooldown_time:
            print(f"[跳过] 冷却中，还需 {self.cooldown_time - (current_time - self.last_interaction_time):.1f}秒")
            return
        
        # 获取响应
        video_path, text = self.get_video_response(action, details)
        
        if video_path and os.path.exists(video_path):
            # 立即更新响应文本（在视频播放前）
            self.response_text = text if text else f"响应动作: {action}"
            self.response_time = current_time
            
            print(f"[响应] 准备播放视频: {os.path.basename(video_path)}")
            print(f"       文本: {text}")
            
            # 开始播放视频
            self.video_player.play(video_path)
            self.last_interaction_time = current_time
        elif video_path:
            print(f"[警告] 视频不存在: {video_path}")
            # 即使视频不存在，也显示文本回应
            self.response_text = text if text else f"识别到动作: {action}"
            self.response_time = current_time
        else:
            print(f"[警告] 未配置动作 '{action}' 的响应")
    
    def get_video_response(self, action, details=None):
        """获取动作对应的视频和文本"""
        if details is None:
            details = {}
            
        config = self.interaction_config.get(action)
        if not config:
            return None, None
        
        # 处理剧情分支
        if action == 'scenario':
            scenario = details.get('scenario', 'happy_wave')
            branch_config = config['branches'].get(scenario)
            if branch_config:
                config = branch_config
            else:
                return None, None
        
        # 处理表情响应
        if action == 'emotion':
            emotion = details.get('emotion', 'happy')
            emotion_config = config['emotions'].get(emotion)
            if emotion_config:
                config = emotion_config
            else:
                return None, None
        
        # 随机选择视频和文本
        video_file = random.choice(config['videos']) if config['videos'] else None
        video_path = os.path.join(self.assets_dir, video_file) if video_file else None
        text = random.choice(config['texts']) if config['texts'] else None
        
        return video_path, text
    
    def simulate_crowd_density(self):
        """模拟客流密度变化（演示用）"""
        # 在实际应用中，这里应该通过YOLO检测真实人数
        # 演示模式下随机生成
        base_count = 2
        variation = random.randint(-1, 3)
        current_count = max(0, base_count + variation)
        
        self.crowd_detector.update_density(current_count)
        
        # 偶尔模拟异常行为
        if random.random() < 0.05:  # 5%概率
            self.crowd_detector.check_abnormal_behavior("推搡")
        else:
            self.crowd_detector.abnormal_behavior_detected = False
    
    def run(self):
        """运行主循环"""
        print("\n" + "=" * 80)
        print("🚀 系统运行中...")
        print("=" * 80)
        print("操作说明:")
        print("  - 按 'q' 键退出程序")
        print("  - 按 'ESC' 键停止正在播放的视频")
        print("  - 按 't' 键手动测试视频播放")
        print("  - 按 'c' 键模拟客流密度变化")

        # 添加对 crowd_detector 的更新逻辑
        # 从 action_history 中获取当前检测到的人数
        # 修正: 原始代码缺少此逻辑，导致密度始终为0
        while True:
            # 获取来自服务器的消息
            message = self.server.get_message()
            
            if message is not None:
                # 处理消息
                self.handle_message(message)
            
            # 关键修复1: 实时获取客户端数量
            current_client_count = len(self.server.clients)
            
            # ✅ 移除错误的客流密度计算逻辑，因为handle_message中已经正确更新了
            
            # 检查是否需要模拟客流密度
            if self.simulate_mode:
                self.simulate_crowd_density()
            
            # 检查键盘输入
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('t'):
                # 手动测试视频播放 - 使用通用方法
                self._test_video_playback()
            elif key == ord('c'):
                # 手动触发客流密度模拟
                self.simulate_crowd_density()
            
            # 渲染界面
            stats = self.perf_monitor.get_stats()
            crowd_stats = self.crowd_detector.get_stats()
            recent_actions = list(self.action_history)
            response_text = self.response_text
            
            # 创建主界面（传入实时客户端数量）
            canvas = self.ui_renderer.create_main_interface(
                stats=stats,
                crowd_stats=crowd_stats,
                recent_actions=recent_actions,
                response_text=response_text,
                is_playing=self.video_player.is_playing(),
                client_count=current_client_count,  # 使用实时数量
                video_frame=self.video_player.get_current_frame()
            )
            
            # 显示界面
            cv2.imshow('Fantawild IP Interaction System', canvas)
            
            # 更新视频播放器
            self.video_player.update()

        # 清理资源
        self.server.close()
        self.video_player.stop()
        cv2.destroyAllWindows()
    
    def _test_video_playback(self):
        """测试视频播放"""
        abs_assets_dir = os.path.abspath(self.assets_dir)
        if os.path.exists(abs_assets_dir):
            videos = [f for f in os.listdir(abs_assets_dir) if f.lower().endswith('.mp4')]
            if videos:
                test_video = os.path.join(abs_assets_dir, videos[0])
                print(f"[测试] 找到视频: {videos[0]}，开始播放...")
                self.video_player.play(test_video)
                self.response_text = f"测试播放: {videos[0]}"
                self.response_time = time.time()
            else:
                print("[测试] 没有找到视频文件 (.mp4)")
                # 即使没有视频，也显示测试文本
                self.response_text = "测试模式：未找到视频文件"
                self.response_time = time.time()
        else:
            print(f"[测试] 视频目录不存在: {abs_assets_dir}")
            self.response_text = f"测试模式：目录不存在 {self.assets_dir}"
            self.response_time = time.time()


def main():
    parser = argparse.ArgumentParser(description='方特乐园IP智能互动系统 - PC端服务器')
    parser.add_argument('--assets', type=str, default='/home/dikl/JCDL_test/video', help='素材目录')
    parser.add_argument('--port', type=int, default=8888, help='监听端口')
    parser.add_argument('--simulate', action='store_true', help='启用模拟模式，自动生成测试动作')
    args = parser.parse_args()
    
    # 将simulate_mode传递给PCServer
    server = PCServer(assets_dir=args.assets, port=args.port, simulate_mode=args.simulate)
    
    # 如果启用模拟模式，启动模拟线程
    if args.simulate:
        print("\n[模拟模式] 已启用，将每3秒发送一个随机测试动作...")
        sim_thread = Thread(target=simulate_actions, args=(server,), daemon=True)
        sim_thread.start()
    
    server.run()


def simulate_actions(server):
    """模拟发送动作消息，用于测试PC端响应"""
    test_actions = ['wave', 'cheer', 'heart', 'clap', 'scenario']
    scenarios = ['happy_wave', 'excited_cheer', 'loving_heart']
    
    while True:
        time.sleep(3)
        
        action_type = random.choice(test_actions)
        message = {
            'timestamp': time.time(),
            'action': action_type,
            'confidence': random.uniform(0.7, 0.95),
            'details': {}
        }
        
        if action_type == 'scenario':
            scenario = random.choice(scenarios)
            message['scenario'] = scenario
            message['action'] = 'scenario'
            print(f"[模拟] 发送剧情分支: {scenario}")
        else:
            print(f"[模拟] 发送动作: {action_type}")
            
        server.server.message_queue.put(message)


if __name__ == '__main__':
    main()
