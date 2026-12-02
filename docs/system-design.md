# 姿态识别互动系统 - 双端架构

> **说明**：本文为参赛期间的原始工程记录，命令中的项目根目录统一写作 `~/ip-interaction`。
> 仓库中代码已拆分为 `board_client/`（边缘端）与 `pc_server/`（服务端）两个目录，阅读时请对照替换路径。

## 系统概述

这是一个基于310B板卡和PC的双端互动系统：
- **板卡端(310B)**：使用YOLO26进行人体检测，MoveNet进行姿态估计，ActionRecognizer识别动作（挥手、欢呼、比心等），通过TCP将动作发送给PC
- **PC端**：建立TCP服务器接收板卡消息，根据动作类型播放对应的回应视频

## 系统架构

```
310B板卡                          PC端
--------                         ----
摄像头                           TCP服务器(8888端口)
   ↓                              ↓
YOLO26检测人体              接收动作消息
   ↓                              ↓
MoveNet姿态估计(可选)        查找对应视频
   ↓                              ↓
ActionRecognizer识别动作      播放视频
   ↓                              ↓
TCP发送动作消息                显示响应文本
```

## 目录结构

```
ip-interaction/
├── board_client.py              # 板卡端程序
├── pc_server.py                 # PC端服务器程序
├── interaction_system_code/      # 参考代码和工具模块
│   ├── det_utils.py            # 检测工具函数
│   ├── pose_estimator.py       # 姿态估计模块
│   └── action_recognizer.py    # 动作识别模块
├── models/                      # 模型文件目录
│   ├── yolo26n-pose.om                 # YOLO26人体检测模型
│   └── movenet.om              # MoveNet姿态估计模型（可选）
├── assets/                      # 素材资源目录
│   └── videos/                 # 回应视频文件
│       ├── xiongda_hello.mp4   # 挥手回应视频
│       ├── xiongda_heart.mp4   # 比心回应视频
│       └── celebration.mp4     # 欢呼回应视频
├── start_board_client.sh        # 板卡端启动脚本
└── start_pc_server.sh           # PC端启动脚本
```

## 安装依赖

### 板卡端(310B)

板卡端已预装以下库：
- OpenCV
- NumPy
- torch
- ais_bench (华为昇腾推理库)

**重要：NumPy版本要求**
- 板卡端（310B）必须使用 **NumPy 1.26.4**
- 不兼容 NumPy 2.x 版本

如果需要安装或重新安装依赖：

```bash
# 安装基础工具
sudo apt-get install -y build-essential cmake g++-aarch64-linux-gnu gcc-aarch64-linux-gnu wget curl
sudo apt install python3-pip -y

# 安装模型转换所需工具（包含NumPy 1.26.4）
pip3 install ultralytics onnx onnxsim "numpy==1.26.4" decorator sympy scipy attrs pyyaml protobuf -i https://pypi.tuna.tsinghua.edu.cn/simple --user

# 安装系统依赖
sudo apt-get install -y libgl1-mesa-glx libglib2.0-0

# 验证NumPy版本
python3 -c "import numpy; print(f'NumPy version: {numpy.__version__}')"
```

如果当前NumPy版本不正确，需要先卸载再安装：

```bash
# 卸载现有版本
pip3 uninstall numpy -y

# 安装指定版本
pip3 install "numpy==1.26.4" --user
```

### PC端

```bash
pip install opencv-python numpy
```

## 准备工作

### 1. 准备模型文件

将模型文件放置到 `models/` 目录：
- `yolo26n-pose` - yolo26n-pose人体检测模型（必需）
- `movenet.om` - MoveNet姿态估计模型（可选，用于更精确的动作识别）

### 2. 准备视频素材

在 `assets/videos/` 目录下放置对应动作的回应视频：

| 动作类型 | 视频文件名 | 说明 |
|---------|-----------|------|
| wave | xiongda_hello.mp4, xionger_welcome.mp4 | 挥手回应 |
| heart | xiongda_heart.mp4, xionger_love.mp4 | 比心回应 |
| cheer | celebration.mp4 | 欢呼回应 |
| clap | clap_response.mp4 | 鼓掌回应 |

### 3. 网络配置

确保310B板卡和PC在同一网络中，或可以互相访问。

- 获取PC的IP地址（假设为 `192.168.1.100`）
- 确保防火墙允许TCP端口8888的访问

## 使用方法

### 方法一：使用启动脚本（推荐）

#### 1. 在PC端启动服务器

```bash
cd /home/dikl/ip-interaction
./start_pc_server.sh
```

#### 2. 在310B板卡端启动客户端

```bash
# 替换为实际的PC端IP地址
./start_board_client.sh <PC_IP地址>
```

### 方法二：直接运行Python程序

#### PC端启动

```bash
cd /home/dikl/ip-interaction
python pc_server.py --assets ./assets --port 8888
```

