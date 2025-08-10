"""
月度音乐精选系统 - 配置文件
包含所有系统配置项和环境变量管理
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic import BaseSettings, validator
from dotenv import load_dotenv

# 加载环境变量文件
load_dotenv()

# 项目根目录
BASE_DIR = Path(__file__).parent.absolute()


class Settings(BaseSettings):
    """系统配置类"""
    
    # ========== 基础配置 ==========
    APP_NAME: str = "月度音乐精选系统"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "一个用于分享和发现优质音乐的平台"
    DEBUG: bool = False
    
    # ========== 服务器配置 ==========
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    RELOAD: bool = False
    
    # ========== 数据库配置 ==========
    # SQLite数据库文件路径
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/data/music_selection.db"
    
    # 数据库连接池配置
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    
    # 是否显示SQL日志
    DATABASE_ECHO: bool = False
    
    # ========== 文件存储配置 ==========
    # 音频文件存储目录
    AUDIO_STORAGE_PATH: Path = BASE_DIR / "audio_files"
    
    # 临时文件目录
    TEMP_PATH: Path = BASE_DIR / "temp"
    
    # 日志文件目录
    LOG_PATH: Path = BASE_DIR / "logs"
    
    # 数据目录
    DATA_PATH: Path = BASE_DIR / "data"
    
    # 最大文件大小（字节）50MB
    MAX_FILE_SIZE: int = 50 * 1024 * 1024
    
    # 允许的音频格式
    ALLOWED_AUDIO_FORMATS: List[str] = ["mp3", "wav", "m4a", "flac", "aac", "ogg"]
    
    # 允许的MIME类型
    ALLOWED_MIME_TYPES: List[str] = [
        "audio/mpeg",
        "audio/wav", 
        "audio/mp4",
        "audio/flac",
        "audio/aac",
        "audio/ogg"
    ]
    
    # ========== B站下载配置 ==========
    # yt-dlp配置
    YTDL_FORMAT: str = "bestaudio/best"
    YTDL_EXTRACT_FLAT: bool = False
    YTDL_NO_WARNINGS: bool = True
    
    # B站下载超时时间（秒）
    BILIBILI_TIMEOUT: int = 300
    
    # 下载重试次数
    DOWNLOAD_RETRY_COUNT: int = 3
    
    # 下载并发限制
    DOWNLOAD_CONCURRENT_LIMIT: int = 3
    
    # ========== 音频处理配置 ==========
    # 音频转换格式
    AUDIO_OUTPUT_FORMAT: str = "mp3"
    
    # 音频质量（比特率）
    AUDIO_BITRATE: str = "192k"
    
    # 音频采样率
    AUDIO_SAMPLE_RATE: int = 44100
    
    # 是否标准化音量
    NORMALIZE_AUDIO: bool = True
    
    # 音频最大时长（秒）30分钟
    MAX_AUDIO_DURATION: int = 30 * 60
    
    # ========== API配置 ==========
    # API前缀
    API_PREFIX: str = "/api"
    
    # 跨域配置
    CORS_ORIGINS: List[str] = ["*"]
    CORS_METHODS: List[str] = ["*"]
    CORS_HEADERS: List[str] = ["*"]
    CORS_CREDENTIALS: bool = True
    
    # 请求限制
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # 秒
    
    # 分页配置
    DEFAULT_PAGE_SIZE: int = 10
    MAX_PAGE_SIZE: int = 100
    
    # ========== 缓存配置 ==========
    # Redis缓存（可选）
    REDIS_URL: Optional[str] = None
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    
    # 缓存过期时间（秒）
    CACHE_EXPIRE_TIME: int = 3600
    
    # 音频列表缓存时间
    AUDIO_LIST_CACHE_TIME: int = 300
    
    # 统计数据缓存时间
    STATS_CACHE_TIME: int = 1800
    
    # ========== 安全配置 ==========
    # JWT密钥（如果需要用户认证）
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    
    # JWT过期时间（小时）
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24
    
    # 密码加密算法
    PASSWORD_HASH_ALGORITHM: str = "HS256"
    
    # ========== 日志配置 ==========
    # 日志级别
    LOG_LEVEL: str = "INFO"
    
    # 日志格式
    LOG_FORMAT: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"
    
    # 日志文件轮转大小（MB）
    LOG_ROTATION_SIZE: str = "10 MB"
    
    # 日志保留时间
    LOG_RETENTION_TIME: str = "30 days"
    
    # 是否输出到控制台
    LOG_TO_CONSOLE: bool = True
    
    # 是否输出到文件
    LOG_TO_FILE: bool = True
    
    # ========== 任务队列配置 ==========
    # Celery配置（如果使用异步任务）
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # 任务超时时间（秒）
    TASK_TIMEOUT: int = 600
    
    # ========== 监控配置 ==========
    # 是否启用性能监控
    ENABLE_MONITORING: bool = False
    
    # 监控数据保留时间（天）
    MONITORING_RETENTION_DAYS: int = 7
    
    # ========== 邮件配置（可选） ==========
    # SMTP服务器配置
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True
    
    # 发件人信息
    EMAIL_FROM: Optional[str] = None
    EMAIL_FROM_NAME: Optional[str] = None
    
    # ========== 第三方服务配置 ==========
    # 音乐识别服务API（可选）
    MUSIC_RECOGNITION_API_KEY: Optional[str] = None
    
    # 内容审核服务API（可选）
    CONTENT_MODERATION_API_KEY: Optional[str] = None
    
    # ========== 功能开关 ==========
    # 是否允许B站下载
    ENABLE_BILIBILI_DOWNLOAD: bool = True
    
    # 是否允许本地上传
    ENABLE_LOCAL_UPLOAD: bool = True
    
    # 是否启用音频转换
    ENABLE_AUDIO_CONVERSION: bool = True
    
    # 是否启用内容审核
    ENABLE_CONTENT_MODERATION: bool = False
    
    # 是否启用用户认证
    ENABLE_USER_AUTH: bool = False
    
    # 是否启用评论功能
    ENABLE_COMMENTS: bool = False
    
    # 是否启用推荐算法
    ENABLE_RECOMMENDATIONS: bool = False
    
    # ========== 验证器 ==========
    @validator("AUDIO_STORAGE_PATH", "TEMP_PATH", "LOG_PATH", "DATA_PATH")
    def validate_paths(cls, v):
        """验证并创建目录路径"""
        if isinstance(v, str):
            v = Path(v)
        
        # 创建目录（如果不存在）
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    @validator("MAX_FILE_SIZE")
    def validate_file_size(cls, v):
        """验证文件大小限制"""
        if v <= 0:
            raise ValueError("文件大小限制必须大于0")
        if v > 100 * 1024 * 1024:  # 100MB
            raise ValueError("文件大小限制不能超过100MB")
        return v
    
    @validator("PORT")
    def validate_port(cls, v):
        """验证端口号"""
        if not (1 <= v <= 65535):
            raise ValueError("端口号必须在1-65535之间")
        return v
    
    @validator("LOG_LEVEL")
    def validate_log_level(cls, v):
        """验证日志级别"""
        valid_levels = ["TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"日志级别必须是以下之一: {', '.join(valid_levels)}")
        return v.upper()
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# 创建全局配置实例
settings = Settings()


class DevelopmentSettings(Settings):
    """开发环境配置"""
    DEBUG: bool = True
    RELOAD: bool = True
    LOG_LEVEL: str = "DEBUG"
    DATABASE_ECHO: bool = True
    LOG_TO_CONSOLE: bool = True
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


class ProductionSettings(Settings):
    """生产环境配置"""
    DEBUG: bool = False
    RELOAD: bool = False
    LOG_LEVEL: str = "INFO"
    DATABASE_ECHO: bool = False
    LOG_TO_FILE: bool = True
    ENABLE_MONITORING: bool = True
    
    # 生产环境安全配置
    CORS_ORIGINS: List[str] = []  # 需要根据实际域名配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-this-in-production")


class TestingSettings(Settings):
    """测试环境配置"""
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///test.db"
    LOG_LEVEL: str = "DEBUG"
    ENABLE_BILIBILI_DOWNLOAD: bool = False  # 测试时禁用外部下载


def get_settings() -> Settings:
    """根据环境变量获取对应的配置"""
    env = os.getenv("ENVIRONMENT", "development").lower()
    
    if env == "production":
        return ProductionSettings()
    elif env == "testing":
        return TestingSettings()
    else:
        return DevelopmentSettings()


# 导出配置实例
settings = get_settings()


# 配置验证函数
def validate_config():
    """验证配置的有效性"""
    errors = []
    
    # 检查必要的目录
    required_dirs = [
        settings.AUDIO_STORAGE_PATH,
        settings.TEMP_PATH,
        settings.LOG_PATH,
        settings.DATA_PATH
    ]
    
    for dir_path in required_dirs:
        if not dir_path.exists():
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                errors.append(f"无法创建目录 {dir_path}: {e}")
    
    # 检查磁盘空间（至少需要1GB可用空间）
    import shutil
    try:
        free_space = shutil.disk_usage(settings.AUDIO_STORAGE_PATH).free
        if free_space < 1024 * 1024 * 1024:  # 1GB
            errors.append("磁盘可用空间不足1GB")
    except Exception as e:
        errors.append(f"无法检查磁盘空间: {e}")
    
    # 检查端口是否可用
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((settings.HOST, settings.PORT))
        sock.close()
        if result == 0:
            errors.append(f"端口 {settings.PORT} 已被占用")
    except Exception as e:
        errors.append(f"无法检查端口可用性: {e}")
    
    if errors:
        raise ValueError("配置验证失败:\n" + "\n".join(f"- {error}" for error in errors))
    
    return True


# 打印配置信息
def print_config_info():
    """打印当前配置信息"""
    print(f"""
