#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
月度音乐精选系统 - 音频处理模块
集成B站视频下载功能，支持音频提取和格式转换
基于原有的 BBDown 下载脚本进行封装和优化
"""

import os
import re
import json
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
import logging

from models import DownloadResult, AudioSource

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 配置常量
class Config:
    """系统配置常量"""
    
    # BBDown 配置 - 使用相对路径或系统PATH中的可执行文件
    BBDOWN_EXECUTABLE = "./BBDown" if os.path.exists("./BBDown") else "BBDown"
    FFMPEG_EXECUTABLE = "ffmpeg"
    
    # 文件大小限制（字节）
    MAX_AUDIO_SIZE = 100 * 1024 * 1024  # 100MB
    MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10MB
    
    # 支持的文件格式
    SUPPORTED_AUDIO_FORMATS = [".mp3", ".wav", ".m4a", ".flac", ".aac"]
    SUPPORTED_IMAGE_FORMATS = [".jpg", ".jpeg", ".png", ".gif", ".webp"]

class AudioProcessor:
    """音频处理器类，负责音频下载、转换和处理"""
    
    def __init__(self):
        """初始化音频处理器"""
                # 根据系统自动选择可执行文件名
        self.bbdown_path = Config.BBDOWN_EXECUTABLE
        self.ffmpeg_path = Config.FFMPEG_EXECUTABLE
        
        # 检查必要工具是否可用
        self._check_dependencies()
        
        logger.info("🎵 音频处理器初始化完成")
    
    def _check_dependencies(self) -> None:
        """检查依赖工具是否可用"""
        try:
            # 检查 BBDown
            result = subprocess.run([self.bbdown_path, "--help"], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info("✅ BBDown 可用")
            else:
                logger.warning("⚠️ BBDown 可能未正确安装或配置")
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            logger.warning(f"⚠️ BBDown 不可用，B站下载功能将被禁用: {e}")
            
        try:
            # 检查 FFmpeg
            result = subprocess.run([self.ffmpeg_path, "-version"], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info("✅ FFmpeg 可用")
            else:
                logger.warning("⚠️ FFmpeg 可能未正确安装或配置")
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            logger.warning(f"⚠️ FFmpeg 不可用，音频转换功能将被禁用: {e}")
    
    def extract_bv_id(self, link_or_id: str) -> Optional[str]:
        """
        从B站链接或直接输入中提取BV号
        支持格式：
        - BV1234567890
        - https://www.bilibili.com/video/BV1234567890
        - https://b23.tv/xxxxx (短链接需要解析)
        """
        if not link_or_id:
            return None
            
        link_or_id = link_or_id.strip()
        logger.info(f"🔍 提取BV号: {link_or_id}")
        
        # 直接是BV号的情况
        if link_or_id.startswith("BV") and len(link_or_id) >= 12:
            bv_id = link_or_id[:12]  # BV号固定12位
            logger.info(f"✅ 直接BV号: {bv_id}")
            return bv_id
        
        # 从完整链接提取BV号
        if "bilibili.com/video/" in link_or_id:
            try:
                # 使用正则表达式提取BV号
                bv_pattern = r'BV[0-9A-Za-z]{10}'
                match = re.search(bv_pattern, link_or_id)
                if match:
                    bv_id = match.group()
                    logger.info(f"✅ 从链接提取BV号: {bv_id}")
                    return bv_id
            except Exception as e:
                logger.error(f"❌ 从链接提取BV号失败: {e}")
        
        # 处理短链接 b23.tv (需要解析重定向)
        if "b23.tv" in link_or_id:
            try:
                bv_id = self._resolve_short_link(link_or_id)
                if bv_id:
                    logger.info(f"✅ 从短链接解析BV号: {bv_id}")
                    return bv_id
            except Exception as e:
                logger.error(f"❌ 短链接解析失败: {e}")
        
        logger.warning(f"⚠️ 无法提取有效的BV号: {link_or_id}")
        return None
    
    def _resolve_short_link(self, short_url: str) -> Optional[str]:
        """解析B站短链接获取真实BV号"""
        try:
            import requests
            # 发送HEAD请求获取重定向地址
            response = requests.head(short_url, allow_redirects=True, timeout=10)
            final_url = response.url
            
            # 从重定向后的URL提取BV号
            return self.extract_bv_id(final_url)
        except Exception as e:
            logger.error(f"❌ 短链接解析失败: {e}")
            return None
    
    def get_video_info(self, bv_id: str) -> Dict[str, Any]:
        """
        获取B站视频信息
        返回标题、时长等基本信息
        """
        logger.info(f"📋 获取视频信息: {bv_id}")
        
        try:
            # 使用BBDown的信息获取功能 - 修复参数名
            cmd = [self.bbdown_path, bv_id, "--only-show-info"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                # 解析BBDown的输出信息
                info = self._parse_bbdown_info(result.stdout)
                logger.info(f"✅ 视频信息获取成功: {info.get('title', 'Unknown')}")
                return info
            else:
                logger.error(f"❌ BBDown获取信息失败: {result.stderr}")
                return {"error": f"获取视频信息失败: {result.stderr}"}
                
        except subprocess.TimeoutExpired:
            logger.error("❌ 获取视频信息超时")
            return {"error": "获取视频信息超时"}
        except FileNotFoundError:
            logger.error("❌ BBDown 不可用")
            return {"error": "BBDown 工具不可用，请检查是否正确安装"}
        except Exception as e:
            logger.error(f"❌ 获取视频信息异常: {e}")
            return {"error": f"获取视频信息失败: {str(e)}"}

    
    def _parse_bbdown_info(self, output: str) -> Dict[str, Any]:
        """解析BBDown的信息输出"""
        info = {}
        try:
            lines = output.split('\n')
            for line in lines:
                line = line.strip()
                if '标题:' in line or 'Title:' in line:
                    info['title'] = line.split(':', 1)[1].strip()
                elif '时长:' in line or 'Duration:' in line:
                    info['duration'] = line.split(':', 1)[1].strip()
                elif '上传者:' in line or 'Uploader:' in line:
                    info['uploader'] = line.split(':', 1)[1].strip()
        except Exception as e:
            logger.warning(f"⚠️ 解析视频信息失败: {e}")
        
        return info
    
    def download_bilibili_audio(self, bv_id: str, output_dir: str) -> DownloadResult:
        """
        下载B站视频音频并转换为WAV格式
        
        Args:
            bv_id: B站视频BV号
            output_dir: 输出目录
            
        Returns:
            DownloadResult: 下载结果信息
        """
        logger.info(f"🎵 开始下载B站音频: {bv_id}")
        
        # 验证BV号格式
        if not bv_id or not bv_id.startswith("BV") or len(bv_id) < 12:
            error_msg = f"无效的BV号格式: {bv_id}"
            logger.error(f"❌ {error_msg}")
            return DownloadResult(success=False, error=error_msg)
        
        # 检查BBDown是否可用
        try:
            subprocess.run([self.bbdown_path, "--help"], 
                          capture_output=True, text=True, timeout=5)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            error_msg = "BBDown 工具不可用，请检查是否正确安装"
            logger.error(f"❌ {error_msg}")
            return DownloadResult(success=False, error=error_msg)
        
        # 确保输出目录存在
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 创建临时工作目录
        with tempfile.TemporaryDirectory(prefix="bbdown_") as temp_dir:
            try:
                # 步骤1: 下载音频文件
                audio_file_path = self._download_audio_with_bbdown(bv_id, temp_dir)
                if not audio_file_path:
                    return DownloadResult(success=False, error="BBDown下载失败")
                
                # 步骤2: 获取音频信息
                audio_info = self._get_audio_info(audio_file_path)
                
                # 步骤3: 转换为WAV格式
                wav_file_path = self._convert_to_wav(audio_file_path, output_path, bv_id)
                if not wav_file_path:
                    return DownloadResult(success=False, error="音频格式转换失败")
                
                # 步骤4: 获取视频标题
                video_info = self.get_video_info(bv_id)
                title = video_info.get('title', bv_id)
                
                # 获取最终文件信息
                final_file_size = os.path.getsize(wav_file_path) if os.path.exists(wav_file_path) else 0
                
                logger.info(f"✅ 音频下载完成: {wav_file_path}")
                
                return DownloadResult(
                    success=True,
                    audio_path=str(wav_file_path),
                    title=title,
                    duration=audio_info.get('duration'),
                    file_size=final_file_size
                )
                
            except Exception as e:
                error_msg = f"下载过程中发生错误: {str(e)}"
                logger.error(f"❌ {error_msg}")
                return DownloadResult(success=False, error=error_msg)
    
    def _download_audio_with_bbdown(self, bv_id: str, work_dir: str) -> Optional[str]:
        """使用BBDown下载音频文件"""
        logger.info(f"📥 使用BBDown下载音频: {bv_id}")
        
        try:
            # BBDown下载命令 - 修复参数
            cmd = [
                self.bbdown_path, bv_id,
                "--audio-only",                    # 仅下载音频
                "--encoding-priority", "aac,m4a",  # 音频编码优先级
                "-F", "<bvid>",                    # 文件名格式
                "--work-dir", work_dir             # 工作目录
            ]
            
            logger.info(f"🔧 执行命令: {' '.join(cmd)}")
            
            # 执行下载
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                # 查找下载的音频文件
                audio_file = self._find_downloaded_audio(work_dir, bv_id)
                if audio_file:
                    logger.info(f"✅ BBDown下载成功: {audio_file}")
                    return audio_file
                else:
                    logger.error("❌ 未找到下载的音频文件")
                    return None
            else:
                logger.error(f"❌ BBDown执行失败: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("❌ BBDown下载超时")
            return None
        except Exception as e:
            logger.error(f"❌ BBDown下载异常: {e}")
            return None

    
    def _find_downloaded_audio(self, work_dir: str, bv_id: str) -> Optional[str]:
        """在工作目录中查找下载的音频文件"""
        work_path = Path(work_dir)
        
        # 可能的文件名模式
        patterns = [
            f"{bv_id}.m4a",
            f"{bv_id}.mp3",
            f"{bv_id}.aac",
        ]
        
        # 按模式查找
        for pattern in patterns:
            file_path = work_path / pattern
            if file_path.exists():
                return str(file_path)
        
        # 如果按模式找不到，遍历目录查找音频文件
        for file_path in work_path.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in ['.m4a', '.mp3', '.aac', '.wav']:
                logger.info(f"🔍 找到音频文件: {file_path}")
                return str(file_path)
        
        return None
    
    def _get_audio_info(self, audio_file_path: str) -> Dict[str, Any]:
        """获取音频文件信息"""
        try:
            cmd = [
                self.ffmpeg_path, "-i", audio_file_path,
                "-f", "null", "-"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            # 解析ffmpeg输出获取时长等信息
            info = {}
            if result.stderr:
                # 从stderr中提取时长信息
                duration_match = re.search(r'Duration: (\d{2}):(\d{2}):(\d{2})', result.stderr)
                if duration_match:
                    hours, minutes, seconds = map(int, duration_match.groups())
                    total_seconds = hours * 3600 + minutes * 60 + seconds
                    info['duration'] = total_seconds
            
            return info
            
        except Exception as e:
            logger.warning(f"⚠️ 获取音频信息失败: {e}")
            return {}
    
    def _convert_to_wav(self, input_file: str, output_dir: Path, bv_id: str) -> Optional[str]:
        """将音频文件转换为WAV格式"""
        logger.info(f"🔄 转换音频格式: {input_file}")
        
        try:
            # 检查FFmpeg是否可用
            subprocess.run([self.ffmpeg_path, "-version"], 
                          capture_output=True, text=True, timeout=5)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            logger.warning("⚠️ FFmpeg 不可用，跳过音频转换")
            # 如果FFmpeg不可用，直接复制原文件
            output_file = output_dir / f"{bv_id}.m4a"
            shutil.copy2(input_file, output_file)
            return str(output_file)
        
        try:
            # 生成输出文件路径
            output_file = output_dir / f"{bv_id}.wav"
            
            # FFmpeg转换命令
            cmd = [
                self.ffmpeg_path, "-y",      # 覆盖输出文件
                "-i", input_file,            # 输入文件
                "-ar", "16000",              # 采样率 16kHz
                "-ac", "1",                  # 单声道
                "-acodec", "pcm_s16le",      # 编码格式
                str(output_file)             # 输出文件
            ]
            
            logger.info(f"🔧 执行转换命令: {' '.join(cmd)}")
            
            # 执行转换
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0 and output_file.exists():
                logger.info(f"✅ 音频转换成功: {output_file}")
                return str(output_file)
            else:
                logger.error(f"❌ 音频转换失败: {result.stderr}")
                # 转换失败时，复制原文件
                fallback_file = output_dir / f"{bv_id}.m4a"
                shutil.copy2(input_file, fallback_file)
                logger.info(f"📁 使用原始文件: {fallback_file}")
                return str(fallback_file)
                
        except subprocess.TimeoutExpired:
            logger.error("❌ 音频转换超时")
            return None
        except Exception as e:
            logger.error(f"❌ 音频转换异常: {e}")
            return None
    
    def process_local_audio(self, input_file_path: str, output_dir: str, 
                          target_filename: str) -> DownloadResult:
        """
        处理本地上传的音频文件
        转换为标准格式并移动到指定目录
        """
        logger.info(f"📁 处理本地音频: {input_file_path}")
        
        try:
            input_path = Path(input_file_path)
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            # 检查输入文件是否存在
            if not input_path.exists():
                return DownloadResult(success=False, error="输入文件不存在")
            
            # 获取文件信息
            file_size = input_path.stat().st_size
            audio_info = self._get_audio_info(str(input_path))
            
            # 生成输出文件路径
            output_file = output_path / f"{target_filename}.wav"
            
            # 转换为WAV格式
            if input_path.suffix.lower() == '.wav':
                # 如果已经是WAV格式，直接复制
                shutil.copy2(input_path, output_file)
                logger.info(f"✅ WAV文件直接复制: {output_file}")
            else:
                # 转换为WAV格式
                converted_file = self._convert_to_wav(str(input_path), output_path, target_filename)
                if not converted_file:
                    return DownloadResult(success=False, error="音频格式转换失败")
                output_file = Path(converted_file)
            
            # 获取最终文件大小
            final_file_size = output_file.stat().st_size
            
            logger.info(f"✅ 本地音频处理完成: {output_file}")
            
            return DownloadResult(
                success=True,
                audio_path=str(output_file),
                title=input_path.stem,  # 使用原文件名作为标题
                duration=audio_info.get('duration'),
                file_size=final_file_size
            )
            
        except Exception as e:
            error_msg = f"处理本地音频时发生错误: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return DownloadResult(success=False, error=error_msg)
    
    def validate_audio_file(self, file_path: str) -> Tuple[bool, str]:
        """
        验证音频文件是否有效
        
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        try:
            file_path_obj = Path(file_path)
            
            # 检查文件是否存在
            if not file_path_obj.exists():
                return False, "文件不存在"
            
            # 检查文件大小
            file_size = file_path_obj.stat().st_size
            if file_size == 0:
                return False, "文件为空"
            if file_size > Config.MAX_AUDIO_SIZE:
                return False, f"文件过大，超过{Config.MAX_AUDIO_SIZE // (1024*1024)}MB限制"
            
            # 检查文件格式
            if file_path_obj.suffix.lower() not in Config.SUPPORTED_AUDIO_FORMATS:
                return False, f"不支持的音频格式: {file_path_obj.suffix}"
            
            # 使用ffmpeg验证音频文件完整性（如果可用）
            try:
                cmd = [self.ffmpeg_path, "-v", "error", "-i", file_path, "-f", "null", "-"]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                
                if result.returncode != 0:
                    return False, f"音频文件损坏或格式不正确: {result.stderr}"
            except (FileNotFoundError, subprocess.TimeoutExpired):
                # FFmpeg不可用时跳过验证
                logger.warning("⚠️ FFmpeg 不可用，跳过音频文件完整性验证")
            
            return True, "音频文件有效"
            
        except Exception as e:
            return False, f"验证音频文件时发生错误: {str(e)}"

