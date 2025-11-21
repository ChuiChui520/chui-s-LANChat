#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用程序配置管理
负责加载、保存和管理应用程序的所有配置项
"""

import os
import json
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class AppConfig(BaseSettings):
    """应用程序配置类"""
    
    # 网络配置
    udp_broadcast_port: int = Field(default=8080)
    tcp_port: int = Field(default=8081)
    udp_broadcast_interval: int = Field(default=5000)  # 毫秒
    udp_buffer_size: int = Field(default=1024)
    max_connection_retries: int = Field(default=3)
    
    # 文件传输配置
    file_chunk_size: int = Field(default=1024 * 1024)  # 1MB
    max_concurrent_transfers: int = Field(default=5)
    max_file_size: int = Field(default=10 * 1024 * 1024 * 1024)  # 默认10GB
    auto_accept_files: bool = Field(default=False)
    
    # 用户信息
    nickname: str = Field(default=f"用户{os.environ.get('USERNAME', 'Guest')}")
    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    avatar_path: Optional[str] = Field(default=None)
    
    # 存储配置
    data_dir: Path = Field(default_factory=lambda: Path(os.path.expanduser("~/.lanchat")))
    database_path: Path = Field(default_factory=lambda: Path(os.path.expanduser("~/.lanchat/chat.db")))
    file_save_dir: Path = Field(default_factory=lambda: Path(os.path.expanduser("~/.lanchat/files")))
    message_cache_size: int = Field(default=1000)
    
    # 界面配置
    theme: str = Field(default="light")  # light or dark
    font_size: int = Field(default=12)
    window_width: int = Field(default=1024)
    window_height: int = Field(default=768)
    
    # 通知配置
    enable_notifications: bool = Field(default=True)
    enable_sound: bool = Field(default=True)
    notification_sound_path: Path = Field(default_factory=lambda: Path(os.path.expanduser("~/.lanchat/sounds/notification.wav")))
    
    # 消息配置
    enable_message_read_receipt: bool = Field(default=True)
    
    # 安全配置
    encryption_key_path: Path = Field(default_factory=lambda: Path(os.path.expanduser("~/.lanchat/encryption.key")))
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    @validator('data_dir', 'database_path', 'file_save_dir', 'encryption_key_path', 'notification_sound_path', pre=True)
    def ensure_path_exists(cls, v: Path) -> Path:
        """确保路径存在"""
        if isinstance(v, str):
            v = Path(v)
        parent_dir = v.parent if not v.is_dir() else v
        parent_dir.mkdir(parents=True, exist_ok=True)
        return v
    
    def save(self) -> None:
        """保存配置到文件"""
        config_dict = {
            "udp_broadcast_port": self.udp_broadcast_port,
            "tcp_port": self.tcp_port,
            "udp_broadcast_interval": self.udp_broadcast_interval,
            "udp_buffer_size": self.udp_buffer_size,
            "max_connection_retries": self.max_connection_retries,
            "file_chunk_size": self.file_chunk_size,
            "max_concurrent_transfers": self.max_concurrent_transfers,
            "max_file_size": self.max_file_size,
            "auto_accept_files": self.auto_accept_files,
            "nickname": self.nickname,
            "user_id": self.user_id,
            "avatar_path": str(self.avatar_path) if self.avatar_path else None,
            "file_save_dir": str(self.file_save_dir),
            "message_cache_size": self.message_cache_size,
            "theme": self.theme,
            "font_size": self.font_size,
            "window_width": self.window_width,
            "window_height": self.window_height,
            "enable_notifications": self.enable_notifications,
            "enable_sound": self.enable_sound,
            "notification_sound_path": str(self.notification_sound_path),
            "enable_message_read_receipt": self.enable_message_read_receipt
        }
        
        config_path = self.data_dir / "config.json"
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_dict, f, ensure_ascii=False, indent=2)
    
    @classmethod
    def load(cls) -> 'AppConfig':
        """从文件加载配置"""
        default_config = cls()
        config_path = default_config.data_dir / "config.json"
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_dict = json.load(f)
                    # 转换路径字符串为Path对象
                    for path_key in ['file_save_dir', 'notification_sound_path']:
                        if path_key in config_dict:
                            config_dict[path_key] = Path(config_dict[path_key])
                    return cls(**config_dict)
            except Exception as e:
                print(f"加载配置文件失败: {e}")
        
        return default_config
    
    def apply_theme(self, app):
        """
        应用主题设置
        
        Args:
            app: PyQt应用实例
        """
        if self.theme == "dark":
            # 暗色主题
            app.setStyleSheet("""
                QMainWindow, QWidget {
                    background-color: #1E1E1E;
                    color: #CCCCCC;
                }
                QTabWidget::pane {
                    background-color: #252525;
                    border: 1px solid #444444;
                }
                QTabBar::tab {
                    background-color: #2D2D2D;
                    color: #CCCCCC;
                    padding: 8px 16px;
                    border: 1px solid #444444;
                    border-bottom: none;
                    margin-right: 2px;
                }
                QTabBar::tab:selected {
                    background-color: #252525;
                    border-bottom: 1px solid #252525;
                }
                QListWidget, QTreeWidget, QTableWidget {
                    background-color: #252525;
                    color: #CCCCCC;
                    border: 1px solid #444444;
                }
                QLineEdit, QTextEdit, QPlainTextEdit {
                    background-color: #2D2D2D;
                    color: #CCCCCC;
                    border: 1px solid #444444;
                    padding: 4px;
                }
                QPushButton {
                    background-color: #3A3A3A;
                    color: #CCCCCC;
                    border: 1px solid #444444;
                    padding: 6px 12px;
                }
                QPushButton:hover {
                    background-color: #4A4A4A;
                }
                QScrollBar:vertical {
                    background-color: #2D2D2D;
                    width: 12px;
                }
                QScrollBar::handle:vertical {
                    background-color: #555555;
                    min-height: 20px;
                }
                QScrollBar::handle:vertical:hover {
                    background-color: #666666;
                }
                QMenu {
                    background-color: #2D2D2D;
                    color: #CCCCCC;
                    border: 1px solid #444444;
                }
                QMenu::item {
                    padding: 6px 20px;
                }
                QMenu::item:selected {
                    background-color: #4A4A4A;
                }
            """)
        else:
            # 亮色主题（默认）
            app.setStyleSheet("""
                QMainWindow, QWidget {
                    background-color: #FFFFFF;
                    color: #000000;
                }
                QTabWidget::pane {
                    background-color: #F5F5F5;
                    border: 1px solid #CCCCCC;
                }
                QTabBar::tab {
                    background-color: #EEEEEE;
                    color: #333333;
                    padding: 8px 16px;
                    border: 1px solid #CCCCCC;
                    border-bottom: none;
                    margin-right: 2px;
                }
                QTabBar::tab:selected {
                    background-color: #F5F5F5;
                    border-bottom: 1px solid #F5F5F5;
                }
            """)
    
    def apply_font_size(self, app):
        """
        应用字体大小设置
        
        Args:
            app: PyQt应用实例
        """
        font = app.font()
        font.setPointSize(self.font_size)
        app.setFont(font)
    
    def update_config(self, new_config):
        """
        更新配置
        
        Args:
            new_config: 新的配置对象或字典
        """
        if isinstance(new_config, dict):
            for key, value in new_config.items():
                if hasattr(self, key):
                    setattr(self, key, value)
        elif hasattr(new_config, '__dict__'):
            for key, value in new_config.__dict__.items():
                if hasattr(self, key):
                    setattr(self, key, value)
        
        # 确保所有路径都存在
        for attr_name, attr_value in self.__dict__.items():
            if isinstance(attr_value, Path):
                parent_dir = attr_value.parent if not attr_value.is_dir() else attr_value
                parent_dir.mkdir(parents=True, exist_ok=True)