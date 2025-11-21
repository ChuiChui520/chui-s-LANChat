#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口
应用程序的主界面
"""

import sys
import os
from PyQt6.QtWidgets import (
    QMainWindow, QSplitter, QVBoxLayout, QWidget, QMenu, 
    QAction, QToolBar, QStatusBar, QMessageBox, QFileDialog,
    QTabWidget, QApplication
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QIcon, QFont

from src.ui.contact_list import ContactListWidget
from src.ui.chat_window import ChatWindowWidget
from src.ui.settings_dialog import SettingsDialog
from src.ui.add_contact_dialog import AddContactDialog
from src.config.app_config import AppConfig
from src.utils.notification_manager import NotificationManager


class MainWindow(QMainWindow):
    """应用程序主窗口"""
    
    # 信号定义
    contact_selected = pyqtSignal(str)  # 联系人IP
    
    def __init__(self, config: AppConfig):
        """
        初始化主窗口
        
        Args:
            config: 应用配置对象
        """
        super().__init__()
        self.config = config
        self.chat_windows: dict[str, ChatWindowWidget] = {}  # IP -> 聊天窗口
        
        # 初始化通知管理器
        self.notification_manager = NotificationManager(QApplication.instance(), config)
        
        self._init_ui()
    
    def _init_ui(self) -> None:
        """
        初始化用户界面
        """
        # 设置窗口基本属性
        self.setWindowTitle(f"LAN Chat - {self.config.nickname}")
        self.setMinimumSize(1024, 768)
        
        # 创建中心窗口部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建分割器
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 创建联系人列表
        self.contact_list_widget = ContactListWidget(self.config)
        self.contact_list_widget.contact_selected.connect(self._on_contact_selected)
        self.contact_list_widget.contact_double_clicked.connect(self._on_contact_double_clicked)
        self.splitter.addWidget(self.contact_list_widget)
        
        # 创建聊天窗口标签页
        self.chat_tabs = QTabWidget()
        self.chat_tabs.setTabsClosable(True)
        self.chat_tabs.tabCloseRequested.connect(self._on_close_chat_tab)
        self.chat_tabs.currentChanged.connect(self._on_chat_tab_changed)
        self.splitter.addWidget(self.chat_tabs)
        
        # 设置分割器初始大小
        self.splitter.setSizes([300, 700])
        self.splitter.setCollapsible(0, False)  # 不允许折叠联系人列表
        
        # 添加分割器到主布局
        main_layout.addWidget(self.splitter)
        
        # 创建菜单栏
        self._create_menu_bar()
        
        # 创建工具栏
        self._create_tool_bar()
        
        # 创建状态栏
        self._create_status_bar()
        
        # 初始状态
        self._update_status()
    
    def _create_menu_bar(self) -> None:
        """
        创建菜单栏
        """
        # 文件菜单
        file_menu = self.menuBar().addMenu("文件")
        
        # 新建聊天
        new_chat_action = QAction("新建聊天", self)
        new_chat_action.setShortcut("Ctrl+N")
        new_chat_action.triggered.connect(self._on_new_chat)
        file_menu.addAction(new_chat_action)
        
        # 发送文件
        send_file_action = QAction("发送文件", self)
        send_file_action.setShortcut("Ctrl+F")
        send_file_action.triggered.connect(self._on_send_file)
        file_menu.addAction(send_file_action)
        
        file_menu.addSeparator()
        
        # 导出聊天记录
        export_chat_action = QAction("导出聊天记录", self)
        export_chat_action.triggered.connect(self._on_export_chat)
        file_menu.addAction(export_chat_action)
        
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 联系人菜单
        contact_menu = self.menuBar().addMenu("联系人")
        
        # 添加联系人
        add_contact_action = QAction("添加联系人", self)
        add_contact_action.setShortcut("Ctrl+A")
        add_contact_action.triggered.connect(self._on_add_contact)
        contact_menu.addAction(add_contact_action)
        
        # 刷新联系人
        refresh_contacts_action = QAction("刷新联系人", self)
        refresh_contacts_action.setShortcut("F5")
        refresh_contacts_action.triggered.connect(self._on_refresh_contacts)
        contact_menu.addAction(refresh_contacts_action)
        
        # 设置菜单
        settings_menu = self.menuBar().addMenu("设置")
        
        # 系统设置
        system_settings_action = QAction("系统设置", self)
        system_settings_action.triggered.connect(self._on_system_settings)
        settings_menu.addAction(system_settings_action)
        
        # 帮助菜单
        help_menu = self.menuBar().addMenu("帮助")
        
        # 关于
        about_action = QAction("关于", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)
        
        # 帮助文档
        help_docs_action = QAction("帮助文档", self)
        help_docs_action.triggered.connect(self._on_help_docs)
        help_menu.addAction(help_docs_action)
    
    def _create_tool_bar(self) -> None:
        """
        创建工具栏
        """
        toolbar = QToolBar("工具栏", self)
        toolbar.setIconSize(QSize(24, 24))
        
        # 新建聊天按钮
        new_chat_action = QAction("新建聊天", self)
        new_chat_action.triggered.connect(self._on_new_chat)
        toolbar.addAction(new_chat_action)
        
        # 添加联系人按钮
        add_contact_action = QAction("添加联系人", self)
        add_contact_action.triggered.connect(self._on_add_contact)
        toolbar.addAction(add_contact_action)
        
        toolbar.addSeparator()
        
        # 刷新联系人按钮
        refresh_action = QAction("刷新", self)
        refresh_action.triggered.connect(self._on_refresh_contacts)
        toolbar.addAction(refresh_action)
        
        toolbar.addSeparator()
        
        # 系统设置按钮
        settings_action = QAction("设置", self)
        settings_action.triggered.connect(self._on_system_settings)
        toolbar.addAction(settings_action)
        
        self.addToolBar(toolbar)
    
    def _create_status_bar(self) -> None:
        """
        创建状态栏
        """
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        
        # 添加状态栏信息
        self.status_label = status_bar.addWidget(self.statusBar().showMessage(f"本地IP: {self.config.local_ip}"))
    
    def _on_contact_selected(self, contact_ip: str) -> None:
        """
        联系人被选中
        
        Args:
            contact_ip: 联系人IP地址
        """
        # 发射信号
        self.contact_selected.emit(contact_ip)
    
    def _on_contact_double_clicked(self, contact_ip: str) -> None:
        """
        联系人被双击，打开聊天窗口
        
        Args:
            contact_ip: 联系人IP地址
        """
        self.open_chat_with_contact(contact_ip)
    
    def _on_new_chat(self) -> None:
        """
        新建聊天
        """
        # 显示添加联系人对话框
        self._on_add_contact()
    
    def _on_add_contact(self) -> None:
        """
        添加联系人
        """
        dialog = AddContactDialog(self)
        if dialog.exec():
            # 获取联系人信息
            contact_ip = dialog.get_ip_address()
            contact_nickname = dialog.get_nickname()
            contact_group = dialog.get_group()
            
            # 发射添加联系人信号
            self.contact_list_widget.add_new_contact(
                ip_address=contact_ip,
                nickname=contact_nickname,
                group_name=contact_group
            )
    
    def _on_refresh_contacts(self) -> None:
        """
        刷新联系人列表
        """
        self.contact_list_widget.refresh_contacts()
    
    def _on_system_settings(self) -> None:
        """
        打开系统设置对话框
        """
        dialog = SettingsDialog(self.config, self)
        if dialog.exec():
            # 设置已更改，更新UI
            self.setWindowTitle(f"LAN Chat - {self.config.nickname}")
            self._update_status()
            
            # 应用新的设置
            self._apply_settings()
    
    def _on_about(self) -> None:
        """
        显示关于对话框
        """
        QMessageBox.about(
            self,
            "关于 LAN Chat",
            "局域网即时通讯工具 v1.0\n\n"  
            "支持局域网内设备自动发现、即时聊天、文件传输等功能。\n\n"  
            "© 2023 LAN Chat Team"
        )
        
    def _apply_settings(self) -> None:
        """
        应用新的设置
        """
        # 应用主题和字体设置
        app = QApplication.instance()
        if hasattr(self.config, 'apply_theme'):
            self.config.apply_theme(app)
        if hasattr(self.config, 'apply_font_size'):
            self.config.apply_font_size(app)
        
        # 更新通知管理器的配置
        self.notification_manager.update_config(self.config)
        
        # 通知各个组件设置已更改
        for chat_window in self.chat_windows.values():
            if hasattr(chat_window, 'on_settings_changed'):
                chat_window.on_settings_changed()
            elif hasattr(chat_window, 'update_style'):
                chat_window.update_style(self.config)
                
    def _on_help_docs(self) -> None:
        """
        显示帮助文档
        """
        QMessageBox.information(
            self,
            "帮助文档",
            "LAN Chat使用说明:\n\n" \
            "1. 局域网设备会自动被发现并显示在联系人列表中\n" \
            "2. 点击联系人开始聊天\n" \
            "3. 使用工具栏发送表情、图片或文件\n" \
            "4. 在设置中可以自定义各种选项\n\n" \
            "更多帮助请查看项目文档。"
        )
    
    def _on_send_file(self) -> None:
        """
        发送文件
        """
        # 获取当前选中的联系人
        current_tab_index = self.chat_tabs.currentIndex()
        if current_tab_index < 0:
            # 如果没有选中的聊天窗口，显示选择文件对话框，然后显示选择联系人对话框
            QMessageBox.information(self, "提示", "请先选择一个联系人或打开一个聊天窗口")
            return
        
        # 获取当前聊天窗口对应的联系人IP
        tab_text = self.chat_tabs.tabText(current_tab_index)
        # 假设tab text格式为 "nickname (ip)"
        # 提取IP地址
        try:
            ip_start = tab_text.rfind('(') + 1
            ip_end = tab_text.rfind(')')
            contact_ip = tab_text[ip_start:ip_end]
        except:
            QMessageBox.warning(self, "错误", "无法获取联系人信息")
            return
        
        # 打开文件选择对话框
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择要发送的文件",
            "",
            "所有文件 (*);;图片文件 (*.jpg *.jpeg *.png *.gif);;文档文件 (*.txt *.doc *.docx *.pdf)"
        )
        
        if file_paths:
            # 发射发送文件信号
            for chat_window in self.chat_windows.values():
                if chat_window.contact_ip == contact_ip:
                    chat_window.send_files(file_paths)
                    break
    
    def _on_export_chat(self) -> None:
        """
        导出聊天记录
        """
        # 获取当前选中的联系人
        current_tab_index = self.chat_tabs.currentIndex()
        if current_tab_index < 0:
            QMessageBox.information(self, "提示", "请先选择一个聊天窗口")
            return
        
        # 获取当前聊天窗口对应的联系人IP
        tab_text = self.chat_tabs.tabText(current_tab_index)
        try:
            ip_start = tab_text.rfind('(') + 1
            ip_end = tab_text.rfind(')')
            contact_ip = tab_text[ip_start:ip_end]
        except:
            QMessageBox.warning(self, "错误", "无法获取联系人信息")
            return
        
        # 打开文件保存对话框
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出聊天记录",
            f"聊天记录_{contact_ip}.txt",
            "文本文件 (*.txt)"
        )
        
        if file_path:
            # 发射导出聊天记录信号
            for chat_window in self.chat_windows.values():
                if chat_window.contact_ip == contact_ip:
                    if chat_window.export_chat_history(file_path):
                        QMessageBox.information(self, "成功", f"聊天记录已导出到: {file_path}")
                    else:
                        QMessageBox.warning(self, "失败", "导出聊天记录失败")
                    break
    
    def _on_close_chat_tab(self, index: int) -> None:
        """
        关闭聊天标签页
        
        Args:
            index: 标签页索引
        """
        # 获取标签页对应的聊天窗口
        tab_text = self.chat_tabs.tabText(index)
        try:
            ip_start = tab_text.rfind('(') + 1
            ip_end = tab_text.rfind(')')
            contact_ip = tab_text[ip_start:ip_end]
        except:
            # 如果无法解析IP，直接删除
            widget = self.chat_tabs.widget(index)
            if widget:
                widget.deleteLater()
            self.chat_tabs.removeTab(index)
            return
        
        # 关闭并移除聊天窗口
        if contact_ip in self.chat_windows:
            chat_window = self.chat_windows[contact_ip]
            chat_window.close()
            del self.chat_windows[contact_ip]
        
        # 移除标签页
        self.chat_tabs.removeTab(index)
    
    def _on_chat_tab_changed(self, index: int) -> None:
        """
        聊天标签页切换
        
        Args:
            index: 新的标签页索引
        """
        if index < 0:
            return
        
        # 获取标签页对应的聊天窗口
        tab_text = self.chat_tabs.tabText(index)
        try:
            ip_start = tab_text.rfind('(') + 1
            ip_end = tab_text.rfind(')')
            contact_ip = tab_text[ip_start:ip_end]
        except:
            return
        
        # 标记聊天为已读
        if contact_ip in self.chat_windows:
            chat_window = self.chat_windows[contact_ip]
            chat_window.mark_messages_as_read()
    
    def _update_status(self) -> None:
        """
        更新状态栏信息
        """
        self.statusBar().showMessage(f"本地IP: {self.config.local_ip} | 昵称: {self.config.nickname}")
    
    def open_chat_with_contact(self, contact_ip: str) -> None:
        """
        打开与指定联系人的聊天窗口
        
        Args:
            contact_ip: 联系人IP地址
        """
        # 检查聊天窗口是否已存在
        if contact_ip in self.chat_windows:
            # 如果已存在，切换到该窗口
            for i in range(self.chat_tabs.count()):
                tab_text = self.chat_tabs.tabText(i)
                if f"({contact_ip})" in tab_text:
                    self.chat_tabs.setCurrentIndex(i)
                    break
        else:
            # 获取联系人昵称
            contact_info = self.contact_list_widget.get_contact_info(contact_ip)
            nickname = contact_info.get('nickname', contact_ip)
            
            # 创建新的聊天窗口
            chat_window = ChatWindowWidget(contact_ip, nickname, self.config, self)
            
            # 添加到标签页
            tab_index = self.chat_tabs.addTab(chat_window, f"{nickname} ({contact_ip})")
            self.chat_tabs.setCurrentIndex(tab_index)
            
            # 保存到字典
            self.chat_windows[contact_ip] = chat_window
            
            # 连接信号
            chat_window.window_title_changed.connect(
                lambda ip=contact_ip, title="": self._on_chat_window_title_changed(ip, title)
            )
    
    def _on_chat_window_title_changed(self, contact_ip: str, title: str) -> None:
        """
        聊天窗口标题变更
        
        Args:
            contact_ip: 联系人IP
            title: 新标题
        """
        # 更新标签页标题
        for i in range(self.chat_tabs.count()):
            tab_text = self.chat_tabs.tabText(i)
            if f"({contact_ip})" in tab_text:
                self.chat_tabs.setTabText(i, title)
                break
    
    def update_contact_status(self, contact_ip: str, is_online: bool) -> None:
        """
        更新联系人在线状态
        
        Args:
            contact_ip: 联系人IP
            is_online: 是否在线
        """
        self.contact_list_widget.update_contact_status(contact_ip, is_online)
    
    def receive_message(self, message) -> None:
        """
        接收新消息
        
        Args:
            message: 消息对象
        """
        sender_ip = message.sender_ip
        
        # 获取联系人昵称
        contact_info = self.contact_list_widget.get_contact_info(sender_ip)
        nickname = contact_info.get('nickname', sender_ip)
        
        # 检查聊天窗口是否已打开
        if sender_ip in self.chat_windows:
            # 如果已打开，直接显示消息
            chat_window = self.chat_windows[sender_ip]
            chat_window.add_message(message)
            
            # 如果不是当前活动窗口，闪烁标签页并显示通知
            current_index = self.chat_tabs.currentIndex()
            sender_index = -1
            for i in range(self.chat_tabs.count()):
                if f"({sender_ip})" in self.chat_tabs.tabText(i):
                    sender_index = i
                    break
            
            if current_index != sender_index:
                # 显示通知
                if hasattr(message, 'content'):
                    self.notification_manager.show_message_notification(nickname, message.content)
                # 可以在这里添加标签页闪烁
        else:
            # 如果没打开，先更新联系人列表的未读消息数
            self.contact_list_widget.increment_unread_count(sender_ip)
            
            # 弹出通知
            if self.config.enable_notifications and hasattr(message, 'content'):
                self.notification_manager.show_message_notification(nickname, message.content)
    
    def closeEvent(self, event) -> None:
        """
        关闭窗口事件处理
        """
        # 关闭所有聊天窗口
        for chat_window in list(self.chat_windows.values()):
            chat_window.close()
        
        self.chat_windows.clear()
        
        # 确认关闭
        reply = QMessageBox.question(
            self,
            '确认退出',
            '确定要退出应用程序吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            event.accept()
        else:
            event.ignore()