#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库管理器
负责SQLite数据库的初始化、聊天记录的存储和查询
"""

import sqlite3
import os
import threading
import json
from typing import Dict, List, Optional
from datetime import datetime

from src.config.app_config import AppConfig


class DatabaseManager:
    """SQLite数据库管理器"""
    
    def __init__(self, config: AppConfig):
        """
        初始化数据库管理器
        
        Args:
            config: 应用配置对象
        """
        self.config = config
        self.db_path = os.path.join(config.data_dir, 'lan_chat.db')
        self._lock = threading.RLock()
        
        # 确保数据目录存在
        os.makedirs(config.data_dir, exist_ok=True)
        
        # 初始化数据库
        self._init_database()
    
    def _init_database(self) -> None:
        """
        初始化数据库表结构
        """
        with self._lock:
            # 创建数据库连接
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建消息表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    message_id TEXT PRIMARY KEY,
                    sender_ip TEXT NOT NULL,
                    receiver_ip TEXT NOT NULL,
                    content TEXT NOT NULL,
                    type TEXT NOT NULL DEFAULT 'text',
                    status TEXT NOT NULL DEFAULT 'pending',
                    timestamp REAL NOT NULL,
                    is_recalled INTEGER NOT NULL DEFAULT 0,
                    is_edited INTEGER NOT NULL DEFAULT 0,
                    original_message_id TEXT,
                    image_path TEXT,
                    thumbnail_path TEXT,
                    image_width INTEGER,
                    image_height INTEGER,
                    is_compressed INTEGER DEFAULT 0,
                    edited_at REAL,
                    UNIQUE(message_id)
                )
            ''')
            
            # 创建索引以提高查询性能
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_sender_receiver ON messages(sender_ip, receiver_ip)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_status ON messages(status)')
            
            # 创建联系人表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS contacts (
                    ip_address TEXT PRIMARY KEY,
                    nickname TEXT,
                    last_seen REAL,
                    is_online INTEGER DEFAULT 0,
                    group_name TEXT DEFAULT '未分组',
                    avatar_path TEXT
                )
            ''')
            
            # 创建设置表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')
            
            # 创建文件传输记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS file_transfers (
                    transfer_id TEXT PRIMARY KEY,
                    file_name TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    sender_ip TEXT NOT NULL,
                    receiver_ip TEXT NOT NULL,
                    transfer_type TEXT NOT NULL, -- 'send' or 'receive'
                    status TEXT NOT NULL, -- 'pending', 'transferring', 'completed', 'failed', 'canceled'
                    progress REAL DEFAULT 0,
                    start_time REAL NOT NULL,
                    end_time REAL,
                    error_message TEXT,
                    retry_count INTEGER DEFAULT 0,
                    block_size INTEGER,
                    last_block_index INTEGER DEFAULT -1
                )
            ''')
            
            # 创建索引以提高查询性能
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_transfers_sender_receiver ON file_transfers(sender_ip, receiver_ip)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_transfers_status ON file_transfers(status)')
            
            # 提交事务并关闭连接
            conn.commit()
            conn.close()
    
    def save_message(self, message_data: Dict) -> bool:
        """
        保存消息到数据库
        
        Args:
            message_data: 消息数据字典
            
        Returns:
            bool: 是否保存成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # 准备SQL语句
                sql = '''
                    INSERT OR REPLACE INTO messages 
                    (message_id, sender_ip, receiver_ip, content, type, status, timestamp, 
                    is_recalled, is_edited, original_message_id, image_path, thumbnail_path,
                    image_width, image_height, is_compressed, edited_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                '''
                
                # 准备参数
                params = (
                    message_data.get('message_id'),
                    message_data.get('sender_ip'),
                    message_data.get('receiver_ip'),
                    message_data.get('content', ''),
                    message_data.get('message_type', 'text'),
                    message_data.get('status', 'pending'),
                    message_data.get('timestamp'),
                    1 if message_data.get('is_recalled', False) else 0,
                    1 if message_data.get('is_edited', False) else 0,
                    message_data.get('original_message_id'),
                    message_data.get('image_path'),
                    message_data.get('thumbnail_path'),
                    message_data.get('image_width'),
                    message_data.get('image_height'),
                    1 if message_data.get('is_compressed', False) else 0,
                    message_data.get('edited_at')
                )
                
                # 执行SQL
                cursor.execute(sql, params)
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"保存消息失败: {e}")
            return False
    
    def update_message(self, message_data: Dict) -> bool:
        """
        更新消息
        
        Args:
            message_data: 更新后的消息数据
            
        Returns:
            bool: 是否更新成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # 准备SQL语句
                sql = '''
                    UPDATE messages 
                    SET content = ?, status = ?, is_recalled = ?, is_edited = ?, 
                    original_message_id = ?, image_path = ?, thumbnail_path = ?, 
                    image_width = ?, image_height = ?, is_compressed = ?, edited_at = ?
                    WHERE message_id = ?
                '''
                
                # 准备参数
                params = (
                    message_data.get('content', ''),
                    message_data.get('status', 'pending'),
                    1 if message_data.get('is_recalled', False) else 0,
                    1 if message_data.get('is_edited', False) else 0,
                    message_data.get('original_message_id'),
                    message_data.get('image_path'),
                    message_data.get('thumbnail_path'),
                    message_data.get('image_width'),
                    message_data.get('image_height'),
                    1 if message_data.get('is_compressed', False) else 0,
                    message_data.get('edited_at'),
                    message_data.get('message_id')
                )
                
                # 执行SQL
                cursor.execute(sql, params)
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"更新消息失败: {e}")
            return False
    
    def update_message_status(self, message_id: str, status: str) -> bool:
        """
        更新消息状态
        
        Args:
            message_id: 消息ID
            status: 新状态
            
        Returns:
            bool: 是否更新成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute(
                    "UPDATE messages SET status = ? WHERE message_id = ?",
                    (status, message_id)
                )
                
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"更新消息状态失败: {e}")
            return False
    
    def get_message_by_id(self, message_id: str) -> Optional[Dict]:
        """
        根据ID获取消息
        
        Args:
            message_id: 消息ID
            
        Returns:
            Dict or None: 消息数据或None
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row  # 使用字典形式返回数据
                cursor = conn.cursor()
                
                cursor.execute(
                    "SELECT * FROM messages WHERE message_id = ?",
                    (message_id,)
                )
                
                row = cursor.fetchone()
                conn.close()
                
                if row:
                    return dict(row)
                return None
        
        except Exception as e:
            print(f"获取消息失败: {e}")
            return None
    
    def get_messages_between(self, user1_ip: str, user2_ip: str, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        获取两个用户之间的聊天记录
        
        Args:
            user1_ip: 用户1的IP地址
            user2_ip: 用户2的IP地址
            limit: 返回记录数量限制
            offset: 偏移量
            
        Returns:
            List[Dict]: 消息列表
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # 查询两个用户之间的消息
                cursor.execute('''
                    SELECT * FROM messages 
                    WHERE (sender_ip = ? AND receiver_ip = ?) 
                       OR (sender_ip = ? AND receiver_ip = ?)
                    ORDER BY timestamp DESC
                    LIMIT ? OFFSET ?
                ''', (user1_ip, user2_ip, user2_ip, user1_ip, limit, offset))
                
                rows = cursor.fetchall()
                conn.close()
                
                # 反转列表，使消息按时间顺序排列
                return [dict(row) for row in reversed(rows)]
        
        except Exception as e:
            print(f"获取聊天记录失败: {e}")
            return []
    
    def get_all_messages(self) -> List[Dict]:
        """
        获取所有消息
        
        Returns:
            List[Dict]: 所有消息列表
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute("SELECT * FROM messages ORDER BY timestamp")
                
                rows = cursor.fetchall()
                conn.close()
                
                return [dict(row) for row in rows]
        
        except Exception as e:
            print(f"获取所有消息失败: {e}")
            return []
    
    def search_messages(self, keyword: str, limit: int = 100) -> List[Dict]:
        """
        搜索消息
        
        Args:
            keyword: 搜索关键词
            limit: 返回记录数量限制
            
        Returns:
            List[Dict]: 符合条件的消息列表
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # 使用LIKE进行模糊搜索
                cursor.execute('''
                    SELECT * FROM messages 
                    WHERE content LIKE ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (f"%{keyword}%", limit))
                
                rows = cursor.fetchall()
                conn.close()
                
                return [dict(row) for row in rows]
        
        except Exception as e:
            print(f"搜索消息失败: {e}")
            return []
    
    def delete_message(self, message_id: str) -> bool:
        """
        删除消息
        
        Args:
            message_id: 消息ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute("DELETE FROM messages WHERE message_id = ?", (message_id,))
                
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"删除消息失败: {e}")
            return False
    
    def delete_all_messages_between(self, user1_ip: str, user2_ip: str) -> bool:
        """
        删除两个用户之间的所有聊天记录
        
        Args:
            user1_ip: 用户1的IP地址
            user2_ip: 用户2的IP地址
            
        Returns:
            bool: 是否删除成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    DELETE FROM messages 
                    WHERE (sender_ip = ? AND receiver_ip = ?) 
                       OR (sender_ip = ? AND receiver_ip = ?)
                ''', (user1_ip, user2_ip, user2_ip, user1_ip))
                
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"删除聊天记录失败: {e}")
            return False
    
    def delete_all_messages(self) -> bool:
        """
        删除所有消息记录
        
        Returns:
            bool: 是否删除成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute("DELETE FROM messages")
                
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"删除所有消息失败: {e}")
            return False
    
    def export_messages_to_txt(self, user1_ip: str, user2_ip: str, export_path: str) -> bool:
        """
        将聊天记录导出为TXT文件
        
        Args:
            user1_ip: 用户1的IP地址
            user2_ip: 用户2的IP地址
            export_path: 导出文件路径
            
        Returns:
            bool: 是否导出成功
        """
        try:
            # 获取聊天记录
            messages = self.get_messages_between(user1_ip, user2_ip)
            
            # 确保目录存在
            os.makedirs(os.path.dirname(os.path.abspath(export_path)), exist_ok=True)
            
            # 导出为TXT
            with open(export_path, 'w', encoding='utf-8') as f:
                # 写入标题和时间
                f.write(f"聊天记录导出\n")
                f.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"聊天对象: {user1_ip} 和 {user2_ip}\n\n")
                
                # 写入消息
                for msg in messages:
                    timestamp = datetime.fromtimestamp(msg['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
                    sender = msg['sender_ip']
                    content = msg['content']
                    
                    # 处理特殊消息类型
                    if msg.get('is_recalled'):
                        content = "[已撤回]"
                    elif msg.get('is_edited'):
                        content = f"{content} [已编辑]"
                    
                    if msg.get('type') == 'image':
                        content = f"[图片] {content}"
                    
                    f.write(f"[{timestamp}] {sender}: {content}\n")
            
            return True
            
        except Exception as e:
            print(f"导出聊天记录失败: {e}")
            return False
    
    def save_contact(self, ip_address: str, nickname: str = None, is_online: bool = False, 
                    group_name: str = "未分组", avatar_path: str = None) -> bool:
        """
        保存联系人信息
        
        Args:
            ip_address: IP地址
            nickname: 昵称
            is_online: 是否在线
            group_name: 分组名称
            avatar_path: 头像路径
            
        Returns:
            bool: 是否保存成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                sql = '''
                    INSERT OR REPLACE INTO contacts 
                    (ip_address, nickname, last_seen, is_online, group_name, avatar_path)
                    VALUES (?, ?, ?, ?, ?, ?)
                '''
                
                params = (
                    ip_address,
                    nickname,
                    datetime.now().timestamp(),
                    1 if is_online else 0,
                    group_name,
                    avatar_path
                )
                
                cursor.execute(sql, params)
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"保存联系人失败: {e}")
            return False
    
    def get_all_contacts(self) -> List[Dict]:
        """
        获取所有联系人
        
        Returns:
            List[Dict]: 联系人列表
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute("SELECT * FROM contacts ORDER BY group_name, nickname")
                
                rows = cursor.fetchall()
                conn.close()
                
                return [dict(row) for row in rows]
        
        except Exception as e:
            print(f"获取联系人列表失败: {e}")
            return []
    
    def save_setting(self, key: str, value: any) -> bool:
        """
        保存设置
        
        Args:
            key: 设置键
            value: 设置值（会被序列化为JSON）
            
        Returns:
            bool: 是否保存成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # 将值序列化为JSON
                value_json = json.dumps(value)
                
                cursor.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    (key, value_json)
                )
                
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"保存设置失败: {e}")
            return False
    
    def get_setting(self, key: str, default: any = None) -> any:
        """
        获取设置
        
        Args:
            key: 设置键
            default: 默认值
            
        Returns:
            any: 设置值或默认值
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
                
                row = cursor.fetchone()
                conn.close()
                
                if row:
                    # 反序列化JSON
                    return json.loads(row[0])
                return default
        
        except Exception as e:
            print(f"获取设置失败: {e}")
            return default
    
    def save_file_transfer(self, transfer_data: Dict) -> bool:
        """
        保存文件传输记录
        
        Args:
            transfer_data: 文件传输数据
            
        Returns:
            bool: 是否保存成功
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                sql = '''
                    INSERT OR REPLACE INTO file_transfers 
                    (transfer_id, file_name, file_path, file_size, sender_ip, receiver_ip, 
                    transfer_type, status, progress, start_time, end_time, error_message, 
                    retry_count, block_size, last_block_index)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                '''
                
                params = (
                    transfer_data.get('transfer_id'),
                    transfer_data.get('file_name'),
                    transfer_data.get('file_path'),
                    transfer_data.get('file_size', 0),
                    transfer_data.get('sender_ip'),
                    transfer_data.get('receiver_ip'),
                    transfer_data.get('transfer_type'),  # 'send' or 'receive'
                    transfer_data.get('status', 'pending'),
                    transfer_data.get('progress', 0),
                    transfer_data.get('start_time', datetime.now().timestamp()),
                    transfer_data.get('end_time'),
                    transfer_data.get('error_message'),
                    transfer_data.get('retry_count', 0),
                    transfer_data.get('block_size'),
                    transfer_data.get('last_block_index', -1)
                )
                
                cursor.execute(sql, params)
                conn.commit()
                conn.close()
                return True
        
        except Exception as e:
            print(f"保存文件传输记录失败: {e}")
            return False
    
    def get_pending_transfers(self, user_ip: str = None, transfer_type: str = None) -> List[Dict]:
        """
        获取待处理的文件传输
        
        Args:
            user_ip: 可选，特定用户的IP
            transfer_type: 可选，传输类型（'send'或'receive'）
            
        Returns:
            List[Dict]: 待处理的传输任务列表
        """
        try:
            with self._lock:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # 构建查询条件
                conditions = ["status IN ('pending', 'transferring')"]
                params = []
                
                if user_ip:
                    if transfer_type == 'send':
                        conditions.append("sender_ip = ?")
                    elif transfer_type == 'receive':
                        conditions.append("receiver_ip = ?")
                    else:
                        conditions.append("(sender_ip = ? OR receiver_ip = ?)")
                        params.append(user_ip)
                    params.append(user_ip)
                
                if transfer_type and transfer_type in ('send', 'receive'):
                    conditions.append("transfer_type = ?")
                    params.append(transfer_type)
                
                # 构建SQL
                sql = f"SELECT * FROM file_transfers WHERE {' AND '.join(conditions)} ORDER BY start_time"
                
                cursor.execute(sql, params)
                
                rows = cursor.fetchall()
                conn.close()
                
                return [dict(row) for row in rows]
        
        except Exception as e:
            print(f"获取待处理传输任务失败: {e}")
            return []