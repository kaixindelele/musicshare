#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
月度音乐精选系统 - 工具函数模块
提供系统中常用的工具函数和辅助功能
包括时间处理、文件操作、字符串处理等
"""

import os
import re
import hashlib
import mimetypes
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
import logging

# 配置日志
logger = logging.getLogger(__name__)

class TimeUtils:
    """时间处理工具类"""
    
    @staticmethod
    def format_upload_time(time_string: str) -> str:
        """
        格式化上传时间为友好显示
        
        Args:
            time_string: ISO格式时间字符串
            
        Returns:
            str: 友好的时间显示
        """
        try:
            # 解析时间字符串
            upload_time = datetime.fromisoformat(time_string.replace('Z', '+00:00'))
            now = datetime.now(upload_time.tzinfo) if upload_time.tzinfo else datetime.now()
            
            # 计算时间差
            time_diff = now - upload_time
            
            # 根据时间差返回不同格式
            if time_diff.total_seconds() < 60:
                return "刚刚"
            elif time_diff.total_seconds() < 3600:
                minutes = int(time_diff.total_seconds() / 60)
                return f"{minutes}分钟前"
            elif time_diff.total_seconds() < 86400:
                hours = int(time_diff.total_seconds() / 3600)
                return f"{hours}小时前"
            elif time_diff.days == 1:
                return "昨天"
            elif time_diff.days < 7:
                return f"{time_diff.days}天前"
            elif time_diff.days < 30:
                weeks = time_diff.days // 7
                return f"{weeks}周前"
            else:
                return upload_time.strftime("%Y年%m月%d日")
                
        except Exception as e:
            logger.warning(f"⚠️ 时间格式化失败: {e}")
            return "未知时间"
    
    @staticmethod
    def format_duration(seconds: Optional[int]) -> str:
        """
        格式化音频时长
        
        Args:
            seconds: 时长（秒）
            
        Returns:
            str: 格式化的时长 (HH:MM:SS 或 MM:SS)
        """
        if not seconds or seconds <= 0:
            return "00:00"
        
        try:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            secs = seconds % 60
            
            if hours > 0:
                return f"{hours:02d}:{minutes:02d}:{secs:02d}"
            else:
                return f"{minutes:02d}:{secs:02d}"
                
        except Exception as e:
            logger.warning(f"⚠️ 时长格式化失败: {e}")
            return "00:00"
    
    @staticmethod
    def get_current_year_month() -> str:
        """
        获取当前年月标识
        
        Returns:
            str: 格式为 YYYY_MM 的年月标识
        """
        return datetime.now().strftime("%Y_%m")
    
    @staticmethod
    def parse_year_month(year_month: str) -> Optional[datetime]:
        """
        解析年月标识为datetime对象
        
        Args:
            year_month: 年月标识 (YYYY_MM)
            
        Returns:
            Optional[datetime]: 对应的datetime对象
        """
        try:
            year, month = year_month.split('_')
            return datetime(int(year), int(month), 1)
        except Exception as e:
            logger.warning(f"⚠️ 年月解析失败: {e}")
            return None
    
    @staticmethod
    def format_month_display(year_month: str) -> str:
        """
        格式化年月显示
        
        Args:
            year_month: 年月标识 (YYYY_MM)
            
        Returns:
            str: 友好的月份显示
        """
        try:
            year, month = year_month.split('_')
            return f"{year}年{int(month)}月"
        except Exception as e:
            logger.warning(f"⚠️ 月份显示格式化失败: {e}")
            return year_month

class FileUtils:
    """文件处理工具类"""
    
    @staticmethod
    def format_file_size(size_bytes: Optional[int]) -> str:
        """
        格式化文件大小
        
        Args:
            size_bytes: 文件大小（字节）
            
        Returns:
            str: 格式化的文件大小
        """
        if not size_bytes or size_bytes <= 0:
            return "0 B"
        
        try:
            # 定义单位
            units = ['B', 'KB', 'MB', 'GB', 'TB']
            
            # 计算合适的单位
            unit_index = 0
            size = float(size_bytes)
            
            while size >= 1024 and unit_index < len(units) - 1:
                size /= 1024
                unit_index += 1
            
            # 格式化显示
            if unit_index == 0:
                return f"{int(size)} {units[unit_index]}"
            else:
                return f"{size:.1f} {units[unit_index]}"
                
        except Exception as e:
            logger.warning(f"⚠️ 文件大小格式化失败: {e}")
            return "未知大小"
    
    @staticmethod
    def get_file_size(file_path: str) -> int:
        """
        获取文件大小
        
        Args:
            file_path: 文件路径
            
        Returns:
            int: 文件大小（字节）
        """
        try:
            return os.path.getsize(file_path)
        except Exception as e:
            logger.warning(f"⚠️ 获取文件大小失败: {e}")
            return 0
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        清理文件名，移除非法字符
        
        Args:
            filename: 原始文件名
            
        Returns:
            str: 清理后的文件名
        """
        if not filename:
            return "untitled"
        
        try:
            # 移除或替换非法字符
            illegal_chars = r'[<>:"/\\|?*\x00-\x1f]'
            cleaned = re.sub(illegal_chars, '_', filename)
            
            # 移除前后空格和点号
            cleaned = cleaned.strip(' .')
            
            # 限制长度
            if len(cleaned) > 100:
                name, ext = os.path.splitext(cleaned)
                max_name_length = 100 - len(ext)
                cleaned = name[:max_name_length] + ext
            
            return cleaned or "untitled"
            
        except Exception as e:
            logger.warning(f"⚠️ 文件名清理失败: {e}")
            return "untitled"
    
    @staticmethod
    def get_safe_path(base_dir: str, filename: str) -> str:
        """
        获取安全的文件路径，防止路径遍历攻击
        
        Args:
            base_dir: 基础目录
            filename: 文件名
            
        Returns:
            str: 安全的文件路径
        """
        try:
            # 清理文件名
            safe_filename = FileUtils.sanitize_filename(filename)
            
            # 构建路径
            base_path = Path(base_dir).resolve()
            file_path = (base_path / safe_filename).resolve()
            
            # 检查路径是否在基础目录内
            if not str(file_path).startswith(str(base_path)):
                raise ValueError("路径遍历攻击检测")
            
            return str(file_path)
            
        except Exception as e:
            logger.error(f"❌ 获取安全路径失败: {e}")
            return os.path.join(base_dir, "safe_file")
    
    @staticmethod
    def ensure_directory(directory: str) -> bool:
        """
        确保目录存在，如果不存在则创建
        
        Args:
            directory: 目录路径
            
        Returns:
            bool: 操作是否成功
        """
        try:
            Path(directory).mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"❌ 创建目录失败: {e}")
            return False
    
    @staticmethod
    def is_valid_audio_file(file_path: str) -> Tuple[bool, str]:
        """
        验证是否为有效的音频文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                return False, "文件不存在"
            
            # 检查文件大小
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                return False, "文件为空"
            
            # 检查文件扩展名
            valid_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg']
            file_ext = Path(file_path).suffix.lower()
            if file_ext not in valid_extensions:
                return False, f"不支持的音频格式: {file_ext}"
            
            # 检查MIME类型
            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type and not mime_type.startswith('audio/'):
                return False, f"MIME类型不是音频: {mime_type}"
            
            return True, "文件有效"
            
        except Exception as e:
            return False, f"验证文件时发生错误: {str(e)}"
    
    @staticmethod
    def get_file_hash(file_path: str) -> Optional[str]:
        """
        计算文件的MD5哈希值
        
        Args:
            file_path: 文件路径
            
        Returns:
            Optional[str]: 文件的MD5哈希值
        """
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.warning(f"⚠️ 计算文件哈希失败: {e}")
            return None

class StringUtils:
    """字符串处理工具类"""
    
    @staticmethod
    def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
        """
        截断文本到指定长度
        
        Args:
            text: 原始文本
            max_length: 最大长度
            suffix: 截断后缀
            
        Returns:
            str: 截断后的文本
        """
        if not text:
            return ""
        
        if len(text) <= max_length:
            return text
        
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def clean_text(text: str) -> str:
        """
        清理文本，移除多余空格和特殊字符
        
        Args:
            text: 原始文本
            
        Returns:
            str: 清理后的文本
        """
        if not text:
            return ""
        
        try:
            # 移除多余空格
            cleaned = re.sub(r'\s+', ' ', text.strip())
            
            # 移除控制字符
            cleaned = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', cleaned)
            
            return cleaned
            
        except Exception as e:
            logger.warning(f"⚠️ 文本清理失败: {e}")
            return text
    
    @staticmethod
    def extract_tags(tag_string: str) -> List[str]:
        """
        从标签字符串中提取标签列表
        
        Args:
            tag_string: 标签字符串，用逗号分隔
            
        Returns:
            List[str]: 标签列表
        """
        if not tag_string:
            return []
        
        try:
            # 分割标签
            tags = [tag.strip() for tag in tag_string.split(',')]
            
            # 过滤空标签和重复标签
            tags = list(dict.fromkeys([tag for tag in tags if tag]))
            
            # 限制标签长度和数量
            tags = [tag[:20] for tag in tags[:10]]
            
            return tags
            
        except Exception as e:
            logger.warning(f"⚠️ 标签提取失败: {e}")
            return []
    
    @staticmethod
    def validate_nickname(nickname: str) -> Tuple[bool, str]:
        """
        验证昵称格式
        
        Args:
            nickname: 昵称
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not nickname or not nickname.strip():
            return False, "昵称不能为空"
        
        nickname = nickname.strip()
        
        if len(nickname) < 2:
            return False, "昵称至少需要2个字符"
        
        if len(nickname) > 20:
            return False, "昵称不能超过20个字符"
        
        # 检查是否包含非法字符
        if re.search(r'[<>:"/\\|?*\x00-\x1f]', nickname):
            return False, "昵称包含非法字符"
        
        return True, "昵称有效"