参数说明：
- `--assets`: 素材目录，默认 `./assets`
- `--port`: 监听端口，默认 `8888`

#### 板卡端启动

```bash

/usr/local/miniconda3/bin/python3 ~/ip-interaction/board_client.py --server_ip 10.226.82.52 --server_port 8888
```

参数说明：
- `--models`: 模型目录，默认 `./models`
- `--server_ip`: PC端服务器IP地址（必需）
- `--server_port`: 服务器端口，默认 `8888`
- `--camera`: 摄像头ID，默认 `0`
- `--no-pose`: 不使用姿态估计（仅使用YOLO26）

## 支持的动作

系统可以识别以下动作：

| 动作 | 英文名 | 检测方式 | 说明 |
|------|--------|---------|------|
| 挥手 | wave | 手腕上下移动 | 左手或右手挥手 |
| 欢呼 | cheer | 双手举过头顶 | 手臂张开 |
| 比心 | heart | 双手在胸前 | 形成心形手势 |
| 鼓掌 | clap | 手腕高频移动 | 双手鼓掌 |

## 工作模式

### 完整模式（使用MoveNet）

使用YOLO26 + MoveNet + ActionRecognizer：
- 精度高
- 可识别复杂动作
- 需要movenet.om模型
- 推荐使用

### 简化模式（仅使用YOLO26）

仅使用YOLO26 + 简单动作检测：
- 基于人体位置变化判断
- 精度较低
- 不需要额外模型
- 适合快速测试

启动简化模式：
```bash
python board_client.py --models ./models --server_ip <PC_IP> --no-pose
```

## 功能说明

### 板卡端(310B)

1. **人体检测**：使用YOLO26检测画面中的人体
2. **姿态估计**（可选）：使用MoveNet提取17个骨骼关键点
3. **动作识别**：识别挥手、欢呼、比心等动作
4. **网络通信**：通过TCP将识别结果发送到PC端
5. **实时显示**：显示检测结果、动作类型、连接状态等

### PC端

1. **TCP服务器**：监听8888端口，接收板卡消息
2. **视频播放**：根据动作类型播放对应的回应视频
3. **状态显示**：实时显示服务器状态、连接数、最近动作历史
4. **响应文本**：显示对应的文字响应
5. **测试功能**：支持手动测试视频播放

## 快捷键

### 板卡端
- `q`：退出程序

### PC端
- `q`：退出程序
- `ESC`：停止正在播放的视频
- `t`：手动测试视频播放

## 常见问题

### 1. 板卡端无法连接到PC端

**原因**：
- IP地址错误
- 防火墙阻止连接
- 网络不通

**解决方法**：
- 检查PC端IP地址是否正确
- 关闭PC端防火墙或添加规则允许8888端口
- 使用 `ping` 命令测试网络连通性

### 2. 视频无法播放

**原因**：
- 视频文件不存在
- 视频格式不支持

**解决方法**：
- 确保视频文件在 `assets/videos/` 目录下
- 确保视频格式为MP4，使用H.264编码

### 3. 动作识别不准确

**原因**：
- 光线不足
- 摄像头角度不佳
- 未使用MoveNet模型

**解决方法**：
- 改善光照条件
- 调整摄像头角度
- 使用完整模式（加载movenet.om）

### 4. 摄像头无法打开

**原因**：
- 摄像头ID错误
- 摄像头被占用

**解决方法**：
- 尝试不同的摄像头ID（0, 1, 2...）
- 确保没有其他程序使用摄像头

## 自定义配置

### 修改动作-视频映射

编辑 `pc_server.py` 中的 `interaction_config` 字典：

```python
self.interaction_config = {
    'wave': {
        'videos': ['your_video1.mp4', 'your_video2.mp4'],
        'texts': ['你的文本1', '你的文本2']
    },
    # ... 添加更多动作配置
}
```

### 修改检测阈值

编辑 `board_client.py` 中的 `self.cfg`：

```python
self.cfg = {
    'conf_thres': 0.4,  # 模型置信度阈值
    'iou_thres': 0.5,   # IOU阈值
    'input_shape': [640, 640]  # 模型输入尺寸
}
```

### 修改动作冷却时间

板卡端：
```python
self.action_cooldown = 3.0  # 秒
```

PC端：
```python
self.cooldown_time = 5.0  # 秒
```

## 技术细节

### 通信协议

板卡端与PC端使用TCP协议通信：

**消息格式**：
```
[4字节长度][JSON数据]
```

**JSON数据结构**：
```json
{
    "timestamp": 1712985600.123,
    "action": "wave",
    "confidence": 0.85,
    "details": {
        "keypoints": {...}
    }
}
```

### 性能优化

- 板卡端：使用NPU加速推理
- PC端：视频播放在独立线程中，不阻塞主循环
- 网络通信：消息队列 + 独立发送线程，避免阻塞


