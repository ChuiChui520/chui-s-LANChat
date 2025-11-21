#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TCP服务器模块
负责建立TCP连接，处理消息和文件传输
"""

import socket
import threading
import json
import uuid
import os
import time
from typing import Dict, Optional, Any
from PyQt6.QtCore import QObject, pyqtSignal

from src.config.app_config import AppConfig
from src.network.file_transfer import FileTransferTask, TransferStatus, TransferType, FileTransferManager
from src.crypto.encryption import EncryptionManager


class TCPServer(QObject):
    """TCP服务器类，处理TCP连接和数据传输"""
    
    # 信号定义
    message_received = pyqtSignal(str, dict)  # (sender_ip, message_data)
    file_transfer_request = pyqtSignal(str, dict)  # (sender_ip, file_info)
    file_transfer_progress = pyqtSignal(str, float)  # (task_id, progress)
    file_transfer_completed = pyqtSignal(str)  # (task_id)
    file_transfer_failed = pyqtSignal(str, str)  # (task_id, error_message)
    
    def __init__(self, config: AppConfig, encryption_manager: EncryptionManager):
        """初始化TCP服务器"""
        super().__init__()
        self.config = config
        self.encryption_manager = encryption_manager
        self.running = False
        self.server_socket: Optional[socket.socket] = None
        self.server_thread: Optional[threading.Thread] = None
        self.client_connections: Dict[str, socket.socket] = {}
        self.connections_lock = threading.RLock()
        self.transfer_manager = FileTransferManager()
    
    def start(self) -> None:
        """启动TCP服务器"""
        if self.running:
            return
        
        self.running = True
        self.server_thread = threading.Thread(target=self._server_loop, daemon=True)
        self.server_thread.start()
    
    def stop(self) -> None:
        """停止TCP服务器"""
        self.running = False
        
        # 关闭所有客户端连接
        with self.connections_lock:
            for conn in list(self.client_connections.values()):
                try:
                    conn.close()
                except Exception:
                    pass
            self.client_connections.clear()
        
        # 关闭服务器套接字
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
        
        # 等待服务器线程结束
        if self.server_thread:
            self.server_thread.join(timeout=2)
    
    def _server_loop(self) -> None:
        """服务器主循环"""
        try:
            # 创建并配置服务器套接字
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(("0.0.0.0", self.config.tcp_port))
            self.server_socket.listen(10)
            self.server_socket.settimeout(1.0)  # 设置超时以便定期检查running状态
            
            print(f"TCP服务器已启动，监听端口 {self.config.tcp_port}")
            
            while self.running:
                try:
                    client_socket, client_address = self.server_socket.accept()
                    client_ip = client_address[0]
                    
                    print(f"接受来自 {client_ip} 的连接")
                    
                    # 创建线程处理客户端连接
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, client_ip),
                        daemon=True
                    )
                    client_thread.start()
                    
                    # 保存连接
                    with self.connections_lock:
                        self.client_connections[client_ip] = client_socket
                    
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:  # 只在服务器运行时报告错误
                        print(f"接受连接时发生错误: {e}")
        
        except Exception as e:
            print(f"TCP服务器错误: {e}")
        finally:
            print("TCP服务器已停止")
    
    def _handle_client(self, client_socket: socket.socket, client_ip: str) -> None:
        """处理客户端连接"""
        try:
            while self.running:
                # 接收消息头（包含消息长度）
                header_data = self._recv_all(client_socket, 4)
                if not header_data:
                    break
                
                # 解析消息长度
                message_length = int.from_bytes(header_data, byteorder='big')
                
                # 接收完整消息
                message_data = self._recv_all(client_socket, message_length)
                if not message_data:
                    break
                
                # 处理接收到的消息
                self._process_message(client_socket, client_ip, message_data)
                
        except Exception as e:
            print(f"处理客户端 {client_ip} 连接时发生错误: {e}")
        finally:
            # 清理连接
            with self.connections_lock:
                if client_ip in self.client_connections:
                    del self.client_connections[client_ip]
            
            try:
                client_socket.close()
            except Exception:
                pass
            
            print(f"客户端 {client_ip} 连接已关闭")
    
    def _recv_all(self, sock: socket.socket, n: int) -> Optional[bytes]:
        """确保接收指定长度的数据"""
        data = bytearray()
        while len(data) < n:
            packet = sock.recv(n - len(data))
            if not packet:
                return None  # 连接关闭
            data.extend(packet)
        return bytes(data)
    
    def _process_message(self, client_socket: socket.socket, client_ip: str, data: bytes) -> None:
        """处理接收到的消息"""
        try:
            # 解密消息
            decrypted_data = self.encryption_manager.decrypt(data)
            message = json.loads(decrypted_data.decode('utf-8'))
            
            message_type = message.get('type')
            
            if message_type == 'chat_message':
                # 处理聊天消息
                self.message_received.emit(client_ip, message)
                
            elif message_type == 'file_request':
                # 处理文件传输请求
                self.file_transfer_request.emit(client_ip, message)
                
            elif message_type == 'file_response':
                # 处理文件传输响应
                self._handle_file_response(client_socket, client_ip, message)
                
            elif message_type == 'file_chunk':
                # 处理文件数据块
                self._handle_file_chunk(client_socket, client_ip, message)
                
            elif message_type == 'file_status':
                # 处理文件传输状态更新
                self._handle_file_status(client_ip, message)
                
        except Exception as e:
            print(f"处理消息时发生错误: {e}")
    
    def send_message(self, target_ip: str, message: Dict[str, Any]) -> bool:
        """发送消息到指定IP"""
        try:
            # 获取或创建连接
            conn = self._get_or_create_connection(target_ip)
            if not conn:
                return False
            
            # 序列化并加密消息
            message_data = json.dumps(message, ensure_ascii=False).encode('utf-8')
            encrypted_data = self.encryption_manager.encrypt(message_data)
            
            # 发送消息头（包含消息长度）
            message_length = len(encrypted_data).to_bytes(4, byteorder='big')
            conn.sendall(message_length + encrypted_data)
            
            return True
        except Exception as e:
            print(f"发送消息到 {target_ip} 失败: {e}")
            # 移除失败的连接
            with self.connections_lock:
                if target_ip in self.client_connections:
                    del self.client_connections[target_ip]
            return False
    
    def _get_or_create_connection(self, target_ip: str) -> Optional[socket.socket]:
        """获取现有连接或创建新连接"""
        with self.connections_lock:
            if target_ip in self.client_connections:
                return self.client_connections[target_ip]
        
        # 创建新连接
        try:
            conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            conn.connect((target_ip, self.config.tcp_port))
            
            # 保存新连接
            with self.connections_lock:
                self.client_connections[target_ip] = conn
            
            # 启动线程处理这个连接
            client_thread = threading.Thread(
                target=self._handle_client,
                args=(conn, target_ip),
                daemon=True
            )
            client_thread.start()
            
            return conn
        except Exception as e:
            print(f"连接到 {target_ip} 失败: {e}")
            return None
    
    def send_file(self, target_ip: str, file_path: str, file_name: Optional[str] = None) -> str:
        """发送文件到指定IP"""
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 获取文件信息
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        file_size = os.path.getsize(file_path)
        file_name = file_name or os.path.basename(file_path)
        
        # 创建传输任务
        task = FileTransferTask(
            task_id=task_id,
            file_name=file_name,
            file_size=file_size,
            transfer_type=TransferType.SEND,
            remote_ip=target_ip,
            remote_nickname="",  # 稍后更新
            local_file_path=file_path,
            chunk_size=self.config.file_chunk_size
        )
        
        self.transfer_manager.add_task(task)
        
        # 创建文件传输线程
        transfer_thread = threading.Thread(
            target=self._send_file_thread,
            args=(task,),
            daemon=True
        )
        transfer_thread.start()
        
        return task_id
    
    def _send_file_thread(self, task: FileTransferTask) -> None:
        """文件发送线程"""
        try:
            task.status = TransferStatus.IN_PROGRESS
            task.start_time = time.time()
            
            # 发送文件请求
            file_request = {
                'type': 'file_request',
                'task_id': task.task_id,
                'file_name': task.file_name,
                'file_size': task.file_size,
                'chunk_size': task.chunk_size
            }
            
            if not self.send_message(task.remote_ip, file_request):
                task.fail("发送文件请求失败")
                self.file_transfer_failed.emit(task.task_id, task.error_message)
                return
            
            # 等待响应（这里简化处理，实际应该有更复杂的状态管理）
            # 实际实现中，应该在收到对方的file_response后再开始发送数据块
            
        except Exception as e:
            task.fail(str(e))
            self.file_transfer_failed.emit(task.task_id, str(e))
    
    def _handle_file_response(self, client_socket: socket.socket, client_ip: str, message: dict) -> None:
        """处理文件传输响应"""
        task_id = message.get('task_id')
        accepted = message.get('accepted', False)
        
        task = self.transfer_manager.get_task(task_id)
        if not task:
            return
        
        if accepted:
            # 开始发送文件块
            threading.Thread(
                target=self._stream_file_chunks,
                args=(task,),
                daemon=True
            ).start()
        else:
            task.status = TransferStatus.CANCELLED
            self.transfer_manager.move_to_completed(task_id)
    
    def _stream_file_chunks(self, task: FileTransferTask) -> None:
        """流式发送文件块"""
        try:
            with open(task.local_file_path, 'rb') as f:
                chunk_index = 0
                while chunk_index < task.total_chunks and task.status == TransferStatus.IN_PROGRESS:
                    # 检查是否需要重试
                    if task.is_chunk_completed(chunk_index):
                        chunk_index += 1
                        continue
                    
                    # 读取数据块
                    f.seek(chunk_index * task.chunk_size)
                    chunk_data = f.read(task.chunk_size)
                    
                    # 发送数据块
                    chunk_message = {
                        'type': 'file_chunk',
                        'task_id': task.task_id,
                        'chunk_index': chunk_index,
                        'total_chunks': task.total_chunks,
                        'chunk_size': len(chunk_data)
                    }
                    
                    # 先发送块头信息
                    if not self.send_message(task.remote_ip, chunk_message):
                        raise Exception("发送数据块头失败")
                    
                    # 然后发送实际数据（通过加密的TCP连接）
                    conn = self._get_or_create_connection(task.remote_ip)
                    if conn:
                        encrypted_chunk = self.encryption_manager.encrypt(chunk_data)
                        conn.sendall(len(encrypted_chunk).to_bytes(4, byteorder='big'))
                        conn.sendall(encrypted_chunk)
                    
                    # 更新进度
                    task.mark_chunk_complete(chunk_index)
                    task.update_progress(len(chunk_data))
                    self.file_transfer_progress.emit(task.task_id, task.get_progress())
                    
                    chunk_index += 1
            
            # 检查是否完成
            if task.get_progress() >= 100:
                task.complete()
                self.transfer_manager.move_to_completed(task.task_id)
                self.file_transfer_completed.emit(task.task_id)
            else:
                task.fail("文件传输未完成")
                self.file_transfer_failed.emit(task.task_id, "文件传输未完成")
                
        except Exception as e:
            if task.should_retry():
                task.increment_retry()
                self._stream_file_chunks(task)  # 重试
            else:
                task.fail(str(e))
                self.file_transfer_failed.emit(task.task_id, str(e))
    
    def _handle_file_chunk(self, client_socket: socket.socket, client_ip: str, message: dict) -> None:
        """处理接收到的文件块"""
        task_id = message.get('task_id')
        chunk_index = message.get('chunk_index')
        
        task = self.transfer_manager.get_task(task_id)
        if not task:
            return
        
        # 接收实际的文件块数据
        header_data = self._recv_all(client_socket, 4)
        if not header_data:
            return
        
        data_length = int.from_bytes(header_data, byteorder='big')
        encrypted_chunk = self._recv_all(client_socket, data_length)
        if not encrypted_chunk:
            return
        
        # 解密数据块
        chunk_data = self.encryption_manager.decrypt(encrypted_chunk)
        
        # 写入文件
        if task.local_file_path:
            with open(task.local_file_path, 'r+b') as f:
                f.seek(chunk_index * task.chunk_size)
                f.write(chunk_data)
        
        # 更新任务状态
        task.mark_chunk_complete(chunk_index)
        task.update_progress(len(chunk_data))
        self.file_transfer_progress.emit(task.task_id, task.get_progress())
        
        # 检查是否完成
        if len(task.completed_chunks) == task.total_chunks:
            task.complete()
            self.transfer_manager.move_to_completed(task_id)
            self.file_transfer_completed.emit(task.task_id)
    
    def _handle_file_status(self, client_ip: str, message: dict) -> None:
        """处理文件传输状态更新"""
        task_id = message.get('task_id')
        progress = message.get('progress', 0)
        status = message.get('status')
        
        task = self.transfer_manager.get_task(task_id)
        if not task:
            return
        
        self.file_transfer_progress.emit(task_id, progress)
        
        if status == 'completed':
            task.complete()
            self.transfer_manager.move_to_completed(task_id)
            self.file_transfer_completed.emit(task_id)
        elif status == 'failed':
            task.fail(message.get('error', '未知错误'))
            self.file_transfer_failed.emit(task_id, task.error_message)
    
    def accept_file_transfer(self, task_id: str, save_path: str) -> None:
        """接受文件传输请求"""
        task = self.transfer_manager.get_task(task_id)
        if task:
            task.local_file_path = save_path
            task.status = TransferStatus.IN_PROGRESS
            
            # 创建空文件
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            with open(save_path, 'wb') as f:
                f.seek(task.file_size - 1) if task.file_size > 0 else None
                f.write(b'\0') if task.file_size > 0 else None
            
            # 发送接受响应
            response = {
                'type': 'file_response',
                'task_id': task_id,
                'accepted': True
            }
            self.send_message(task.remote_ip, response)
    
    def reject_file_transfer(self, task_id: str) -> None:
        """拒绝文件传输请求"""
        task = self.transfer_manager.get_task(task_id)
        if task:
            task.status = TransferStatus.CANCELLED
            
            # 发送拒绝响应
            response = {
                'type': 'file_response',
                'task_id': task_id,
                'accepted': False
            }
            self.send_message(task.remote_ip, response)
            
            self.transfer_manager.move_to_completed(task_id)