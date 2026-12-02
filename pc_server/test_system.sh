#!/bin/bash
# 系统测试脚本 - 检查系统环境是否配置正确

echo "=========================================="
echo "姿态识别互动系统 - 环境检查"
echo "=========================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查结果统计
PASS=0
FAIL=0
WARN=0

# 检查函数
check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}[OK]${NC} $1"
        ((PASS++))
        return 0
    else
        echo -e "${RED}[FAIL]${NC} $1 - 文件不存在"
        ((FAIL++))
        return 1
    fi
}

check_dir() {
    if [ -d "$1" ]; then
        echo -e "${GREEN}[OK]${NC} $1"
        ((PASS++))
        return 0
    else
        echo -e "${YELLOW}[WARN]${NC} $1 - 目录不存在，将自动创建"
        ((WARN++))
        mkdir -p "$1"
        return 1
    fi
}

check_command() {
    if command -v $1 &> /dev/null; then
        echo -e "${GREEN}[OK]${NC} $1"
        ((PASS++))
        return 0
    else
        echo -e "${RED}[FAIL]${NC} $1 - 未安装"
        ((FAIL++))
        return 1
    fi
}

echo "1. 检查Python环境"
echo "----------------------------------------"
check_command "python3"
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo "    版本: $PYTHON_VERSION"
fi

echo ""
echo "2. 检查必需的Python库"
echo "----------------------------------------"

python3 -c "import cv2" 2>/dev/null
if [ $? -eq 0 ]; then
    echo -e "${GREEN}[OK]${NC} OpenCV"
    ((PASS++))
    OPENCV_VERSION=$(python3 -c "import cv2; print(cv2.__version__)")
    echo "    版本: $OPENCV_VERSION"
else
    echo -e "${RED}[FAIL]${NC} OpenCV - 未安装"
    echo "    安装命令: pip install opencv-python"
    ((FAIL++))
fi

python3 -c "import numpy" 2>/dev/null
if [ $? -eq 0 ]; then
    NUMPY_VERSION=$(python3 -c "import numpy; print(numpy.__version__)")
    echo "    版本: $NUMPY_VERSION"
    
    # 检查NumPy版本是否符合要求
    REQUIRED_VERSION="1.26.4"
    if [[ "$NUMPY_VERSION" == "2"* ]]; then
        echo -e "${RED}[FAIL]${NC} NumPy版本不兼容！"
        echo "    当前版本: $NUMPY_VERSION"
        echo "    要求版本: $REQUIRED_VERSION (或1.26.x)"
        echo "    NumPy 2.x 与310B板卡不兼容"
        echo "    解决方案: pip3 install 'numpy==1.26.4' --user"
        ((FAIL++))
    elif [[ "$NUMPY_VERSION" == "1.26.4" ]]; then
        echo -e "${GREEN}[OK]${NC} NumPy (版本正确)"
        ((PASS++))
    elif [[ "$NUMPY_VERSION" == "1.26"* ]]; then
        echo -e "${YELLOW}[WARN]${NC} NumPy版本接近要求"
        echo "    当前版本: $NUMPY_VERSION"
        echo "    推荐版本: $REQUIRED_VERSION"
        ((WARN++))
    else
        echo -e "${YELLOW}[WARN]${NC} NumPy版本可能不兼容"
        echo "    当前版本: $NUMPY_VERSION"
        echo "    推荐版本: $REQUIRED_VERSION"
        ((WARN++))
    fi
else
    echo -e "${RED}[FAIL]${NC} NumPy - 未安装"
    echo "    安装命令: pip3 install 'numpy==1.26.4' --user"
    ((FAIL++))
fi

python3 -c "import torch" 2>/dev/null
if [ $? -eq 0 ]; then
    echo -e "${GREEN}[OK]${NC} PyTorch"
    ((PASS++))
    TORCH_VERSION=$(python3 -c "import torch; print(torch.__version__)")
    echo "    版本: $TORCH_VERSION"
else
    echo -e "${YELLOW}[WARN]${NC} PyTorch - 未安装（板卡端需要）"
    ((WARN++))
fi

python3 -c "from ais_bench.infer.interface import InferSession" 2>/dev/null
if [ $? -eq 0 ]; then
    echo -e "${GREEN}[OK]${NC} ais_bench (昇腾推理库)"
    ((PASS++))
else
    echo -e "${YELLOW}[WARN]${NC} ais_bench - 未安装（板卡端需要）"
    ((WARN++))
fi

echo ""
echo "3. 检查系统文件"
echo "----------------------------------------"
check_file "board_client.py"
check_file "pc_server.py"
check_file "config.py"
check_file "start_pc_server.sh"
check_file "start_board_client.sh"

echo ""
echo "4. 检查辅助模块"
echo "----------------------------------------"
check_file "interaction_system_code/det_utils.py"
check_file "interaction_system_code/pose_estimator.py"
check_file "interaction_system_code/action_recognizer.py"

