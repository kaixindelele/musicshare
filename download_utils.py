#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
月度音乐精选系统 - 下载工具模块
提供月度音乐打包下载功能
"""

import os
import json
import zipfile
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime
import logging

from models import AudioRecommendation

logger = logging.getLogger(__name__)

class MonthlyMusicDownloader:
    """月度音乐下载器类"""
    
    def __init__(self):
        """初始化下载器"""
        self.temp_dir = None
        logger.info("🎵 月度音乐下载器初始化完成")
    
    def create_monthly_package(self, audio_list: List[AudioRecommendation], 
                             month: str) -> Tuple[bool, str, str, str]:
        """
        创建月度音乐压缩包
        
        Args:
            audio_list: 音频推荐列表
            month: 月份标识 (格式: YYYY_MM)
            
        Returns:
            Tuple[success, zip_path, temp_dir_path, error_message]
        """
        logger.info(f"📦 开始创建月度音乐压缩包: {month}")
        
        if not audio_list:
            error_msg = f"该月份({month})没有音乐数据"
            logger.warning(f"⚠️ {error_msg}")
            return False, "", "", error_msg
        
        try:
            # 创建临时工作目录
            self.temp_dir = tempfile.mkdtemp(prefix=f"monthly_music_{month}_")
            logger.info(f"📁 创建临时目录: {self.temp_dir}")
            
            # 创建压缩包文件路径
            zip_filename = f"月度音乐精选_{self._format_month_display(month)}.zip"
            zip_path = os.path.join(self.temp_dir, zip_filename)
            
            # 创建压缩包
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # 添加音频文件
                audio_count = self._add_audio_files(zipf, audio_list, month)
                
                # 添加JSON数据文件
                self._add_json_data(zipf, audio_list, month)
                
                # 添加说明文件
                self._add_readme_file(zipf, audio_list, month)
            
            logger.info(f"✅ 压缩包创建成功: {zip_path}, 包含{audio_count}个音频文件")
            # 🔥 修复：返回临时目录路径，不要立即清理
            return True, zip_path, self.temp_dir, ""
            
        except Exception as e:
            error_msg = f"创建压缩包时发生错误: {str(e)}"
            logger.error(f"❌ {error_msg}")
            # 出错时才清理临时目录
            self._cleanup_temp_dir()
            return False, "", "", error_msg
    
    def _add_audio_files(self, zipf: zipfile.ZipFile, 
                        audio_list: List[AudioRecommendation], 
                        month: str) -> int:
        """
        添加音频文件到压缩包
        
        Args:
            zipf: ZipFile对象
            audio_list: 音频列表
            month: 月份标识
            
        Returns:
            成功添加的音频文件数量
        """
        logger.info(f"🎵 开始添加音频文件到压缩包")
        
        audio_count = 0
        failed_files = []
        
        for i, audio in enumerate(audio_list, 1):
            try:
                # 检查音频文件是否存在
                audio_file_path = audio.audio_file_path
                if not os.path.exists(audio_file_path):
                    logger.warning(f"⚠️ 音频文件不存在: {audio_file_path}")
                    failed_files.append(audio.title)
                    continue
                
                # 生成压缩包内的文件名
                # 优先使用歌名，如果没有则使用标题
                display_name = audio.song_name if audio.song_name and audio.song_name.strip() else audio.title
                safe_filename = self._sanitize_filename(display_name)
                
                # 获取文件扩展名
                file_ext = Path(audio_file_path).suffix
                if not file_ext:
                    file_ext = '.mp3'  # 默认扩展名
                
                # 生成唯一文件名（避免重名冲突）
                zip_filename = f"{i:02d}_{safe_filename}{file_ext}"
                
                # 添加到压缩包
                zipf.write(audio_file_path, f"音频文件/{zip_filename}")
                audio_count += 1
                
                logger.debug(f"✅ 添加音频文件: {zip_filename}")
                
            except Exception as e:
                logger.error(f"❌ 添加音频文件失败 {audio.title}: {str(e)}")
                failed_files.append(audio.title)
                continue
        
        if failed_files:
            logger.warning(f"⚠️ {len(failed_files)}个音频文件添加失败: {failed_files[:3]}...")
        
        logger.info(f"🎵 音频文件添加完成: 成功{audio_count}个，失败{len(failed_files)}个")
        return audio_count
    
    def _add_json_data(self, zipf: zipfile.ZipFile, 
                      audio_list: List[AudioRecommendation], 
                      month: str) -> None:
        """
        添加JSON数据文件到压缩包
        
        Args:
            zipf: ZipFile对象
            audio_list: 音频列表
            month: 月份标识
        """
        logger.info(f"📄 开始添加JSON数据文件")
        
        try:
            # 构建JSON数据
            json_data = {
                "export_info": {
                    "month": month,
                    "month_display": self._format_month_display(month),
                    "export_time": datetime.now().isoformat(),
                    "total_count": len(audio_list),
                    "system_name": "月度音乐精选系统",
                    "version": "1.0.0"
                },
                "statistics": self._calculate_month_statistics(audio_list),
                "audio_list": [audio.to_dict() for audio in audio_list]
            }
            
            # 创建临时JSON文件
            json_filename = f"月度音乐数据_{self._format_month_display(month)}.json"
            json_temp_path = os.path.join(self.temp_dir, json_filename)
            
            with open(json_temp_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            
            # 添加到压缩包
            zipf.write(json_temp_path, json_filename)
            
            logger.info(f"✅ JSON数据文件添加成功: {json_filename}")
            
        except Exception as e:
            logger.error(f"❌ 添加JSON数据文件失败: {str(e)}")
            raise
    
    def _add_readme_file(self, zipf: zipfile.ZipFile, 
                        audio_list: List[AudioRecommendation], 
                        month: str) -> None:
        """
        添加说明文件到压缩包
        
        Args:
            zipf: ZipFile对象
            audio_list: 音频列表
            month: 月份标识
        """
        logger.info(f"📝 开始添加说明文件")
        
        try:
            # 生成说明文件内容
            readme_content = self._generate_readme_content(audio_list, month)
            
            # 创建临时说明文件
            readme_filename = "使用说明.txt"
            readme_temp_path = os.path.join(self.temp_dir, readme_filename)
            
            with open(readme_temp_path, 'w', encoding='utf-8') as f:
                f.write(readme_content)
            
            # 添加到压缩包
            zipf.write(readme_temp_path, readme_filename)
            
            logger.info(f"✅ 说明文件添加成功: {readme_filename}")
            
        except Exception as e:
            logger.error(f"❌ 添加说明文件失败: {str(e)}")
            # 说明文件添加失败不影响主要功能
    
    def _generate_readme_content(self, audio_list: List[AudioRecommendation], 
                               month: str) -> str:
        """
        生成说明文件内容
        
        Args:
            audio_list: 音频列表
            month: 月份标识
            
        Returns:
            说明文件内容
        """
        stats = self._calculate_month_statistics(audio_list)
        month_display = self._format_month_display(month)
        
        content = f"""
