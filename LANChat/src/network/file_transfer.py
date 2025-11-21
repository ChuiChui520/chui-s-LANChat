#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件传输相关数据类
用于管理文件传输任务、进度和状态
"""

import os
import time
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict


class TransferStatus(Enum):
    """传输状态枚举"""
    PENDING = "pending"       # 等待中
    IN_PROGRESS = "in_progress"  # 传输中
    PAUSED = "paused"         # 已暂停
    COMPLETED = "completed"   # 已完成
    FAILED = "failed"         # 失败
    CANCELLED = "cancelled"   # 已取消


class TransferType(Enum):
    """传输类型枚举"""
    SEND = "send"       # 发送
    RECEIVE = "receive" # 接收


@dataclass
class FileTransferTask:
    """文件传输任务类"""
    
    # 基本信息
    task_id: str
    file_name: str
    file_size: int
    transfer_type: TransferType
    remote_ip: str
    remote_nickname: str
    
    # 传输状态
    status: TransferStatus = TransferStatus.PENDING
    current_size: int = 0
    error_message: Optional[str] = None
    
    # 文件路径
    local_file_path: Optional[str] = None
    
    # 断点续传信息
    chunk_size: int = 1024 * 1024  # 1MB默认块大小
    completed_chunks: Dict[int, bool] = field(default_factory=dict)
    total_chunks: int = 0
    
    # 统计信息
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3
    
    def __post_init__(self):
        """初始化后计算总块数"""
        self.total_chunks = (self.file_size + self.chunk_size - 1) // self.chunk_size
    
    def get_progress(self) -> float:
        """获取传输进度百分比"""
        if self.file_size == 0:
            return 0.0
        return min(100.0, (self.current_size / self.file_size) * 100)
    
    def update_progress(self, bytes_transferred: int) -> None:
        """更新传输进度"""
        self.current_size = min(self.file_size, self.current_size + bytes_transferred)
    
    def mark_chunk_complete(self, chunk_index: int) -> None:
        """标记块传输完成"""
        self.completed_chunks[chunk_index] = True
    
    def is_chunk_completed(self, chunk_index: int) -> bool:
        """检查块是否已传输完成"""
        return chunk_index in self.completed_chunks
    
    def get_missing_chunks(self) -> list:
        """获取尚未传输的块索引列表"""
        return [i for i in range(self.total_chunks) if not self.is_chunk_completed(i)]
    
    def get_transfer_speed(self) -> float:
        """获取传输速度（字节/秒）"""
        if not self.start_time or self.status == TransferStatus.PAUSED:
            return 0.0
        
        end_time = self.end_time if self.end_time else time.time()
        elapsed = end_time - self.start_time
        
        if elapsed <= 0:
            return 0.0
        
        return self.current_size / elapsed
    
    def pause(self) -> None:
        """暂停传输"""
        if self.status == TransferStatus.IN_PROGRESS:
            self.status = TransferStatus.PAUSED
    
    def resume(self) -> None:
        """恢复传输"""
        if self.status == TransferStatus.PAUSED:
            self.status = TransferStatus.IN_PROGRESS
    
    def cancel(self) -> None:
        """取消传输"""
        if self.status not in [TransferStatus.COMPLETED, TransferStatus.CANCELLED]:
            self.status = TransferStatus.CANCELLED
            self.end_time = time.time()
    
    def fail(self, error_message: str) -> None:
        """标记传输失败"""
        if self.status not in [TransferStatus.COMPLETED, TransferStatus.CANCELLED]:
            self.status = TransferStatus.FAILED
            self.error_message = error_message
            self.end_time = time.time()
    
    def complete(self) -> None:
        """标记传输完成"""
        if self.status in [TransferStatus.IN_PROGRESS, TransferStatus.PENDING]:
            self.status = TransferStatus.COMPLETED
            self.current_size = self.file_size
            self.end_time = time.time()
    
    def should_retry(self) -> bool:
        """检查是否应该重试"""
        return self.retry_count < self.max_retries
    
    def increment_retry(self) -> None:
        """增加重试计数"""
        self.retry_count += 1


class FileTransferManager:
    """文件传输管理器"""
    
    def __init__(self):
        self.active_tasks: Dict[str, FileTransferTask] = {}
        self.completed_tasks: Dict[str, FileTransferTask] = {}
    
    def add_task(self, task: FileTransferTask) -> None:
        """添加传输任务"""
        self.active_tasks[task.task_id] = task
    
    def get_task(self, task_id: str) -> Optional[FileTransferTask]:
        """获取传输任务"""
        return self.active_tasks.get(task_id) or self.completed_tasks.get(task_id)
    
    def move_to_completed(self, task_id: str) -> None:
        """将任务移动到已完成列表"""
        if task_id in self.active_tasks:
            task = self.active_tasks.pop(task_id)
            self.completed_tasks[task_id] = task
    
    def remove_completed_task(self, task_id: str) -> None:
        """移除已完成的任务"""
        if task_id in self.completed_tasks:
            del self.completed_tasks[task_id]
    
    def get_active_tasks(self) -> list[FileTransferTask]:
        """获取所有活动任务"""
        return list(self.active_tasks.values())
    
    def get_completed_tasks(self) -> list[FileTransferTask]:
        """获取所有已完成任务"""
        return list(self.completed_tasks.values())
    
    def cancel_all_tasks(self) -> None:
        """取消所有任务"""
        for task in list(self.active_tasks.values()):
            task.cancel()
            self.move_to_completed(task.task_id)