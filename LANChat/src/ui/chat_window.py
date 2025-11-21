#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
聊天窗口组件
显示聊天消息，支持消息发送、接收等功能
"""

import os
import time
from typing import List, Optional, Dict
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextBrowser, QTextEdit, 
    QPushButton, QFileDialog, QSplitter, QLabel, QProgressBar,
    QScrollArea, QFrame, QMessageBox, QToolButton, QApplication
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QEvent, QTimer
from PyQt6.QtGui import QIcon, QFont, QColor, QTextCursor, QPixmap, QTextDocument, QTextImageFormat

from src.config.app_config import AppConfig
from src.network.message import Message, MessageType, MessageStatus
from src.network.file_transfer import TransferStatus
from src.utils.image_utils import compress_image
from src.utils.notification_manager import NotificationManager


class ChatWindowWidget(QWidget):
    """
    聊天窗口组件
    """
    
    # 信号定义
    send_message = pyqtSignal(object)  # 发送消息
    send_file = pyqtSignal(str, str)  # 发送文件 (文件路径, 目标IP)
    window_title_changed = pyqtSignal(str, str)  # 窗口标题变更
    
    def __init__(self, contact_ip: str, contact_nickname: str, config: AppConfig, parent=None):
        """
        初始化聊天窗口
        
        Args:
            contact_ip: 联系人IP
            contact_nickname: 联系人昵称
            config: 应用配置
            parent: 父窗口
        """
        super().__init__(parent)
        self.contact_ip = contact_ip
        self.contact_nickname = contact_nickname
        self.config = config
        self.messages: List[Message] = []
        
        # 初始化通知管理器引用（会从父窗口获取）
        self.notification_manager = None
        
        # 当前正在传输的文件任务
        self.active_transfers = {}
        
        self._init_ui()
        # 应用当前主题
        self.update_style(config)
    
    def _init_ui(self) -> None:
        """
        初始化用户界面
        """
        # 创建主布局
        main_layout = QVBoxLayout(self)
        
        # 创建消息显示区域
        self.message_display = QTextBrowser()
        self.message_display.setReadOnly(True)
        self.message_display.setOpenExternalLinks(True)
        self.message_display.document().setDefaultStyleSheet(self._get_message_style())
        self.message_display.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        
        # 创建输入区域
        input_layout = QVBoxLayout()
        
        # 创建工具栏
        tool_layout = QHBoxLayout()
        
        # 表情按钮
        self.emoji_button = QToolButton()
        self.emoji_button.setText("😀")
        self.emoji_button.setToolTip("表情")
        self.emoji_button.clicked.connect(self._on_emoji)
        tool_layout.addWidget(self.emoji_button)
        
        # 图片按钮
        self.image_button = QToolButton()
        self.image_button.setText("🖼️")
        self.image_button.setToolTip("发送图片")
        self.image_button.clicked.connect(self._on_send_image)
        tool_layout.addWidget(self.image_button)
        
        # 文件按钮
        self.file_button = QToolButton()
        self.file_button.setText("📎")
        self.file_button.setToolTip("发送文件")
        self.file_button.clicked.connect(self._on_send_file)
        tool_layout.addWidget(self.file_button)
        
        tool_layout.addStretch()
        input_layout.addLayout(tool_layout)
        
        # 创建文本输入框
        self.text_input = QTextEdit()
        self.text_input.setMinimumHeight(80)
        self.text_input.setMaximumHeight(200)
        self.text_input.setPlaceholderText("输入消息...")
        self.text_input.installEventFilter(self)
        input_layout.addWidget(self.text_input)
        
        # 创建发送按钮
        send_layout = QHBoxLayout()
        
        self.send_button = QPushButton("发送")
        self.send_button.clicked.connect(self._on_send_message)
        send_layout.addStretch()
        send_layout.addWidget(self.send_button)
        
        input_layout.addLayout(send_layout)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.message_display)
        
        # 将输入区域包装在QWidget中
        input_widget = QWidget()
        input_widget.setLayout(input_layout)
        splitter.addWidget(input_widget)
        
        # 设置分割器比例
        splitter.setSizes([500, 200])
        
        # 添加到主布局
        main_layout.addWidget(splitter)
        
        # 初始化文件传输进度区域
        self.file_transfers: Dict[str, QWidget] = {}
    
    def _get_message_style(self) -> str:
        """
        获取消息样式表
        
        Returns:
            样式表字符串
        """
        return """
            .message {
                margin: 5px 0;
                padding: 8px;
                border-radius: 8px;
                max-width: 70%;
                word-wrap: break-word;
            }
            .my-message {
                background-color: #DCF8C6;
                margin-left: auto;
                margin-right: 5px;
                text-align: left;
            }
            .other-message {
                background-color: #FFFFFF;
                margin-left: 5px;
                margin-right: auto;
                text-align: left;
            }
            .message-header {
                font-size: 12px;
                color: #666;
                margin-bottom: 4px;
            }
            .message-time {
                font-size: 11px;
                color: #999;
                text-align: right;
                margin-top: 4px;
            }
            .message-status {
                font-size: 11px;
                color: #999;
                text-align: right;
                margin-top: 2px;
            }
            .message-content {
                font-size: 14px;
                line-height: 1.4;
            }
            .image-container {
                max-width: 300px;
                max-height: 300px;
                margin: 5px 0;
            }
            .image-container img {
                max-width: 100%;
                max-height: 100%;
                border-radius: 4px;
            }
            .file-message {
                padding: 5px;
                background-color: #f0f0f0;
                border-radius: 4px;
                display: flex;
                align-items: center;
            }
            .file-icon {
                margin-right: 10px;
            }
            .file-info {
                flex: 1;
            }
            .file-name {
                font-weight: bold;
            }
            .file-size {
                font-size: 12px;
                color: #666;
            }
        """
    
    def eventFilter(self, obj, event) -> bool:
        """
        事件过滤器，处理Enter键发送消息
        """
        if obj == self.text_input and event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Return and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self._on_send_message()
                return True
        return super().eventFilter(obj, event)
    
    def _on_emoji(self) -> None:
        """
        显示表情选择器
        """
        # 简单表情列表
        emojis = ["😀", "😂", "😍", "😎", "😢", "😡", "👍", "👎", "❤️", "🎉"]
        
        # 选择表情
        emoji, ok = QInputDialog.getItem(
            self,
            "选择表情",
            "选择一个表情:",
            emojis,
            0,
            False
        )
        
        if ok:
            # 插入表情到文本输入框
            cursor = self.text_input.textCursor()
            cursor.insertText(emoji)
            self.text_input.setFocus()
    
    def _on_send_image(self) -> None:
        """
        发送图片
        """
        # 打开文件选择对话框
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择图片",
            "",
            "图片文件 (*.jpg *.jpeg *.png *.gif)"
        )
        
        if file_paths:
            # 询问是否压缩图片
            if self.config.enable_image_compression:
                reply = QMessageBox.question(
                    self,
                    "图片压缩",
                    "是否压缩图片以节省传输流量？",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Yes
                )
                
                if reply == QMessageBox.StandardButton.Cancel:
                    return
                
                compress = reply == QMessageBox.StandardButton.Yes
            else:
                compress = False
            
            # 处理每个图片
            for file_path in file_paths:
                if compress:
                    # 压缩图片
                    compressed_path = compress_image(file_path)
                    if compressed_path:
                        self.send_files([compressed_path])
                else:
                    self.send_files([file_path])
    
    def _on_send_file(self) -> None:
        """
        发送文件
        """
        # 打开文件选择对话框
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择文件",
            "",
            "所有文件 (*)"
        )
        
        if file_paths:
            self.send_files(file_paths)
    
    def _on_send_message(self) -> None:
        """
        发送消息
        """
        # 获取文本内容
        text = self.text_input.toPlainText().strip()
        if not text:
            return
        
        # 创建消息对象
        message = Message(
            message_id=Message.generate_message_id(),
            sender_ip=self.config.local_ip,
            receiver_ip=self.contact_ip,
            message_type=MessageType.TEXT,
            content=text,
            timestamp=time.time(),
            status=MessageStatus.SENDING
        )
        
        # 添加到消息列表
        self.messages.append(message)
        
        # 显示消息
        self.add_message(message)
        
        # 清空输入框
        self.text_input.clear()
        
        # 发送消息
        self.send_message.emit(message)
    
    def add_message(self, message: Message) -> None:
        """
        添加消息到显示区域
        
        Args:
            message: 消息对象
        """
        # 检查消息是否已存在
        existing_index = -1
        for i, msg in enumerate(self.messages):
            if msg.message_id == message.message_id:
                existing_index = i
                break
        
        # 如果是更新现有消息
        if existing_index >= 0:
            # 更新消息
            self.messages[existing_index] = message
            # 更新显示（简化处理，实际可能需要重新渲染整个消息区域）
            self._refresh_message_display()
            return
        
        # 添加新消息
        self.messages.append(message)
        
        # 确定消息样式
        is_my_message = message.sender_ip == self.config.local_ip
        message_class = "my-message" if is_my_message else "other-message"
        nickname = self.config.nickname if is_my_message else self.contact_nickname
        
        # 格式化时间
        time_str = time.strftime("%H:%M:%S", time.localtime(message.timestamp))
        
        # 创建消息HTML
        html = f'<div class="message {message_class}">'  
        
        # 添加头部（仅对他人消息）
        if not is_my_message:
            html += f'<div class="message-header">{nickname}</div>'
        
        # 添加消息内容
        html += '<div class="message-content">'
        
        if message.message_type == MessageType.TEXT:
            # 文本消息，转义HTML
            escaped_content = message.content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            html += escaped_content
        elif message.message_type == MessageType.IMAGE:
            # 图片消息
            if os.path.exists(message.content):
                html += f'<div class="image-container"><img src="{message.content}" /></div>'
            else:
                html += f'<div>图片无法显示: {os.path.basename(message.content)}</div>'
        elif message.message_type == MessageType.FILE:
            # 文件消息
            file_name = os.path.basename(message.content)
            file_size = self._get_file_size(message.content)
            html += f'<div class="file-message">'
            html += f'<div class="file-icon">📄</div>'
            html += f'<div class="file-info">'
            html += f'<div class="file-name">{file_name}</div>'
            html += f'<div class="file-size">{file_size}</div>'
            html += f'</div>'
            html += f'</div>'
        
        html += '</div>'  # 关闭message-content
        
        # 添加时间
        html += f'<div class="message-time">{time_str}</div>'
        
        # 添加状态（仅对自己的消息）
        if is_my_message:
            status_text = self._get_status_text(message.status)
            html += f'<div class="message-status">{status_text}</div>'
        
        html += '</div>'  # 关闭message
        
        # 添加到显示区域
        self.message_display.insertHtml(html)
        self.message_display.insertPlainText("\n")
        
        # 滚动到底部
        self.message_display.verticalScrollBar().setValue(
            self.message_display.verticalScrollBar().maximum()
        )
        
        # 如果是收到的消息，标记为已读并显示通知
        if not is_my_message:
            self._mark_as_read(message)
            
            # 如果窗口不是活动窗口且启用了通知，显示通知
            if (self.notification_manager and 
                not self.isActiveWindow() and 
                self.config.enable_notifications):
                # 准备通知内容
                if message.message_type == MessageType.TEXT:
                    content = message.content[:50] + ("..." if len(message.content) > 50 else "")
                elif message.message_type == MessageType.IMAGE:
                    content = "[图片]"
                elif message.message_type == MessageType.FILE:
                    content = f"[文件] {os.path.basename(message.content)}"
                else:
                    content = "[其他类型消息]"
                
                # 显示通知
                self.notification_manager.show_notification(
                    title=f"来自{nickname}的消息",
                    message=content,
                    timeout=5000
                )
    
    def _refresh_message_display(self) -> None:
        """
        刷新消息显示
        """
        # 清空显示区域
        self.message_display.clear()
        
        # 重新显示所有消息
        for message in self.messages:
            # 复制消息对象，避免递归调用
            msg_copy = Message(**message.__dict__)
            self.messages.remove(message)
            self.add_message(msg_copy)
    
    def _get_status_text(self, status: MessageStatus) -> str:
        """
        获取消息状态文本
        
        Args:
            status: 消息状态
            
        Returns:
            状态文本
        """
        status_map = {
            MessageStatus.SENDING: "发送中...",
            MessageStatus.SENT: "已发送",
            MessageStatus.DELIVERED: "已送达",
            MessageStatus.READ: "已读",
            MessageStatus.FAILED: "发送失败",
            MessageStatus.RECALLED: "已撤回",
            MessageStatus.EDITED: "已编辑"
        }
        return status_map.get(status, "未知")
    
    def _get_file_size(self, file_path: str) -> str:
        """
        获取文件大小的人类可读格式
        
        Args:
            file_path: 文件路径
            
        Returns:
            格式化的文件大小
        """
        try:
            size = os.path.getsize(file_path)
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1024 or unit == 'GB':
                    return f"{size:.2f} {unit}"
                size /= 1024
        except:
            return "未知大小"
    
    def _mark_as_read(self, message: Message) -> None:
        """
        标记消息为已读
        
        Args:
            message: 消息对象
        """
        # 更新消息状态
        message.status = MessageStatus.READ
        
        # 发送已读回执
        read_receipt = Message(
            message_id=Message.generate_message_id(),
            sender_ip=self.config.local_ip,
            receiver_ip=message.sender_ip,
            message_type=MessageType.READ_RECEIPT,
            content=message.message_id,  # 内容为原始消息的ID
            timestamp=time.time(),
            status=MessageStatus.SENT
        )
        
        # 发送回执
        self.send_message.emit(read_receipt)
    
    def update_message_status(self, message_id: str, status: MessageStatus) -> None:
        """
        更新消息状态
        
        Args:
            message_id: 消息ID
            status: 新状态
        """
        for message in self.messages:
            if message.message_id == message_id:
                message.status = status
                self._refresh_message_display()
                break
    
    def send_files(self, file_paths: List[str]) -> None:
        """
        发送文件
        
        Args:
            file_paths: 文件路径列表
        """
        for file_path in file_paths:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                QMessageBox.warning(self, "错误", f"文件不存在: {file_path}")
                continue
            
            # 发送文件
            self.send_file.emit(file_path, self.contact_ip)
            
            # 创建文件消息
            message = Message(
                message_id=Message.generate_message_id(),
                sender_ip=self.config.local_ip,
                receiver_ip=self.contact_ip,
                message_type=MessageType.FILE,
                content=file_path,
                timestamp=time.time(),
                status=MessageStatus.SENDING
            )
            
            # 添加到消息列表
            self.messages.append(message)
            
            # 显示消息
            self.add_message(message)
    
    def update_file_transfer_progress(self, file_path: str, progress: int, status: TransferStatus) -> None:
        """
        更新文件传输进度
        
        Args:
            file_path: 文件路径
            progress: 进度 (0-100)
            status: 传输状态
        """
        # 这里可以实现文件传输进度的显示
        # 暂时简化处理，只更新消息状态
        if status == TransferStatus.COMPLETED:
            for message in self.messages:
                if message.content == file_path and message.status == MessageStatus.SENDING:
                    message.status = MessageStatus.SENT
                    self._refresh_message_display()
                    break
        elif status == TransferStatus.FAILED:
            for message in self.messages:
                if message.content == file_path and message.status == MessageStatus.SENDING:
                    message.status = MessageStatus.FAILED
                    self._refresh_message_display()
                    break
    
    def mark_messages_as_read(self) -> None:
        """
        标记所有未读消息为已读
        """
        for message in self.messages:
            if message.sender_ip == self.contact_ip and message.status != MessageStatus.READ:
                self._mark_as_read(message)
    
    def export_chat_history(self, file_path: str) -> bool:
        """
        导出聊天记录
        
        Args:
            file_path: 导出文件路径
            
        Returns:
            是否成功
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                # 写入头部信息
                f.write(f"聊天记录 - {self.contact_nickname} ({self.contact_ip})\n")
                f.write(f"导出时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("-" * 50 + "\n\n")
                
                # 写入消息
                for message in self.messages:
                    nickname = self.config.nickname if message.sender_ip == self.config.local_ip else self.contact_nickname
                    time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(message.timestamp))
                    
                    f.write(f"[{time_str}] {nickname}:\n")
                    
                    if message.message_type == MessageType.TEXT:
                        f.write(f"{message.content}\n")
                    elif message.message_type == MessageType.IMAGE:
                        f.write(f"[图片] {os.path.basename(message.content)}\n")
                    elif message.message_type == MessageType.FILE:
                        f.write(f"[文件] {os.path.basename(message.content)}\n")
                    
                    status_text = self._get_status_text(message.status)
                    if message.sender_ip == self.config.local_ip:
                        f.write(f"状态: {status_text}\n")
                    
                    f.write("\n")
            
            return True
        except Exception as e:
            print(f"导出聊天记录失败: {e}")
            return False
    
    def on_settings_changed(self) -> None:
        """
        当设置变更时调用
        """
        # 更新样式表
        self.update_style(self.config)
        
        # 刷新消息显示
        self._refresh_message_display()
    
    def update_style(self, config: AppConfig) -> None:
        """
        更新界面样式
        
        Args:
            config: 应用配置
        """
        # 更新消息样式表
        self.message_display.document().setDefaultStyleSheet(self._get_message_style())
        
        # 根据主题更新颜色
        if hasattr(config, 'theme'):
            if config.theme == 'dark':
                # 暗黑主题样式调整
                bg_color = QColor(30, 30, 30)
                text_color = QColor(240, 240, 240)
                self.message_display.setStyleSheet(f"background-color: {bg_color.name()}; color: {text_color.name()};")
                self.text_input.setStyleSheet(f"background-color: {bg_color.name()}; color: {text_color.name()};")
            else:
                # 恢复默认样式
                self.message_display.setStyleSheet("")
                self.text_input.setStyleSheet("")
    
    def closeEvent(self, event) -> None:
        """
        关闭窗口事件
        """
        # 可以在这里添加清理逻辑
        event.accept()