# 全局音频处理器实例
audio_processor = AudioProcessor()

# 提供给外部调用的便捷函数
def download_bilibili_audio(bv_id: str, output_dir: str) -> Dict[str, Any]:
    """
    下载B站音频的便捷函数
    兼容原有的调用方式
    """
    # 提取BV号
    clean_bv_id = audio_processor.extract_bv_id(bv_id)
    if not clean_bv_id:
        return {
            "success": False,
            "error": f"无效的BV号: {bv_id}"
        }
    
    # 执行下载
    result = audio_processor.download_bilibili_audio(clean_bv_id, output_dir)
    
    # 转换为兼容格式
    return {
        "success": result.success,
        "audio_path": result.audio_path,
        "title": result.title,
        "duration": result.duration,
        "file_size": result.file_size,
        "error": result.error
    }

def process_local_audio(input_file: str, output_dir: str, filename: str) -> Dict[str, Any]:
    """处理本地音频的便捷函数"""
    result = audio_processor.process_local_audio(input_file, output_dir, filename)
    
    return {
        "success": result.success,
        "audio_path": result.audio_path,
        "title": result.title,
        "duration": result.duration,
        "file_size": result.file_size,
        "error": result.error
    }

if __name__ == "__main__":
    # 测试音频处理器
    print("🧪 测试音频处理器...")
    
    processor = AudioProcessor()
    
    # 测试BV号提取
    test_links = [
        "BV1Ve4y1N7RV"
    ]
    
    for link in test_links:
        bv_id = processor.extract_bv_id(link)
        print(f"🔍 测试链接: {link} -> BV号: {bv_id}")
    
    # 测试音频文件验证
    test_file = "BV1Ve4y1N7RV.wav"
    is_valid, message = processor.validate_audio_file(test_file)
    print(f"📋 音频验证测试: {test_file} -> {is_valid}, {message}")
    
    print("🎉 音频处理器测试完成")

