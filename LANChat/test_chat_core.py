#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LANChat 核心功能测试脚本
用于验证聊天功能、网络通信、加密等核心模块的基本功能
"""

import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# 测试核心功能模块
try:
    from src.config.app_config import AppConfig
    from src.crypto.encryption_manager import EncryptionManager
    from src.network.tcp_server import TCPServer
    from src.network.udp_discovery import UDPDiscovery
    from src.storage.database_manager import DatabaseManager
    from src.utils.notification_manager import NotificationManager
    MODULES_LOADED = True
except ImportError as e:
    print(f"导入模块失败: {e}")
    MODULES_LOADED = False

class TestAppConfig(unittest.TestCase):
    """测试应用配置管理"""
    
    def setUp(self):
        self.config = AppConfig()
    
    def test_config_initialization(self):
        """测试配置初始化"""
        self.assertEqual(self.config.network.port, 9999)
        self.assertEqual(self.config.network.buffer_size, 4096)
        self.assertTrue(hasattr(self.config, 'user'))
        self.assertTrue(hasattr(self.config, 'storage'))

class TestEncryptionManager(unittest.TestCase):
    """测试加密模块"""
    
    @unittest.skipIf(not MODULES_LOADED, "模块未加载")
    def test_encryption_decryption(self):
        """测试加密解密功能"""
        manager = EncryptionManager()
        original_text = "测试加密解密功能"
        
        # 测试加密
        encrypted = manager.encrypt(original_text)
        self.assertNotEqual(original_text, encrypted)
        
        # 测试解密
        decrypted = manager.decrypt(encrypted)
        self.assertEqual(original_text, decrypted)

class TestNetworkModules(unittest.TestCase):
    """测试网络模块"""
    
    @unittest.skipIf(not MODULES_LOADED, "模块未加载")
    @patch('src.network.tcp_server.socket.socket')
    def test_tcp_server_initialization(self, mock_socket):
        """测试TCP服务器初始化"""
        server = TCPServer(port=9999)
        self.assertEqual(server.port, 9999)

if __name__ == '__main__':
    print("开始测试LANChat核心功能...")
    unittest.main(verbosity=2)