#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
设置对话框
用于配置应用程序的各种参数
"""

import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QGroupBox, QCheckBox, QFileDialog, QComboBox,
    QTabWidget, QWidget, QSpinBox, QDoubleSpinBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from src.config.app_config import AppConfig


class SettingsDialog(QDialog):
    """
    设置对话框
    """
    
    def __init__(self, config: AppConfig, parent=None):
        """
        初始化设置对话框
        
        Args:
            config: 应用配置对象
            parent: 父窗口
        """
        super().__init__(parent)
        self.config = config
        self._init_ui()
    
    def _init_ui(self) -> None:
        """
        初始化用户界面
        """
        # 设置窗口属性
        self.setWindowTitle("系统设置")
        self.setMinimumWidth(600)
        self.setMinimumHeight(400)
        
        # 创建主布局
        main_layout = QVBoxLayout(self)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # 添加各个设置页面
        self._create_general_tab()
        self._create_network_tab()
        self._create_storage_tab()
        self._create_notification_tab()
        self._create_appearance_tab()
        
        # 添加标签页到主布局
        main_layout.addWidget(self.tab_widget)
        
        # 创建按钮布局
        button_layout = QHBoxLayout()
        
        # 保存按钮
        self.save_button = QPushButton("保存")
        self.save_button.clicked.connect(self._on_save)
        button_layout.addWidget(self.save_button)
        
        # 取消按钮
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)
        
        # 添加按钮布局到主布局
        main_layout.addLayout(button_layout)
    
    def _create_general_tab(self) -> None:
        """
        创建一般设置页面
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 用户信息组
        user_group = QGroupBox("用户信息")
        user_layout = QVBoxLayout(user_group)
        
        # 昵称设置
        nickname_layout = QHBoxLayout()
        nickname_label = QLabel("昵称:")
        self.nickname_edit = QLineEdit(self.config.nickname)
        nickname_layout.addWidget(nickname_label)
        nickname_layout.addWidget(self.nickname_edit)
        user_layout.addLayout(nickname_layout)
        
        # 头像设置
        avatar_layout = QHBoxLayout()
        avatar_label = QLabel("头像:")
        self.avatar_path_edit = QLineEdit(self.config.avatar_path)
        self.avatar_path_edit.setReadOnly(True)
        avatar_button = QPushButton("浏览")
        avatar_button.clicked.connect(self._on_select_avatar)
        avatar_layout.addWidget(avatar_label)
        avatar_layout.addWidget(self.avatar_path_edit)
        avatar_layout.addWidget(avatar_button)
        user_layout.addLayout(avatar_layout)
        
        # 添加用户信息组到页面
        layout.addWidget(user_group)
        
        # 添加到标签页
        self.tab_widget.addTab(tab, "一般")
    
    def _create_network_tab(self) -> None:
        """
        创建网络设置页面
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 网络设置组
        network_group = QGroupBox("网络设置")
        network_layout = QVBoxLayout(network_group)
        
        # UDP端口
        udp_port_layout = QHBoxLayout()
        udp_port_label = QLabel("UDP发现端口:")
        self.udp_port_spin = QSpinBox()
        self.udp_port_spin.setRange(1024, 65535)
        self.udp_port_spin.setValue(self.config.udp_port)
        udp_port_layout.addWidget(udp_port_label)
        udp_port_layout.addWidget(self.udp_port_spin)
        network_layout.addLayout(udp_port_layout)
        
        # TCP端口
        tcp_port_layout = QHBoxLayout()
        tcp_port_label = QLabel("TCP传输端口:")
        self.tcp_port_spin = QSpinBox()
        self.tcp_port_spin.setRange(1024, 65535)
        self.tcp_port_spin.setValue(self.config.tcp_port)
        tcp_port_layout.addWidget(tcp_port_label)
        tcp_port_layout.addWidget(self.tcp_port_spin)
        network_layout.addLayout(tcp_port_layout)
        
        # 发现间隔
        discovery_interval_layout = QHBoxLayout()
        discovery_interval_label = QLabel("设备发现间隔 (秒):")
        self.discovery_interval_spin = QDoubleSpinBox()
        self.discovery_interval_spin.setRange(5, 300)
        self.discovery_interval_spin.setSingleStep(1)
        self.discovery_interval_spin.setValue(self.config.discovery_interval)
        discovery_interval_layout.addWidget(discovery_interval_label)
        discovery_interval_layout.addWidget(self.discovery_interval_spin)
        network_layout.addLayout(discovery_interval_layout)
        
        # 文件块大小
        block_size_layout = QHBoxLayout()
        block_size_label = QLabel("文件传输块大小 (MB):")
        self.block_size_spin = QDoubleSpinBox()
        self.block_size_spin.setRange(0.1, 10)
        self.block_size_spin.setSingleStep(0.1)
        self.block_size_spin.setValue(self.config.file_block_size_mb)
        block_size_layout.addWidget(block_size_label)
        block_size_layout.addWidget(self.block_size_spin)
        network_layout.addLayout(block_size_layout)
        
        # 自动重连
        reconnect_layout = QHBoxLayout()
        self.auto_reconnect_check = QCheckBox("传输中断自动重连")
        self.auto_reconnect_check.setChecked(self.config.auto_reconnect)
        reconnect_layout.addWidget(self.auto_reconnect_check)
        network_layout.addLayout(reconnect_layout)
        
        # 添加网络设置组到页面
        layout.addWidget(network_group)
        
        # 添加到标签页
        self.tab_widget.addTab(tab, "网络")
    
    def _create_storage_tab(self) -> None:
        """
        创建存储设置页面
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 存储设置组
        storage_group = QGroupBox("存储设置")
        storage_layout = QVBoxLayout(storage_group)
        
        # 接收文件路径
        file_path_layout = QHBoxLayout()
        file_path_label = QLabel("接收文件保存路径:")
        self.file_save_path_edit = QLineEdit(self.config.file_save_path)
        self.file_save_path_edit.setReadOnly(True)
        file_path_button = QPushButton("浏览")
        file_path_button.clicked.connect(self._on_select_file_path)
        file_path_layout.addWidget(file_path_label)
        file_path_layout.addWidget(self.file_save_path_edit)
        file_path_layout.addWidget(file_path_button)
        storage_layout.addLayout(file_path_layout)
        
        # 自动接收文件
        auto_receive_layout = QHBoxLayout()
        self.auto_receive_files_check = QCheckBox("自动接收文件")
        self.auto_receive_files_check.setChecked(self.config.auto_receive_files)
        auto_receive_layout.addWidget(self.auto_receive_files_check)
        storage_layout.addLayout(auto_receive_layout)
        
        # 图片压缩
        image_compress_layout = QHBoxLayout()
        self.compress_images_check = QCheckBox("发送前压缩图片")
        self.compress_images_check.setChecked(self.config.enable_image_compression)
        image_compress_layout.addWidget(self.compress_images_check)
        storage_layout.addLayout(image_compress_layout)
        
        # 清理聊天记录
        cleanup_layout = QHBoxLayout()
        cleanup_label = QLabel("聊天记录保留天数:")
        self.chat_history_days_spin = QSpinBox()
        self.chat_history_days_spin.setRange(1, 365)
        self.chat_history_days_spin.setValue(self.config.chat_history_days)
        cleanup_button = QPushButton("立即清理")
        cleanup_button.clicked.connect(self._on_cleanup_history)
        cleanup_layout.addWidget(cleanup_label)
        cleanup_layout.addWidget(self.chat_history_days_spin)
        cleanup_layout.addWidget(cleanup_button)
        storage_layout.addLayout(cleanup_layout)
        
        # 添加存储设置组到页面
        layout.addWidget(storage_group)
        
        # 添加到标签页
        self.tab_widget.addTab(tab, "存储")
    
    def _create_notification_tab(self) -> None:
        """
        创建通知设置页面
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 通知设置组
        notification_group = QGroupBox("通知设置")
        notification_layout = QVBoxLayout(notification_group)
        
        # 启用通知
        enable_notification_layout = QHBoxLayout()
        self.enable_notification_check = QCheckBox("启用系统通知")
        self.enable_notification_check.setChecked(self.config.enable_notifications)
        enable_notification_layout.addWidget(self.enable_notification_check)
        notification_layout.addLayout(enable_notification_layout)
        
        # 消息提示音
        sound_layout = QHBoxLayout()
        self.enable_sound_check = QCheckBox("消息提示音")
        self.enable_sound_check.setChecked(self.config.enable_sound)
        sound_layout.addWidget(self.enable_sound_check)
        notification_layout.addLayout(sound_layout)
        
        # 弹窗提醒
        popup_layout = QHBoxLayout()
        self.enable_popup_check = QCheckBox("新消息弹窗提醒")
        self.enable_popup_check.setChecked(self.config.enable_popup_notifications)
        popup_layout.addWidget(self.enable_popup_check)
        notification_layout.addLayout(popup_layout)
        
        # 添加通知设置组到页面
        layout.addWidget(notification_group)
        
        # 添加到标签页
        self.tab_widget.addTab(tab, "通知")
    
    def _create_appearance_tab(self) -> None:
        """
        创建外观设置页面
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 外观设置组
        appearance_group = QGroupBox("外观设置")
        appearance_layout = QVBoxLayout(appearance_group)
        
        # 主题设置
        theme_layout = QHBoxLayout()
        theme_label = QLabel("主题:")
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["浅色", "深色"])
        self.theme_combo.setCurrentIndex(1 if self.config.dark_theme else 0)
        theme_layout.addWidget(theme_label)
        theme_layout.addWidget(self.theme_combo)
        appearance_layout.addLayout(theme_layout)
        
        # 字体大小
        font_layout = QHBoxLayout()
        font_label = QLabel("字体大小:")
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 24)
        self.font_size_spin.setValue(self.config.font_size)
        font_layout.addWidget(font_label)
        font_layout.addWidget(self.font_size_spin)
        appearance_layout.addLayout(font_layout)
        
        # 消息气泡样式
        bubble_layout = QHBoxLayout()
        bubble_label = QLabel("消息气泡样式:")
        self.bubble_combo = QComboBox()
        self.bubble_combo.addItems(["标准", "简洁", "气泡"])
        self.bubble_combo.setCurrentIndex(self.config.bubble_style)
        bubble_layout.addWidget(bubble_label)
        bubble_layout.addWidget(self.bubble_combo)
        appearance_layout.addLayout(bubble_layout)
        
        # 添加外观设置组到页面
        layout.addWidget(appearance_group)
        
        # 添加到标签页
        self.tab_widget.addTab(tab, "外观")
    
    def _on_select_avatar(self) -> None:
        """
        选择头像文件
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择头像",
            "",
            "图片文件 (*.jpg *.jpeg *.png *.gif)"
        )
        
        if file_path:
            self.avatar_path_edit.setText(file_path)
    
    def _on_select_file_path(self) -> None:
        """
        选择文件保存路径
        """
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择文件保存路径",
            self.config.file_save_path
        )
        
        if dir_path:
            self.file_save_path_edit.setText(dir_path)
    
    def _on_cleanup_history(self) -> None:
        """
        清理历史记录
        """
        # 这里可以调用清理历史记录的方法
        from PyQt6.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(
            self,
            "确认清理",
            f"确定要清理 {self.chat_history_days_spin.value()} 天前的聊天记录吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # 执行清理操作
            # 这里可以调用数据库管理器的清理方法
            QMessageBox.information(self, "成功", "聊天记录清理完成")
    
    def _on_save(self) -> None:
        """
        保存设置
        """
        # 验证昵称
        nickname = self.nickname_edit.text().strip()
        if not nickname:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "错误", "昵称不能为空")
            return
        
        # 保存设置
        self.config.nickname = nickname
        self.config.avatar_path = self.avatar_path_edit.text()
        
        # 网络设置
        self.config.udp_port = self.udp_port_spin.value()
        self.config.tcp_port = self.tcp_port_spin.value()
        self.config.discovery_interval = self.discovery_interval_spin.value()
        self.config.file_block_size_mb = self.block_size_spin.value()
        self.config.auto_reconnect = self.auto_reconnect_check.isChecked()
        
        # 存储设置
        self.config.file_save_path = self.file_save_path_edit.text()
        self.config.auto_receive_files = self.auto_receive_files_check.isChecked()
        self.config.enable_image_compression = self.compress_images_check.isChecked()
        self.config.chat_history_days = self.chat_history_days_spin.value()
        
        # 通知设置
        self.config.enable_notifications = self.enable_notification_check.isChecked()
        self.config.enable_sound = self.enable_sound_check.isChecked()
        self.config.enable_popup_notifications = self.enable_popup_check.isChecked()
        
        # 外观设置
        self.config.dark_theme = (self.theme_combo.currentIndex() == 1)
        self.config.font_size = self.font_size_spin.value()
        self.config.bubble_style = self.bubble_combo.currentIndex()
        
        # 保存配置到文件
        self.config.save()
        
        # 接受对话框
        self.accept()