class ValidationUtils:
    """验证工具类"""
    
    @staticmethod
    def is_valid_bv_id(bv_id: str) -> bool:
        """
        验证B站BV号格式
        
        Args:
            bv_id: BV号
            
        Returns:
            bool: 是否有效
        """
        if not bv_id:
            return False
        
        # BV号格式：BV + 10位字符（数字和大小写字母）
        pattern = r'^BV[0-9A-Za-z]{10}$'
        return bool(re.match(pattern, bv_id))
    
    @staticmethod
    def is_valid_url(url: str) -> bool:
        """
        验证URL格式
        
        Args:
            url: URL字符串
            
        Returns:
            bool: 是否有效
        """
        if not url:
            return False
        
        # 简单的URL格式验证
        url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        return bool(re.match(url_pattern, url))
    
    @staticmethod
    def extract_bv_from_url(url: str) -> Optional[str]:
        """
        从B站URL中提取BV号
        
        Args:
            url: B站URL
            
        Returns:
            Optional[str]: 提取的BV号
        """
        if not url:
            return None
        
        try:
            # 匹配BV号
            bv_pattern = r'BV[0-9A-Za-z]{10}'
            match = re.search(bv_pattern, url)
            
            if match:
                return match.group()
            
            return None
            
        except Exception as e:
            logger.warning(f"⚠️ 从URL提取BV号失败: {e}")
            return None

