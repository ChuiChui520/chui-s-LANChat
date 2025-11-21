#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UDP设备发现模块
基于UDP广播实现局域网设备自动发现功能
"""

import socket
import json
import time
import threading
from typing import Dict, List, Optional, Callable
from PyQt6.QtCore import QThread, pyqtSignal, QObject

from src.config.app_config import AppConfig
from src.network.device import DeviceInfo


class DeviceDiscovery(QObject):
    """设备发现类，负责UDP广播和设备管理"""
    
    # 信号定义
    device_connected = pyqtSignal(DeviceInfo)
    device_disconnected = pyqtSignal(DeviceInfo)
    device_updated = pyqtSignal(DeviceInfo)
    
    def __init__(self, config: AppConfig):
        """初始化设备发现模块"""
        super().__init__()
        self.config = config
        self.devices: Dict[str, DeviceInfo] = {}
        self.running = False
        self.broadcast_thread: Optional[threading.Thread] = None
        self.listen_thread: Optional[threading.Thread] = None
        self.cleanup_thread: Optional[threading.Thread] = None
        self.lock = threading.RLock()
        
        # 获取本机IP地址
        self.local_ip = self._get_local_ip()
    
    def start(self) -> None:
        """启动设备发现服务"""
        if self.running:
            return
        
        self.running = True
        
        # 启动监听线程
        self.listen_thread = threading.Thread(target=self._listen_for_devices, daemon=True)
        self.listen_thread.start()
        
        # 启动广播线程
        self.broadcast_thread = threading.Thread(target=self._broadcast_presence, daemon=True)
        self.broadcast_thread.start()
        
        # 启动清理线程
        self.cleanup_thread = threading.Thread(target=self._cleanup_devices, daemon=True)
        self.cleanup_thread.start()
    
    def stop(self) -> None:
        """停止设备发现服务"""
        self.running = False
        
        # 等待线程结束
        if self.listen_thread:
            self.listen_thread.join(timeout=1)
        if self.broadcast_thread:
            self.broadcast_thread.join(timeout=1)
        if self.cleanup_thread:
            self.cleanup_thread.join(timeout=1)
    
    def _get_local_ip(self) -> str:
        """获取本机IP地址"""
        try:
            # 创建socket连接来确定本机IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception as e:
            print(f"获取本机IP地址失败: {e}")
            return "127.0.0.1"
    
    def _get_broadcast_address(self) -> str:
        """获取广播地址"""
        # 将IP地址的最后一部分设为255作为广播地址
        parts = self.local_ip.split('.')
        if len(parts) == 4:
            return f"{parts[0]}.{parts[1]}.{parts[2]}.255"
        return "255.255.255.255"
    
    def _create_discovery_packet(self) -> bytes:
        """创建设备发现数据包"""
        packet = {
            "type": "discovery",
            "nickname": self.config.nickname,
            "ip": self.local_ip,
            "port": self.config.tcp_port,
            "timestamp": time.time()
        }
        return json.dumps(packet, ensure_ascii=False).encode('utf-8')
    
    def _broadcast_presence(self) -> None:
        """周期性发送广播包"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) as sock:
                # 设置socket选项，允许广播
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                
                while self.running:
                    try:
                        packet = self._create_discovery_packet()
                        broadcast_addr = self._get_broadcast_address()
                        sock.sendto(packet, (broadcast_addr, self.config.udp_broadcast_port))
                        # print(f"发送广播到 {broadcast_addr}:{self.config.udp_broadcast_port}")
                    except Exception as e:
                        print(f"发送广播失败: {e}")
                    
                    # 等待指定的广播间隔
                    time.sleep(self.config.udp_broadcast_interval / 1000.0)
        except Exception as e:
            print(f"广播线程异常: {e}")
    
    def _listen_for_devices(self) -> None:
        """监听UDP广播包"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                # 设置socket选项
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                
                # 绑定到所有接口的广播端口
                sock.bind(("0.0.0.0", self.config.udp_broadcast_port))
                
                # 设置接收超时
                sock.settimeout(1.0)
                
                while self.running:
                    try:
                        data, addr = sock.recvfrom(self.config.udp_buffer_size)
                        self._process_discovery_packet(data, addr[0])
                    except socket.timeout:
                        continue
                    except Exception as e:
                        print(f"接收广播包失败: {e}")
        except Exception as e:
            print(f"监听线程异常: {e}")
    
    def _process_discovery_packet(self, data: bytes, sender_ip: str) -> None:
        """处理收到的发现数据包"""
        # 忽略自己发送的广播包
        if sender_ip == self.local_ip:
            return
        
        try:
            packet = json.loads(data.decode('utf-8'))
            
            if packet.get('type') == 'discovery':
                with self.lock:
                    device_ip = packet.get('ip', sender_ip)
                    device_tcp_port = packet.get('port', self.config.tcp_port)
                    device_nickname = packet.get('nickname', f"未知设备({device_ip})")
                    
                    # 检查设备是否已存在
                    if device_ip in self.devices:
                        # 更新现有设备信息
                        device = self.devices[device_ip]
                        device.update_info(nickname=device_nickname)
                        device.set_online()
                        self.device_updated.emit(device)
                    else:
                        # 创建新设备信息
                        device = DeviceInfo(
                            ip_address=device_ip,
                            nickname=device_nickname,
                            tcp_port=device_tcp_port
                        )
                        self.devices[device_ip] = device
                        self.device_connected.emit(device)
        except Exception as e:
            print(f"处理发现数据包失败: {e}")
    
    def _cleanup_devices(self) -> None:
        """清理超时的设备"""
        while self.running:
            time.sleep(5)  # 每5秒检查一次
            
            with self.lock:
                timeout_devices = []
                
                for ip, device in self.devices.items():
                    if device.is_online and device.is_timed_out():
                        device.set_offline()
                        timeout_devices.append(device)
                
                # 发出设备离线信号
                for device in timeout_devices:
                    self.device_disconnected.emit(device)
    
    def get_device_list(self) -> List[DeviceInfo]:
        """获取当前设备列表"""
        with self.lock:
            return list(self.devices.values())
    
    def get_device_by_ip(self, ip_address: str) -> Optional[DeviceInfo]:
        """根据IP地址获取设备信息"""
        with self.lock:
            return self.devices.get(ip_address)
    
    def add_manual_device(self, ip_address: str, nickname: Optional[str] = None) -> bool:
        """手动添加设备"""
        if ip_address == self.local_ip:
            return False
        
        with self.lock:
            if ip_address not in self.devices:
                device = DeviceInfo(
                    ip_address=ip_address,
                    nickname=nickname or f"手动添加({ip_address})",
                    tcp_port=self.config.tcp_port
                )
                self.devices[ip_address] = device
                self.device_connected.emit(device)
                return True
        return False
    
    def update_device_group(self, ip_address: str, group_name: str) -> bool:
        """更新设备分组"""
        with self.lock:
            if ip_address in self.devices:
                device = self.devices[ip_address]
                device.update_info(group_name=group_name)
                self.device_updated.emit(device)
                return True
        return False