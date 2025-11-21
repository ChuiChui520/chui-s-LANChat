#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
设备信息类
用于存储和管理局域网中发现的设备信息
"""

import time
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class DeviceInfo:
    """设备信息数据类"""
    
    # 设备基本信息
    ip_address: str
    nickname: str
    tcp_port: int = 8081
    
    # 设备状态信息
    is_online: bool = True
    last_seen: float = field(default_factory=time.time)
    avatar_path: Optional[str] = None
    group_name: str = "默认"
    
    # 消息统计
    unread_count: int = 0
    
    def update_last_seen(self) -> None:
        """更新最后在线时间"""
        self.last_seen = time.time()
    
    def set_online(self) -> None:
        """设置设备为在线状态"""
        if not self.is_online:
            self.is_online = True
            self.update_last_seen()
    
    def set_offline(self) -> None:
        """设置设备为离线状态"""
        self.is_online = False
    
    def is_timed_out(self, timeout_seconds: int = 15) -> bool:
        """检查设备是否超时未响应"""
        return time.time() - self.last_seen > timeout_seconds
    
    def increment_unread(self) -> None:
        """增加未读消息计数"""
        self.unread_count += 1
    
    def reset_unread(self) -> None:
        """重置未读消息计数"""
        self.unread_count = 0
    
    def update_info(self, nickname: Optional[str] = None, 
                   avatar_path: Optional[str] = None, 
                   group_name: Optional[str] = None) -> None:
        """更新设备信息"""
        if nickname is not None:
            self.nickname = nickname
        if avatar_path is not None:
            self.avatar_path = avatar_path
        if group_name is not None:
            self.group_name = group_name
        self.update_last_seen()
    
    def __eq__(self, other) -> bool:
        """设备比较，基于IP地址"""
        if not isinstance(other, DeviceInfo):
            return False
        return self.ip_address == other.ip_address
    
    def __hash__(self) -> int:
        """设备哈希，基于IP地址"""
        return hash(self.ip_address)