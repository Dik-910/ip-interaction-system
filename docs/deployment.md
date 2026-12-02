# 昇腾310B双端互动系统 - 部署与运行指南

> **说明**：本文为参赛期间的原始工程记录，命令中的项目根目录统一写作 `~/ip-interaction`。
> 仓库中代码已拆分为 `board_client/`（边缘端）与 `pc_server/`（服务端）两个目录，阅读时请对照替换路径。

## 1. 系统概述

本系统基于华为昇腾310B板卡（边缘端）和PC虚拟机（服务端）构建的双端互动系统，通过计算机视觉技术实现人机交互。系统能够实时检测人体姿态，识别挥手、欢呼、比心、鼓掌等动作，并在PC端播放对应的《熊出没》IP互动视频。

### 系统架构
- **边缘端 (Client)**: 昇腾310B算力盒 - 负责摄像头数据采集、YOLO26人体检测、姿态估计、动作识别
- **服务端 (Server)**: Ubuntu 22.04虚拟机 - 负责接收识别结果、视频播放、UI展示
- **通信协议**: TCP长连接，自定义消息格式 `[4字节长度][JSON数据]`
- **网络要求**: 双端需在同一局域网内，防火墙开放8888端口

## 2. 环境准备

### 2.1 服务端环境 (Ubuntu 22.04 虚拟机)

#### 硬件要求
- CPU: 4核以上
- 内存: 8GB以上  
- 存储: 20GB可用空间
- 网络: 支持桥接模式

#### 软件依赖安装
```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装基础依赖
sudo apt install -y python3 python3-pip opencv-python libgl1-mesa-glx libglib2.0-0

# 安装Python依赖
pip3 install numpy==1.26.4 opencv-python pillow matplotlib -i https://pypi.tuna.tsinghua.edu.cn/simple

# 验证安装
python3 -c "import cv2, numpy; print('OpenCV版本:', cv2.__version__); print('NumPy版本:', numpy.__version__)"
```

#### 网络配置
- 虚拟机网络模式：**桥接模式 (Bridged)**
- 获取服务端IP地址：
  ```bash
  ip addr show | grep 'inet ' | grep -v '127.0.0.1'
  # 示例输出: inet 192.168.209.52/24 brd 192.168.209.255 scope global eth0
  ```

### 2.2 边缘端环境 (昇腾310B算力盒)

#### 硬件要求
- 华为昇腾310B板卡
- USB摄像头 (支持V4L2)
- 网络连接

#### 软件依赖安装
```bash
# 安装编译工具链
sudo apt-get install -y build-essential cmake g++-aarch64-linux-gnu gcc-aarch64-linux-gnu wget curl

# 安装Python和pip
sudo apt install python3-pip -y

# 安装AI推理依赖 (关键：NumPy必须为1.26.4版本)
pip3 install ultralytics onnx onnxsim "numpy==1.26.4" decorator sympy scipy attrs pyyaml protobuf -i https://pypi.tuna.tsinghua.edu.cn/simple --user

# 安装OpenCV依赖
sudo apt-get install -y libgl1-mesa-glx libglib2.0-0

# 验证NumPy版本 (非常重要)
python3 -c "import numpy; print('NumPy版本:', numpy.__version__)"
# 必须显示: NumPy版本: 1.26.4
```

#### 摄像头测试
```bash
# 检查摄像头设备
ls -la /dev/video*

# 测试摄像头可用性
python3 -c "import cv2; cap = cv2.VideoCapture(0); print('Camera 0:', cap.isOpened()); cap.release()"

# 如果摄像头不是/dev/video0，请调整摄像头ID参数
```

## 3. 文件准备

### 3.1 项目文件结构
```
ip-interaction/
├── board_client.py          # 边缘端主程序
├── pc_server.py            # 服务端主程序
├── det_utils.py            # 检测工具函数
├── models/                 # 昇腾模型目录
│   ├── yolo26n-pose.om     # YOLO26姿态估计模型
├── video/                  # 互动视频素材目录
│   ├── xiongda-hello.mp4   # 挥手回应视频
│   ├── hello.mp4          # 比心回应视频  
│   ├── xiongda_watermark.mp4 # 欢呼回应视频
│   └── xiongda_cheer.mp4   # 鼓掌回应视频
├── assets/                 # UI资源目录
│   └── background.png      # 背景图片
└── start_pc_server.sh      # 服务端启动脚本
```

