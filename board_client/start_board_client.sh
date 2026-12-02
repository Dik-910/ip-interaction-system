#!/bin/bash
# 板卡端客户端启动脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "启动310B板卡端客户端"
echo "=========================================="

# 检查Python环境
if ! command -v python &> /dev/null; then
    echo "[错误] 未找到Python，请先安装Python"
    exit 1
fi

# 检查脚本文件
if [ ! -f "board_client.py" ]; then
    echo "[错误] 找不到 board_client.py 文件"
    exit 1
fi

# 检查模型文件
if [ ! -f "models/yolo.om" ]; then
    echo "[错误] 找不到模型文件: models/yolo.om"
    echo "请将YOLOv5模型文件放置到 models/ 目录下"
    exit 1
fi

# 获取PC端IP地址
if [ -z "$1" ]; then
    echo ""
    echo "用法: $0 <PC_IP地址> [其他参数]"
    echo ""
    echo "示例:"
    echo "  $0 192.168.1.100"
    echo "  $0 192.168.1.100 --no-pose"
    echo ""
    echo "可选参数:"
    echo "  --models <模型目录>       默认: ./models"
    echo "  --server_port <端口>      默认: 8888"
    echo "  --camera <摄像头ID>       默认: 0"
    echo "  --no-pose                 不使用姿态估计"
    echo ""
    exit 1
fi

PC_IP=$1
shift  # 移除第一个参数（PC IP），其余参数传递给程序

# 测试网络连通性
echo ""
echo "测试网络连接..."
if ping -c 1 -W 2 $PC_IP &> /dev/null; then
    echo "[OK] 可以连接到PC端: $PC_IP"
else
    echo "[警告] 无法连接到PC端: $PC_IP"
    echo "请检查网络连接和IP地址是否正确"
    echo ""
    read -p "是否继续启动? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 检查是否使用姿态估计
USE_POSE=true
for arg in "$@"; do
    if [ "$arg" == "--no-pose" ]; then
        USE_POSE=false
        break
    fi
done

if [ "$USE_POSE" = true ]; then
    if [ ! -f "models/movenet.om" ]; then
        echo ""
        echo "[提示] 未找到 MoveNet模型: models/movenet.om"
        echo "      将使用简化模式（仅YOLOv5检测）"
        echo ""
        read -p "是否继续启动? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
fi

# 显示配置信息
echo ""
echo "配置信息:"
echo "  PC端IP: $PC_IP"
echo "  PC端端口: 8888"
echo "  模型目录: ./models"
echo "  摄像头ID: 0"
echo "  姿态估计: $([ "$USE_POSE" = true ] && echo "启用" || echo "禁用")"
echo "=========================================="
echo ""

# 启动客户端
python board_client.py --models ./models --server_ip $PC_IP --server_port 8888 --camera 0 "$@"
