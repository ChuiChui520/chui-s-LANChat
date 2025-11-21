#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件传输进度对话框
用于显示文件传输的进度和状态
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QIcon

from src.network.file_transfer import FileTransferTask, TransferStatus


class FileTransferDialog(QDialog):
    """
    文件传输进度对话框
    """
    
    # 信号定义
    pause_requested = pyqtSignal()
    resume_requested = pyqtSignal()
    cancel_requested = pyqtSignal()
    
    def __init__(self, transfer_task: FileTransferTask, parent=None):
        """
        初始化文件传输对话框
        
        Args:
            transfer_task: 文件传输任务对象
            parent: 父窗口
        """
        super().__init__(parent)
        self.transfer_task = transfer_task
        self._init_ui()
        self._connect_signals()
        
    def _init_ui(self) -> None:
        """
        初始化用户界面
        """
        # 设置窗口属性
        self.setWindowTitle("文件传输")
        self.setMinimumWidth(400)
        self.setModal(False)
        
        # 创建主布局
        main_layout = QVBoxLayout(self)
        
        # 文件信息
        file_info_layout = QVBoxLayout()
        
        # 文件名
        self.filename_label = QLabel(f"文件名: {self.transfer_task.filename}")
        file_info_layout.addWidget(self.filename_label)
        
        # 传输方向
        direction_text = "发送到" if self.transfer_task.is_sender else "从接收"
        peer_info = self.transfer_task.peer_nickname or self.transfer_task.peer_ip
        self.peer_label = QLabel(f"{direction_text}: {peer_info}")
        file_info_layout.addWidget(self.peer_label)
        
        # 文件大小
        self.size_label = QLabel(f"文件大小: {self._format_size(self.transfer_task.file_size)}")
        file_info_layout.addWidget(self.size_label)
        
        # 添加文件信息到主布局
        main_layout.addLayout(file_info_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("0%")
        main_layout.addWidget(self.progress_bar)
        
        # 进度信息
        self.progress_info_layout = QHBoxLayout()
        self.transferred_label = QLabel("已传输: 0 B")
        self.speed_label = QLabel("速度: 0 B/s")
        self.eta_label = QLabel("剩余时间: 计算中...")
        
        self.progress_info_layout.addWidget(self.transferred_label)
        self.progress_info_layout.addWidget(self.speed_label)
        self.progress_info_layout.addWidget(self.eta_label)
        
        main_layout.addLayout(self.progress_info_layout)
        
        # 状态信息
        self.status_label = QLabel("状态: 等待传输开始...")
        main_layout.addWidget(self.status_label)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 暂停/继续按钮
        self.pause_button = QPushButton("暂停")
        self.pause_button.clicked.connect(self._on_pause_resume)
        button_layout.addWidget(self.pause_button)
        
        # 取消按钮
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self._on_cancel)
        button_layout.addWidget(self.cancel_button)
        
        # 关闭按钮（仅用于查看已完成的传输）
        self.close_button = QPushButton("关闭")
        self.close_button.clicked.connect(self.close)
        self.close_button.setVisible(False)
        button_layout.addWidget(self.close_button)
        
        # 添加按钮布局到主布局
        main_layout.addLayout(button_layout)
    
    def _connect_signals(self) -> None:
        """
        连接信号和槽
        """
        # 连接传输任务的信号
        if hasattr(self.transfer_task, 'progress_updated'):
            self.transfer_task.progress_updated.connect(self._on_progress_updated)
        
        if hasattr(self.transfer_task, 'status_changed'):
            self.transfer_task.status_changed.connect(self._on_status_changed)
    
    def _on_progress_updated(self, progress: float, transferred: int, speed: float, eta: float) -> None:
        """
        处理进度更新
        
        Args:
            progress: 进度百分比 (0-100)
            transferred: 已传输字节数
            speed: 传输速度 (字节/秒)
            eta: 预计剩余时间 (秒)
        """
        # 更新进度条
        self.progress_bar.setValue(int(progress))
        self.progress_bar.setFormat(f"{progress:.1f}%")
        
        # 更新传输信息
        self.transferred_label.setText(f"已传输: {self._format_size(transferred)}")
        self.speed_label.setText(f"速度: {self._format_size(speed)}/s")
        
        # 更新剩余时间
        if eta > 0:
            self.eta_label.setText(f"剩余时间: {self._format_time(eta)}")
        else:
            self.eta_label.setText("剩余时间: 计算中...")
    
    def _on_status_changed(self, status: TransferStatus, message: str = "") -> None:
        """
        处理状态变化
        
        Args:
            status: 新的传输状态
            message: 状态消息
        """
        # 映射状态到文本
        status_text_map = {
            TransferStatus.WAITING: "等待中",
            TransferStatus.TRANSFERRING: "传输中",
            TransferStatus.PAUSED: "已暂停",
            TransferStatus.COMPLETED: "已完成",
            TransferStatus.FAILED: "传输失败",
            TransferStatus.CANCELLED: "已取消"
        }
        
        status_text = status_text_map.get(status, "未知状态")
        if message:
            status_text += f": {message}"
        
        self.status_label.setText(f"状态: {status_text}")
        
        # 根据状态更新界面
        if status == TransferStatus.TRANSFERRING:
            self.pause_button.setText("暂停")
            self.pause_button.setEnabled(True)
            self.cancel_button.setEnabled(True)
        elif status == TransferStatus.PAUSED:
            self.pause_button.setText("继续")
            self.pause_button.setEnabled(True)
            self.cancel_button.setEnabled(True)
        elif status in [TransferStatus.COMPLETED, TransferStatus.FAILED, TransferStatus.CANCELLED]:
            # 传输已结束，更新按钮状态
            self.pause_button.setEnabled(False)
            self.cancel_button.setEnabled(False)
            self.close_button.setVisible(True)
    
    def _on_pause_resume(self) -> None:
        """
        处理暂停/继续按钮点击
        """
        if self.transfer_task.status == TransferStatus.TRANSFERRING:
            # 暂停传输
            self.pause_requested.emit()
        elif self.transfer_task.status == TransferStatus.PAUSED:
            # 继续传输
            self.resume_requested.emit()
    
    def _on_cancel(self) -> None:
        """
        处理取消按钮点击
        """
        # 确认取消
        reply = QMessageBox.question(
            self,
            "确认取消",
            "确定要取消当前文件传输吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # 发送取消请求
            self.cancel_requested.emit()
            # 关闭对话框
            self.close()
    
    def _format_size(self, size_bytes: int) -> str:
        """
        格式化文件大小
        
        Args:
            size_bytes: 字节大小
            
        Returns:
            str: 格式化后的大小字符串
        """
        if size_bytes < 0:
            return "0 B"
            
        units = ["B", "KB", "MB", "GB", "TB"]
        unit_index = 0
        size = float(size_bytes)
        
        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1
        
        if unit_index == 0:
            return f"{int(size)} {units[unit_index]}"
        else:
            return f"{size:.2f} {units[unit_index]}"
    
    def _format_time(self, seconds: float) -> str:
        """
        格式化时间
        
        Args:
            seconds: 秒数
            
        Returns:
            str: 格式化后的时间字符串
        """
        if seconds < 0:
            return "0s"
        
        # 小于1分钟
        if seconds < 60:
            return f"{int(seconds)}s"
        # 小于1小时
        elif seconds < 3600:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"
        # 大于等于1小时
        else:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            return f"{hours}h {minutes}m"


class BatchFileTransferDialog(QDialog):
    """
    批量文件传输对话框
    用于管理多个文件传输任务
    """
    
    def __init__(self, transfer_tasks: list[FileTransferTask], parent=None):
        """
        初始化批量文件传输对话框
        
        Args:
            transfer_tasks: 文件传输任务列表
            parent: 父窗口
        """
        super().__init__(parent)
        self.transfer_tasks = transfer_tasks
        self.active_dialogs = []
        self._init_ui()
    
    def _init_ui(self) -> None:
        """
        初始化用户界面
        """
        # 设置窗口属性
        self.setWindowTitle("批量文件传输")
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)
        self.setModal(False)
        
        # 创建主布局
        main_layout = QVBoxLayout(self)
        
        # 标题
        title = f"批量文件传输 ({len(self.transfer_tasks)}个文件)"
        title_label = QLabel(title)
        main_layout.addWidget(title_label)
        
        # 总进度
        self.total_progress_label = QLabel("总进度: 0/0 (0%)")
        main_layout.addWidget(self.total_progress_label)
        
        self.total_progress_bar = QProgressBar()
        self.total_progress_bar.setRange(0, 100)
        self.total_progress_bar.setValue(0)
        main_layout.addWidget(self.total_progress_bar)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 全部暂停按钮
        self.pause_all_button = QPushButton("全部暂停")
        self.pause_all_button.clicked.connect(self._on_pause_all)
        button_layout.addWidget(self.pause_all_button)
        
        # 全部继续按钮
        self.resume_all_button = QPushButton("全部继续")
        self.resume_all_button.clicked.connect(self._on_resume_all)
        button_layout.addWidget(self.resume_all_button)
        
        # 全部取消按钮
        self.cancel_all_button = QPushButton("全部取消")
        self.cancel_all_button.clicked.connect(self._on_cancel_all)
        button_layout.addWidget(self.cancel_all_button)
        
        # 查看详情按钮
        self.details_button = QPushButton("查看详情")
        self.details_button.clicked.connect(self._on_view_details)
        button_layout.addWidget(self.details_button)
        
        # 关闭按钮
        self.close_button = QPushButton("关闭")
        self.close_button.clicked.connect(self.close)
        button_layout.addWidget(self.close_button)
        
        # 添加按钮布局到主布局
        main_layout.addLayout(button_layout)
        
        # 连接任务信号
        self._connect_task_signals()
    
    def _connect_task_signals(self) -> None:
        """
        连接任务的信号
        """
        for task in self.transfer_tasks:
            if hasattr(task, 'status_changed'):
                task.status_changed.connect(self._on_task_status_changed)
    
    def _on_task_status_changed(self) -> None:
        """
        处理任务状态变化，更新总进度
        """
        # 计算已完成的任务数
        completed_count = sum(1 for task in self.transfer_tasks 
                            if task.status == TransferStatus.COMPLETED)
        total_count = len(self.transfer_tasks)
        
        # 计算总进度百分比
        total_size = sum(task.file_size for task in self.transfer_tasks)
        transferred_size = sum(task.transferred_size for task in self.transfer_tasks)
        
        if total_size > 0:
            progress_percent = (transferred_size / total_size) * 100
        else:
            progress_percent = 0
        
        # 更新界面
        self.total_progress_label.setText(
            f"总进度: {completed_count}/{total_count} ({progress_percent:.1f}%)"
        )
        self.total_progress_bar.setValue(int(progress_percent))
        
        # 检查是否全部完成
        if completed_count == total_count:
            QMessageBox.information(self, "完成", "所有文件传输已完成")
    
    def _on_pause_all(self) -> None:
        """
        暂停所有传输
        """
        for task in self.transfer_tasks:
            if task.status == TransferStatus.TRANSFERRING:
                task.pause()
    
    def _on_resume_all(self) -> None:
        """
        继续所有传输
        """
        for task in self.transfer_tasks:
            if task.status == TransferStatus.PAUSED:
                task.resume()
    
    def _on_cancel_all(self) -> None:
        """
        取消所有传输
        """
        reply = QMessageBox.question(
            self,
            "确认取消",
            "确定要取消所有文件传输吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            for task in self.transfer_tasks:
                if task.status not in [TransferStatus.COMPLETED, TransferStatus.FAILED, TransferStatus.CANCELLED]:
                    task.cancel()
            self.close()
    
    def _on_view_details(self) -> None:
        """
        查看详细传输进度
        """
        # 为每个活跃任务创建一个进度对话框
        for task in self.transfer_tasks:
            # 只显示未完成的任务
            if task.status not in [TransferStatus.COMPLETED, TransferStatus.FAILED, TransferStatus.CANCELLED]:
                dialog = FileTransferDialog(task, self)
                dialog.show()
                self.active_dialogs.append(dialog)