🎵 {settings.APP_NAME} v{settings.APP_VERSION}
📝 {settings.APP_DESCRIPTION}

🔧 运行配置:
   - 环境: {'开发' if settings.DEBUG else '生产'}
   - 主机: {settings.HOST}
   - 端口: {settings.PORT}
   - 调试: {'开启' if settings.DEBUG else '关闭'}

💾 存储配置:
   - 音频目录: {settings.AUDIO_STORAGE_PATH}
   - 临时目录: {settings.TEMP_PATH}
   - 数据目录: {settings.DATA_PATH}
   - 日志目录: {settings.LOG_PATH}

📊 功能开关:
   - B站下载: {'✅' if settings.ENABLE_BILIBILI_DOWNLOAD else '❌'}
   - 本地上传: {'✅' if settings.ENABLE_LOCAL_UPLOAD else '❌'}
   - 音频转换: {'✅' if settings.ENABLE_AUDIO_CONVERSION else '❌'}
   - 内容审核: {'✅' if settings.ENABLE_CONTENT_MODERATION else '❌'}

📝 日志配置:
   - 级别: {settings.LOG_LEVEL}
   - 控制台: {'✅' if settings.LOG_TO_CONSOLE else '❌'}
   - 文件: {'✅' if settings.LOG_TO_FILE else '❌'}
""")


if __name__ == "__main__":
    # 验证配置
    try:
        validate_config()
        print("✅ 配置验证通过")
        print_config_info()
    except Exception as e:
        print(f"❌ 配置验证失败: {e}")