# 月度音乐精选 - {month_display}

## 📊 本月统计
- 音乐总数：{len(audio_list)} 首
- 总播放数：{stats['total_plays']} 次
- 总点赞数：{stats['total_likes']} 次
- 总下载数：{stats['total_downloads']} 次
- 分享用户：{stats['unique_users']} 人

## 📁 文件说明
- 音频文件/ - 包含本月所有音频文件，按序号_歌名命名
- 月度音乐数据_{month_display}.json - 包含完整的音乐数据和统计信息
- 使用说明.txt - 本文件

## 🎵 音乐列表
"""
        
        # 添加音乐列表
        for i, audio in enumerate(audio_list, 1):
            display_name = audio.song_name if audio.song_name and audio.song_name.strip() else audio.title
            content += f"{i:2d}. {display_name}\n"
            content += f"    分享者：{audio.nickname}\n"
            content += f"    推荐语：{audio.recommendation_text[:50]}{'...' if len(audio.recommendation_text) > 50 else ''}\n"
            content += f"    统计：播放{audio.play_count} | 点赞{audio.likes} | 下载{audio.downloads}\n"
            if audio.tags:
                content += f"    标签：{', '.join(audio.tags)}\n"
            content += "\n"
        
        content += f"""
## 📅 导出信息
- 导出时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}
- 系统版本：月度音乐精选系统 v1.0.0
- 数据来源：魔方月度音乐精选平台