### 3.2 模型文件准备
将训练好的昇腾离线模型 `yolo26n-pose.om` 放入 `models/` 目录：
```bash
mkdir -p ~/ip-interaction/models
# 将模型文件复制到该目录
cp /path/to/yolo26n-pose.om ~/ip-interaction/models/
```

### 3.3 视频素材准备
将所有互动视频文件放入 `video/` 目录：
```bash
mkdir -p ~/ip-interaction/video
# 复制视频文件
cp /path/to/*.mp4 ~/ip-interaction/video/
```

## 4. 启动流程

### 4.1 服务端启动 (Ubuntu虚拟机)

#### 方法一：使用启动脚本
```bash
cd ~/ip-interaction
chmod +x start_pc_server.sh
./start_pc_server.sh
```

#### 方法二：直接运行命令
```bash
cd ~/ip-interaction
python3 pc_server.py --assets ./video --port 8888
```

#### 预期输出
```
================================================================================
🎢 方特乐园 IP智能互动系统 - 启动中...
================================================================================
[素材] 正在检查目录: /home/dikl/ip-interaction/video
[素材] 视频文件数量: 4
       ✓ xiongda-hello.mp4 (2456 KB)
       ✓ hello.mp4 (1892 KB)
       ✓ xiongda_watermark.mp4 (3124 KB)
       ✓ xiongda_cheer.mp4 (2789 KB)
[TCPServer] 服务器已启动，监听 0.0.0.0:8888
[TCPServer] 等待客户端连接...
================================================================================
✅ 系统初始化完成！
================================================================================
```

### 4.2 边缘端启动 (昇腾310B算力盒)

#### 标准启动命令
```bash
/usr/local/miniconda3/bin/python3 ~/ip-interaction/board_client.py --server_ip 192.168.209.52 --server_port 8888
```

#### 参数说明
- `--server_ip`: 服务端虚拟机的IP地址（桥接模式下的真实IP）
- `--server_port`: 服务端监听端口（默认8888）
- `--camera`: 摄像头ID（默认0，如果使用其他摄像头请指定）
- `--no-display`: 不显示摄像头画面（节省资源）

#### 带摄像头ID的启动示例
```bash
# 如果摄像头是/dev/video1
/usr/local/miniconda3/bin/python3 ~/ip-interaction/board_client.py --server_ip 192.168.209.52 --server_port 8888 --camera 1
```

#### 无显示模式启动（推荐生产环境使用）
```bash
/usr/local/miniconda3/bin/python3 ~/ip-interaction/board_client.py --server_ip 192.168.209.52 --server_port 8888 --no-display
```

#### 预期输出
```
============================================================
310B板卡端客户端 - 启动中...
============================================================
[NetworkSender] 初始化完成，目标服务器: 192.168.209.52:8888
[OK] 加载YOLO姿态模型: /home/dikl/ip-interaction/models/yolo26n-pose.om
============================================================
系统初始化完成！
============================================================

============================================================
系统运行中... (显示模式 - 含检测框)
可识别动作: 挥手(wave)、欢呼(cheer)、比心(heart)、鼓掌(clap)
按 'q' 键退出
============================================================

[✓] 成功连接到PC服务器
[识别] 检测到动作: wave (置信度: 0.85)
[发送] 已发送结果到PC端
```

## 5. 系统交互说明

### 5.1 支持的动作类型
| 动作 | 触发条件 | 对应视频 |
|------|----------|----------|
| 挥手 (wave) | 单手高举过头顶并左右摆动 | xiongda-hello.mp4 |
| 欢呼 (cheer) | 双手高举过头顶 | xiongda_watermark.mp4 |
| 比心 (heart) | 双手靠近胸前形成心形 | hello.mp4 |
| 鼓掌 (clap) | 双手在胸前快速开合 | xiongda_cheer.mp4 |

### 5.2 动作冷却机制
- 每个动作识别后有2秒冷却时间，避免重复触发
- 同一动作在冷却期间不会重复发送

### 5.3 服务端操作控制
- **按 'q'**: 退出程序
- **按 'ESC'**: 停止正在播放的视频
- **按 't'**: 手动测试视频播放
- **按 'c'**: 模拟客流密度变化

## 6. 故障排除

### 6.1 连接问题

#### 问题：边缘端无法连接到服务端
**症状**:
```
[✗] 连接失败 (尝试 1): [Errno 113] No route to host
```

