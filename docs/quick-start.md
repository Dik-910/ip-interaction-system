# 快速开始指南

> **说明**：本文为参赛期间的原始工程记录，命令中的项目根目录统一写作 `~/ip-interaction`。
> 仓库中代码已拆分为 `board_client/`（边缘端）与 `pc_server/`（服务端）两个目录，阅读时请对照替换路径。

## 前置要求：安装NumPy 1.26.4

⚠️ **重要：** 310B板卡**必须**使用 **NumPy 1.26.4** 版本！

检查当前NumPy版本：
```bash
python3 -c "import numpy; print(numpy.__version__)"
```

如果显示版本是 **2.x**（如 2.2.6），需要降级到1.26.4：

```bash
# 卸载现有版本
pip3 uninstall numpy -y

# 安装指定版本
pip3 install "numpy==1.26.4" --user

# 验证安装
python3 -c "import numpy; print(f'NumPy version: {numpy.__version__}')"
```

完整的环境配置命令（在310B板卡上运行）：

```bash
# 安装基础工具
sudo apt-get install -y build-essential cmake g++-aarch64-linux-gnu gcc-aarch64-linux-gnu wget curl
sudo apt install python3-pip -y

# 安装模型转换所需工具（包含NumPy 1.26.4）
pip3 install ultralytics onnx onnxsim "numpy==1.26.4" decorator sympy scipy attrs pyyaml protobuf -i https://pypi.tuna.tsinghua.edu.cn/simple --user

# 安装系统依赖
sudo apt-get install -y libgl1-mesa-glx libglib2.0-0
```

## 第一步：准备模型文件

系统需要以下模型文件（放置在 `models/` 目录）：

### 必需文件
- **yolo.om** - YOLOv5人体检测模型

### 可选文件
- **movenet.om** - MoveNet姿态估计模型（用于更精确的动作识别）

### 获取模型文件

如果您的310B板卡或示例目录中已有这些模型，请复制到 `models/` 目录：

```bash
# 从示例目录复制（如果存在）
cp usb_camera_yolov5_display/yolo.om models/

# 或从其他位置复制
cp /path/to/yolo.om models/
```

如果没有模型文件，请联系您的硬件供应商或参考华为昇腾文档获取。

## 第二步：准备视频素材

将回应视频放置在 `assets/videos/` 目录：

```bash
# 创建视频目录（如果不存在）
mkdir -p assets/videos

# 将视频文件复制到该目录
cp /path/to/your_videos/*.mp4 assets/videos/
```

### 推荐的视频文件

| 动作 | 文件名 |
|------|--------|
| 挥手 | xiongda_hello.mp4, xionger_welcome.mp4 |
| 比心 | xiongda_heart.mp4, xionger_love.mp4 |
| 欢呼 | celebration.mp4 |
| 鼓掌 | clap_response.mp4 |

如果没有这些文件，系统会显示警告但仍能运行（只是无法播放视频）。

## 第三步：获取PC的IP地址

在PC端运行以下命令获取IP地址：

**Linux/Mac:**
```bash
hostname -I
```

**Windows:**
```cmd
ipconfig
```

记下IP地址（例如：`192.168.1.100`），板卡端需要使用这个地址连接。

## 第四步：启动PC端服务器

**方法一：使用启动脚本（推荐）**
```bash
cd /home/dikl/ip-interaction
./start_pc_server.sh
```

**方法二：直接运行Python程序**
```bash
cd /home/dikl/ip-interaction
python3 pc_server.py --assets ./assets --port 8888
```

启动后，您会看到一个状态窗口显示服务器信息。

## 第五步：启动板卡端客户端

**重要：** 请先确保PC端服务器已启动！

**方法一：使用启动脚本（推荐）**
```bash
# 替换为您的PC端IP地址
cd /home/dikl/ip-interaction
./start_board_client.sh 192.168.1.100
```

**方法二：直接运行Python程序**
```bash
cd /home/dikl/ip-interaction
python board_client.py --models ./models --server_ip 192.168.1.100 --server_port 8888 --camera 0
```

