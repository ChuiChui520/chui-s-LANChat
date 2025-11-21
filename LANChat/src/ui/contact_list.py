#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
联系人列表组件
显示所有联系人，支持分组、在线状态显示等
"""

import time
from typing import Dict, List, Optional, Tuple
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem, 
    QMenu, QAction, QInputDialog, QLineEdit, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QFont, QColor

from src.config.app_config import AppConfig
from src.network.device import DeviceInfo


class ContactListWidget(QWidget):
    """
    联系人列表组件
    """
    
    # 信号定义
    contact_selected = pyqtSignal(str)  # 联系人IP
    contact_double_clicked = pyqtSignal(str)  # 联系人IP
    
    def __init__(self, config: AppConfig):
        """
        初始化联系人列表
        
        Args:
            config: 应用配置对象
        """
        super().__init__()
        self.config = config
        self._online_devices: Dict[str, DeviceInfo] = {}
        self._contact_groups: Dict[str, Dict[str, Dict]] = {}
        self._unread_counts: Dict[str, int] = {}
        self._init_ui()
    
    def _init_ui(self) -> None:
        """
        初始化用户界面
        """
        # 创建主布局
        layout = QVBoxLayout(self)
        
        # 创建联系人树状视图
        self.contact_tree = QTreeWidget()
        self.contact_tree.setHeaderHidden(True)
        self.contact_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.contact_tree.customContextMenuRequested.connect(self._show_context_menu)
        self.contact_tree.itemClicked.connect(self._on_item_clicked)
        self.contact_tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        
        # 添加联系人树到布局
        layout.addWidget(self.contact_tree)
        
        # 初始化分组
        self._init_groups()
        
        # 初始化定时器，用于定期清理离线设备
        self.cleanup_timer = QTimer(self)
        self.cleanup_timer.timeout.connect(self._cleanup_offline_devices)
        self.cleanup_timer.start(60000)  # 每分钟清理一次
    
    def _init_groups(self) -> None:
        """
        初始化联系人分组
        """
        # 默认分组
        default_groups = ["在线", "同事", "朋友", "其他"]
        
        for group_name in default_groups:
            self._add_group(group_name)
    
    def _add_group(self, group_name: str) -> QTreeWidgetItem:
        """
        添加分组
        
        Args:
            group_name: 分组名称
            
        Returns:
            分组项
        """
        # 检查分组是否已存在
        if group_name in self._contact_groups:
            return self._contact_groups[group_name]['item']
        
        # 创建分组项
        group_item = QTreeWidgetItem(self.contact_tree)
        group_item.setText(0, f"{group_name} (0)")
        group_item.setData(0, Qt.ItemDataRole.UserRole, ('group', group_name))
        group_item.setExpanded(True)
        
        # 保存分组信息
        self._contact_groups[group_name] = {
            'item': group_item,
            'contacts': {}
        }
        
        return group_item
    
    def _show_context_menu(self, position) -> None:
        """
        显示右键菜单
        
        Args:
            position: 右键点击位置
        """
        # 获取当前选中项
        item = self.contact_tree.itemAt(position)
        if not item:
            return
        
        # 获取数据
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        
        # 创建菜单
        menu = QMenu()
        
        if data[0] == 'group':
            # 分组菜单
            rename_action = QAction("重命名分组", self)
            rename_action.triggered.connect(lambda: self._rename_group(data[1]))
            menu.addAction(rename_action)
            
            add_contact_action = QAction("添加联系人", self)
            add_contact_action.triggered.connect(lambda: self._add_contact_to_group(data[1]))
            menu.addAction(add_contact_action)
        elif data[0] == 'contact':
            # 联系人菜单
            contact_ip = data[1]
            contact_info = self.get_contact_info(contact_ip)
            
            rename_action = QAction("重命名", self)
            rename_action.triggered.connect(lambda: self._rename_contact(contact_ip))
            menu.addAction(rename_action)
            
            change_group_action = QAction("移动到分组", self)
            change_group_action.triggered.connect(lambda: self._move_contact_to_group(contact_ip))
            menu.addAction(change_group_action)
            
            menu.addSeparator()
            
            send_file_action = QAction("发送文件", self)
            send_file_action.triggered.connect(lambda: self.contact_double_clicked.emit(contact_ip))
            menu.addAction(send_file_action)
            
            menu.addSeparator()
            
            delete_action = QAction("删除联系人", self)
            delete_action.triggered.connect(lambda: self._delete_contact(contact_ip))
            menu.addAction(delete_action)
        
        # 显示菜单
        menu.exec(self.contact_tree.viewport().mapToGlobal(position))
    
    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """
        点击项处理
        
        Args:
            item: 被点击的项
            column: 列索引
        """
        # 获取数据
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data or data[0] != 'contact':
            return
        
        # 发射联系人选中信号
        contact_ip = data[1]
        self.contact_selected.emit(contact_ip)
    
    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """
        双击项处理
        
        Args:
            item: 被双击的项
            column: 列索引
        """
        # 获取数据
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data or data[0] != 'contact':
            return
        
        # 发射联系人双击信号
        contact_ip = data[1]
        self.contact_double_clicked.emit(contact_ip)
    
    def _rename_group(self, group_name: str) -> None:
        """
        重命名分组
        
        Args:
            group_name: 当前分组名称
        """
        if group_name == "在线":
            QMessageBox.warning(self, "提示", "在线分组不能重命名")
            return
        
        new_name, ok = QInputDialog.getText(
            self, 
            "重命名分组", 
            "请输入新的分组名称:",
            QLineEdit.EchoMode.Normal,
            group_name
        )
        
        if ok and new_name and new_name != group_name:
            # 检查新名称是否已存在
            if new_name in self._contact_groups:
                QMessageBox.warning(self, "错误", "分组名称已存在")
                return
            
            # 获取分组信息
            group_info = self._contact_groups[group_name]
            group_item = group_info['item']
            contacts = group_info['contacts']
            
            # 更新分组名称
            group_item.setText(0, f"{new_name} ({len(contacts)})")
            group_item.setData(0, Qt.ItemDataRole.UserRole, ('group', new_name))
            
            # 更新字典
            self._contact_groups[new_name] = group_info
            del self._contact_groups[group_name]
    
    def _rename_contact(self, contact_ip: str) -> None:
        """
        重命名联系人
        
        Args:
            contact_ip: 联系人IP地址
        """
        # 获取当前联系人信息
        contact_info = self.get_contact_info(contact_ip)
        if not contact_info:
            return
        
        current_name = contact_info.get('nickname', contact_ip)
        
        new_name, ok = QInputDialog.getText(
            self, 
            "重命名联系人", 
            "请输入新的联系人名称:",
            QLineEdit.EchoMode.Normal,
            current_name
        )
        
        if ok and new_name:
            # 更新联系人名称
            for group_name, group_info in self._contact_groups.items():
                if contact_ip in group_info['contacts']:
                    contact_item = group_info['contacts'][contact_ip]['item']
                    unread_count = self._unread_counts.get(contact_ip, 0)
                    
                    # 更新联系人项
                    if unread_count > 0:
                        contact_item.setText(0, f"{new_name} ({unread_count})")
                    else:
                        contact_item.setText(0, new_name)
                    
                    # 更新联系人信息
                    group_info['contacts'][contact_ip]['nickname'] = new_name
                    break
    
    def _add_contact_to_group(self, group_name: str) -> None:
        """
        向分组添加联系人
        
        Args:
            group_name: 分组名称
        """
        # 这里可以打开添加联系人对话框
        from src.ui.add_contact_dialog import AddContactDialog
        
        dialog = AddContactDialog(self)
        if dialog.exec():
            contact_ip = dialog.get_ip_address()
            contact_nickname = dialog.get_nickname()
            
            # 添加联系人
            self.add_new_contact(contact_ip, contact_nickname, group_name)
    
    def _move_contact_to_group(self, contact_ip: str) -> None:
        """
        移动联系人到其他分组
        
        Args:
            contact_ip: 联系人IP地址
        """
        # 获取当前联系人信息
        contact_info = self.get_contact_info(contact_ip)
        if not contact_info:
            return
        
        current_group = contact_info.get('group', '其他')
        
        # 获取所有分组名称
        group_names = list(self._contact_groups.keys())
        
        # 显示选择分组对话框
        new_group, ok = QInputDialog.getItem(
            self,
            "移动到分组",
            "选择目标分组:",
            group_names,
            group_names.index(current_group),
            False
        )
        
        if ok and new_group and new_group != current_group:
            # 从当前分组移除
            if current_group in self._contact_groups and contact_ip in self._contact_groups[current_group]['contacts']:
                # 保存联系人信息
                contact_data = self._contact_groups[current_group]['contacts'][contact_ip]
                nickname = contact_data['nickname']
                
                # 移除当前分组中的联系人
                del self._contact_groups[current_group]['contacts'][contact_ip]
                
                # 更新当前分组计数
                self._update_group_count(current_group)
            
            # 添加到新分组
            self._add_contact_to_tree(new_group, contact_ip, nickname)
    
    def _delete_contact(self, contact_ip: str) -> None:
        """
        删除联系人
        
        Args:
            contact_ip: 联系人IP地址
        """
        # 确认删除
        reply = QMessageBox.question(
            self,
            '确认删除',
            f'确定要删除联系人 {contact_ip} 吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # 从所有分组中查找并删除
            for group_name, group_info in self._contact_groups.items():
                if contact_ip in group_info['contacts']:
                    # 获取联系人项
                    contact_item = group_info['contacts'][contact_ip]['item']
                    
                    # 从树中移除
                    group_item = group_info['item']
                    index = group_item.indexOfChild(contact_item)
                    group_item.removeChild(contact_item)
                    
                    # 从字典中移除
                    del group_info['contacts'][contact_ip]
                    
                    # 更新分组计数
                    self._update_group_count(group_name)
                    
                    # 清除未读计数
                    if contact_ip in self._unread_counts:
                        del self._unread_counts[contact_ip]
                    
                    break
            
            # 从在线设备中移除
            if contact_ip in self._online_devices:
                del self._online_devices[contact_ip]
    
    def _add_contact_to_tree(self, group_name: str, contact_ip: str, nickname: str) -> None:
        """
        将联系人添加到树中
        
        Args:
            group_name: 分组名称
            contact_ip: 联系人IP
            nickname: 联系人昵称
        """
        # 获取或创建分组
        group_item = self._add_group(group_name)
        
        # 检查联系人是否已存在
        if contact_ip in self._contact_groups[group_name]['contacts']:
            # 更新昵称
            contact_item = self._contact_groups[group_name]['contacts'][contact_ip]['item']
            unread_count = self._unread_counts.get(contact_ip, 0)
            
            if unread_count > 0:
                contact_item.setText(0, f"{nickname} ({unread_count})")
            else:
                contact_item.setText(0, nickname)
            
            self._contact_groups[group_name]['contacts'][contact_ip]['nickname'] = nickname
            return
        
        # 创建联系人项
        contact_item = QTreeWidgetItem(group_item)
        unread_count = self._unread_counts.get(contact_ip, 0)
        
        if unread_count > 0:
            contact_item.setText(0, f"{nickname} ({unread_count})")
        else:
            contact_item.setText(0, nickname)
        
        contact_item.setData(0, Qt.ItemDataRole.UserRole, ('contact', contact_ip))
        
        # 设置在线状态
        if contact_ip in self._online_devices:
            contact_item.setForeground(0, QColor(0, 128, 0))  # 绿色表示在线
        else:
            contact_item.setForeground(0, QColor(128, 128, 128))  # 灰色表示离线
        
        # 保存联系人信息
        self._contact_groups[group_name]['contacts'][contact_ip] = {
            'item': contact_item,
            'nickname': nickname,
            'ip': contact_ip,
            'group': group_name
        }
        
        # 更新分组计数
        self._update_group_count(group_name)
    
    def _update_group_count(self, group_name: str) -> None:
        """
        更新分组联系人计数
        
        Args:
            group_name: 分组名称
        """
        if group_name in self._contact_groups:
            count = len(self._contact_groups[group_name]['contacts'])
            self._contact_groups[group_name]['item'].setText(0, f"{group_name} ({count})")
    
    def _cleanup_offline_devices(self) -> None:
        """
        清理长时间未更新的离线设备
        """
        current_time = time.time()
        offline_threshold = 300  # 5分钟
        
        # 检查所有在线设备
        for ip, device in list(self._online_devices.items()):
            if current_time - device.last_seen > offline_threshold:
                # 设备超时，标记为离线
                self.update_contact_status(ip, False)
    
    def add_new_contact(self, ip_address: str, nickname: str, group_name: str = "其他") -> None:
        """
        添加新联系人
        
        Args:
            ip_address: IP地址
            nickname: 昵称
            group_name: 分组名称
        """
        # 检查是否是自己
        if ip_address == self.config.local_ip:
            QMessageBox.warning(self, "错误", "不能添加自己为联系人")
            return
        
        # 添加到联系人树
        self._add_contact_to_tree(group_name, ip_address, nickname)
    
    def update_online_devices(self, devices: List[DeviceInfo]) -> None:
        """
        更新在线设备列表
        
        Args:
            devices: 设备信息列表
        """
        # 更新在线设备字典
        for device in devices:
            self._online_devices[device.ip_address] = device
            
            # 更新联系人状态
            self.update_contact_status(device.ip_address, True)
            
            # 检查是否需要添加到联系人列表
            found = False
            for group_info in self._contact_groups.values():
                if device.ip_address in group_info['contacts']:
                    # 如果已存在，更新昵称
                    group_info['contacts'][device.ip_address]['nickname'] = device.nickname
                    contact_item = group_info['contacts'][device.ip_address]['item']
                    unread_count = self._unread_counts.get(device.ip_address, 0)
                    
                    if unread_count > 0:
                        contact_item.setText(0, f"{device.nickname} ({unread_count})")
                    else:
                        contact_item.setText(0, device.nickname)
                    
                    found = True
                    break
            
            # 如果不存在，添加到在线分组
            if not found:
                self._add_contact_to_tree("在线", device.ip_address, device.nickname)
    
    def update_contact_status(self, contact_ip: str, is_online: bool) -> None:
        """
        更新联系人在线状态
        
        Args:
            contact_ip: 联系人IP
            is_online: 是否在线
        """
        # 更新在线设备字典
        if is_online:
            # 刷新最后在线时间
            if contact_ip in self._online_devices:
                self._online_devices[contact_ip].last_seen = time.time()
        else:
            # 从在线设备中移除
            if contact_ip in self._online_devices:
                del self._online_devices[contact_ip]
        
        # 更新树中联系人的状态
        for group_info in self._contact_groups.values():
            if contact_ip in group_info['contacts']:
                contact_item = group_info['contacts'][contact_ip]['item']
                
                if is_online:
                    contact_item.setForeground(0, QColor(0, 128, 0))  # 绿色表示在线
                else:
                    contact_item.setForeground(0, QColor(128, 128, 128))  # 灰色表示离线
                
                break
    
    def increment_unread_count(self, contact_ip: str) -> None:
        """
        增加未读消息计数
        
        Args:
            contact_ip: 联系人IP
        """
        # 增加未读计数
        self._unread_counts[contact_ip] = self._unread_counts.get(contact_ip, 0) + 1
        
        # 更新显示
        for group_info in self._contact_groups.values():
            if contact_ip in group_info['contacts']:
                contact_item = group_info['contacts'][contact_ip]['item']
                nickname = group_info['contacts'][contact_ip]['nickname']
                contact_item.setText(0, f"{nickname} ({self._unread_counts[contact_ip]})")
                break
    
    def reset_unread_count(self, contact_ip: str) -> None:
        """
        重置未读消息计数
        
        Args:
            contact_ip: 联系人IP
        """
        if contact_ip in self._unread_counts:
            del self._unread_counts[contact_ip]
            
            # 更新显示
            for group_info in self._contact_groups.values():
                if contact_ip in group_info['contacts']:
                    contact_item = group_info['contacts'][contact_ip]['item']
                    nickname = group_info['contacts'][contact_ip]['nickname']
                    contact_item.setText(0, nickname)
                    break
    
    def get_contact_info(self, contact_ip: str) -> Optional[Dict]:
        """
        获取联系人信息
        
        Args:
            contact_ip: 联系人IP
            
        Returns:
            联系人信息字典
        """
        for group_name, group_info in self._contact_groups.items():
            if contact_ip in group_info['contacts']:
                contact_data = group_info['contacts'][contact_ip]
                return {
                    'ip': contact_ip,
                    'nickname': contact_data['nickname'],
                    'group': group_name,
                    'is_online': contact_ip in self._online_devices
                }
        
        return None
    
    def refresh_contacts(self) -> None:
        """
        刷新联系人列表
        """
        # 这里可以触发设备发现
        # 临时清除所有在线状态，稍后会更新
        for group_info in self._contact_groups.values():
            for contact_ip, contact_data in group_info['contacts'].items():
                if contact_ip != self.config.local_ip:
                    self.update_contact_status(contact_ip, False)
    
    def get_all_contacts(self) -> Dict[str, Dict]:
        """
        获取所有联系人
        
        Returns:
            联系人字典 {ip: {nickname, group}}
        """
        contacts = {}
        
        for group_name, group_info in self._contact_groups.items():
            for contact_ip, contact_data in group_info['contacts'].items():
                contacts[contact_ip] = {
                    'nickname': contact_data['nickname'],
                    'group': group_name
                }
        
        return contacts