**解决方案**:
1. 确认虚拟机网络为**桥接模式**
2. 在边缘端ping服务端IP确认网络连通性：
   ```bash
   ping 192.168.209.52
   ```
3. 检查服务端防火墙设置：
   ```bash
   # Ubuntu 22.04 默认使用ufw
   sudo ufw allow 8888/tcp
   sudo ufw status
   ```

#### 问题：服务端无法接收连接
**症状**: 服务端显示"等待客户端连接..."但边缘端连接失败

**解决方案**:
1. 确认服务端绑定地址为 `0.0.0.0`（已在代码中配置）
2. 检查端口占用情况：
   ```bash
   netstat -tlnp | grep 8888
   ```

### 6.2 摄像头问题

#### 问题：无法打开摄像头
**症状**:
```
[错误] 无法打开摄像头 0
```

**解决方案**:
1. 检查摄像头设备是否存在：
   ```bash
   ls -la /dev/video*
   ```
2. 测试不同摄像头ID：
   ```bash
   python3 -c "import cv2; cap = cv2.VideoCapture(0); print('Camera 0:', cap.isOpened()); cap.release()"
   python3 -c "import cv2; cap = cv2.VideoCapture(1); print('Camera 1:', cap.isOpened()); cap.release()"
   ```
3. 检查用户权限：
   ```bash
   groups  # 确认当前用户在video组
   sudo usermod -aG video $USER  # 如果不在，添加到video组
   ```

### 6.3 模型加载问题

#### 问题：NumPy版本冲突
**症状**:
```
ImportError: numpy.core.multiarray failed to import
```

**解决方案**:
1. 强制降级NumPy到1.26.4版本：
   ```bash
   pip3 uninstall numpy -y
   pip3 install numpy==1.26.4 -i https://pypi.tuna.tsinghua.edu.cn/simple
   ```

#### 问题：模型文件不存在或格式错误
**症状**:
```
[错误] YOLO模型不存在: /home/dikl/ip-interaction/models/yolo26n-pose.om
```

**解决方案**:
1. 确认模型文件路径正确
2. 确认模型为昇腾310B兼容的 `.om` 格式
3. 使用华为ModelZoo提供的预训练模型

### 6.4 性能优化建议

#### 边缘端优化
- 使用 `--no-display` 参数禁用本地画面显示，节省GPU资源
- 确保使用正确的NumPy 1.26.4版本，避免兼容性问题
- 在光线充足的环境下使用，提高识别准确率

#### 服务端优化
- 确保虚拟机分配足够的CPU和内存资源
- 使用SSD存储提高视频加载速度
- 关闭不必要的后台程序，保证系统响应速度

## 7. 生产环境部署建议

### 7.1 自动化启动
创建系统服务确保程序开机自启：

**服务端 systemd 服务文件** (`/etc/systemd/system/pc-server.service`):
```ini
[Unit]
Description=Fantawild PC Server
After=network.target

[Service]
Type=simple
User=dikl
WorkingDirectory=/home/dikl/ip-interaction
ExecStart=/usr/bin/python3 pc_server.py --assets ./video --port 8888
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**启用服务**:
```bash
sudo systemctl daemon-reload
sudo systemctl enable pc-server.service
sudo systemctl start pc-server.service
```

### 7.2 日志监控
- 边缘端：仅在识别到动作时输出日志，避免日志爆炸
- 服务端：可通过系统日志查看详细信息
  ```bash
  journalctl -u pc-server.service -f
  ```

### 7.3 网络安全
- 在生产环境中，建议使用专用网络段
- 可考虑添加简单的认证机制
- 定期更新系统和依赖包

## 8. 维护与升级

### 8.1 版本更新
- 备份现有配置和素材文件
- 更新代码文件后重新测试
- 注意保持NumPy版本兼容性

### 8.2 素材管理
- 视频文件命名需符合配置要求
- 支持动态添加新的互动视频
- 背景图片可自定义替换

### 8.3 扩展功能
- 可添加更多动作识别类型
- 支持多摄像头同时处理
- 集成语音识别增强互动体验

---

**注意事项**:
1. 本系统对NumPy版本有严格要求，必须使用1.26.4版本
2. 虚拟机必须使用桥接网络模式以确保双端通信
3. 昇腾310B板卡需要预装ais_bench推理库
4. 视频素材建议使用H.264编码的MP4格式以确保兼容性

**技术支持**:
如遇无法解决的问题，请提供完整的错误日志和系统环境信息。