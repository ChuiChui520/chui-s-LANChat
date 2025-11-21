#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LANChat - 局域网即时通讯工具
主应用程序入口
"""

import sys
import os
import signal
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ui.main_window import MainWindow
from src.config.app_config import AppConfig
from src.network.discovery import DeviceDiscovery
from src.network.tcp_server import TCPServer
from src.crypto.encryption_manager import EncryptionManager
from src.storage.database_manager import DatabaseManager
from src.network.chat_manager import ChatManager


def setup_signal_handlers():
    """
    设置信号处理器，用于优雅退出
    """
    if sys.platform != 'win32':
        # 对于Unix/Linux系统
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    # Windows上的信号处理由PyQt6自动处理


def main():
    """
    主函数
    初始化和启动应用程序
    """
    # 设置信号处理器
    setup_signal_handlers()
    
    # 创建应用程序实例
    app = QApplication(sys.argv)
    
    # 设置应用信息
    app.setApplicationName("LANChat")
    app.setApplicationVersion("1.0.0")
    
    # 加载配置
    config = AppConfig.from_file()
    
    # 应用主题和字体设置
    if hasattr(config, 'apply_theme'):
        config.apply_theme(app)
    if hasattr(config, 'apply_font_size'):
        config.apply_font_size(app)
    
    # 初始化核心组件
    try:
        # 初始化数据库管理器
        db_manager = DatabaseManager()
        db_manager.init_database()
        
        # 初始化加密管理器
        encryption_manager = EncryptionManager()
        
        # 初始化TCP服务器
        tcp_server = TCPServer(
            port=config.tcp_port,
            file_block_size_mb=config.file_block_size_mb,
            encryption_manager=encryption_manager
        )
        tcp_server.start()
        
        # 初始化设备发现
        device_discovery = DeviceDiscovery(
            udp_port=config.udp_port,
            tcp_port=config.tcp_port,
            nickname=config.nickname,
            discovery_interval=config.discovery_interval
        )
        device_discovery.start()
        
        # 初始化聊天管理器
        chat_manager = ChatManager(
            db_manager=db_manager,
            encryption_manager=encryption_manager,
            tcp_server=tcp_server
        )
        
        # 创建主窗口
        main_window = MainWindow(
            config=config,
            device_discovery=device_discovery,
            chat_manager=chat_manager,
            tcp_server=tcp_server,
            db_manager=db_manager
        )
        
        # 显示主窗口
        main_window.show()
        
        # 连接关闭信号，确保优雅退出
        app.aboutToQuit.connect(lambda: cleanup_resources(
            device_discovery, tcp_server, db_manager
        ))
        
        # 运行应用程序
        sys.exit(app.exec())
        
    except Exception as e:
        print(f"启动应用程序失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def cleanup_resources(device_discovery, tcp_server, db_manager):
    """
    清理资源
    
    Args:
        device_discovery: 设备发现实例
        tcp_server: TCP服务器实例
        db_manager: 数据库管理器实例
    """
    try:
        # 停止设备发现
        if hasattr(device_discovery, 'stop'):
            device_discovery.stop()
        
        # 停止TCP服务器
        if hasattr(tcp_server, 'stop'):
            tcp_server.stop()
        
        # 关闭数据库连接
        if hasattr(db_manager, 'close'):
            db_manager.close()
        
        print("资源已清理，应用程序已安全退出")
    except Exception as e:
        print(f"清理资源时出错: {e}")


if __name__ == "__main__":
    main()