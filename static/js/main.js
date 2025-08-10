// ===== Vue应用主实例 =====
const { createApp } = Vue;

createApp({
    data() {
        return {
            // 🔥 修复：统一使用currentView而不是activeTab
            currentView: 'list', // 'list', 'upload', 'stats'
            
            // 主题设置
            currentTheme: 'light',
            
            // 🔥 修复：音频数据结构
            audioList: [],
            availableMonths: [],
            globalStats: {},
            monthlyStats: [],
            
            // 🔥 修复：筛选和搜索参数
            selectedMonth: '',
            sortBy: 'upload_time',
            sortOrder: 'desc',
            searchKeyword: '',
            currentPage: 1,
            totalPages: 1,
            pageSize: 10,
            
            // 🔥 新增：下载状态
            downloadLoading: false,
            
            // 音频播放器状态
            currentAudio: null,
            currentPlaying: null,
            isPlaying: false,
            currentTime: 0,
            duration: 0,
            volume: 70,
            isMuted: false,
            showPlayer: false,
            
            // 加载状态
            loading: false,
            uploading: false,
            
            // 消息系统
            message: {
                show: false,
                text: '',
                type: 'info' // info, success, warning, error
            },
            
            // 确认对话框
            confirmDialog: {
                show: false,
                title: '',
                message: '',
                onConfirm: null
            },
            
            // 🔥 修复：上传表单数据结构
            uploadForm: {
                source: 'bilibili', // 'bilibili' 或 'local'
                bilibiliLink: '',
                songName: '',
                recommendationText: '',
                nickname: '',
                tagsInput: '',
                selectedFile: null,
                selectedImage: null
            },
            
            // 🔥 新增：上传进度
            uploadProgress: {
                show: false,
                message: '准备中...',
                percent: 0
            }
        };
    },
    
    computed: {
        // 音量图标
        volumeIcon() {
            if (this.isMuted || this.volume === 0) return 'fa-volume-mute';
            if (this.volume < 50) return 'fa-volume-down';
            return 'fa-volume-up';
        },
        
        // 播放进度百分比
        progressPercent() {
            if (!this.duration) return 0;
            return (this.currentTime / this.duration) * 100;
        },
        
        // 消息图标
        messageIcon() {
            const icons = {
                info: 'fa-info-circle',
                success: 'fa-check-circle',
                warning: 'fa-exclamation-triangle',
                error: 'fa-times-circle'
            };
            return icons[this.message.type] || 'fa-info-circle';
        },
        
        // 🔥 新增：表单验证
        isFormValid() {
            const form = this.uploadForm;
            
            // 基本验证
            if (!form.recommendationText.trim() || !form.nickname.trim()) {
                return false;
            }
            
            // 根据来源验证
            if (form.source === 'bilibili') {
                return !!form.bilibiliLink.trim();
            } else {
                return !!form.selectedFile;
            }
        }
    },
    
    mounted() {
        console.log('🚀 Vue应用初始化');
        this.initializeApp();
    },
    
    methods: {
        // ===== 应用初始化 =====
        async initializeApp() {
            console.log('📱 初始化应用');
            this.loadTheme();
            await this.loadAvailableMonths();
            await this.loadAudioList();
            await this.loadGlobalStats();
        },
        
        // ===== 🔥 修复：视图切换方法 =====
        setView(view) {
            console.log('🔄 切换视图:', view);
            this.currentView = view;
            
            // 根据视图加载对应数据
            if (view === 'list') {
                this.loadAudioList();
            } else if (view === 'stats') {
                this.loadGlobalStats();
                this.loadMonthlyStats();
            } else if (view === 'upload') {
                this.resetForm();
            }
        },
        
        // ===== 主题管理 =====
        loadTheme() {
            const savedTheme = localStorage.getItem('theme') || 'light';
            this.setTheme(savedTheme);
        },
        
        setTheme(theme) {
            this.currentTheme = theme;
            document.documentElement.setAttribute('data-theme', theme);
            localStorage.setItem('theme', theme);
        },
        
        toggleTheme() {
            const newTheme = this.currentTheme === 'light' ? 'dark' : 'light';
            this.setTheme(newTheme);
        },
        
        // ===== 🔥 修复：数据加载方法 =====
        async loadAvailableMonths() {
            try {
                console.log('📅 加载可用月份');
                const response = await fetch('/api/months');
                if (response.ok) {
                    const data = await response.json();
                    this.availableMonths = data.months || [];
                    console.log('✅ 月份加载成功:', this.availableMonths);
                } else {
                    throw new Error('获取月份失败');
                }
            } catch (error) {
                console.error('❌ 加载月份失败:', error);
                this.showMessage('加载月份失败', 'error');
            }
        },
        
        async loadAudioList() {
            try {
                console.log('🎵 加载音频列表');
                this.loading = true;
                
                const params = new URLSearchParams({
                    page: this.currentPage,
                    size: this.pageSize,
                    sort_by: this.sortBy,
                    sort_order: this.sortOrder
                });
                
                if (this.selectedMonth) {
                    params.append('month', this.selectedMonth);
                }
                
                if (this.searchKeyword.trim()) {
                    params.append('search', this.searchKeyword.trim());
                }
                
                const response = await fetch(`/api/audios?${params}`);
                if (response.ok) {
                    const data = await response.json();
                    this.audioList = data.audios || [];
                    this.totalPages = data.total_pages || 1;
                    console.log('✅ 音频列表加载成功:', this.audioList.length, '条');
                } else {
                    throw new Error('获取音频列表失败');
                }
            } catch (error) {
                console.error('❌ 加载音频列表失败:', error);
                this.showMessage('加载音频列表失败', 'error');
            } finally {
                this.loading = false;
            }
        },
        
        async loadGlobalStats() {
            try {
                console.log('📊 加载全局统计');
                const response = await fetch('/api/stats');
                if (response.ok) {
                    this.globalStats = await response.json();
                    console.log('✅ 统计信息加载成功');
                } else {
                    throw new Error('获取统计信息失败');
                }
            } catch (error) {
                console.error('❌ 加载统计信息失败:', error);
                this.showMessage('加载统计信息失败', 'error');
            }
        },
        
        async loadMonthlyStats() {
            try {
                console.log('📊 加载月度统计');
                const response = await fetch('/api/stats/monthly');
                if (response.ok) {
                    const data = await response.json();
                    this.monthlyStats = data.monthly_stats || [];
                    console.log('✅ 月度统计加载成功');
                } else {
                    throw new Error('获取月度统计失败');
                }
            } catch (error) {
                console.error('❌ 加载月度统计失败:', error);
                this.showMessage('加载月度统计失败', 'error');
            }
        },
        
        // ===== 🔥 新增：一键下载月度音乐方法 =====
        async downloadMonthlyMusic() {
            console.log('📦 开始下载月度音乐');
            
            // 防止重复点击
            if (this.downloadLoading) {
                console.log('⚠️ 下载正在进行中，忽略重复点击');
                return;
            }
            
            try {
                this.downloadLoading = true;
                
                // 确定要下载的月份
                const targetMonth = this.selectedMonth || new Date().toISOString().slice(0, 7).replace('-', '_');
                console.log('📅 目标下载月份:', targetMonth);
                
                // 显示开始下载的消息
                this.showMessage('正在准备月度音乐压缩包，请稍候...', 'info', 8000);
                
                // 构建下载URL
                const downloadUrl = `/api/download/monthly${targetMonth ? `?month=${targetMonth}` : ''}`;
                console.log('🔗 下载URL:', downloadUrl);
                
                // 发起下载请求
                const response = await fetch(downloadUrl, {
                    method: 'GET',
                    headers: {
                        'Accept': 'application/zip'
                    }
                });
                
                if (!response.ok) {
                    // 尝试解析错误信息
                    let errorMessage = '下载失败';
                    try {
                        const errorData = await response.json();
                        errorMessage = errorData.detail || errorMessage;
                    } catch (e) {
                        errorMessage = `下载失败 (${response.status})`;
                    }
                    throw new Error(errorMessage);
                }
                
                // 获取文件名（从响应头中提取）
                const contentDisposition = response.headers.get('Content-Disposition');
                let fileName = `月度音乐精选_${this.formatMonthDisplay(targetMonth)}.zip`;
                
                if (contentDisposition) {
                    const fileNameMatch = contentDisposition.match(/filename\*?=['"]?([^'";\r\n]+)['"]?/);
                    if (fileNameMatch) {
                        fileName = decodeURIComponent(fileNameMatch[1]);
                    }
                }
                
                console.log('📁 下载文件名:', fileName);
                
                // 获取文件数据
                const blob = await response.blob();
                console.log('📦 压缩包大小:', this.formatFileSize(blob.size));
                
                // 创建下载链接并触发下载
                const url = window.URL.createObjectURL(blob);
                const link = document.createElement('a');
                link.href = url;
                link.download = fileName;
                link.style.display = 'none';
                
                // 添加到页面并点击
                document.body.appendChild(link);
                link.click();
                
                // 清理资源
                document.body.removeChild(link);
                window.URL.revokeObjectURL(url);
                
                // 显示成功消息
                this.showMessage(`月度音乐压缩包下载成功！文件：${fileName}`, 'success', 5000);
                console.log('✅ 月度音乐下载完成');
                
            } catch (error) {
                console.error('❌ 下载月度音乐失败:', error);
                this.showMessage(error.message || '下载失败，请稍后重试', 'error');
            } finally {
                this.downloadLoading = false;
            }
        },
        
        // ===== 🔥 修复：分页方法 =====
        changePage(page) {
            if (page >= 1 && page <= this.totalPages && page !== this.currentPage) {
                console.log('📄 切换页面:', page);
                this.currentPage = page;
                this.loadAudioList();
            }
        },
        
        // ===== 🔥 修复：音频播放器 =====
        async playAudio(audio) {
            console.log('🎵 播放音频:', audio.song_name || audio.title);
            
            try {
                // 如果是同一个音频，切换播放状态
                if (this.currentPlaying === audio.id) {
                    this.togglePlay();
                    return;
                }
                
                // 设置当前音频
                this.currentAudio = audio;
                this.currentPlaying = audio.id;
                this.showPlayer = true;
                
                // 增加播放计数
                await this.incrementPlayCount(audio.id);
                
                // 等待DOM更新后设置音频源
                this.$nextTick(() => {
                    const audioElement = this.$refs.audioPlayer;
                    if (audioElement) {
                        audioElement.src = `/api/audio/${audio.id}/stream`;
                        audioElement.load();
                        audioElement.play().then(() => {
                            this.isPlaying = true;
                            console.log('✅ 音频播放开始');
                        }).catch(error => {
                            console.error('❌ 播放失败:', error);
                            this.showMessage('播放失败，请检查音频文件', 'error');
                        });
                    }
                });
                
            } catch (error) {
                console.error('❌ 播放音频失败:', error);
                this.showMessage('播放失败', 'error');
            }
        },
        
        togglePlay() {
            const audio = this.$refs.audioPlayer;
            if (!audio) return;
            
            if (this.isPlaying) {
                audio.pause();
                this.isPlaying = false;
                console.log('⏸️ 音频暂停');
            } else {
                audio.play().then(() => {
                    this.isPlaying = true;
                    console.log('▶️ 音频继续播放');
                }).catch(error => {
                    console.error('❌ 播放失败:', error);
                    this.showMessage('播放失败', 'error');
                });
            }
        },
        
        closePlayer() {
            console.log('❌ 关闭播放器');
            const audio = this.$refs.audioPlayer;
            if (audio) {
                audio.pause();
                audio.src = '';
            }
            this.currentAudio = null;
            this.currentPlaying = null;
            this.isPlaying = false;
            this.showPlayer = false;
            this.currentTime = 0;
            this.duration = 0;
        },
        
        seekTo(event) {
            const audio = this.$refs.audioPlayer;
            if (!audio || !this.duration) return;
            
            const rect = event.currentTarget.getBoundingClientRect();
            const percent = (event.clientX - rect.left) / rect.width;
            const newTime = percent * this.duration;
            
            audio.currentTime = newTime;
            this.currentTime = newTime;
        },
        
        updateVolume() {
            const audio = this.$refs.audioPlayer;
            if (audio) {
                audio.volume = this.volume / 100;
                this.isMuted = this.volume === 0;
            }
        },
        
        toggleMute() {
            const audio = this.$refs.audioPlayer;
            if (!audio) return;
            
            if (this.isMuted) {
                this.volume = 70;
                audio.volume = 0.7;
                this.isMuted = false;
            } else {
                this.volume = 0;
                audio.volume = 0;
                this.isMuted = true;
            }
        },
        
        // 音频事件处理
        onAudioLoaded() {
            const audio = this.$refs.audioPlayer;
            if (audio) {
                this.duration = audio.duration;
                audio.volume = this.volume / 100;
                console.log('✅ 音频加载完成，时长:', this.formatTime(this.duration));
            }
        },
        
        onTimeUpdate() {
            const audio = this.$refs.audioPlayer;
            if (audio) {
                this.currentTime = audio.currentTime;
            }
        },
        
        onAudioEnded() {
            console.log('🔚 音频播放结束');
            this.isPlaying = false;
            this.currentTime = 0;
        },
        
        onAudioError() {
            console.error('❌ 音频加载失败');
            this.showMessage('音频加载失败', 'error');
            this.isPlaying = false;
        },
        
        // ===== 🔥 修复：音频操作方法 =====
        async likeAudio(audio) {
            try {
                console.log('👍 点赞音频:', audio.id);
                const response = await fetch(`/api/audio/${audio.id}/like`, {
                    method: 'POST'
                });
                
                if (response.ok) {
                    const data = await response.json();
                    audio.likes = data.likes;
                    audio.userLiked = data.liked;
                    this.showMessage('点赞成功！', 'success');
                    console.log('✅ 点赞成功');
                } else {
                    throw new Error('点赞失败');
                }
            } catch (error) {
                console.error('❌ 点赞失败:', error);
                this.showMessage('点赞失败，请稍后重试', 'error');
            }
        },
        
        async downloadAudio(audio) {
            try {
                console.log('📥 下载音频:', audio.id);
                
                // 增加下载计数
                await this.incrementDownloadCount(audio.id);
                
                // 创建下载链接
                const link = document.createElement('a');
                link.href = `/api/audio/${audio.id}/download`;
                link.download = audio.song_name || audio.title;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                
                this.showMessage('下载开始！', 'success');
                console.log('✅ 下载开始');
                
            } catch (error) {
                console.error('❌ 下载失败:', error);
                this.showMessage('下载失败，请稍后重试', 'error');
            }
        },
        
        async incrementPlayCount(audioId) {
            try {
                const response = await fetch(`/api/audio/${audioId}/play`, {
                    method: 'POST'
                });
                if (response.ok) {
                    const data = await response.json();
                    // 更新本地数据
                    const audio = this.audioList.find(a => a.id === audioId);
                    if (audio) {
                        audio.play_count = data.play_count;
                    }
                }
            } catch (error) {
                console.error('❌ 更新播放计数失败:', error);
            }
        },
        
        async incrementDownloadCount(audioId) {
            try {
                const response = await fetch(`/api/audio/${audioId}/download`, {
                    method: 'POST'
                });
                if (response.ok) {
                    const data = await response.json();
                    // 更新本地数据
                    const audio = this.audioList.find(a => a.id === audioId);
                    if (audio) {
                        audio.downloads = data.downloads;
                    }
                }
            } catch (error) {
                console.error('❌ 更新下载计数失败:', error);
            }
        },
        
        // ===== 🔥 修复：表单处理方法 =====
        resetForm() {
            console.log('🔄 重置表单');
            this.uploadForm = {
                source: 'bilibili',
                bilibiliLink: '',
                songName: '',
                recommendationText: '',
                nickname: '',
                tagsInput: '',
                selectedFile: null,
                selectedImage: null
            };
            
            // 清空文件输入
            if (this.$refs.audioFileInput) {
                this.$refs.audioFileInput.value = '';
            }
            if (this.$refs.imageFileInput) {
                this.$refs.imageFileInput.value = '';
            }
        },
        
        async submitAudio() {
            if (!this.isFormValid) {
                this.showMessage('请检查表单填写是否完整', 'warning');
                return;
            }
            
            console.log('📤 提交音频');
            this.uploading = true;
            this.uploadProgress.show = true;
            this.uploadProgress.percent = 0;
            this.uploadProgress.message = '准备提交...';
            
            try {
                const formData = new FormData();
                const form = this.uploadForm;
                
                // 基本信息
                formData.append('source', form.source);
                formData.append('recommendation_text', form.recommendationText);
                formData.append('nickname', form.nickname);
                formData.append('song_name', form.songName || '');
                
                // 标签处理
                if (form.tagsInput.trim()) {
                    const tags = form.tagsInput.split(',').map(tag => tag.trim()).filter(tag => tag);
                    formData.append('tags', JSON.stringify(tags));
                }
                
                // 根据来源添加对应数据
                if (form.source === 'bilibili') {
                    formData.append('bilibili_url', form.bilibiliLink);
                } else {
                    formData.append('audio_file', form.selectedFile);
                }
                
                // 封面图片
                if (form.selectedImage) {
                    formData.append('cover_image', form.selectedImage);
                }
                
                this.uploadProgress.message = '正在上传...';
                this.uploadProgress.percent = 30;
                
                const response = await fetch('/api/upload', {
                    method: 'POST',
                    body: formData
                });
                
                this.uploadProgress.percent = 80;
                
                if (response.ok) {
                    const result = await response.json();
                    this.uploadProgress.percent = 100;
                    this.uploadProgress.message = '提交成功！';
                    
                    setTimeout(() => {
                        this.showMessage('音频分享成功！', 'success');
                        this.resetForm();
                        this.setView('list'); // 跳转到列表页
                        this.loadAudioList(); // 刷新列表
                    }, 1000);
                    
                    console.log('✅ 提交成功:', result);
                } else {
                    const error = await response.json();
                    throw new Error(error.detail || '提交失败');
                }
                
            } catch (error) {
                console.error('❌ 提交失败:', error);
                this.showMessage(error.message || '提交失败，请稍后重试', 'error');
            } finally {
                this.uploading = false;
                setTimeout(() => {
                    this.uploadProgress.show = false;
                }, 2000);
            }
        },
        
        // 🔥 修复：文件处理方法
        handleFileSelect(event) {
            const file = event.target.files[0];
            if (file) {
                console.log('📁 选择音频文件:', file.name);
                this.uploadForm.selectedFile = file;
            }
        },
        
        handleImageSelect(event) {
            const file = event.target.files[0];
            if (file) {
                console.log('🖼️ 选择图片文件:', file.name);
                this.uploadForm.selectedImage = file;
            }
        },
        
        handleFileDrop(event) {
            event.preventDefault();
            const files = event.dataTransfer.files;
            if (files.length > 0) {
                const file = files[0];
                if (file.type.startsWith('audio/')) {
                    console.log('📁 拖拽音频文件:', file.name);
                    this.uploadForm.selectedFile = file;
                }
            }
        },
        
        handleImageDrop(event) {
            event.preventDefault();
            const files = event.dataTransfer.files;
            if (files.length > 0) {
                const file = files[0];
                if (file.type.startsWith('image/')) {
                    console.log('🖼️ 拖拽图片文件:', file.name);
                    this.uploadForm.selectedImage = file;
                }
            }
        },
        
        clearSelectedFile() {
            console.log('🗑️ 清除选择的音频文件');
            this.uploadForm.selectedFile = null;
            if (this.$refs.audioFileInput) {
                this.$refs.audioFileInput.value = '';
            }
        },
        
        clearSelectedImage() {
            console.log('🗑️ 清除选择的图片文件');
            this.uploadForm.selectedImage = null;
            if (this.$refs.imageFileInput) {
                this.$refs.imageFileInput.value = '';
            }
        },
        
        // ===== 工具方法 =====
        formatTime(seconds) {
            if (!seconds || isNaN(seconds)) return '0:00';
            const mins = Math.floor(seconds / 60);
            const secs = Math.floor(seconds % 60);
            return `${mins}:${secs.toString().padStart(2, '0')}`;
        },
        
        formatFileSize(bytes) {
            if (!bytes) return '0 B';
            const k = 1024;
            const sizes = ['B', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(k));
            return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
        },
        
        formatUploadTime(timeStr) {
            try {
                const date = new Date(timeStr);
                return date.toLocaleDateString('zh-CN') + ' ' + date.toLocaleTimeString('zh-CN', {
                    hour: '2-digit',
                    minute: '2-digit'
                });
            } catch {
                return timeStr;
            }
        },
        
        formatMonthDisplay(monthStr) {
            try {
                const [year, month] = monthStr.split('_');
                return `${year}年${parseInt(month)}月`;
            } catch {
                return monthStr;
            }
        },
        
        formatDuration(seconds) {
            if (!seconds) return '';
            return this.formatTime(seconds);
        },
        
        getAudioDisplayName(audio) {
            return audio.song_name || audio.title || '未知标题';
        },
        
        // ===== 消息系统 =====
        showMessage(text, type = 'info', duration = 5000) {
            console.log(`💬 显示消息 [${type}]:`, text);
            this.message = {
                show: true,
                text,
                type
            };
            
            setTimeout(() => {
                this.hideMessage();
            }, duration);
        },
        
        hideMessage() {
            this.message.show = false;
        },
        
        // ===== 确认对话框 =====
        showConfirmDialog(title, message, onConfirm) {
            this.confirmDialog = {
                show: true,
                title,
                message,
                onConfirm: () => {
                    onConfirm();
                    this.hideConfirmDialog();
                }
            };
        },
        
        hideConfirmDialog() {
            this.confirmDialog.show = false;
        }
    }
}).mount('#app');
