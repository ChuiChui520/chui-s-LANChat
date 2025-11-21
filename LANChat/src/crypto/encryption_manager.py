#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
加密管理器
实现AES-256加密功能，用于保护传输数据和本地存储
"""

import os
import base64
import hashlib
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Protocol.KDF import PBKDF2
from typing import Tuple, Optional


class EncryptionManager:
    """
    AES-256加密管理器
    负责数据加密、解密和密钥管理
    """
    
    # 加密配置
    AES_BLOCK_SIZE = AES.block_size  # AES块大小，通常为16字节
    KEY_SIZE = 32  # AES-256使用32字节密钥
    SALT_SIZE = 32  # 盐值大小
    ITERATIONS = 100000  # PBKDF2迭代次数，提高安全性
    
    def __init__(self, master_key: Optional[str] = None):
        """
        初始化加密管理器
        
        Args:
            master_key: 主密钥，如果为None则使用默认密钥
        """
        # 如果没有提供主密钥，使用默认密钥（实际应用中应该要求用户设置密码）
        if not master_key:
            self._master_key = "default_lan_chat_master_key_2023"  # 实际应用中应该生成或要求用户设置
        else:
            self._master_key = master_key
        
        # 生成主加密密钥
        self._encryption_key = self._derive_key_from_password(self._master_key)
    
    def _derive_key_from_password(self, password: str, salt: Optional[bytes] = None) -> bytes:
        """
        从密码派生加密密钥
        
        Args:
            password: 用户密码
            salt: 盐值，如果为None则生成新的
            
        Returns:
            bytes: 派生的密钥
        """
        if salt is None:
            salt = get_random_bytes(self.SALT_SIZE)
        
        # 使用PBKDF2函数从密码派生密钥
        key = PBKDF2(
            password,
            salt,
            dkLen=self.KEY_SIZE,
            count=self.ITERATIONS,
            hmac_hash_module=hashlib.sha256
        )
        
        return key
    
    def _pad(self, data: bytes) -> bytes:
        """
        对数据进行填充，使其长度为AES块大小的倍数
        
        Args:
            data: 原始数据
            
        Returns:
            bytes: 填充后的数据
        """
        padding_size = self.AES_BLOCK_SIZE - (len(data) % self.AES_BLOCK_SIZE)
        padding = bytes([padding_size]) * padding_size
        return data + padding
    
    def _unpad(self, data: bytes) -> bytes:
        """
        去除填充
        
        Args:
            data: 填充后的数据
            
        Returns:
            bytes: 原始数据
        """
        padding_size = data[-1]
        return data[:-padding_size]
    
    def encrypt(self, plaintext: bytes, additional_key: Optional[bytes] = None) -> str:
        """
        加密数据
        
        Args:
            plaintext: 要加密的明文数据
            additional_key: 可选的额外密钥，用于特定会话加密
            
        Returns:
            str: Base64编码的加密数据
        """
        # 选择使用的密钥
        key = additional_key if additional_key else self._encryption_key
        
        # 生成随机IV（初始化向量）
        iv = get_random_bytes(self.AES_BLOCK_SIZE)
        
        # 创建加密器
        cipher = AES.new(key, AES.MODE_CBC, iv)
        
        # 填充数据并加密
        padded_data = self._pad(plaintext)
        encrypted_data = cipher.encrypt(padded_data)
        
        # 组合IV和加密数据，然后进行Base64编码
        combined = iv + encrypted_data
        return base64.b64encode(combined).decode('utf-8')
    
    def decrypt(self, encrypted_data: str, additional_key: Optional[bytes] = None) -> bytes:
        """
        解密数据
        
        Args:
            encrypted_data: Base64编码的加密数据
            additional_key: 可选的额外密钥，必须与加密时使用的相同
            
        Returns:
            bytes: 解密后的原始数据
            
        Raises:
            ValueError: 如果解密失败
        """
        try:
            # 选择使用的密钥
            key = additional_key if additional_key else self._encryption_key
            
            # Base64解码
            combined = base64.b64decode(encrypted_data)
            
            # 提取IV和加密数据
            iv = combined[:self.AES_BLOCK_SIZE]
            ciphertext = combined[self.AES_BLOCK_SIZE:]
            
            # 创建解密器
            cipher = AES.new(key, AES.MODE_CBC, iv)
            
            # 解密并去除填充
            padded_plaintext = cipher.decrypt(ciphertext)
            plaintext = self._unpad(padded_plaintext)
            
            return plaintext
            
        except Exception as e:
            raise ValueError(f"解密失败: {str(e)}")
    
    def encrypt_string(self, text: str, additional_key: Optional[bytes] = None) -> str:
        """
        加密字符串
        
        Args:
            text: 要加密的文本
            additional_key: 可选的额外密钥
            
        Returns:
            str: 加密后的字符串
        """
        plaintext_bytes = text.encode('utf-8')
        return self.encrypt(plaintext_bytes, additional_key)
    
    def decrypt_string(self, encrypted_text: str, additional_key: Optional[bytes] = None) -> str:
        """
        解密字符串
        
        Args:
            encrypted_text: 要解密的文本
            additional_key: 可选的额外密钥
            
        Returns:
            str: 解密后的文本
        """
        plaintext_bytes = self.decrypt(encrypted_text, additional_key)
        return plaintext_bytes.decode('utf-8')
    
    def generate_session_key(self, password: str, salt: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """
        生成会话加密密钥
        
        Args:
            password: 用于生成会话密钥的密码
            salt: 盐值，如果为None则生成新的
            
        Returns:
            Tuple[bytes, bytes]: (会话密钥, 盐值)
        """
        if salt is None:
            salt = get_random_bytes(self.SALT_SIZE)
        
        # 使用PBKDF2派生会话密钥
        session_key = PBKDF2(
            password,
            salt,
            dkLen=self.KEY_SIZE,
            count=self.ITERATIONS // 10,  # 会话密钥可以使用较少的迭代次数
            hmac_hash_module=hashlib.sha256
        )
        
        return session_key, salt
    
    def encrypt_file(self, file_path: str, output_path: str, additional_key: Optional[bytes] = None) -> bool:
        """
        加密文件
        
        Args:
            file_path: 原始文件路径
            output_path: 加密后文件路径
            additional_key: 可选的额外密钥
            
        Returns:
            bool: 是否加密成功
        """
        try:
            # 选择使用的密钥
            key = additional_key if additional_key else self._encryption_key
            
            # 生成随机IV
            iv = get_random_bytes(self.AES_BLOCK_SIZE)
            
            # 创建加密器
            cipher = AES.new(key, AES.MODE_CBC, iv)
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # 分块处理大文件
            with open(file_path, 'rb') as infile, open(output_path, 'wb') as outfile:
                # 先写入IV
                outfile.write(iv)
                
                # 分块读取和加密
                while True:
                    chunk = infile.read(65536)  # 64KB chunks
                    if not chunk:
                        break
                    
                    # 填充并加密
                    padded_chunk = self._pad(chunk)
                    encrypted_chunk = cipher.encrypt(padded_chunk)
                    outfile.write(encrypted_chunk)
            
            return True
            
        except Exception as e:
            print(f"加密文件失败: {e}")
            return False
    
    def decrypt_file(self, encrypted_file_path: str, output_path: str, additional_key: Optional[bytes] = None) -> bool:
        """
        解密文件
        
        Args:
            encrypted_file_path: 加密文件路径
            output_path: 解密后文件路径
            additional_key: 可选的额外密钥
            
        Returns:
            bool: 是否解密成功
        """
        try:
            # 选择使用的密钥
            key = additional_key if additional_key else self._encryption_key
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # 分块处理大文件
            with open(encrypted_file_path, 'rb') as infile, open(output_path, 'wb') as outfile:
                # 读取IV
                iv = infile.read(self.AES_BLOCK_SIZE)
                
                # 创建解密器
                cipher = AES.new(key, AES.MODE_CBC, iv)
                
                # 读取最后一个块（用于处理填充）
                prev_chunk = b''
                
                while True:
                    chunk = infile.read(65536)  # 64KB chunks
                    if not chunk:
                        break
                    
                    # 解密前一个块（除了第一个块）
                    if prev_chunk:
                        decrypted_chunk = cipher.decrypt(prev_chunk)
                        outfile.write(decrypted_chunk)
                    
                    prev_chunk = chunk
                
                # 处理最后一个块（去除填充）
                if prev_chunk:
                    decrypted_final_chunk = cipher.decrypt(prev_chunk)
                    decrypted_final_chunk = self._unpad(decrypted_final_chunk)
                    outfile.write(decrypted_final_chunk)
            
            return True
            
        except Exception as e:
            print(f"解密文件失败: {e}")
            return False
    
    def generate_key_pair_for_devices(self, device1_id: str, device2_id: str) -> bytes:
        """
        为两个设备生成共享密钥
        注意：在实际应用中，应该使用Diffie-Hellman密钥交换
        这里使用简化的方法，实际应用应替换为更安全的密钥交换机制
        
        Args:
            device1_id: 设备1的标识符
            device2_id: 设备2的标识符
            
        Returns:
            bytes: 共享密钥
        """
        # 按顺序组合设备ID以确保一致性
        if device1_id > device2_id:
            combined_id = device1_id + device2_id
        else:
            combined_id = device2_id + device1_id
        
        # 使用SHA-256生成密钥
        hash_obj = hashlib.sha256()
        hash_obj.update(combined_id.encode('utf-8'))
        hash_obj.update(self._encryption_key)  # 加入主密钥以增强安全性
        
        return hash_obj.digest()
    
    def verify_integrity(self, data: bytes, expected_hash: str) -> bool:
        """
        验证数据完整性
        
        Args:
            data: 要验证的数据
            expected_hash: 预期的哈希值（Base64编码）
            
        Returns:
            bool: 数据是否完整
        """
        try:
            # 计算数据哈希值
            hash_obj = hashlib.sha256()
            hash_obj.update(data)
            actual_hash = base64.b64encode(hash_obj.digest()).decode('utf-8')
            
            # 比较哈希值
            return actual_hash == expected_hash
            
        except Exception as e:
            print(f"验证数据完整性失败: {e}")
            return False
    
    def compute_hash(self, data: bytes) -> str:
        """
        计算数据的哈希值
        
        Args:
            data: 输入数据
            
        Returns:
            str: Base64编码的哈希值
        """
        hash_obj = hashlib.sha256()
        hash_obj.update(data)
        return base64.b64encode(hash_obj.digest()).decode('utf-8')
    
    def change_master_key(self, new_master_key: str) -> bool:
        """
        更改主密钥
        注意：在实际应用中，更改主密钥后需要重新加密所有数据
        
        Args:
            new_master_key: 新的主密钥
            
        Returns:
            bool: 是否更改成功
        """
        try:
            # 更新主密钥
            self._master_key = new_master_key
            # 重新派生加密密钥
            self._encryption_key = self._derive_key_from_password(self._master_key)
            return True
        except Exception as e:
            print(f"更改主密钥失败: {e}")
            return False


# 单例模式包装器
_encryption_manager_instance = None

def get_encryption_manager(master_key: Optional[str] = None) -> EncryptionManager:
    """
    获取加密管理器实例（单例模式）
    
    Args:
        master_key: 主密钥，如果为None则使用默认密钥
        
    Returns:
        EncryptionManager: 加密管理器实例
    """
    global _encryption_manager_instance
    
    if _encryption_manager_instance is None:
        _encryption_manager_instance = EncryptionManager(master_key)
    
    return _encryption_manager_instance


def reset_encryption_manager() -> None:
    """
    重置加密管理器实例
    当需要使用新的主密钥时调用
    """
    global _encryption_manager_instance
    _encryption_manager_instance = None