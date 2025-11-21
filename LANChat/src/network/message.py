#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
消息相关数据类
定义消息的结构、类型和状态
"""

import time
import uuid
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


class MessageType(Enum):
    """消息类型枚举"""
    TEXT = "text"           # 文本消息
    IMAGE = "image"         # 图片消息
    FILE = "file"           # 文件消息
    SYSTEM = "system"       # 系统消息
    STATUS = "status"       # 状态消息
    RECALL = "recall"       # 撤回消息
    EDIT = "edit"           # 编辑消息
    READ_RECEIPT = "read_receipt"  # 已读回执


class MessageStatus(Enum):
    """消息状态枚举"""
    SENDING = "sending"     # 发送中
    SENT = "sent"           # 已发送
    DELIVERED = "delivered" # 已送达
    READ = "read"           # 已读
    FAILED = "failed"       # 发送失败
    RECALLED = "recalled"   # 已撤回
    EDITED = "edited"       # 已编辑


@dataclass
class Message:
    """消息类"""
    
    # 唯一标识符
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # 基本信息
    sender_ip: str
    receiver_ip: str
    content: str
    message_type: MessageType = MessageType.TEXT
    timestamp: float = field(default_factory=time.time)
    
    # 消息状态
    status: MessageStatus = MessageStatus.SENDING
    
    # 额外信息
    original_message_id: Optional[str] = None  # 用于撤回和编辑消息
    image_path: Optional[str] = None  # 图片路径
    thumbnail_path: Optional[str] = None  # 缩略图路径
    image_width: Optional[int] = None  # 图片宽度
    image_height: Optional[int] = None  # 图片高度
    is_compressed: bool = False  # 是否压缩
    
    # 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """将消息转换为字典格式"""
        return {
            "message_id": self.message_id,
            "sender_ip": self.sender_ip,
            "receiver_ip": self.receiver_ip,
            "content": self.content,
            "message_type": self.message_type.value,
            "timestamp": self.timestamp,
            "status": self.status.value,
            "original_message_id": self.original_message_id,
            "image_path": self.image_path,
            "thumbnail_path": self.thumbnail_path,
            "image_width": self.image_width,
            "image_height": self.image_height,
            "is_compressed": self.is_compressed,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Message':
        """从字典创建消息对象"""
        return cls(
            message_id=data.get("message_id", str(uuid.uuid4())),
            sender_ip=data["sender_ip"],
            receiver_ip=data["receiver_ip"],
            content=data["content"],
            message_type=MessageType(data.get("message_type", "text")),
            timestamp=data.get("timestamp", time.time()),
            status=MessageStatus(data.get("status", "sending")),
            original_message_id=data.get("original_message_id"),
            image_path=data.get("image_path"),
            thumbnail_path=data.get("thumbnail_path"),
            image_width=data.get("image_width"),
            image_height=data.get("image_height"),
            is_compressed=data.get("is_compressed", False),
            metadata=data.get("metadata", {})
        )
    
    def get_display_time(self) -> str:
        """获取消息的显示时间"""
        return time.strftime("%H:%M:%S", time.localtime(self.timestamp))
    
    def get_display_date_time(self) -> str:
        """获取消息的完整显示时间（日期+时间）"""
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.timestamp))
    
    def can_be_recalled(self) -> bool:
        """检查消息是否可以撤回（2分钟内）"""
        current_time = time.time()
        return current_time - self.timestamp <= 120  # 2分钟
    
    def can_be_edited(self) -> bool:
        """检查消息是否可以编辑（2分钟内且未被撤回）"""
        return self.can_be_recalled() and self.status != MessageStatus.RECALLED
    
    def mark_as_sent(self) -> None:
        """标记消息为已发送"""
        self.status = MessageStatus.SENT
    
    def mark_as_delivered(self) -> None:
        """标记消息为已送达"""
        self.status = MessageStatus.DELIVERED
    
    def mark_as_read(self) -> None:
        """标记消息为已读"""
        self.status = MessageStatus.READ
    
    def mark_as_failed(self) -> None:
        """标记消息为发送失败"""
        self.status = MessageStatus.FAILED
    
    def mark_as_recalled(self) -> None:
        """标记消息为已撤回"""
        self.status = MessageStatus.RECALLED
    
    def mark_as_edited(self, new_content: str) -> None:
        """标记消息为已编辑"""
        self.status = MessageStatus.EDITED
        self.content = new_content
        # 可以在这里添加编辑历史记录


class ChatSession:
    """聊天会话类"""
    
    def __init__(self, contact_ip: str, contact_nickname: str):
        """初始化聊天会话"""
        self.contact_ip = contact_ip
        self.contact_nickname = contact_nickname
        self.messages: list[Message] = []
        self.unread_count = 0
        self.last_message_time: Optional[float] = None
    
    def add_message(self, message: Message) -> None:
        """添加消息到会话"""
        self.messages.append(message)
        self.last_message_time = message.timestamp
        
        # 如果是收到的消息且未读，增加未读计数
        if message.sender_ip == self.contact_ip and message.status != MessageStatus.READ:
            self.unread_count += 1
    
    def mark_messages_as_read(self) -> None:
        """标记所有消息为已读"""
        for message in self.messages:
            if message.sender_ip == self.contact_ip and message.status != MessageStatus.READ:
                message.mark_as_read()
        self.unread_count = 0
    
    def get_last_message(self) -> Optional[Message]:
        """获取最后一条消息"""
        if self.messages:
            return self.messages[-1]
        return None
    
    def get_messages_by_date(self, date: str) -> list[Message]:
        """获取指定日期的消息"""
        target_date = date
        return [msg for msg in self.messages 
                if time.strftime("%Y-%m-%d", time.localtime(msg.timestamp)) == target_date]
    
    def search_messages(self, keyword: str) -> list[Message]:
        """搜索消息内容包含关键词的消息"""
        return [msg for msg in self.messages 
                if keyword.lower() in msg.content.lower()]