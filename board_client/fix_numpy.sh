#!/bin/bash
# NumPy版本修复脚本 - 安装/修复到1.26.4版本

echo "=========================================="
echo "NumPy版本检查与修复"
echo "=========================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

REQUIRED_VERSION="1.26.4"

# 检查当前NumPy版本
echo "检查当前NumPy版本..."
python3 -c "import numpy; print(f'当前版本: {numpy.__version__}')" 2>/dev/null

if [ $? -ne 0 ]; then
    echo -e "${RED}[错误]${NC} NumPy未安装"
    echo ""
    echo "正在安装 NumPy $REQUIRED_VERSION ..."
    pip3 install "numpy==$REQUIRED_VERSION" --user
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}[成功]${NC} NumPy $REQUIRED_VERSION 安装成功"
    else
        echo -e "${RED}[失败]${NC} NumPy安装失败"
        exit 1
    fi
else
    CURRENT_VERSION=$(python3 -c "import numpy; print(numpy.__version__)")
    
    # 检查版本是否为2.x
    if [[ "$CURRENT_VERSION" == "2"* ]]; then
        echo -e "${RED}[警告]${NC} 检测到 NumPy 2.x 版本"
        echo "    当前版本: $CURRENT_VERSION"
        echo "    要求版本: $REQUIRED_VERSION"
        echo ""
        echo "NumPy 2.x 与310B板卡不兼容，需要降级到1.26.4"
        echo ""
        read -p "是否继续降级NumPy版本? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            echo "操作已取消"
            exit 0
        fi
        
        echo ""
        echo "正在卸载现有版本..."
        pip3 uninstall numpy -y
        
        echo "正在安装 NumPy $REQUIRED_VERSION ..."
        pip3 install "numpy==$REQUIRED_VERSION" --user
        
        if [ $? -eq 0 ]; then
            echo -e "${GREEN}[成功]${NC} NumPy已降级到 $REQUIRED_VERSION"
        else
            echo -e "${RED}[失败]${NC} NumPy降级失败"
            exit 1
        fi
    
    # 检查版本是否完全匹配
    elif [[ "$CURRENT_VERSION" == "$REQUIRED_VERSION" ]]; then
        echo -e "${GREEN}[OK]${NC} NumPy版本正确: $CURRENT_VERSION"
        echo ""
        echo "无需修复，NumPy版本已符合要求"
        exit 0
    
    # 检查版本是否接近
    elif [[ "$CURRENT_VERSION" == "1.26"* ]]; then
        echo -e "${YELLOW}[提示]${NC} NumPy版本接近要求"
        echo "    当前版本: $CURRENT_VERSION"
        echo "    推荐版本: $REQUIRED_VERSION"
        echo ""
        read -p "是否更新到推荐版本? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo "正在更新 NumPy ..."
            pip3 install "numpy==$REQUIRED_VERSION" --user
            
            if [ $? -eq 0 ]; then
                echo -e "${GREEN}[成功]${NC} NumPy已更新到 $REQUIRED_VERSION"
            else
                echo -e "${RED}[失败]${NC} NumPy更新失败"
                exit 1
            fi
        else
            echo "跳过更新"
            exit 0
        fi
    
    # 其他情况
    else
        echo -e "${YELLOW}[提示]${NC} NumPy版本可能不兼容"
        echo "    当前版本: $CURRENT_VERSION"
        echo "    推荐版本: $REQUIRED_VERSION"
        echo ""
        read -p "是否更新到推荐版本? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo "正在更新 NumPy ..."
            pip3 install "numpy==$REQUIRED_VERSION" --user
            
            if [ $? -eq 0 ]; then
                echo -e "${GREEN}[成功]${NC} NumPy已更新到 $REQUIRED_VERSION"
            else
                echo -e "${RED}[失败]${NC} NumPy更新失败"
                exit 1
            fi
        else
            echo "跳过更新"
            exit 0
        fi
    fi
fi

# 验证安装
echo ""
echo "=========================================="
echo "验证NumPy版本"
echo "=========================================="
python3 -c "import numpy; print(f'NumPy版本: {numpy.__version__}')" 2>/dev/null

if [ $? -eq 0 ]; then
    FINAL_VERSION=$(python3 -c "import numpy; print(numpy.__version__)")
    echo ""
    if [[ "$FINAL_VERSION" == "$REQUIRED_VERSION" ]]; then
        echo -e "${GREEN}[成功]${NC} NumPy版本验证通过"
        echo ""
        echo "NumPy版本已符合310B板卡要求，可以正常运行系统"
    else
        echo -e "${YELLOW}[提示]${NC} NumPy版本: $FINAL_VERSION"
        echo "    推荐版本: $REQUIRED_VERSION"
    fi
else
    echo -e "${RED}[错误]${NC} NumPy验证失败"
    exit 1
fi