class SystemUtils:
    """系统工具类"""
    
    @staticmethod
    def get_disk_usage(path: str) -> Dict[str, int]:
        """
        获取磁盘使用情况
        
        Args:
            path: 路径
            
        Returns:
            Dict[str, int]: 磁盘使用信息
        """
        try:
            import shutil
            total, used, free = shutil.disk_usage(path)
            
            return {
                "total": total,
                "used": used,
                "free": free,
                "used_percent": round((used / total) * 100, 2) if total > 0 else 0
            }
            
        except Exception as e:
            logger.warning(f"⚠️ 获取磁盘使用情况失败: {e}")
            return {
                "total": 0,
                "used": 0,
                "free": 0,
                "used_percent": 0
            }
    
    @staticmethod
    def get_directory_size(directory: str) -> int:
        """
        获取目录总大小
        
        Args:
            directory: 目录路径
            
        Returns:
            int: 目录大小（字节）
        """
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(directory):
                for filename in filenames:
                    file_path = os.path.join(dirpath, filename)
                    try:
                        total_size += os.path.getsize(file_path)
                    except (OSError, FileNotFoundError):
                        continue
            
            return total_size
            
        except Exception as e:
            logger.warning(f"⚠️ 获取目录大小失败: {e}")
            return 0
    
    @staticmethod
    def cleanup_temp_files(temp_dir: str, max_age_hours: int = 24) -> int:
        """
        清理临时文件
        
        Args:
            temp_dir: 临时文件目录
            max_age_hours: 最大保留时间（小时）
            
        Returns:
            int: 清理的文件数量
        """
        try:
            if not os.path.exists(temp_dir):
                return 0
            
            current_time = datetime.now()
            max_age = timedelta(hours=max_age_hours)
            cleaned_count = 0
            
            for filename in os.listdir(temp_dir):
                file_path = os.path.join(temp_dir, filename)
                
                try:
                    # 获取文件修改时间
                    file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                    
                    # 如果文件过期则删除
                    if current_time - file_time > max_age:
                        if os.path.isfile(file_path):
                            os.remove(file_path)
                            cleaned_count += 1
                        elif os.path.isdir(file_path):
                            import shutil
                            shutil.rmtree(file_path)
                            cleaned_count += 1
                            
                except Exception as e:
                    logger.warning(f"⚠️ 清理文件失败 {file_path}: {e}")
                    continue
            
            logger.info(f"🧹 清理临时文件完成，删除 {cleaned_count} 个文件")
            return cleaned_count
            
        except Exception as e:
            logger.error(f"❌ 清理临时文件时发生错误: {e}")
            return 0

