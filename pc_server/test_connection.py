#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_connection.py - 测试板卡端与PC端的TCP连接
用法: python3 test_connection.py --server_ip <PC_IP>
"""

import socket
import json
import time
import argparse


def test_tcp_connection(server_ip, server_port=8888):
    """测试TCP连接并发送测试消息"""
    print(f"=" * 60)
    print(f"测试TCP连接到 {server_ip}:{server_port}")
    print(f"=" * 60)
    
    try:
        # 创建socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        
        print(f"\n[1] 正在连接...")
        sock.connect((server_ip, server_port))
        print(f"[✓] 连接成功！")
        
        # 发送测试消息
        test_messages = [
            {'action': 'wave', 'confidence': 0.85},
            {'action': 'cheer', 'confidence': 0.90},
            {'action': 'heart', 'confidence': 0.75},
        ]
        
        for i, msg in enumerate(test_messages, 1):
            message = {
                'timestamp': time.time(),
                'action': msg['action'],
                'confidence': msg['confidence'],
                'details': {'test': True}
            }
            
            json_data = json.dumps(message, ensure_ascii=False).encode('utf-8')
            length = len(json_data)
            
            print(f"\n[{i}] 发送测试消息: {msg['action']}")
            sock.sendall(length.to_bytes(4, byteorder='big'))
            sock.sendall(json_data)
            print(f"    数据大小: {length} 字节")
            
            time.sleep(1)
        
        print(f"\n[✓] 所有测试消息发送成功！")
        print(f"[提示] 请检查PC端是否收到消息并正确响应")
        
        sock.close()
        return True
        
    except ConnectionRefusedError:
        print(f"\n[✗] 连接被拒绝！")
        print(f"可能原因:")
        print(f"  1. PC端服务器未启动")
        print(f"  2. 防火墙阻止了端口 {server_port}")
        print(f"  3. IP地址不正确")
        return False
        
    except socket.timeout:
        print(f"\n[✗] 连接超时！")
        print(f"可能原因:")
        print(f"  1. 网络不通，请ping {server_ip} 测试")
        print(f"  2. PC端服务器未监听该端口")
        return False
        
    except Exception as e:
        print(f"\n[✗] 错误: {e}")
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='测试TCP连接')
    parser.add_argument('--server_ip', type=str, required=True, help='PC端IP地址')
    parser.add_argument('--server_port', type=int, default=8888, help='端口号')
    args = parser.parse_args()
    
    test_tcp_connection(args.server_ip, args.server_port)
