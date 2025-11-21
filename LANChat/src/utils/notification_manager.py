#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通知管理器
负责处理系统通知、声音提醒等功能
"""

import os
import platform
from typing import Optional

from PyQt6.QtWidgets import QSystemTrayIcon, QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QPixmap

from src.config.app_config import AppConfig


class NotificationManager:
    """
    通知管理器类
    处理系统通知和声音提醒
    """
    
    def __init__(self, app: QApplication, config: AppConfig):
        """
        初始化通知管理器
        
        Args:
            app: QApplication实例
            config: 应用配置
        """
        self.app = app
        self.config = config
        
        # 系统托盘图标（用于显示通知）
        self.tray_icon = None
        
        # 初始化系统托盘
        self._init_system_tray()
    
    def _init_system_tray(self) -> None:
        """
        初始化系统托盘
        """
        # 检查是否支持系统托盘
        if not QSystemTrayIcon.isSystemTrayAvailable():
            print("警告: 系统不支持托盘图标")
            return
        
        # 创建系统托盘图标
        self.tray_icon = QSystemTrayIcon()
        self.tray_icon.setIcon(self._get_app_icon())
        self.tray_icon.setToolTip("LANChat")
        
        # 显示托盘图标
        self.tray_icon.show()
    
    def _get_app_icon(self) -> QIcon:
        """
        获取应用图标
        
        Returns:
            QIcon: 应用图标
        """
        # 尝试加载图标文件
        icon_path = self._find_app_icon()
        if icon_path and os.path.exists(icon_path):
            return QIcon(icon_path)
        
        # 如果没有图标文件，创建一个简单的图标
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.blue)
        return QIcon(pixmap)
    
    def _find_app_icon(self) -> Optional[str]:
        """
        查找应用图标文件
        
        Returns:
            Optional[str]: 图标文件路径
        """
        # 图标可能的位置
        icon_names = ["app_icon.png", "logo.png", "icon.ico"]
        
        # 检查当前目录
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        # 检查resources目录
        resources_dir = os.path.join(current_dir, "resources")
        
        for icon_name in icon_names:
            # 检查resources目录
            path = os.path.join(resources_dir, icon_name)
            if os.path.exists(path):
                return path
            
            # 检查当前目录
            path = os.path.join(current_dir, icon_name)
            if os.path.exists(path):
                return path
        
        return None
    
    def show_notification(self, title: str, message: str, timeout: int = 5000) -> None:
        """
        显示系统通知
        
        Args:
            title: 通知标题
            message: 通知内容
            timeout: 通知显示时间（毫秒）
        """
        # 检查是否启用通知
        if not self.config.enable_notifications:
            return
        
        # 使用系统托盘显示通知
        if self.tray_icon:
            self.tray_icon.showMessage(
                title,
                message,
                QSystemTrayIcon.MessageIcon.Information,
                timeout
            )
        else:
            print(f"通知: {title} - {message}")
        
        # 播放声音提醒
        if self.config.enable_sound:
            self._play_notification_sound()
    
    def show_message_notification(self, sender_name: str, message: str) -> None:
        """
        显示新消息通知
        
        Args:
            sender_name: 发送者名称
            message: 消息内容
        """
        # 限制消息长度
        if len(message) > 50:
            message = message[:47] + "..."
        
        self.show_notification(
            title=f"来自 {sender_name} 的新消息",
            message=message
        )
    
    def show_file_transfer_notification(self, peer_name: str, filename: str, is_finished: bool = False) -> None:
        """
        显示文件传输通知
        
        Args:
            peer_name: 对方名称
            filename: 文件名
            is_finished: 是否传输完成
        """
        if is_finished:
            self.show_notification(
                title="文件传输完成",
                message=f"已从 {peer_name} 接收文件: {filename}"
            )
        else:
            self.show_notification(
                title="文件传输请求",
                message=f"{peer_name} 向您发送文件: {filename}"
            )
    
    def _play_notification_sound(self) -> None:
        """
        播放通知声音
        """
        try:
            # 尝试播放通知声音
            if platform.system() == "Windows":
                # Windows系统使用winsound
                import winsound
                winsound.MessageBeep()
            elif platform.system() == "Darwin":
                # macOS系统使用afplay
                import subprocess
                subprocess.run(["afplay", "-v", "0.5", "/System/Library/Sounds/Ping.aiff"], 
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            else:
                # Linux系统使用aplay或paplay
                import subprocess
                try:
                    subprocess.run(["aplay", "/usr/share/sounds/gnome/default/alerts/glass.ogg"], 
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                except FileNotFoundError:
                    try:
                        subprocess.run(["paplay", "/usr/share/sounds/freedesktop/stereo/message-new-instant.oga"], 
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    except FileNotFoundError:
                        pass  # 如果都找不到声音文件，静默失败
        except Exception as e:
            print(f"播放通知声音失败: {e}")
    
    def show_popup_notification(self, title: str, message: str, timeout: int = 3000) -> None:
        """
        显示弹窗通知（非系统托盘）
        
        Args:
            title: 通知标题
            message: 通知内容
            timeout: 弹窗显示时间（毫秒）
        """
        # 检查是否启用弹窗通知
        if not self.config.enable_popup_notifications:
            return
        
        # 创建一个简单的弹窗
        from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
        from PyQt6.QtCore import QPoint
        
        # 创建弹窗窗口
        popup = QWidget(None, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint)
        popup.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc; border-radius: 5px; padding: 10px;")
        
        # 创建布局
        layout = QVBoxLayout(popup)
        
        # 标题
        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: bold; color: #333;")
        layout.addWidget(title_label)
        
        # 内容
        content_label = QLabel(message)
        content_label.setWordWrap(True)
        layout.addWidget(content_label)
        
        # 调整大小
        popup.adjustSize()
        
        # 显示在屏幕右下角
        screen_geo = self.app.primaryScreen().availableGeometry()
        popup_geo = popup.geometry()
        x = screen_geo.right() - popup_geo.width() - 20
        y = screen_geo.bottom() - popup_geo.height() - 20
        popup.move(x, y)
        
        # 显示弹窗
        popup.show()
        
        # 设置定时器自动关闭
        QTimer.singleShot(timeout, popup.close)
    
    def update_config(self, config: AppConfig) -> None:
        """
        更新配置
        
        Args:
            config: 新的配置对象
        """
        self.config = config
    
    def set_tray_menu(self, menu) -> None:
        """
        设置托盘菜单
        
        Args:
            menu: QMenu对象
        """
        if self.tray_icon:
            self.tray_icon.setContextMenu(menu)
    
    def set_tray_visible(self, visible: bool) -> None:
        """
        设置托盘图标可见性
        
        Args:
            visible: 是否可见
        """
        if self.tray_icon:
            if visible:
                self.tray_icon.show()
            else:
                self.tray_icon.hide()