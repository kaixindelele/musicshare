#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
月度音乐精选系统 - 数据库管理模块
基于JSON文件的轻量级数据库，管理音频推荐数据的存储和查询
"""

import json
import os
import shutil
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

from models import AudioRecommendation, AudioSource

class DatabaseManager:
    """数据库管理器类"""
    
    def __init__(self, db_file_path: str = "data/user_data.json"):
        """
        初始化数据库管理器
        
        Args:
            db_file_path: 数据库文件路径
        """
        self.db_file_path = db_file_path
        self.data_dir = Path(db_file_path).parent
        
        # 确保数据目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"💾 数据库管理器初始化: {db_file_path}")
    
    def init_database(self) -> bool:
        """
        初始化数据库文件
        如果文件不存在，创建新的空数据库
        
        Returns:
            bool: 初始化是否成功
        """
        try:
            if not os.path.exists(self.db_file_path):
                print("📝 创建新的数据库文件")
                initial_data = {
                    "version": "1.0.0",
                    "created_at": datetime.now().isoformat(),
                    "last_updated": datetime.now().isoformat(),
                    "total_count": 0,
                    "audio_recommendations": []
                }
                
                with open(self.db_file_path, 'w', encoding='utf-8') as f:
                    json.dump(initial_data, f, ensure_ascii=False, indent=2)
                
                print("✅ 数据库文件创建成功")
            else:
                print("📂 数据库文件已存在，检查数据完整性")
                # 验证现有数据库文件的完整性
                self._validate_database()
            
            return True
            
        except Exception as e:
            print(f"❌ 数据库初始化失败: {str(e)}")
            return False
    
    def _validate_database(self) -> bool:
        """
        验证数据库文件的完整性和格式
        
        Returns:
            bool: 验证是否通过
        """
        try:
            with open(self.db_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 检查必要的字段
            required_fields = ["version", "created_at", "last_updated", "total_count", "audio_recommendations"]
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                print(f"⚠️ 数据库缺少必要字段: {missing_fields}")
                return False
            
            # 验证音频推荐数据的完整性
            recommendations = data.get("audio_recommendations", [])
            updated_recommendations = []
            needs_update = False
            
            for i, rec_data in enumerate(recommendations):
                try:
                    # 处理向后兼容性：为旧数据添加新字段
                    if "song_name" not in rec_data:
                        rec_data["song_name"] = rec_data.get("title", "")
                        needs_update = True
                        print(f"🔄 为音频 {rec_data.get('id', f'索引{i}')} 添加歌名字段")
                    
                    if "play_count" not in rec_data:
                        rec_data["play_count"] = 0
                        needs_update = True
                        print(f"🔄 为音频 {rec_data.get('id', f'索引{i}')} 添加播放计数字段")
                    
                    # 验证数据模型
                    recommendation = AudioRecommendation.from_dict(rec_data)
                    updated_recommendations.append(recommendation.to_dict())
                    
                except Exception as e:
                    print(f"⚠️ 音频推荐数据验证失败 (索引 {i}): {str(e)}")
                    # 跳过无效数据，但记录错误
                    continue
            
            # 如果需要更新，保存修复后的数据
            if needs_update:
                print("🔧 更新数据库以支持新字段")
                data["audio_recommendations"] = updated_recommendations
                data["last_updated"] = datetime.now().isoformat()
                data["total_count"] = len(updated_recommendations)
                
                # 备份原文件
                backup_path = f"{self.db_file_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(self.db_file_path, backup_path)
                print(f"📋 原数据库已备份到: {backup_path}")
                
                # 保存更新后的数据
                with open(self.db_file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                print("✅ 数据库更新完成")
            
            print(f"✅ 数据库验证通过，包含 {len(updated_recommendations)} 条音频记录")
            return True
            
        except Exception as e:
            print(f"❌ 数据库验证失败: {str(e)}")
            return False
    
    def _load_database(self) -> Dict[str, Any]:
        """
        加载数据库内容
        
        Returns:
            Dict[str, Any]: 数据库内容
        """
        try:
            if not os.path.exists(self.db_file_path):
                print("⚠️ 数据库文件不存在，初始化新数据库")
                self.init_database()
            
            with open(self.db_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return data
            
        except Exception as e:
            print(f"❌ 加载数据库失败: {str(e)}")
            return {
                "version": "1.0.0",
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat(),
                "total_count": 0,
                "audio_recommendations": []
            }
    
    def _save_database(self, data: Dict[str, Any]) -> bool:
        """
        保存数据库内容
        
        Args:
            data: 要保存的数据
            
        Returns:
            bool: 保存是否成功
        """
        try:
            # 更新最后修改时间和总数
            data["last_updated"] = datetime.now().isoformat()
            data["total_count"] = len(data.get("audio_recommendations", []))
            
            # 原子性写入：先写入临时文件，再重命名
            temp_file = f"{self.db_file_path}.tmp"
            
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            # 重命名临时文件为正式文件
            os.replace(temp_file, self.db_file_path)
            
            print(f"💾 数据库保存成功，包含 {data['total_count']} 条记录")
            return True
            
        except Exception as e:
            print(f"❌ 保存数据库失败: {str(e)}")
            # 清理临时文件
            temp_file = f"{self.db_file_path}.tmp"
            if os.path.exists(temp_file):
                os.remove(temp_file)
            return False
    
    def add_recommendation(self, recommendation: AudioRecommendation) -> bool:
        """
        添加新的音频推荐
        
        Args:
            recommendation: 音频推荐对象
            
        Returns:
            bool: 添加是否成功
        """
        try:
            print(f"📝 添加音频推荐: {recommendation.title} (歌名: {recommendation.song_name})")
            
            data = self._load_database()
            
            # 检查ID是否已存在
            existing_ids = [rec.get("id") for rec in data["audio_recommendations"]]
            if recommendation.id in existing_ids:
                print(f"⚠️ 音频ID已存在: {recommendation.id}")
                return False
            
            # 添加新推荐
            data["audio_recommendations"].append(recommendation.to_dict())
            
            # 保存数据库
            success = self._save_database(data)
            
            if success:
                print(f"✅ 音频推荐添加成功: {recommendation.title}")
            
            return success
            
        except Exception as e:
            print(f"❌ 添加音频推荐失败: {str(e)}")
            return False
    
    def get_recommendation_by_id(self, audio_id: str) -> Optional[AudioRecommendation]:
        """
        根据ID获取音频推荐
        
        Args:
            audio_id: 音频ID
            
        Returns:
            Optional[AudioRecommendation]: 音频推荐对象，如果不存在返回None
        """
        try:
            data = self._load_database()
            
            for rec_data in data["audio_recommendations"]:
                if rec_data.get("id") == audio_id:
                    return AudioRecommendation.from_dict(rec_data)
            
            print(f"⚠️ 未找到音频: {audio_id}")
            return None
            
        except Exception as e:
            print(f"❌ 获取音频推荐失败: {str(e)}")
            return None
    
    def get_all_recommendations(self) -> List[AudioRecommendation]:
        """
        获取所有音频推荐
        
        Returns:
            List[AudioRecommendation]: 音频推荐列表
        """
        try:
            data = self._load_database()
            recommendations = []
            
            for rec_data in data["audio_recommendations"]:
                try:
                    recommendation = AudioRecommendation.from_dict(rec_data)
                    recommendations.append(recommendation)
                except Exception as e:
                    print(f"⚠️ 跳过无效的音频数据: {str(e)}")
                    continue
            
            print(f"📋 获取到 {len(recommendations)} 条音频推荐")
            return recommendations
            
        except Exception as e:
            print(f"❌ 获取所有音频推荐失败: {str(e)}")
            return []
    
    def get_recommendations_by_month(self, year_month: str, 
                                   sort_by: str = "upload_time", 
                                   sort_order: str = "desc") -> List[AudioRecommendation]:
        """
        根据年月获取音频推荐
        
        Args:
            year_month: 年月字符串，格式为 YYYY_MM
            sort_by: 排序字段
            sort_order: 排序顺序 (asc/desc)
            
        Returns:
            List[AudioRecommendation]: 音频推荐列表
        """
        try:
            print(f"📅 获取 {year_month} 的音频推荐，排序: {sort_by} {sort_order}")
            
            all_recommendations = self.get_all_recommendations()
            
            # 按月份筛选
            if year_month:
                filtered_recommendations = [
                    rec for rec in all_recommendations 
                    if rec.year_month == year_month
                ]
            else:
                filtered_recommendations = all_recommendations
            
            # 排序
            reverse_order = (sort_order.lower() == "desc")
            
            if sort_by == "upload_time":
                filtered_recommendations.sort(
                    key=lambda x: x.upload_time, 
                    reverse=reverse_order
                )
            elif sort_by == "likes":
                filtered_recommendations.sort(
                    key=lambda x: x.likes, 
                    reverse=reverse_order
                )
            elif sort_by == "downloads":
                filtered_recommendations.sort(
                    key=lambda x: x.downloads, 
                    reverse=reverse_order
                )
            elif sort_by == "play_count":
                filtered_recommendations.sort(
                    key=lambda x: x.play_count, 
                    reverse=reverse_order
                )
            elif sort_by == "title":
                filtered_recommendations.sort(
                    key=lambda x: x.title.lower(), 
                    reverse=reverse_order
                )
            elif sort_by == "song_name":
                filtered_recommendations.sort(
                    key=lambda x: x.song_name.lower() if x.song_name else x.title.lower(), 
                    reverse=reverse_order
                )
            
            print(f"✅ 获取到 {len(filtered_recommendations)} 条音频推荐")
            return filtered_recommendations
            
        except Exception as e:
            print(f"❌ 获取月度音频推荐失败: {str(e)}")
            return []
    
    def get_available_months(self) -> List[str]:
        """
        获取有数据的月份列表
        
        Returns:
            List[str]: 月份列表，格式为 YYYY_MM
        """
        try:
            all_recommendations = self.get_all_recommendations()
            months = set()
            
            for rec in all_recommendations:
                if rec.year_month:
                    months.add(rec.year_month)
            
            # 按时间倒序排列
            sorted_months = sorted(list(months), reverse=True)
            
            print(f"📅 找到 {len(sorted_months)} 个有数据的月份")
            return sorted_months
            
        except Exception as e:
            print(f"❌ 获取可用月份失败: {str(e)}")
            return []
    
    def increment_likes(self, audio_id: str) -> bool:
        """
        增加音频点赞数
        
        Args:
            audio_id: 音频ID
            
        Returns:
            bool: 操作是否成功
        """
        try:
            print(f"👍 增加点赞数: {audio_id}")
            
            data = self._load_database()
            
            for rec_data in data["audio_recommendations"]:
                if rec_data.get("id") == audio_id:
                    rec_data["likes"] = rec_data.get("likes", 0) + 1
                    success = self._save_database(data)
                    
                    if success:
                        print(f"✅ 点赞数更新成功: {audio_id}, 当前点赞数: {rec_data['likes']}")
                    
                    return success
            
            print(f"⚠️ 未找到音频: {audio_id}")
            return False
            
        except Exception as e:
            print(f"❌ 增加点赞数失败: {str(e)}")
            return False
    
    def increment_downloads(self, audio_id: str) -> bool:
        """
        增加音频下载数
        
        Args:
            audio_id: 音频ID
            
        Returns:
            bool: 操作是否成功
        """
        try:
            print(f"⬇️ 增加下载数: {audio_id}")
            
            data = self._load_database()
            
            for rec_data in data["audio_recommendations"]:
                if rec_data.get("id") == audio_id:
                    rec_data["downloads"] = rec_data.get("downloads", 0) + 1
                    success = self._save_database(data)
                    
                    if success:
                        print(f"✅ 下载数更新成功: {audio_id}, 当前下载数: {rec_data['downloads']}")
                    
                    return success
            
            print(f"⚠️ 未找到音频: {audio_id}")
            return False
            
        except Exception as e:
            print(f"❌ 增加下载数失败: {str(e)}")
            return False
    
    def increment_play_count(self, audio_id: str) -> bool:
        """
        增加音频播放次数
        
        Args:
            audio_id: 音频ID
            
        Returns:
            bool: 操作是否成功
        """
        try:
            print(f"▶️ 增加播放次数: {audio_id}")
            
            data = self._load_database()
            
            for rec_data in data["audio_recommendations"]:
                if rec_data.get("id") == audio_id:
                    rec_data["play_count"] = rec_data.get("play_count", 0) + 1
                    success = self._save_database(data)
                    
                    if success:
                        print(f"✅ 播放次数更新成功: {audio_id}, 当前播放次数: {rec_data['play_count']}")
                    
                    return success
            
            print(f"⚠️ 未找到音频: {audio_id}")
            return False
            
        except Exception as e:
            print(f"❌ 增加播放次数失败: {str(e)}")
            return False
    
    def update_recommendation(self, audio_id: str, updates: Dict[str, Any]) -> bool:
        """
        更新音频推荐信息
        
        Args:
            audio_id: 音频ID
            updates: 要更新的字段字典
            
        Returns:
            bool: 更新是否成功
        """
        try:
            print(f"🔄 更新音频推荐: {audio_id}")
            
            data = self._load_database()
            
            for rec_data in data["audio_recommendations"]:
                if rec_data.get("id") == audio_id:
                    # 更新指定字段
                    for key, value in updates.items():
                        if key in rec_data or key in ["song_name", "play_count", "likes", "downloads"]:
                            rec_data[key] = value
                            print(f"🔧 更新字段 {key}: {value}")
                    
                    # 验证更新后的数据
                    try:
                        AudioRecommendation.from_dict(rec_data)
                    except Exception as e:
                        print(f"❌ 更新后数据验证失败: {str(e)}")
                        return False
                    
                    success = self._save_database(data)
                    
                    if success:
                        print(f"✅ 音频推荐更新成功: {audio_id}")
                    
                    return success
            
            print(f"⚠️ 未找到音频: {audio_id}")
            return False
            
        except Exception as e:
            print(f"❌ 更新音频推荐失败: {str(e)}")
            return False
    
    def delete_recommendation(self, audio_id: str) -> bool:
        """
        删除音频推荐
        
        Args:
            audio_id: 音频ID
            
        Returns:
            bool: 删除是否成功
        """
        try:
            print(f"🗑️ 删除音频推荐: {audio_id}")
            
            data = self._load_database()
            original_count = len(data["audio_recommendations"])
            
            # 过滤掉要删除的推荐
            data["audio_recommendations"] = [
                rec for rec in data["audio_recommendations"] 
                if rec.get("id") != audio_id
            ]
            
            new_count = len(data["audio_recommendations"])
            
            if new_count < original_count:
                success = self._save_database(data)
                
                if success:
                    print(f"✅ 音频推荐删除成功: {audio_id}")
                
                return success
            else:
                print(f"⚠️ 未找到要删除的音频: {audio_id}")
                return False
            
        except Exception as e:
            print(f"❌ 删除音频推荐失败: {str(e)}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            print("📊 计算统计信息")
            
            all_recommendations = self.get_all_recommendations()
            
            total_audios = len(all_recommendations)
            total_likes = sum(rec.likes for rec in all_recommendations)
            total_downloads = sum(rec.downloads for rec in all_recommendations)
            total_plays = sum(rec.play_count for rec in all_recommendations)
            
            # 统计用户数（去重昵称）
            unique_users = set(rec.nickname for rec in all_recommendations)
            total_users = len(unique_users)
            
            # 按来源统计
            source_stats = {}
            for rec in all_recommendations:
                source = rec.source.value
                if source not in source_stats:
                    source_stats[source] = 0
                source_stats[source] += 1
            
            # 最受欢迎的音频（按点赞数）
            most_liked = max(all_recommendations, key=lambda x: x.likes) if all_recommendations else None
            
            # 播放最多的音频
            most_played = max(all_recommendations, key=lambda x: x.play_count) if all_recommendations else None
            
            stats = {
                "total_audios": total_audios,
                "total_likes": total_likes,
                "total_downloads": total_downloads,
                "total_plays": total_plays,
                "total_users": total_users,
                "source_stats": source_stats,
                "most_liked_audio": most_liked.to_dict() if most_liked else None,
                "most_played_audio": most_played.to_dict() if most_played else None,
                "last_updated": datetime.now().isoformat()
            }
            
            print(f"✅ 统计信息计算完成: 音频{total_audios}首, 点赞{total_likes}次, 下载{total_downloads}次, 播放{total_plays}次, 用户{total_users}人")
            
            return stats
            
        except Exception as e:
            print(f"❌ 获取统计信息失败: {str(e)}")
            return {
                "total_audios": 0,
                "total_likes": 0,
                "total_downloads": 0,
                "total_plays": 0,
                "total_users": 0,
                "source_stats": {},
                "most_liked_audio": None,
                "most_played_audio": None,
                "last_updated": datetime.now().isoformat()
            }

if __name__ == "__main__":
    # 测试数据库管理器
    print("🧪 测试数据库管理器...")
    
    # 创建测试实例
    db_manager = DatabaseManager("test_database.json")
    
    # 初始化数据库
    print("📝 初始化数据库...")
    success = db_manager.init_database()
    print(f"初始化结果: {success}")
    
    # 创建测试数据
    test_recommendation = AudioRecommendation(
        id="test-001",
        title="测试音频",
        song_name="测试歌名",
        recommendation_text="这是一个测试音频推荐",
        nickname="测试用户",
        audio_file_path="/path/to/test.wav",
        upload_time=datetime.now().isoformat(),
        year_month="2024_08",
        likes=5,
        downloads=10,
        play_count=20
    )
    
    # 添加测试数据
    print("📝 添加测试数据...")
    success = db_manager.add_recommendation(test_recommendation)
    print(f"添加结果: {success}")
    
    # 测试播放计数
    print("▶️ 测试播放计数...")
    success = db_manager.increment_play_count("test-001")
    print(f"播放计数结果: {success}")
    
    # 获取统计信息
    print("📊 获取统计信息...")
    stats = db_manager.get_statistics()
    print(f"统计信息: {stats}")
    
    # 清理测试文件
    if os.path.exists("test_database.json"):
        os.remove("test_database.json")
        print("🗑️ 清理测试文件")
    
    print("🎉 数据库管理器测试完成")
