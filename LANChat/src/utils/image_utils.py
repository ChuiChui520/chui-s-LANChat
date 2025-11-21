#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片工具模块
提供图片压缩、缩略图生成等功能
"""

import os
import io
from PIL import Image
from typing import Tuple, Optional


def get_image_info(image_path: str) -> Tuple[int, int, str]:
    """
    获取图片基本信息
    
    Args:
        image_path: 图片文件路径
        
    Returns:
        Tuple[int, int, str]: (宽度, 高度, 格式)
        
    Raises:
        FileNotFoundError: 如果文件不存在
        IOError: 如果文件不是有效的图片
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"图片文件不存在: {image_path}")
    
    with Image.open(image_path) as img:
        return img.width, img.height, img.format


def compress_image(
    source_path: str, 
    target_path: str, 
    quality: int = 85, 
    max_size: Optional[Tuple[int, int]] = None
) -> bool:
    """
    压缩图片
    
    Args:
        source_path: 源图片路径
        target_path: 目标图片路径
        quality: 压缩质量 (1-100), 默认85
        max_size: 最大尺寸 (width, height), 如果图片尺寸超过这个值会被等比例缩小
        
    Returns:
        bool: 是否压缩成功
    """
    try:
        with Image.open(source_path) as img:
            # 确保目录存在
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            
            # 如果指定了最大尺寸，并且图片尺寸超过限制，进行缩放
            if max_size:
                width, height = img.size
                max_width, max_height = max_size
                
                # 计算缩放比例
                ratio = min(max_width / width, max_height / height)
                if ratio < 1:
                    new_width = int(width * ratio)
                    new_height = int(height * ratio)
                    # 使用LANCZOS滤镜保持高质量
                    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 确保目标格式正确
            file_ext = os.path.splitext(target_path)[1].lower()
            if file_ext == '.jpg' or file_ext == '.jpeg':
                format_type = 'JPEG'
                # 如果是RGBA模式，转换为RGB
                if img.mode == 'RGBA':
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
            elif file_ext == '.png':
                format_type = 'PNG'
                # PNG支持透明度，无需转换
                if img.mode != 'RGBA' and img.mode != 'RGB':
                    img = img.convert('RGBA' if 'A' in img.mode else 'RGB')
            else:
                # 对于其他格式，使用与原图片相同的格式
                format_type = img.format
            
            # 保存压缩后的图片
            img.save(target_path, format=format_type, quality=quality, optimize=True)
            
        return True
        
    except Exception as e:
        print(f"压缩图片失败: {e}")
        return False


def create_thumbnail(
    source_path: str, 
    target_path: str, 
    size: Tuple[int, int] = (200, 200)
) -> bool:
    """
    创建图片缩略图
    
    Args:
        source_path: 源图片路径
        target_path: 目标缩略图路径
        size: 缩略图尺寸 (width, height)
        
    Returns:
        bool: 是否创建成功
    """
    try:
        with Image.open(source_path) as img:
            # 确保目录存在
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            
            # 创建缩略图（保持宽高比，图片会被裁剪到指定尺寸）
            img.thumbnail(size, Image.Resampling.LANCZOS)
            
            # 创建一个新的白色背景图片
            background = Image.new('RGB', size, (255, 255, 255))
            
            # 计算居中位置
            img_w, img_h = img.size
            bg_w, bg_h = size
            paste_x = (bg_w - img_w) // 2
            paste_y = (bg_h - img_h) // 2
            
            # 粘贴图片到背景
            if img.mode == 'RGBA':
                background.paste(img, (paste_x, paste_y), mask=img.split()[3])
            else:
                background.paste(img, (paste_x, paste_y))
            
            # 保存缩略图
            background.save(target_path, format='JPEG', quality=80, optimize=True)
        
        return True
        
    except Exception as e:
        print(f"创建缩略图失败: {e}")
        return False


def convert_image_format(
    source_path: str, 
    target_path: str, 
    target_format: str = 'PNG'
) -> bool:
    """
    转换图片格式
    
    Args:
        source_path: 源图片路径
        target_path: 目标图片路径
        target_format: 目标格式 (JPEG, PNG, GIF等)
        
    Returns:
        bool: 是否转换成功
    """
    try:
        with Image.open(source_path) as img:
            # 确保目录存在
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            
            # 根据目标格式做适当转换
            if target_format == 'JPEG':
                # JPEG不支持透明度，需要转换
                if img.mode == 'RGBA':
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
            
            img.save(target_path, format=target_format)
        
        return True
        
    except Exception as e:
        print(f"转换图片格式失败: {e}")
        return False


def image_to_bytes(image_path: str, format: str = None) -> bytes:
    """
    将图片转换为字节数据
    
    Args:
        image_path: 图片路径
        format: 输出格式，如果为None则使用原格式
        
    Returns:
        bytes: 图片的字节数据
    """
    try:
        with Image.open(image_path) as img:
            buffer = io.BytesIO()
            # 如果没有指定格式，使用原格式
            save_format = format or img.format
            img.save(buffer, format=save_format)
            return buffer.getvalue()
    except Exception as e:
        print(f"转换图片为字节数据失败: {e}")
        raise


def is_image_file(file_path: str) -> bool:
    """
    检查文件是否为有效的图片文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 是否为有效图片
    """
    if not os.path.exists(file_path):
        return False
    
    try:
        with Image.open(file_path) as img:
            # 尝试获取图片信息，如果成功则是有效的图片
            img.verify()
            return True
    except:
        return False


def get_image_file_size(image_path: str) -> int:
    """
    获取图片文件大小（字节）
    
    Args:
        image_path: 图片路径
        
    Returns:
        int: 文件大小（字节）
    """
    try:
        return os.path.getsize(image_path)
    except Exception:
        return 0


def calculate_optimal_quality(
    image_path: str, 
    target_size_kb: int = 500
) -> int:
    """
    计算最佳压缩质量（简单的二分搜索策略）
    
    Args:
        image_path: 图片路径
        target_size_kb: 目标大小（KB）
        
    Returns:
        int: 建议的压缩质量（1-100）
    """
    # 获取原始大小
    original_size = get_image_file_size(image_path)
    target_size = target_size_kb * 1024
    
    # 如果原始大小已经小于目标大小，无需压缩
    if original_size <= target_size:
        return 100
    
    # 简单的质量估算（基于经验公式）
    # 实际应用中可能需要使用二分搜索进行更精确的压缩质量计算
    ratio = target_size / original_size
    # 非线性映射，因为质量和文件大小不是线性关系
    quality = max(1, min(100, int(90 * ratio ** 0.5)))
    
    return quality