echo ""
echo "5. 检查模型文件"
echo "----------------------------------------"
check_file "models/yolo.om"
if [ -f "models/movenet.om" ]; then
    check_file "models/movenet.om"
    echo -e "    ${GREEN}MoveNet模型存在，将启用姿态估计${NC}"
else
    echo -e "${YELLOW}[WARN]${NC} models/movenet.om - 不存在"
    echo "    将使用简化模式（仅YOLOv5检测）"
    ((WARN++))
fi

echo ""
echo "6. 检查素材目录"
echo "----------------------------------------"
check_dir "assets"
check_dir "assets/videos"

# 检查视频文件数量
if [ -d "assets/videos" ]; then
    VIDEO_COUNT=$(find assets/videos -name "*.mp4" -o -name "*.avi" -o -name "*.mov" 2>/dev/null | wc -l)
    echo "    视频文件数量: $VIDEO_COUNT"
    if [ $VIDEO_COUNT -eq 0 ]; then
        echo -e "    ${YELLOW}[提示]${NC} 请将回应视频放置到 assets/videos/ 目录"
        ((WARN++))
    else
        echo -e "    ${GREEN}[OK]${NC} 找到 $VIDEO_COUNT 个视频文件"
        ((PASS++))
        # 列出视频文件
        echo "    视频列表:"
        find assets/videos -type f \( -name "*.mp4" -o -name "*.avi" -o -name "*.mov" \) -exec basename {} \; | while read video; do
            echo "      - $video"
        done
    fi
fi

echo ""
echo "7. 检查脚本权限"
echo "----------------------------------------"
for script in start_pc_server.sh start_board_client.sh; do
    if [ -x "$script" ]; then
        echo -e "${GREEN}[OK]${NC} $script - 可执行"
        ((PASS++))
    else
        echo -e "${YELLOW}[WARN]${NC} $script - 不可执行"
        echo "    运行: chmod +x $script"
        ((WARN++))
    fi
done

echo ""
echo "8. 网络配置检查"
echo "----------------------------------------"
IP_ADDR=$(hostname -I | awk '{print $1}')
if [ -n "$IP_ADDR" ]; then
    echo -e "${GREEN}[OK]${NC} 本机IP地址: $IP_ADDR"
    ((PASS++))
    echo "    板卡端启动时使用: --server_ip $IP_ADDR"
else
    echo -e "${YELLOW}[WARN]${NC} 无法获取本机IP地址"
    ((WARN++))
fi

# 检查端口是否被占用
if command -v netstat &> /dev/null; then
    if netstat -tuln 2>/dev/null | grep -q ":8888 "; then
        echo -e "${YELLOW}[WARN]${NC} 端口8888已被占用"
        echo "    请检查是否有其他程序在使用该端口"
        ((WARN++))
    else
        echo -e "${GREEN}[OK]${NC} 端口8888可用"
        ((PASS++))
    fi
elif command -v ss &> /dev/null; then
    if ss -tuln 2>/dev/null | grep -q ":8888 "; then
        echo -e "${YELLOW}[WARN]${NC} 端口8888已被占用"
        echo "    请检查是否有其他程序在使用该端口"
        ((WARN++))
    else
        echo -e "${GREEN}[OK]${NC} 端口8888可用"
        ((PASS++))
    fi
fi

echo ""
echo "9. 摄像头检查"
echo "----------------------------------------"
if command -v v4l2-ctl &> /dev/null; then
    CAM_DEVICES=$(v4l2-ctl --list-devices 2>/dev/null | grep "/dev/video" | wc -l)
    if [ $CAM_DEVICES -gt 0 ]; then
        echo -e "${GREEN}[OK]${NC} 检测到 $CAM_DEVICES 个摄像头设备"
        ((PASS++))
        v4l2-ctl --list-devices 2>/dev/null | grep -A1 "video" | head -20
    else
        echo -e "${YELLOW}[WARN]${NC} 未检测到摄像头设备"
        ((WARN++))
    fi
else
    echo -e "${YELLOW}[INFO]${NC} v4l2-ctl未安装，跳过摄像头检查"
fi

echo ""
echo "=========================================="
echo "检查结果统计"
echo "=========================================="
echo -e "通过: ${GREEN}$PASS${NC}"
echo -e "失败: ${RED}$FAIL${NC}"
echo -e "警告: ${YELLOW}$WARN${NC}"
echo "=========================================="

if [ $FAIL -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✓ 系统环境检查通过！${NC}"
    echo ""
    echo "下一步："
    echo "1. 在PC端启动服务器："
    echo "   ./start_pc_server.sh"
    echo ""
    echo "2. 在板卡端启动客户端："
    echo "   ./start_board_client.sh <PC_IP地址>"
    echo ""
    exit 0
else
    echo ""
    echo -e "${RED}✗ 系统环境检查失败！${NC}"
    echo ""
    echo "请根据上述提示修复问题后再试。"
    echo ""
    exit 1
fi