# 导出常用函数的快捷方式
format_upload_time = TimeUtils.format_upload_time
format_duration = TimeUtils.format_duration
format_file_size = FileUtils.format_file_size
sanitize_filename = FileUtils.sanitize_filename
clean_text = StringUtils.clean_text
extract_tags = StringUtils.extract_tags
is_valid_bv_id = ValidationUtils.is_valid_bv_id

if __name__ == "__main__":
    # 测试工具函数
    print("🧪 测试工具函数...")
    
    # 测试时间格式化
    test_time = datetime.now().isoformat()
    print(f"⏰ 时间格式化测试: {format_upload_time(test_time)}")
    
    # 测试时长格式化
    print(f"⏱️ 时长格式化测试: {format_duration(3661)}")  # 1小时1分1秒
    
    # 测试文件大小格式化
    print(f"💾 文件大小测试: {format_file_size(1024*1024*5)}")  # 5MB
    
    # 测试文件名清理
    test_filename = "测试<文件>名:带特殊字符.mp3"
    print(f"📁 文件名清理测试: {sanitize_filename(test_filename)}")
    
    # 测试BV号验证
    test_bv = "BV1234567890"
    print(f"🔍 BV号验证测试: {is_valid_bv_id(test_bv)}")
    
    # 测试标签提取
    test_tags = "流行, 治愈,推荐 , 经典"
    print(f"🏷️ 标签提取测试: {extract_tags(test_tags)}")
    
    # 测试磁盘使用情况
    disk_info = SystemUtils.get_disk_usage(".")
    print(f"💿 磁盘使用测试: {disk_info}")
    
    print("🎉 工具函数测试完成")
