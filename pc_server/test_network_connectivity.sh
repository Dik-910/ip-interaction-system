#!/bin/bash
# 网络连通性测试脚本

echo "========================================"
echo "昇腾310B双端系统网络连通性测试"
echo "========================================"

# 获取本机IP
LOCAL_IP=$(hostname -I | awk '{print $1}')
echo "本机IP地址: $LOCAL_IP"

# 检查是否在服务端还是边缘端
if [[ "$LOCAL_IP" == *"192.168.209"* ]]; then
    echo "检测到您在服务端 (Ubuntu虚拟机)"
    echo ""
    echo "请在边缘端(昇腾310B)执行以下命令测试连接:"
    echo "  telnet $LOCAL_IP 8888"
    echo ""
    echo "或者使用Python测试:"
    echo "  python3 -c \"import socket; s=socket.socket(); s.connect(('$LOCAL_IP', 8888)); print('连接成功'); s.close()\""
else
    echo "检测到您在边缘端 (昇腾310B)"
    echo ""
    read -p "请输入服务端IP地址: " SERVER_IP
    if [ -z "$SERVER_IP" ]; then
        echo "未输入服务端IP，退出测试"
        exit 1
    fi
    
    echo "正在测试到 $SERVER_IP:8888 的连接..."
    
    # 测试TCP连接
    if command -v telnet >/dev/null 2>&1; then
        timeout 5 telnet "$SERVER_IP" 8888 </dev/null
        if [ $? -eq 0 ]; then
            echo "[✓] TCP连接测试成功"
        else
            echo "[✗] TCP连接测试失败"
        fi
    else
        # 使用Python测试
        python3 -c "
import socket, sys
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    s.connect(('$SERVER_IP', 8888))
    print('[✓] TCP连接测试成功')
    s.close()
except Exception as e:
    print('[✗] TCP连接测试失败:', str(e))
    sys.exit(1)
"
    fi
    
    echo ""
    echo "如果连接失败，请检查:"
    echo "1. 虚拟机是否使用桥接网络模式"
    echo "2. 服务端pc_server.py是否正在运行"
    echo "3. 防火墙是否开放8888端口"
    echo "4. 双端是否在同一网段"
fi

echo "========================================"