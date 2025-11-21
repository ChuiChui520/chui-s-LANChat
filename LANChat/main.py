#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LANChat - 局域网即时通讯工具
主入口文件
"""

import sys
import os
import logging
import traceback
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt, QSettings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(os.path.expanduser('~'), '.lanchat', 'app.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('LANChat')

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.ui.main_window import MainWindow
from src.config.app_config import AppConfig
from src.network.discovery import DeviceDiscovery
from src.network.tcp_server import TCPServer
from src.storage.database_manager import DatabaseManager
from src.crypto.encryption import EncryptionManager


def ensure_app_directories():
    """确保应用所需的目录存在"""
    app_data_dir = os.path.join(os.path.expanduser('~'), '.lanchat')
    log_dir = os.path.join(app_data_dir, 'logs')
    file_transfer_dir = os.path.join(app_data_dir, 'file_transfers')
    
    for directory in [app_data_dir, log_dir, file_transfer_dir]:
        if not os.path.exists(directory):
            try:
                os.makedirs(directory)
                logger.info(f"创建目录: {directory}")
            except Exception as e:
                logger.error(f"创建目录失败 {directory}: {e}")

def main():
    """主程序入口"""
    try:
        # 确保必要的目录存在
        ensure_app_directories()
        
        # 设置高DPI支持
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
        
        # 初始化应用程序
        app = QApplication(sys.argv)
        app.setApplicationName("LANChat")
        app.setApplicationVersion("1.0.0")
        
        # 初始化核心组件
        logger.info("初始化核心组件...")
        config = AppConfig()
        encryption_manager = EncryptionManager(config)
        db_manager = DatabaseManager(config)
        device_discovery = DeviceDiscovery(config)
        tcp_server = TCPServer(config, encryption_manager)
        
        # 创建主窗口
        main_window = MainWindow(
            config=config,
            device_discovery=device_discovery,
            tcp_server=tcp_server,
            db_manager=db_manager,
            encryption_manager=encryption_manager
        )
        main_window.show()
        
        # 启动后台服务
        logger.info("启动后台服务...")
        device_discovery.start()
        tcp_server.start()
        
        # 运行应用程序
        logger.info("应用程序启动成功")
        exit_code = app.exec()
        
        # 清理资源
        logger.info("清理资源...")
        device_discovery.stop()
        tcp_server.stop()
        db_manager.close()
        
        logger.info(f"应用程序退出，退出码: {exit_code}")
        sys.exit(exit_code)
    
    except Exception as e:
        logger.error(f"应用程序启动失败: {e}")
        logger.error(traceback.format_exc())
        
        # 显示错误对话框
        app = QApplication(sys.argv)
        QMessageBox.critical(
            None,
            "启动失败",
            f"LANChat启动失败：\n{str(e)}\n\n请检查日志文件获取更多信息。",
            QMessageBox.StandardButton.Ok
        )
        sys.exit(1)


if __name__ == "__main__":
    main()