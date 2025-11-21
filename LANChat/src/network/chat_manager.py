#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
聊天管理器
负责管理聊天会话、消息发送和接收、离线消息等核心功能
"""

import os
import threading
import time
from typing import Dict, Optional, List
from PyQt6.QtCore import QObject, pyqtSignal

from src.network.message import Message, MessageType, MessageStatus, ChatSession
from src.network.tcp_server import TCPServer
from src.storage.database_manager import DatabaseManager
from src.config.app_config import AppConfig
from src.utils.image_utils import compress_image, create_thumbnail


class ChatManager(QObject):
    """聊天管理器类"""
    
    # 信号定义
    new_message_received = pyqtSignal(Message)
    message_status_changed = pyqtSignal(Message)
    session_updated = pyqtSignal(str)  # session_id (contact_ip)
    
    def __init__(self, config: AppConfig, tcp_server: TCPServer, db_manager: DatabaseManager):
        """初始化聊天管理器"""
        super().__init__()
        self.config = config
        self.tcp_server = tcp_server
        self.db_manager = db_manager
        self.sessions: Dict[str, ChatSession] = {}
        self.sessions_lock = threading.RLock()
        self.pending_messages: Dict[str, List[Message]] = {}
        
        # 连接TCP服务器信号
        self.tcp_server.message_received.connect(self._handle_message_received)
    
    def start(self) -> None:
        """启动聊天管理器"""
        # 从数据库加载聊天历史
        self._load_chat_history()
        
        # 启动离线消息处理线程
        self._process_offline_messages()
    
    def _load_chat_history(self) -> None:
        """从数据库加载聊天历史"""
        try:
            # 获取所有联系人的聊天记录
            all_messages = self.db_manager.get_all_messages()
            
            with self.sessions_lock:
                # 按联系人组织消息
                messages_by_contact: Dict[str, List[Message]] = {}
                
                for msg_dict in all_messages:
                    msg = Message.from_dict(msg_dict)
                    # 确定联系人IP（对于接收的消息是sender_ip，对于发送的消息是receiver_ip）
                    contact_ip = msg.sender_ip if msg.sender_ip != self.config.local_ip else msg.receiver_ip
                    
                    if contact_ip not in messages_by_contact:
                        messages_by_contact[contact_ip] = []
                    messages_by_contact[contact_ip].append(msg)
                
                # 为每个联系人创建会话
                for contact_ip, messages in messages_by_contact.items():
                    # 获取联系人昵称（这里简化处理，实际应该从设备信息中获取）
                    contact_nickname = f"联系人({contact_ip})"
                    
                    session = ChatSession(contact_ip, contact_nickname)
                    # 添加所有消息到会话
                    for msg in sorted(messages, key=lambda x: x.timestamp):
                        session.add_message(msg)
                    
                    self.sessions[contact_ip] = session
        
        except Exception as e:
            print(f"加载聊天历史失败: {e}")
    
    def _handle_message_received(self, sender_ip: str, message_data: dict) -> None:
        """处理接收到的消息"""
        try:
            # 创建消息对象
            message = Message(
                sender_ip=sender_ip,
                receiver_ip=message_data.get('receiver_ip', self.config.local_ip),
                content=message_data.get('content', ''),
                message_type=MessageType(message_data.get('type', 'text')),
                timestamp=message_data.get('timestamp', time.time())
            )
            
            # 处理特殊消息类型
            if message.message_type == MessageType.IMAGE:
                # 处理图片消息
                message.image_path = message_data.get('image_path')
                message.thumbnail_path = message_data.get('thumbnail_path')
                message.image_width = message_data.get('width')
                message.image_height = message_data.get('height')
                message.is_compressed = message_data.get('is_compressed', False)
            
            elif message.message_type == MessageType.RECALL:
                # 处理撤回消息
                original_message_id = message_data.get('original_message_id')
                if original_message_id:
                    self._handle_message_recall(sender_ip, original_message_id)
                return
            
            elif message.message_type == MessageType.EDIT:
                # 处理编辑消息
                original_message_id = message_data.get('original_message_id')
                if original_message_id:
                    self._handle_message_edit(sender_ip, original_message_id, message.content)
                return
            
            elif message.message_type == MessageType.READ_RECEIPT:
                # 处理已读回执
                message_id = message_data.get('message_id')
                if message_id:
                    self._handle_read_receipt(sender_ip, message_id)
                return
            
            # 处理普通消息
            message.status = MessageStatus.DELIVERED
            
            # 保存到数据库
            self.db_manager.save_message(message.to_dict())
            
            # 添加到会话
            self._add_message_to_session(message)
            
            # 发送已送达回执
            self._send_receipt(sender_ip, message.message_id, 'delivered')
            
            # 发出新消息信号
            self.new_message_received.emit(message)
            
        except Exception as e:
            print(f"处理接收到的消息失败: {e}")
    
    def send_text_message(self, contact_ip: str, content: str) -> Message:
        """发送文本消息"""
        # 创建消息对象
        message = Message(
            sender_ip=self.config.local_ip,
            receiver_ip=contact_ip,
            content=content,
            message_type=MessageType.TEXT
        )
        
        # 保存到数据库（发送前先保存，确保离线消息可用）
        self.db_manager.save_message(message.to_dict())
        
        # 添加到会话
        self._add_message_to_session(message)
        
        # 尝试发送消息
        self._send_message_to_contact(message)
        
        return message
    
    def send_image_message(self, contact_ip: str, image_path: str, compress: bool = True) -> Message:
        """发送图片消息"""
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")
        
        # 处理图片（压缩和生成缩略图）
        processed_image_path = image_path
        thumbnail_path = None
        width, height = 0, 0
        
        try:
            # 获取图片尺寸
            from PIL import Image
            with Image.open(image_path) as img:
                width, height = img.size
            
            # 创建缩略图
            thumbnail_dir = os.path.join(self.config.data_dir, "thumbnails")
            os.makedirs(thumbnail_dir, exist_ok=True)
            thumbnail_filename = f"{os.path.basename(image_path)}.thumb.jpg"
            thumbnail_path = os.path.join(thumbnail_dir, thumbnail_filename)
            create_thumbnail(image_path, thumbnail_path, size=(200, 200))
            
            # 如果需要压缩
            if compress:
                compressed_dir = os.path.join(self.config.data_dir, "compressed_images")
                os.makedirs(compressed_dir, exist_ok=True)
                compressed_filename = f"compressed_{os.path.basename(image_path)}"
                processed_image_path = os.path.join(compressed_dir, compressed_filename)
                
                # 压缩图片，保持质量
                compress_image(image_path, processed_image_path, max_size=(1920, 1080))
        
        except Exception as e:
            print(f"处理图片失败: {e}")
            # 如果处理失败，使用原图
            processed_image_path = image_path
        
        # 创建消息对象
        message = Message(
            sender_ip=self.config.local_ip,
            receiver_ip=contact_ip,
            content=f"[图片] {os.path.basename(image_path)}",
            message_type=MessageType.IMAGE,
            image_path=processed_image_path,
            thumbnail_path=thumbnail_path,
            image_width=width,
            image_height=height,
            is_compressed=compress
        )
        
        # 保存到数据库
        self.db_manager.save_message(message.to_dict())
        
        # 添加到会话
        self._add_message_to_session(message)
        
        # 发送图片消息
        message_data = message.to_dict()
        # 注意：实际发送图片时，可能需要先发送图片文件，再发送消息
        # 这里简化处理，在真实实现中应该结合文件传输模块
        
        self._send_message_to_contact(message)
        
        return message
    
    def recall_message(self, contact_ip: str, message_id: str) -> bool:
        """撤回消息"""
        # 查找消息
        message = self._find_message(contact_ip, message_id)
        if not message:
            return False
        
        # 检查是否可以撤回
        if not message.can_be_recalled():
            return False
        
        # 标记消息为已撤回
        message.mark_as_recalled()
        self.db_manager.update_message(message.to_dict())
        self.message_status_changed.emit(message)
        
        # 发送撤回通知给对方
        recall_message = Message(
            sender_ip=self.config.local_ip,
            receiver_ip=contact_ip,
            content="",
            message_type=MessageType.RECALL,
            original_message_id=message_id
        )
        
        self._send_message_to_contact(recall_message)
        
        return True
    
    def edit_message(self, contact_ip: str, message_id: str, new_content: str) -> bool:
        """编辑消息"""
        # 查找消息
        message = self._find_message(contact_ip, message_id)
        if not message:
            return False
        
        # 检查是否可以编辑
        if not message.can_be_edited():
            return False
        
        # 标记消息为已编辑
        message.mark_as_edited(new_content)
        self.db_manager.update_message(message.to_dict())
        self.message_status_changed.emit(message)
        
        # 发送编辑通知给对方
        edit_message = Message(
            sender_ip=self.config.local_ip,
            receiver_ip=contact_ip,
            content=new_content,
            message_type=MessageType.EDIT,
            original_message_id=message_id
        )
        
        self._send_message_to_contact(edit_message)
        
        return True
    
    def mark_session_as_read(self, contact_ip: str) -> None:
        """标记会话为已读"""
        with self.sessions_lock:
            if contact_ip in self.sessions:
                session = self.sessions[contact_ip]
                session.mark_messages_as_read()
                
                # 发送已读回执
                for message in session.messages:
                    if (message.sender_ip == contact_ip and 
                        message.status == MessageStatus.DELIVERED):
                        self._send_read_receipt(contact_ip, message.message_id)
                
                self.session_updated.emit(contact_ip)
    
    def get_session(self, contact_ip: str, create_if_not_exists: bool = True) -> Optional[ChatSession]:
        """获取或创建聊天会话"""
        with self.sessions_lock:
            if contact_ip not in self.sessions and create_if_not_exists:
                # 创建新会话
                session = ChatSession(contact_ip, f"联系人({contact_ip})")
                self.sessions[contact_ip] = session
                return session
            return self.sessions.get(contact_ip)
    
    def get_all_sessions(self) -> List[ChatSession]:
        """获取所有聊天会话"""
        with self.sessions_lock:
            return list(self.sessions.values())
    
    def _add_message_to_session(self, message: Message) -> None:
        """添加消息到会话"""
        # 确定联系人IP
        contact_ip = message.sender_ip if message.sender_ip != self.config.local_ip else message.receiver_ip
        
        # 获取或创建会话
        session = self.get_session(contact_ip)
        if session:
            session.add_message(message)
            self.session_updated.emit(contact_ip)
    
    def _send_message_to_contact(self, message: Message) -> bool:
        """发送消息给联系人"""
        try:
            # 构建消息数据
            message_data = {
                'type': message.message_type.value,
                'content': message.content,
                'timestamp': message.timestamp,
                'message_id': message.message_id,
                'sender_ip': message.sender_ip,
                'receiver_ip': message.receiver_ip
            }
            
            # 添加特殊字段
            if message.message_type == MessageType.IMAGE:
                message_data.update({
                    'image_path': message.image_path,
                    'thumbnail_path': message.thumbnail_path,
                    'width': message.image_width,
                    'height': message.image_height,
                    'is_compressed': message.is_compressed
                })
            elif message.message_type in [MessageType.RECALL, MessageType.EDIT]:
                message_data['original_message_id'] = message.original_message_id
            elif message.message_type == MessageType.READ_RECEIPT:
                message_data['message_id'] = message.original_message_id
            
            # 通过TCP服务器发送消息
            success = self.tcp_server.send_message(message.receiver_ip, message_data)
            
            if success:
                message.mark_as_sent()
                # 更新数据库中的消息状态
                self.db_manager.update_message_status(message.message_id, message.status.value)
                self.message_status_changed.emit(message)
            else:
                # 如果发送失败，将消息加入离线消息队列
                self._add_to_offline_messages(message)
                message.mark_as_failed()
                self.message_status_changed.emit(message)
            
            return success
            
        except Exception as e:
            print(f"发送消息失败: {e}")
            message.mark_as_failed()
            self.message_status_changed.emit(message)
            return False
    
    def _add_to_offline_messages(self, message: Message) -> None:
        """添加消息到离线队列"""
        receiver_ip = message.receiver_ip
        with self.sessions_lock:
            if receiver_ip not in self.pending_messages:
                self.pending_messages[receiver_ip] = []
            self.pending_messages[receiver_ip].append(message)
    
    def _process_offline_messages(self) -> None:
        """处理离线消息"""
        # 在实际实现中，这应该在后台线程中定期运行
        # 这里简化处理，只在联系人上线时尝试重新发送
        pass
    
    def retry_failed_messages(self, contact_ip: str) -> None:
        """重试发送失败的消息"""
        with self.sessions_lock:
            if contact_ip in self.pending_messages:
                for message in list(self.pending_messages[contact_ip]):
                    if self._send_message_to_contact(message):
                        self.pending_messages[contact_ip].remove(message)
    
    def _send_receipt(self, contact_ip: str, message_id: str, receipt_type: str) -> None:
        """发送消息回执"""
        receipt_message = Message(
            sender_ip=self.config.local_ip,
            receiver_ip=contact_ip,
            content='',
            message_type=MessageType.STATUS if receipt_type == 'delivered' else MessageType.READ_RECEIPT,
            original_message_id=message_id
        )
        
        receipt_data = {
            'type': receipt_message.message_type.value,
            'message_id': message_id,
            'timestamp': time.time()
        }
        
        self.tcp_server.send_message(contact_ip, receipt_data)
    
    def _send_read_receipt(self, contact_ip: str, message_id: str) -> None:
        """发送已读回执"""
        self._send_receipt(contact_ip, message_id, 'read')
    
    def _handle_message_recall(self, sender_ip: str, original_message_id: str) -> None:
        """处理消息撤回"""
        # 查找并标记消息为已撤回
        message = self._find_message(sender_ip, original_message_id)
        if message:
            message.mark_as_recalled()
            self.db_manager.update_message(message.to_dict())
            self.message_status_changed.emit(message)
    
    def _handle_message_edit(self, sender_ip: str, original_message_id: str, new_content: str) -> None:
        """处理消息编辑"""
        # 查找并更新消息内容
        message = self._find_message(sender_ip, original_message_id)
        if message:
            message.mark_as_edited(new_content)
            self.db_manager.update_message(message.to_dict())
            self.message_status_changed.emit(message)
    
    def _handle_read_receipt(self, sender_ip: str, message_id: str) -> None:
        """处理已读回执"""
        # 查找并标记消息为已读
        message = self._find_message(sender_ip, message_id)
        if message:
            message.mark_as_read()
            self.db_manager.update_message_status(message.message_id, 'read')
            self.message_status_changed.emit(message)
    
    def _find_message(self, contact_ip: str, message_id: str) -> Optional[Message]:
        """查找消息"""
        session = self.get_session(contact_ip, create_if_not_exists=False)
        if session:
            for message in session.messages:
                if message.message_id == message_id:
                    return message
        
        # 如果在会话中找不到，从数据库查找
        msg_dict = self.db_manager.get_message_by_id(message_id)
        if msg_dict:
            return Message.from_dict(msg_dict)
        
        return None
    
    def search_all_messages(self, keyword: str) -> List[Message]:
        """在所有会话中搜索消息"""
        results = []
        
        # 首先在内存中的会话搜索
        with self.sessions_lock:
            for session in self.sessions.values():
                results.extend(session.search_messages(keyword))
        
        # 然后在数据库中搜索（以防消息不在内存中）
        db_results = self.db_manager.search_messages(keyword)
        db_message_ids = {msg['message_id'] for msg in db_results}
        
        # 添加数据库中存在但内存中没有的消息
        for msg_dict in db_results:
            if msg_dict['message_id'] not in [msg.message_id for msg in results]:
                results.append(Message.from_dict(msg_dict))
        
        # 按时间排序
        return sorted(results, key=lambda x: x.timestamp)