## 第六步：测试系统

1. **板卡端：** 站在摄像头前，尝试做以下动作：
   - 👋 挥手
   - 🙌 欢呼（双手举过头顶）
   - ❤️ 比心（双手在胸前）
   - 👏 鼓掌

2. **PC端：** 观察是否播放对应的回应视频

## 故障排查

### 板卡端无法连接到PC端

**问题：** 板卡端显示 "连接失败"

**解决方案：**
1. 确认PC端服务器已启动
2. 检查IP地址是否正确
3. 测试网络连通性：
   ```bash
   ping <PC_IP地址>
   ```
4. 检查防火墙设置（PC端需要允许8888端口）

### 视频无法播放

**问题：** PC端显示 "视频文件不存在"

**解决方案：**
1. 确认视频文件在 `assets/videos/` 目录
2. 检查视频文件名是否与配置一致
3. 确认视频格式为MP4（H.264编码）

### NumPy版本不兼容

**问题：** 板卡端提示 "NumPy版本不兼容" 或推理失败

**原因：** 310B板卡必须使用 NumPy 1.26.4，不兼容 NumPy 2.x

**解决方案：**
```bash
# 1. 检查当前版本
python3 -c "import numpy; print(numpy.__version__)"

# 2. 如果是2.x版本，卸载并重新安装
pip3 uninstall numpy -y
pip3 install "numpy==1.26.4" --user

# 3. 验证安装
python3 -c "import numpy; print(f'NumPy version: {numpy.__version__}')"
```

**说明：**
- NumPy 2.x 版本与华为昇腾推理库（ais_bench）不兼容
- 必须使用 NumPy 1.26.4 版本
- 如果使用模型转换工具，也需要这个版本

### 动作识别不准确

**问题：** 无法识别动作或识别错误

**解决方案：**
1. 确保光照充足
2. 调整摄像头角度，让全身在画面中
3. 如果有 `movenet.om` 模型，使用完整模式：
   ```bash
   python board_client.py --models ./models --server_ip <PC_IP> --use-pose
   ```
4. 等待系统积累足够的历史帧（约1-2秒）

### 摄像头无法打开

**问题：** 显示 "无法打开摄像头"

**解决方案：**
1. 尝试不同的摄像头ID（0, 1, 2...）：
   ```bash
   python board_client.py --models ./models --server_ip <PC_IP> --camera 1
   ```
2. 确认摄像头没有被其他程序占用

## 快速命令参考

### 环境检查
```bash
./test_system.sh
```

### 启动PC端服务器
```bash
./start_pc_server.sh
```

### 启动板卡端（完整模式）
```bash
./start_board_client.sh <PC_IP>
```

### 启动板卡端（简化模式）
```bash
./start_board_client.sh <PC_IP> --no-pose
```

### 指定摄像头
```bash
python board_client.py --models ./models --server_ip <PC_IP> --camera 1
```

## 文件说明

| 文件 | 说明 |
|------|------|
| `board_client.py` | 板卡端主程序 |
| `pc_server.py` | PC端主程序 |
| `config.py` | 配置文件 |
| `test_system.sh` | 环境检查脚本 |
| `start_pc_server.sh` | PC端启动脚本 |
| `start_board_client.sh` | 板卡端启动脚本 |
| `README_IP_SYSTEM.md` | 详细文档 |
| `QUICK_START.md` | 本文件 |

## 下一步

系统运行后，您可以：

1. **自定义动作-视频映射：** 编辑 `pc_server.py` 中的 `interaction_config`
2. **调整检测阈值：** 编辑 `config.py` 中的 `ACTION_THRESHOLDS`
3. **添加新动作：** 参考 `action_recognizer.py` 中的现有实现
4. **修改冷却时间：** 编辑 `config.py` 中的 `action_cooldown`

## 获取帮助

如果遇到问题：
1. 查看 `README_IP_SYSTEM.md` 获取详细文档
2. 运行 `./test_system.sh` 检查环境配置
3. 查看代码中的注释了解详细实现
