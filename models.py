#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
月度音乐精选系统 - 数据模型定义
定义系统中使用的所有数据结构和模型
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum
import os

class SortOrder(str, Enum):
    """排序方式枚举"""
    ASC = "asc"   # 升序
    DESC = "desc" # 降序

class SortField(str, Enum):
    """排序字段枚举"""
    UPLOAD_TIME = "upload_time"  # 上传时间
    LIKES = "likes"              # 点赞数
    DOWNLOADS = "downloads"      # 下载数
    PLAY_COUNT = "play_count"    # 播放次数
    TITLE = "title"              # 标题
    SONG_NAME = "song_name"      # 歌名

class AudioSource(str, Enum):
    """音频来源枚举"""
    BILIBILI = "bilibili"        # B站
    YOUTUBE = "youtube"          # 油管（预留）
    LOCAL = "local"              # 本地上传

class AudioRecommendation(BaseModel):
    """音频推荐数据模型"""
    
    # 基本信息
    id: str = Field(..., description="音频唯一标识符")
    title: str = Field(..., description="音频标题")
    song_name: str = Field(default="", description="歌名（用户自定义）")
    link_or_id: Optional[str] = Field(None, description="原始链接或ID")
    recommendation_text: str = Field(..., description="推荐文案")
    nickname: str = Field(..., description="分享人昵称")
    
    # 文件路径
    audio_file_path: str = Field(..., description="音频文件路径")
    cover_image_path: Optional[str] = Field(None, description="封面图片路径")
    
    # 时间信息
    upload_time: str = Field(..., description="上传时间 ISO格式")
    year_month: str = Field(..., description="年月标识 格式: YYYY_MM")
    
    # 统计信息
    likes: int = Field(default=0, description="点赞数", ge=0)
    downloads: int = Field(default=0, description="下载数", ge=0)
    play_count: int = Field(default=0, description="播放次数", ge=0)
    
    # 扩展信息
    source: AudioSource = Field(default=AudioSource.BILIBILI, description="音频来源")
    duration: Optional[int] = Field(None, description="音频时长（秒）")
    file_size: Optional[int] = Field(None, description="文件大小（字节）")
    tags: List[str] = Field(default_factory=list, description="标签列表")
    
    @validator('year_month')
    def validate_year_month(cls, v):
        """验证年月格式"""
        if not v:
            return v
        try:
            # 验证格式是否为 YYYY_MM
            parts = v.split('_')
            if len(parts) != 2:
                raise ValueError("年月格式必须为 YYYY_MM")
            year, month = int(parts[0]), int(parts[1])
            if year < 2020 or year > 2100:
                raise ValueError("年份必须在 2020-2100 之间")
            if month < 1 or month > 12:
                raise ValueError("月份必须在 1-12 之间")
            return v
        except (ValueError, IndexError) as e:
            raise ValueError(f"无效的年月格式: {e}")
    
    @validator('upload_time')
    def validate_upload_time(cls, v):
        """验证上传时间格式"""
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
            return v
        except ValueError:
            raise ValueError("上传时间必须为有效的ISO格式")
    
    @validator('song_name')
    def validate_song_name(cls, v):
        """验证歌名格式"""
        if v is None:
            return ""
        return str(v).strip()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式，用于JSON序列化"""
        return {
            "id": self.id,
            "title": self.title,
            "song_name": self.song_name,
            "link_or_id": self.link_or_id,
            "recommendation_text": self.recommendation_text,
            "nickname": self.nickname,
            "audio_file_path": self.audio_file_path,
            "cover_image_path": self.cover_image_path,
            "upload_time": self.upload_time,
            "year_month": self.year_month,
            "likes": self.likes,
            "downloads": self.downloads,
            "play_count": self.play_count,
            "source": self.source.value,
            "duration": self.duration,
            "file_size": self.file_size,
            "tags": self.tags
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AudioRecommendation':
        """从字典创建实例"""
        # 处理可能的None值和类型转换
        processed_data = data.copy()
        
        # 确保必需字段存在
        required_fields = ["id", "title", "recommendation_text", "nickname", 
                          "audio_file_path", "upload_time", "year_month"]
        for field in required_fields:
            if field not in processed_data or processed_data[field] is None:
                if field in ["likes", "downloads", "play_count"]:
                    processed_data[field] = 0
                elif field == "tags":
                    processed_data[field] = []
                elif field == "song_name":
                    processed_data[field] = ""
                elif field in ["id", "title", "recommendation_text", "nickname", 
                              "audio_file_path", "upload_time", "year_month"]:
                    raise ValueError(f"必需字段 {field} 不能为空")
        
        # 处理新增字段的向后兼容性
        if "song_name" not in processed_data:
            processed_data["song_name"] = processed_data.get("title", "")
        
        if "play_count" not in processed_data:
            processed_data["play_count"] = 0
        
        # 处理枚举类型
        if "source" in processed_data and isinstance(processed_data["source"], str):
            try:
                processed_data["source"] = AudioSource(processed_data["source"])
            except ValueError:
                processed_data["source"] = AudioSource.BILIBILI
        
        return cls(**processed_data)

class AudioSubmissionRequest(BaseModel):
    """音频提交请求模型"""
    
    link_or_id: Optional[str] = Field(None, description="B站链接或BV号")
    song_name: str = Field(default="", description="歌名", max_length=100)
    recommendation_text: str = Field(..., description="推荐文案", min_length=1, max_length=500)
    nickname: str = Field(..., description="分享人昵称", min_length=1, max_length=50)
    tags: Optional[List[str]] = Field(default_factory=list, description="标签列表")
    
    @validator('recommendation_text')
    def validate_recommendation_text(cls, v):
        """验证推荐文案"""
        if not v or not v.strip():
            raise ValueError("推荐文案不能为空")
        if len(v.strip()) > 500:
            raise ValueError("推荐文案不能超过500个字符")
        return v.strip()
    
    @validator('nickname')
    def validate_nickname(cls, v):
        """验证昵称"""
        if not v or not v.strip():
            raise ValueError("昵称不能为空")
        if len(v.strip()) > 50:
            raise ValueError("昵称不能超过50个字符")
        return v.strip()
    
    @validator('song_name')
    def validate_song_name(cls, v):
        """验证歌名"""
        if v is None:
            return ""
        v = str(v).strip()
        if len(v) > 100:
            raise ValueError("歌名不能超过100个字符")
        return v

class AudioListRequest(BaseModel):
    """音频列表请求模型"""
    
    year_month: Optional[str] = Field(None, description="年月筛选 格式: YYYY_MM")
    sort_by: SortField = Field(default=SortField.UPLOAD_TIME, description="排序字段")
    sort_order: SortOrder = Field(default=SortOrder.DESC, description="排序方式")
    page: int = Field(default=1, description="页码", ge=1)
    page_size: int = Field(default=20, description="每页数量", ge=1, le=100)
    search_keyword: Optional[str] = Field(None, description="搜索关键词")
    
    @validator('year_month')
    def validate_year_month(cls, v):
        """验证年月格式"""
        if not v:
            return v
        try:
            parts = v.split('_')
            if len(parts) != 2:
                raise ValueError("年月格式必须为 YYYY_MM")
            year, month = int(parts[0]), int(parts[1])
            if year < 2020 or year > 2100:
                raise ValueError("年份必须在 2020-2100 之间")
            if month < 1 or month > 12:
                raise ValueError("月份必须在 1-12 之间")
            return v
        except (ValueError, IndexError) as e:
            raise ValueError(f"无效的年月格式: {e}")

class AudioListResponse(BaseModel):
    """音频列表响应模型"""
    
    success: bool = Field(..., description="请求是否成功")
    message: Optional[str] = Field(None, description="响应消息")
    data: List[AudioRecommendation] = Field(default_factory=list, description="音频数据列表")
    total: int = Field(default=0, description="总数量")
    page: int = Field(default=1, description="当前页码")
    page_size: int = Field(default=20, description="每页数量")
    total_pages: int = Field(default=0, description="总页数")
    year_month: Optional[str] = Field(None, description="当前筛选的年月")
    available_months: List[str] = Field(default_factory=list, description="可用的年月列表")

class AudioActionResponse(BaseModel):
    """音频操作响应模型（点赞、下载、播放等）"""
    
    success: bool = Field(..., description="操作是否成功")
    message: str = Field(..., description="响应消息")
    audio_id: Optional[str] = Field(None, description="音频ID")
    new_count: Optional[int] = Field(None, description="新的计数值")

class DownloadResult(BaseModel):
    """音频下载结果模型"""
    
    success: bool = Field(..., description="下载是否成功")
    audio_path: Optional[str] = Field(None, description="音频文件路径")
    title: Optional[str] = Field(None, description="音频标题")
    duration: Optional[int] = Field(None, description="音频时长（秒）")
    file_size: Optional[int] = Field(None, description="文件大小（字节）")
    error: Optional[str] = Field(None, description="错误信息")

class MonthStatistics(BaseModel):
    """月度统计模型"""
    
    year_month: str = Field(..., description="年月标识")
    total_audios: int = Field(default=0, description="音频总数")
    total_likes: int = Field(default=0, description="总点赞数")
    total_downloads: int = Field(default=0, description="总下载数")
    total_plays: int = Field(default=0, description="总播放数")
    top_audio: Optional[AudioRecommendation] = Field(None, description="最热门音频")
    active_users: int = Field(default=0, description="活跃用户数")

class SystemStatus(BaseModel):
    """系统状态模型"""
    
    status: str = Field(..., description="系统状态")
    version: str = Field(..., description="系统版本")
    total_audios: int = Field(default=0, description="音频总数")
    total_users: int = Field(default=0, description="用户总数")
    total_plays: int = Field(default=0, description="总播放数")
    disk_usage: Dict[str, Any] = Field(default_factory=dict, description="磁盘使用情况")
    last_update: str = Field(..., description="最后更新时间")

class ErrorResponse(BaseModel):
    """错误响应模型"""
    
    success: bool = Field(default=False, description="请求是否成功")
    error_code: str = Field(..., description="错误代码")
    error_message: str = Field(..., description="错误消息")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    timestamp: str = Field(..., description="错误发生时间")

# 常用的响应模板
class ResponseTemplates:
    """常用响应模板"""
    
    @staticmethod
    def success(message: str = "操作成功", data: Any = None) -> Dict[str, Any]:
        """成功响应模板"""
        response = {
            "success": True,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        if data is not None:
            response["data"] = data
        return response
    
    @staticmethod
    def error(message: str = "操作失败", error_code: str = "UNKNOWN_ERROR", 
              details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """错误响应模板"""
        response = {
            "success": False,
            "error_code": error_code,
            "error_message": message,
            "timestamp": datetime.now().isoformat()
        }
        if details:
            response["details"] = details
        return response

# 数据验证工具函数
class DataValidator:
    """数据验证工具类"""
    
    @staticmethod
    def is_valid_bv_id(bv_id: str) -> bool:
        """验证BV号格式是否正确"""
        if not bv_id or not isinstance(bv_id, str):
            return False
        return bv_id.startswith("BV") and len(bv_id) >= 12
    
    @staticmethod
    def is_valid_year_month(year_month: str) -> bool:
        """验证年月格式是否正确"""
        if not year_month or not isinstance(year_month, str):
            return False
        try:
            parts = year_month.split('_')
            if len(parts) != 2:
                return False
            year, month = int(parts[0]), int(parts[1])
            return 2020 <= year <= 2100 and 1 <= month <= 12
        except (ValueError, IndexError):
            return False
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """清理文件名，移除非法字符"""
        import re
        if not filename:
            return "untitled"
        
        # 移除或替换非法字符
        illegal_chars = r'[<>:"/\\|?*]'
        filename = re.sub(illegal_chars, '_', filename)
        
        # 移除前后空格和点号
        filename = filename.strip(' .')
        
        # 限制长度
        if len(filename) > 100:
            filename = filename[:100]
        
        return filename or "untitled"

# 配置常量
class Config:
    """系统配置常量"""
    
    # 文件路径配置
    DATA_DIR = "data"
    AUDIO_DIR = "audio_files"
    UPLOAD_DIR = "uploads"
    STATIC_DIR = "static"
    
    # 数据库文件
    DATABASE_FILE = "data/user_data.json"
    
    # 文件大小限制（字节）
    MAX_AUDIO_SIZE = 100 * 1024 * 1024  # 100MB
    MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10MB
    
    # 支持的文件格式
    SUPPORTED_AUDIO_FORMATS = [".mp3", ".wav", ".m4a", ".flac", ".aac"]
    SUPPORTED_IMAGE_FORMATS = [".jpg", ".jpeg", ".png", ".gif", ".webp"]
    
    # 分页配置
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100
    
    # BBDown 配置
    BBDOWN_EXECUTABLE = "BBDown"
    FFMPEG_EXECUTABLE = "ffmpeg"

if __name__ == "__main__":
    # 测试数据模型
    print("🧪 测试数据模型...")
    
    # 测试音频推荐模型
    try:
        test_recommendation = AudioRecommendation(
            id="test-123",
            title="测试音频",
            song_name="测试歌名",
            recommendation_text="这是一个测试音频",
            nickname="测试用户",
            audio_file_path="/path/to/audio.wav",
            upload_time=datetime.now().isoformat(),
            year_month="2024_08",
            play_count=10
        )
        print("✅ AudioRecommendation 模型测试通过")
        print(f"   转换为字典: {test_recommendation.to_dict()}")
        
    except Exception as e:
        print(f"❌ AudioRecommendation 模型测试失败: {e}")
    
    # 测试数据验证
    validator = DataValidator()
    print(f"✅ BV号验证测试: {validator.is_valid_bv_id('BV1234567890')}")
    print(f"✅ 年月验证测试: {validator.is_valid_year_month('2024_08')}")
    print(f"✅ 文件名清理测试: {validator.sanitize_filename('测试<文件>名.mp3')}")
    
    print("🎉 所有模型测试完成")
