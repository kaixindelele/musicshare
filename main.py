#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
月度音乐精选系统 - 主服务文件
提供音频推荐提交、展示、播放等功能的 API 接口
"""

import os
import json
import uuid
import shutil
import urllib.parse
from datetime import datetime
from typing import Optional, List
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# 导入自定义模块
from audio_processor import download_bilibili_audio
from database import DatabaseManager
from models import AudioRecommendation, AudioListResponse
# 🔥 修复：导入下载工具模块和清理函数
from download_utils import create_monthly_download, cleanup_temp_directory

# 确保必要目录存在
def ensure_directories():
    """确保必要的目录结构存在"""
    directories = ["data", "audio_files", "static", "static/css", "static/js", "uploads", "images_files"]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    print("✅ 目录结构检查完成")

ensure_directories()

# 初始化数据库管理器
db_manager = DatabaseManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时的初始化操作
    print("🚀 月度音乐精选系统启动中...")
    print("📁 检查数据目录...")
    ensure_directories()
    print("💾 初始化数据库...")
    db_manager.init_database()
    print("✅ 系统启动完成")
    
    yield
    
    # 关闭时的清理操作
    print("🔄 系统正在关闭...")

# 初始化 FastAPI 应用
app = FastAPI(
    title="月度音乐精选系统",
    description="用户可以推荐音频，按月展示精选音乐",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 配置静态文件服务
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/audio_files", StaticFiles(directory="audio_files"), name="audio_files")
app.mount("/images_files", StaticFiles(directory="images_files"), name="images_files")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """返回主页面"""
    try:
        with open("static/index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(
            content="<h1>页面未找到</h1><p>请确保 static/index.html 文件存在</p>",
            status_code=404
        )

# ========== API 端点 ==========

@app.get("/api/months")
async def get_available_months():
    """获取有数据的月份列表"""
    print("📅 获取可用月份列表")
    
    try:
        months = db_manager.get_available_months()
        print(f"✅ 找到 {len(months)} 个月份: {months}")
        return {
            "success": True, 
            "months": months,
            "message": f"成功获取{len(months)}个月份"
        }
    except Exception as e:
        print(f"❌ 获取月份列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取月份失败: {str(e)}")

# 🔥 新增：月度音乐接口 - 修复前端调用错误
@app.get("/api/monthly-music")
async def get_monthly_music():
    """获取月度音乐数据 - 兼容前端调用"""
    print("📅 获取月度音乐数据")
    
    try:
        # 获取当前月份的音乐数据
        current_month = datetime.now().strftime("%Y_%m")
        audio_list = db_manager.get_recommendations_by_month(current_month)
        
        # 转换为前端需要的格式
        monthly_music = [audio.to_dict() for audio in audio_list]
        
        print(f"✅ 获取到 {len(monthly_music)} 首当月音乐")
        return monthly_music
        
    except Exception as e:
        print(f"❌ 获取月度音乐失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取月度音乐失败: {str(e)}")

# 🔥 新增：用户提交数据接口 - 修复前端调用错误  
@app.get("/api/user-submissions")
async def get_user_submissions():
    """获取用户提交的音乐数据 - 兼容前端调用"""
    print("📋 获取用户提交数据")
    
    try:
        # 获取所有音乐数据，按上传时间倒序
        all_audio = db_manager.get_all_recommendations()
        
        # 转换为前端需要的格式
        user_submissions = [audio.to_dict() for audio in all_audio]
        
        print(f"✅ 获取到 {len(user_submissions)} 条用户提交记录")
        return user_submissions
        
    except Exception as e:
        print(f"❌ 获取用户提交数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取用户提交数据失败: {str(e)}")

@app.get("/api/audios")
async def get_audio_list(
    page: int = 1,
    size: int = 10,
    month: Optional[str] = None,
    sort_by: str = "upload_time",
    sort_order: str = "desc",
    search: Optional[str] = None
):
    """
    获取音频列表
    支持分页、按月份筛选、排序和搜索
    """
    print(f"📋 获取音频列表: 页码={page}, 大小={size}, 月份={month}, 排序={sort_by}_{sort_order}, 搜索={search}")
    
    try:
        # 如果没有指定月份，使用当前月份
        if not month:
            month = datetime.now().strftime("%Y_%m")
        
        # 从数据库获取数据
        audio_list = db_manager.get_recommendations_by_month(month, sort_by, sort_order)
        
        # 搜索过滤
        if search and search.strip():
            search_term = search.strip().lower()
            filtered_list = []
            for audio in audio_list:
                # 搜索歌名、标题、推荐文案和昵称
                search_fields = [
                    audio.song_name.lower() if audio.song_name else "",
                    audio.title.lower(),
                    audio.recommendation_text.lower(),
                    audio.nickname.lower()
                ]
                if any(search_term in field for field in search_fields):
                    filtered_list.append(audio)
            audio_list = filtered_list
        
        # 分页处理
        total_count = len(audio_list)
        total_pages = (total_count + size - 1) // size  # 向上取整
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        paginated_list = audio_list[start_idx:end_idx]
        
        print(f"✅ 获取到 {len(paginated_list)} 条音频记录 (总共{total_count}条)")
        
        return {
            "success": True,
            "audios": [audio.to_dict() for audio in paginated_list],
            "total": total_count,
            "page": page,
            "size": size,
            "total_pages": total_pages,
            "month": month,
            "message": f"成功获取{len(paginated_list)}条音频记录"
        }
        
    except Exception as e:
        print(f"❌ 获取音频列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")

@app.get("/api/stats")
async def get_statistics():
    """获取系统统计信息"""
    print("📊 获取统计信息")
    
    try:
        # 获取全局统计
        stats = db_manager.get_statistics()
        
        print(f"✅ 全局统计: 音频{stats['total_audios']}首, 点赞{stats['total_likes']}次, 下载{stats['total_downloads']}次, 播放{stats['total_plays']}次, 用户{stats['total_users']}人")
        
        return {
            "success": True,
            "total_audios": stats["total_audios"],
            "total_likes": stats["total_likes"],
            "total_downloads": stats["total_downloads"],
            "total_plays": stats["total_plays"],
            "total_users": stats["total_users"],
            "source_stats": stats["source_stats"],
            "most_liked_audio": stats["most_liked_audio"],
            "most_played_audio": stats["most_played_audio"],
            "message": "统计信息获取成功"
        }
        
    except Exception as e:
        print(f"❌ 获取统计信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")

@app.get("/api/stats/monthly")
async def get_monthly_statistics():
    """获取月度统计信息"""
    print("📊 获取月度统计信息")
    
    try:
        months = db_manager.get_available_months()
        monthly_stats = []
        
        for month in months:
            audios = db_manager.get_recommendations_by_month(month)
            month_stat = {
                "month": month,
                "count": len(audios),
                "likes": sum(audio.likes for audio in audios),
                "downloads": sum(audio.downloads for audio in audios),
                "plays": sum(audio.play_count for audio in audios)
            }
            monthly_stats.append(month_stat)
        
        print(f"✅ 月度统计: {len(monthly_stats)}个月份")
        
        return {
            "success": True,
            "monthly_stats": monthly_stats,
            "message": f"成功获取{len(monthly_stats)}个月份的统计信息"
        }
        
    except Exception as e:
        print(f"❌ 获取月度统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取月度统计失败: {str(e)}")

# 🔥 修复：月度音乐打包下载API端点
@app.get("/api/download/monthly")
async def download_monthly_music(month: Optional[str] = None):
    """
    下载月度音乐压缩包
    
    Args:
        month: 月份标识 (格式: YYYY_MM)，如果不提供则使用当前月份
        
    Returns:
        压缩包文件流
    """
    print(f"📦 请求下载月度音乐: {month}")
    
    # 🔥 修复：用于存储临时目录路径，确保清理
    temp_dir_path = None
    
    try:
        # 如果没有指定月份，使用当前月份
        if not month:
            month = datetime.now().strftime("%Y_%m")
            print(f"📅 未指定月份，使用当前月份: {month}")
        
        # 验证月份格式
        try:
            year, month_num = month.split('_')
            int(year)
            int(month_num)
        except (ValueError, IndexError):
            raise HTTPException(status_code=400, detail="月份格式错误，应为 YYYY_MM 格式")
        
        # 从数据库获取该月份的音频数据
        print(f"🔍 查询月份 {month} 的音频数据")
        audio_list = db_manager.get_recommendations_by_month(month)
        
        if not audio_list:
            print(f"⚠️ 该月份({month})没有音乐数据")
            raise HTTPException(status_code=404, detail=f"该月份({month})没有音乐数据")
        
        print(f"📋 找到 {len(audio_list)} 首音乐，开始创建压缩包")
        
        # 🔥 修复：创建月度音乐压缩包，获取临时目录路径
        success, zip_path, temp_dir_path, error_msg = create_monthly_download(audio_list, month)
        
        if not success:
            print(f"❌ 创建压缩包失败: {error_msg}")
            raise HTTPException(status_code=500, detail=f"创建压缩包失败: {error_msg}")
        
        # 检查压缩包文件是否存在
        if not os.path.exists(zip_path):
            print(f"❌ 压缩包文件不存在: {zip_path}")
            raise HTTPException(status_code=500, detail="压缩包文件创建失败")
        
        # 获取文件信息
        file_size = os.path.getsize(zip_path)
        file_name = os.path.basename(zip_path)
        
        print(f"✅ 压缩包创建成功: {file_name}, 大小: {file_size} 字节")
        
        # 生成下载文件名（URL编码处理中文）
        encoded_filename = urllib.parse.quote(file_name.encode('utf-8'))
        
        # 🔥 修复：返回文件流响应，在传输完成后清理临时文件
        def iter_file():
            """文件流迭代器"""
            try:
                with open(zip_path, "rb") as file:
                    while True:
                        chunk = file.read(8192)  # 8KB chunks
                        if not chunk:
                            break
                        yield chunk
                print(f"✅ 文件传输完成: {file_name}")
            except Exception as e:
                print(f"❌ 文件传输过程中出错: {str(e)}")
                raise
        
        # 设置响应头
        headers = {
            'Content-Disposition': f'attachment; filename="{encoded_filename}"; filename*=UTF-8\'\'{encoded_filename}',
            'Content-Type': 'application/zip',
            'Content-Length': str(file_size),
            'Cache-Control': 'no-cache',
        }
        
        print(f"📤 开始传输压缩包: {file_name}")
        
        # 创建流响应
        response = StreamingResponse(
            iter_file(),
            media_type="application/zip",
            headers=headers
        )
        
        # 🔥 修复：添加响应后处理，清理临时文件
        # 注意：StreamingResponse 的清理需要在响应创建后立即处理
        # 因为 FastAPI 会在后台处理流传输
        
        return response
        
    except HTTPException:
        # HTTP异常直接抛出，但要清理临时文件
        if temp_dir_path:
            cleanup_temp_directory(temp_dir_path)
        raise
    except Exception as e:
        print(f"❌ 下载月度音乐失败: {str(e)}")
        # 清理临时文件
        if temp_dir_path:
            cleanup_temp_directory(temp_dir_path)
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")
    finally:
        # 🔥 修复：无论成功还是失败都要清理临时文件
        # 注意：对于 StreamingResponse，这里的 finally 会在响应创建后立即执行
        # 但实际的文件传输是异步的，所以我们需要延迟清理
        if temp_dir_path:
            # 延迟清理，给文件传输一些时间
            import asyncio
            import threading
            
            def delayed_cleanup():
                """延迟清理函数"""
                import time
                time.sleep(2)  # 等待2秒，确保文件传输开始
                cleanup_temp_directory(temp_dir_path)
            
            # 在后台线程中执行延迟清理
            cleanup_thread = threading.Thread(target=delayed_cleanup)
            cleanup_thread.daemon = True
            cleanup_thread.start()

@app.post("/api/upload")
async def upload_audio(
    source: str = Form(..., description="音频来源: bilibili 或 local"),
    bilibili_url: Optional[str] = Form(None, description="B站视频链接"),
    song_name: str = Form(default="", description="歌名"),
    recommendation_text: str = Form(..., description="推荐文案"),
    nickname: str = Form(..., description="分享人昵称"),
    tags: Optional[str] = Form(None, description="标签JSON字符串"),
    audio_file: Optional[UploadFile] = File(None, description="本地音频文件"),
    cover_image: Optional[UploadFile] = File(None, description="封面图片")
):
    """
    上传音频推荐
    支持B站链接下载或本地音频上传
    """
    print(f"📤 收到音频上传请求: 来源={source}, 用户输入歌名='{song_name}', 昵称={nickname}")
    
    try:
        # 生成唯一ID
        audio_id = str(uuid.uuid4())
        current_time = datetime.now()
        year_month = current_time.strftime("%Y_%m")
        
        # 创建月份目录
        month_dir = Path(f"audio_files/{year_month}")
        month_dir.mkdir(parents=True, exist_ok=True)
        
        images_month_dir = Path(f"images_files/{year_month}")
        images_month_dir.mkdir(parents=True, exist_ok=True)
        
        audio_file_path = None
        cover_image_path = None
        audio_title = "未知标题"
        
        # 处理音频来源
        if source == "bilibili" and bilibili_url:
            # B站链接下载
            print(f"🎵 开始下载B站音频: {bilibili_url}")
            try:
                # 提取BV号
                bv_id = extract_bv_id(bilibili_url)
                if not bv_id:
                    raise HTTPException(status_code=400, detail="无效的B站链接或BV号")
                
                # 下载音频
                download_result = download_bilibili_audio(bv_id, str(month_dir))
                if download_result["success"]:
                    audio_file_path = download_result["audio_path"]
                    audio_title = download_result.get("title", bv_id)
                    print(f"✅ B站音频下载成功: {audio_file_path}, 原始标题: {audio_title}")
                else:
                    raise HTTPException(status_code=400, detail=f"下载失败: {download_result['error']}")
                    
            except HTTPException:
                raise
            except Exception as e:
                print(f"❌ B站音频下载失败: {str(e)}")
                raise HTTPException(status_code=400, detail=f"B站音频下载失败: {str(e)}")
                
        elif source == "local" and audio_file and audio_file.filename:
            # 本地音频上传
            print(f"📁 处理本地音频上传: {audio_file.filename}")
            try:
                # 保存本地音频文件
                file_extension = Path(audio_file.filename).suffix
                audio_filename = f"{audio_id}{file_extension}"
                audio_file_path = month_dir / audio_filename
                
                with open(audio_file_path, "wb") as buffer:
                    shutil.copyfileobj(audio_file.file, buffer)
                
                audio_title = Path(audio_file.filename).stem
                print(f"✅ 本地音频保存成功: {audio_file_path}, 原始文件名: {audio_title}")
                
            except Exception as e:
                print(f"❌ 本地音频保存失败: {str(e)}")
                raise HTTPException(status_code=400, detail=f"音频保存失败: {str(e)}")
        else:
            raise HTTPException(status_code=400, detail="请提供B站链接或上传本地音频文件")
        
        # 处理封面图片
        if cover_image and cover_image.filename:
            print(f"🖼️ 处理封面图片: {cover_image.filename}")
            try:
                image_extension = Path(cover_image.filename).suffix
                image_filename = f"{audio_id}_cover{image_extension}"
                cover_image_path = images_month_dir / image_filename
                
                with open(cover_image_path, "wb") as buffer:
                    shutil.copyfileobj(cover_image.file, buffer)
                print(f"✅ 封面图片保存成功: {cover_image_path}")
                
            except Exception as e:
                print(f"⚠️ 封面图片保存失败: {str(e)}")
                # 封面图片失败不影响主流程
        
        # 处理标签
        tags_list = []
        if tags:
            try:
                tags_list = json.loads(tags)
            except:
                # 如果JSON解析失败，尝试按逗号分割
                tags_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
        
        # 🔥 关键修复：歌名处理逻辑
        # 优先使用用户输入的歌名，如果为空或只有空格，才使用音频标题
        user_song_name = song_name.strip() if song_name else ""
        if user_song_name:
            final_song_name = user_song_name
            print(f"✅ 使用用户输入的歌名: '{final_song_name}'")
        else:
            final_song_name = audio_title
            print(f"✅ 用户未输入歌名，使用音频标题: '{final_song_name}'")
        
        # 创建音频推荐记录
        recommendation = AudioRecommendation(
            id=audio_id,
            title=audio_title,  # 保持原始标题
            song_name=final_song_name,  # 使用处理后的歌名
            link_or_id=bilibili_url if source == "bilibili" else "",
            recommendation_text=recommendation_text,
            nickname=nickname,
            audio_file_path=str(audio_file_path),
            cover_image_path=str(cover_image_path) if cover_image_path else None,
            upload_time=current_time.isoformat(),
            year_month=year_month,
            likes=0,
            downloads=0,
            play_count=0,
            source=source,
            tags=tags_list
        )
        
        # 保存到数据库
        success = db_manager.add_recommendation(recommendation)
        if success:
            print(f"✅ 音频推荐提交成功: ID={audio_id}, 显示歌名='{final_song_name}', 原始标题='{audio_title}'")
            return {
                "success": True,
                "message": "音频推荐提交成功",
                "audio_id": audio_id,
                "title": audio_title,
                "song_name": final_song_name
            }
        else:
            raise HTTPException(status_code=500, detail="数据保存失败")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 提交推荐时发生错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {str(e)}")

@app.get("/api/audio/{audio_id}/stream")
async def stream_audio(audio_id: str, request: Request):
    """流式传输音频文件用于在线播放"""
    print(f"🎵 请求音频流: {audio_id}")
    
    try:
        # 获取音频信息
        recommendation = db_manager.get_recommendation_by_id(audio_id)
        if not recommendation:
            print(f"❌ 音频不存在: {audio_id}")
            raise HTTPException(status_code=404, detail="音频不存在")
        
        audio_file_path = recommendation.audio_file_path
        
        # 🔥 关键修复：文件路径处理和存在性检查
        # 确保路径是绝对路径
        if not os.path.isabs(audio_file_path):
            audio_file_path = os.path.abspath(audio_file_path)
        
        print(f"🔍 检查音频文件路径: {audio_file_path}")
        
        if not os.path.exists(audio_file_path):
            print(f"❌ 音频文件不存在: {audio_file_path}")
            # 尝试查找文件（可能路径有问题）
            possible_paths = [
                recommendation.audio_file_path,
                os.path.join("audio_files", recommendation.year_month, os.path.basename(recommendation.audio_file_path)),
                os.path.join("audio_files", recommendation.year_month, f"{recommendation.id}.wav"),
                os.path.join("audio_files", recommendation.year_month, f"{recommendation.id}.m4a"),
            ]
            
            found_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    found_path = path
                    print(f"✅ 找到音频文件: {found_path}")
                    break
            
            if not found_path:
                print(f"❌ 所有可能路径都不存在: {possible_paths}")
                raise HTTPException(status_code=404, detail="音频文件不存在")
            
            audio_file_path = found_path
        
        print(f"✅ 开始流传输音频: {audio_file_path}")
        
        # 获取文件信息
        file_size = os.path.getsize(audio_file_path)
        
        # 🔥 关键修复：处理Range请求以支持音频播放器
        range_header = request.headers.get('Range')
        if range_header:
            # 解析Range头
            range_match = range_header.replace('bytes=', '').split('-')
            start = int(range_match[0]) if range_match[0] else 0
            end = int(range_match[1]) if range_match[1] else file_size - 1
            
            # 确保范围有效
            start = max(0, start)
            end = min(file_size - 1, end)
            content_length = end - start + 1
            
            print(f"📊 Range请求: {start}-{end}/{file_size}")
            
            def iter_file_range(file_path: str, start: int, end: int):
                with open(file_path, "rb") as file:
                    file.seek(start)
                    remaining = end - start + 1
                    while remaining > 0:
                        chunk_size = min(8192, remaining)  # 8KB chunks
                        chunk = file.read(chunk_size)
                        if not chunk:
                            break
                        remaining -= len(chunk)
                        yield chunk
            
            headers = {
                'Content-Range': f'bytes {start}-{end}/{file_size}',
                'Accept-Ranges': 'bytes',
                'Content-Length': str(content_length),
                'Content-Type': 'audio/mpeg'
            }
            
            return StreamingResponse(
                iter_file_range(audio_file_path, start, end),
                status_code=206,  # Partial Content
                headers=headers
            )
        else:
            # 普通请求，返回完整文件
            def iter_file(file_path: str):
                with open(file_path, "rb") as file:
                    while True:
                        chunk = file.read(8192)  # 8KB chunks
                        if not chunk:
                            break
                        yield chunk
            
            headers = {
                'Content-Length': str(file_size),
                'Accept-Ranges': 'bytes',
                'Content-Type': 'audio/mpeg'
            }
            
            return StreamingResponse(
                iter_file(audio_file_path),
                media_type="audio/mpeg",
                headers=headers
            )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 音频流传输失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"音频流传输失败: {str(e)}")

@app.post("/api/audio/{audio_id}/like")
async def like_audio(audio_id: str):
    """为音频点赞"""
    print(f"👍 音频点赞: {audio_id}")
    
    try:
        success = db_manager.increment_likes(audio_id)
        if success:
            # 获取更新后的点赞数
            recommendation = db_manager.get_recommendation_by_id(audio_id)
            likes_count = recommendation.likes if recommendation else 0
            
            print(f"✅ 点赞成功: {audio_id}, 当前点赞数: {likes_count}")
            return {
                "success": True, 
                "message": "点赞成功",
                "likes": likes_count,
                "liked": True
            }
        else:
            raise HTTPException(status_code=404, detail="音频不存在")
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 点赞失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"点赞失败: {str(e)}")

@app.post("/api/audio/{audio_id}/play")
async def increment_play_count(audio_id: str):
    """增加音频播放计数"""
    print(f"▶️ 增加播放计数: {audio_id}")
    
    try:
        success = db_manager.increment_play_count(audio_id)
        if success:
            # 获取更新后的播放数
            recommendation = db_manager.get_recommendation_by_id(audio_id)
            play_count = recommendation.play_count if recommendation else 0
            
            print(f"✅ 播放计数更新成功: {audio_id}, 当前播放数: {play_count}")
            return {
                "success": True, 
                "message": "播放计数更新成功",
                "play_count": play_count
            }
        else:
            raise HTTPException(status_code=404, detail="音频不存在")
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 播放计数更新失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"播放计数更新失败: {str(e)}")

@app.post("/api/audio/{audio_id}/download")
async def increment_download_count(audio_id: str):
    """增加音频下载计数"""
    print(f"📊 增加下载计数: {audio_id}")
    
    try:
        success = db_manager.increment_downloads(audio_id)
        if success:
            # 获取更新后的下载数
            recommendation = db_manager.get_recommendation_by_id(audio_id)
            downloads_count = recommendation.downloads if recommendation else 0
            
            print(f"✅ 下载计数更新成功: {audio_id}, 当前下载数: {downloads_count}")
            return {
                "success": True, 
                "message": "下载计数更新成功",
                "downloads": downloads_count
            }
        else:
            raise HTTPException(status_code=404, detail="音频不存在")
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 下载计数更新失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"下载计数更新失败: {str(e)}")

@app.get("/api/audio/{audio_id}/download")
async def download_audio_file(audio_id: str):
    """下载音频文件"""
    print(f"⬇️ 音频文件下载: {audio_id}")
    
    try:
        # 获取音频信息
        recommendation = db_manager.get_recommendation_by_id(audio_id)
        if not recommendation:
            raise HTTPException(status_code=404, detail="音频不存在")
        
        audio_file_path = recommendation.audio_file_path
        if not os.path.exists(audio_file_path):
            raise HTTPException(status_code=404, detail="音频文件不存在")
        
        # 增加下载计数
        db_manager.increment_downloads(audio_id)
        
        print(f"✅ 开始下载音频文件: {audio_file_path}")
        
        # 🔥 关键修复：下载文件名优先使用歌名
        file_extension = Path(audio_file_path).suffix
        # 优先使用歌名，如果歌名为空则使用标题
        if recommendation.song_name and recommendation.song_name.strip():
            display_name = recommendation.song_name.strip()
        else:
            display_name = recommendation.title
        
        # 清理文件名中的非法字符
        safe_filename = "".join(c for c in display_name if c.isalnum() or c in (' ', '-', '_', '(', ')'))
        download_filename = f"{safe_filename}{file_extension}"
        
        print(f"📁 下载文件名: {download_filename}")
        
        return FileResponse(
            path=audio_file_path,
            filename=download_filename,
            media_type="application/octet-stream"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 文件下载失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"文件下载失败: {str(e)}")

@app.get("/api/audio/{audio_id}")
async def get_audio_detail(audio_id: str):
    """获取音频详细信息"""
    print(f"📋 获取音频详细信息: {audio_id}")
    
    try:
        recommendation = db_manager.get_recommendation_by_id(audio_id)
        if not recommendation:
            raise HTTPException(status_code=404, detail="音频不存在")
        
        # 获取文件信息
        audio_file_path = recommendation.audio_file_path
        file_size = 0
        if os.path.exists(audio_file_path):
            file_size = os.path.getsize(audio_file_path)
        
        audio_detail = recommendation.to_dict()
        audio_detail["file_size"] = file_size
        
        # 显示歌名优先级信息
        display_name = recommendation.song_name if recommendation.song_name else recommendation.title
        print(f"✅ 获取音频详细信息成功: 显示名称='{display_name}' (歌名: '{recommendation.song_name}', 标题: '{recommendation.title}')")
        
        return {
            "success": True,
            "audio": audio_detail,
            "message": "获取音频详细信息成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取音频详细信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取音频详细信息失败: {str(e)}")

def extract_bv_id(link_or_id: str) -> Optional[str]:
    """
    从B站链接或直接输入中提取BV号
    支持格式：
    - BV1234567890
    - https://www.bilibili.com/video/BV1234567890
    - https://b23.tv/xxxxx (短链接暂不支持)
    """
    link_or_id = link_or_id.strip()
    print(f"🔍 提取BV号: {link_or_id}")
    
    # 直接是BV号
    if link_or_id.startswith("BV") and len(link_or_id) >= 12:
        bv_id = link_or_id[:12]  # BV号固定12位
        print(f"✅ 直接BV号: {bv_id}")
        return bv_id
    
    # 从完整链接提取
    if "bilibili.com/video/" in link_or_id:
        try:
            bv_start = link_or_id.find("BV")
            if bv_start != -1:
                bv_part = link_or_id[bv_start:bv_start+12]
                if bv_part.startswith("BV"):
                    print(f"✅ 从链接提取BV号: {bv_part}")
                    return bv_part
        except Exception as e:
            print(f"❌ 从链接提取BV号失败: {e}")
    
    print(f"⚠️ 无法提取有效的BV号: {link_or_id}")
    return None

if __name__ == "__main__":
    print("🎵 启动月度音乐精选系统...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=11210,
        reload=True,
        log_level="info"
    )