## 💡 使用提示
1. 音频文件已按序号和歌名重命名，方便识别
2. JSON文件包含完整的元数据，可用于数据分析
3. 如有问题，请联系系统管理员

---
感谢使用月度音乐精选系统！🎵
"""
        
        return content
    
    def _calculate_month_statistics(self, audio_list: List[AudioRecommendation]) -> Dict[str, Any]:
        """
        计算月度统计信息
        
        Args:
            audio_list: 音频列表
            
        Returns:
            统计信息字典
        """
        if not audio_list:
            return {
                "total_plays": 0,
                "total_likes": 0,
                "total_downloads": 0,
                "unique_users": 0,
                "source_stats": {},
                "top_tags": []
            }
        
        # 计算基础统计
        total_plays = sum(audio.play_count for audio in audio_list)
        total_likes = sum(audio.likes for audio in audio_list)
        total_downloads = sum(audio.downloads for audio in audio_list)
        
        # 统计唯一用户数
        unique_users = len(set(audio.nickname for audio in audio_list))
        
        # 统计音频来源
        source_stats = {}
        for audio in audio_list:
            source = audio.source
            source_stats[source] = source_stats.get(source, 0) + 1
        
        # 统计热门标签
        tag_counts = {}
        for audio in audio_list:
            for tag in audio.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        # 获取前5个热门标签
        top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            "total_plays": total_plays,
            "total_likes": total_likes,
            "total_downloads": total_downloads,
            "unique_users": unique_users,
            "source_stats": source_stats,
            "top_tags": [{"tag": tag, "count": count} for tag, count in top_tags]
        }
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        清理文件名，移除非法字符
        
        Args:
            filename: 原始文件名
            
        Returns:
            清理后的文件名
        """
        if not filename:
            return "untitled"
        
        # 移除或替换非法字符
        import re
        illegal_chars = r'[<>:"/\\|?*]'
        filename = re.sub(illegal_chars, '_', filename)
        
        # 移除前后空格和点号
        filename = filename.strip(' .')
        
        # 限制长度
        if len(filename) > 50:
            filename = filename[:50]
        
        return filename or "untitled"
    
    def _format_month_display(self, month: str) -> str:
        """
        格式化月份显示
        
        Args:
            month: 月份标识 (YYYY_MM)
            
        Returns:
            格式化后的月份显示 (YYYY年MM月)
        """
        try:
            year, month_num = month.split('_')
            return f"{year}年{int(month_num):02d}月"
        except:
            return month
    
    def cleanup_temp_dir(self) -> None:
        """清理临时目录"""
        self._cleanup_temp_dir()
    
    def _cleanup_temp_dir(self) -> None:
        """内部清理临时目录方法"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir)
                logger.info(f"🗑️ 临时目录清理完成: {self.temp_dir}")
                self.temp_dir = None
            except Exception as e:
                logger.error(f"❌ 清理临时目录失败: {str(e)}")

def create_monthly_download(audio_list: List[AudioRecommendation], 
                          month: str) -> Tuple[bool, str, str, str]:
    """
    创建月度音乐下载包的便捷函数
    
    Args:
        audio_list: 音频推荐列表
        month: 月份标识
        
    Returns:
        Tuple[success, zip_path, temp_dir_path, error_message]
    """
    downloader = MonthlyMusicDownloader()
    # 🔥 修复：不要在这里清理，返回临时目录路径供调用方清理
    return downloader.create_monthly_package(audio_list, month)

# 🔥 新增：清理临时目录的独立函数
def cleanup_temp_directory(temp_dir_path: str) -> None:
    """
    清理临时目录的独立函数
    
    Args:
        temp_dir_path: 临时目录路径
    """
    if temp_dir_path and os.path.exists(temp_dir_path):
        try:
            shutil.rmtree(temp_dir_path)
            logger.info(f"🗑️ 临时目录清理完成: {temp_dir_path}")
        except Exception as e:
            logger.error(f"❌ 清理临时目录失败: {str(e)}")

if __name__ == "__main__":
    # 测试代码
    print("🧪 测试月度音乐下载器...")
    
    # 这里可以添加测试代码
    print("✅ 月度音乐下载器模块加载完成")
