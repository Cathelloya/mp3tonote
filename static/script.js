// 全局变量
let currentTaskId = null;
let selectedFiles = new Set();
let fileList = [];
let uploadFiles = [];

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    refreshFiles();
    loadTree();
    initUploadArea();
    initResizablePanels();
    
    // 添加显示所有文件的按钮事件
    console.log('页面初始化完成');
});

// 刷新文件列表
async function refreshFiles() {
    try {
        const fileListElement = document.getElementById('fileList');
        fileListElement.innerHTML = '<div class="loading"><i class="fas fa-spinner fa-spin"></i><span>正在加载文件列表...</span></div>';
        
        const response = await fetch('/api/files');
        if (!response.ok) {
            throw new Error('获取文件列表失败');
        }
        
        const data = await response.json();
        fileList = data.files || [];
        
        if (fileList.length === 0) {
            fileListElement.innerHTML = '<div class="loading"><i class="fas fa-folder-open"></i><span>data文件夹中没有找到MP3文件</span></div>';
        } else {
            renderFileList();
        }
        
        updateSelectedCount();
    } catch (error) {
        console.error('刷新文件列表失败:', error);
        document.getElementById('fileList').innerHTML = 
            '<div class="loading"><i class="fas fa-exclamation-triangle"></i><span>加载失败: ' + error.message + '</span></div>';
    }
}

// 渲染文件列表
function renderFileList() {
    const fileListElement = document.getElementById('fileList');
    fileListElement.innerHTML = '';
    
    fileList.forEach(file => {
        const fileItem = document.createElement('div');
        fileItem.className = 'file-item';
        fileItem.onclick = () => toggleFileSelection(file.filename);
        
        const isSelected = selectedFiles.has(file.filename);
        if (isSelected) {
            fileItem.classList.add('selected');
        }
        
        const duration = file.duration ? formatDuration(file.duration) : '未知';
        const size = formatFileSize(file.size);
        
        fileItem.innerHTML = `
            <input type="checkbox" class="file-checkbox" ${isSelected ? 'checked' : ''} onchange="event.stopPropagation(); toggleFileSelection('${file.filename.replace(/'/g, "\\'")}')">
            <div class="file-info">
                <div class="file-name">${file.filename}</div>
                <div class="file-details">
                    <span><i class="fas fa-clock"></i> ${duration}</span>
                    <span><i class="fas fa-file-audio"></i> ${size}</span>
                </div>
            </div>
        `;
        
        fileListElement.appendChild(fileItem);
    });
}

// 载入目录树
async function loadTree() {
    try {
        const el = document.getElementById('tree');
        el.innerHTML = '<div class="loading"><i class="fas fa-spinner fa-spin"></i><span>加载目录...</span></div>';
        const res = await fetch('/api/tree');
        if (!res.ok) throw new Error('获取目录失败');
        const tree = await res.json();
        el.innerHTML = '';
        el.appendChild(renderNode(tree));
    } catch (e) {
        console.error(e);
        document.getElementById('tree').innerHTML = '<div class="loading"><i class="fas fa-exclamation-triangle"></i><span>加载目录失败</span></div>';
    }
}

// 显示所有文件
function showAllFiles() {
    console.log('显示所有文件');
    filterByFolder('');  // 传递空字符串表示显示所有文件
}

// 显示初始化状态
function showInitializingStatus() {
    const statusContent = document.getElementById('statusContent');
    statusContent.innerHTML = `
        <div class="progress-container">
            <div class="progress-header">
                <span class="progress-step">正在初始化...</span>
                <span class="progress-percentage">0%</span>
            </div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: 0%"></div>
            </div>
            <div class="progress-details">
                <span class="progress-file-count">准备处理 ${selectedFiles.size} 个文件</span>
            </div>
        </div>
    `;
}

// 显示错误状态
function showErrorStatus(errorMessage) {
    const statusContent = document.getElementById('statusContent');
    statusContent.innerHTML = `
        <div class="status-item failed">
            <div class="status-text">处理失败: ${errorMessage}</div>
            <div class="status-time">${new Date().toLocaleTimeString()}</div>
        </div>
    `;
}

function renderNode(node) {
    const li = document.createElement('div');
    li.className = 'tree-node';
    if (node.type === 'dir') {
        const title = document.createElement('div');
        title.className = 'tree-dir';
        title.textContent = node.name;
        title.onclick = () => filterByFolder(node.path);
        li.appendChild(title);
        const children = document.createElement('div');
        children.style.marginLeft = '16px';
        (node.children || []).forEach(ch => children.appendChild(renderNode(ch)));
        li.appendChild(children);
    } else {
        const item = document.createElement('div');
        item.className = 'tree-file';
        item.innerHTML = `<i class="fas fa-file-audio"></i> ${node.name}`;
        // 使用相对路径作为文件标识符，与API返回的filename一致
        item.onclick = () => toggleFileSelection(node.path);
        li.appendChild(item);
    }
    return li;
}

// 一键全选
function selectAllFiles() {
    fileList.forEach(f => selectedFiles.add(f.filename));
    renderFileList();
    updateSelectedCount();
}

// 清空选择
function clearSelection() {
    selectedFiles.clear();
    renderFileList();
    updateSelectedCount();
}

// 初始化上传区域
function initUploadArea() {
    const uploadArea = document.getElementById('uploadArea');
    const uploadInput = document.getElementById('uploadInput');
    
    // 拖拽功能
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, preventDefaults, false);
    });
    
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    ['dragenter', 'dragover'].forEach(eventName => {
        uploadArea.addEventListener(eventName, highlight, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, unhighlight, false);
    });
    
    function highlight(e) {
        uploadArea.querySelector('.upload-drop-zone').classList.add('dragover');
    }
    
    function unhighlight(e) {
        uploadArea.querySelector('.upload-drop-zone').classList.remove('dragover');
    }
    
    uploadArea.addEventListener('drop', handleDrop, false);
    
    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFileSelect(files);
    }
}

// 处理文件选择
function handleFileSelect(files) {
    uploadFiles = Array.from(files).filter(file => {
        const ext = file.name.split('.').pop().toLowerCase();
        return ['mp3', 'wav', 'm4a', 'flac', 'aac'].includes(ext);
    });
    
    if (uploadFiles.length === 0) {
        showNotification('请选择有效的音频文件', 'warning');
        return;
    }
    
    if (uploadFiles.length !== files.length) {
        showNotification(`已过滤 ${files.length - uploadFiles.length} 个不支持的文件`, 'warning');
    }
    
    renderUploadFileList();
    document.getElementById('uploadBtn').style.display = 'block';
}

// 渲染上传文件列表
function renderUploadFileList() {
    const uploadFileList = document.getElementById('uploadFileList');
    uploadFileList.innerHTML = '';
    
    uploadFiles.forEach((file, index) => {
        const fileItem = document.createElement('div');
        fileItem.className = 'upload-file-item';
        fileItem.innerHTML = `
            <span class="upload-file-name" title="${file.name}">${file.name}</span>
            <span class="upload-file-size">${formatFileSize(file.size)}</span>
            <span class="upload-file-remove" onclick="removeUploadFile(${index})">
                <i class="fas fa-times"></i>
            </span>
        `;
        uploadFileList.appendChild(fileItem);
    });
}

// 移除上传文件
function removeUploadFile(index) {
    uploadFiles.splice(index, 1);
    renderUploadFileList();
    
    if (uploadFiles.length === 0) {
        document.getElementById('uploadBtn').style.display = 'none';
        document.getElementById('uploadInput').value = '';
    }
}

// 上传所选文件
async function uploadSelected() {
    if (uploadFiles.length === 0) {
        showNotification('请选择要上传的音频文件', 'warning');
        return;
    }
    
    try {
        showLoadingOverlay();
        let successCount = 0;
        let failedCount = 0;
        
        for (let i = 0; i < uploadFiles.length; i++) {
            const file = uploadFiles[i];
            try {
                const form = new FormData();
                form.append('file', file);
                const res = await fetch('/api/upload', { method: 'POST', body: form });
                if (res.ok) {
                    successCount++;
                } else {
                    failedCount++;
                    console.error(`上传失败: ${file.name}`);
                }
            } catch (error) {
                failedCount++;
                console.error(`上传失败: ${file.name}`, error);
            }
        }
        
        hideLoadingOverlay();
        
        if (failedCount === 0) {
            showNotification(`成功上传 ${successCount} 个文件`, 'success');
        } else if (successCount === 0) {
            showNotification('上传失败', 'error');
        } else {
            showNotification(`上传完成：${successCount} 个成功，${failedCount} 个失败`, 'warning');
        }
        
        // 清空上传列表
        uploadFiles = [];
        renderUploadFileList();
        document.getElementById('uploadBtn').style.display = 'none';
        document.getElementById('uploadInput').value = '';
        
        // 刷新文件列表
        await refreshFiles();
        await loadTree();
        
    } catch (error) {
        hideLoadingOverlay();
        console.error('上传失败', error);
        showNotification('上传失败: ' + error.message, 'error');
    }
}

// 切换文件选择状态
function toggleFileSelection(filename) {
    console.log('切换文件选择:', filename);
    
    if (selectedFiles.has(filename)) {
        selectedFiles.delete(filename);
        console.log('取消选择:', filename);
    } else {
        selectedFiles.add(filename);
        console.log('添加选择:', filename);
    }
    
    console.log('当前选中的文件:', Array.from(selectedFiles));
    
    renderFileList();
    updateSelectedCount();
}

// 根据左侧点击的文件夹过滤右侧文件列表
function filterByFolder(folderPath) {
    console.log('过滤文件夹:', folderPath);
    
    // 重新获取一次完整文件列表，以避免多次过滤造成堆叠
    fetch('/api/files').then(r => r.json()).then(data => {
        const allFiles = data.files || [];
        console.log('所有文件:', allFiles.map(f => f.filename));
        
        // 如果是根目录（空字符串），显示所有文件
        if (!folderPath) {
            fileList = allFiles;
        } else {
            // 过滤以指定文件夹路径开头的文件
            fileList = allFiles.filter(f => {
                const matchesFolder = f.filename.startsWith(folderPath + '/') || f.filename === folderPath;
                console.log(`检查文件 ${f.filename} 是否匹配文件夹 ${folderPath}:`, matchesFolder);
                return matchesFolder;
            });
        }
        
        console.log('过滤后的文件:', fileList.map(f => f.filename));
        
        // 保持之前的选择状态，不清空选中的文件
        renderFileList();
        updateSelectedCount();
    }).catch(err => {
        console.error('按目录过滤失败', err);
        showNotification('获取文件列表失败: ' + err.message, 'error');
    });
}

// 全选/取消全选
function toggleSelectAll() {
    const selectAllCheckbox = document.getElementById('selectAll');
    
    if (selectAllCheckbox.checked) {
        fileList.forEach(file => selectedFiles.add(file.filename));
    } else {
        selectedFiles.clear();
    }
    
    renderFileList();
    updateSelectedCount();
}

// 更新选择计数
function updateSelectedCount() {
    const selectedCountElement = document.getElementById('selectedCount');
    const count = selectedFiles.size;
    selectedCountElement.textContent = `已选择 ${count} 个文件`;
    
    // 显示选中文件的详细信息
    if (count > 0) {
        console.log('当前选中的文件列表:', Array.from(selectedFiles));
    }
    
    const processBtn = document.getElementById('processBtn');
    if (processBtn) {
        processBtn.disabled = count === 0;
        
        // 更新按钮文本以显示选中文件数
        const btnText = count > 0 ? `开始处理 (${count}个文件)` : '开始处理';
        const icon = processBtn.querySelector('i');
        const textNode = processBtn.lastChild;
        if (textNode && textNode.nodeType === Node.TEXT_NODE) {
            textNode.textContent = ' ' + btnText;
        }
    }
}

// 开始处理文件
async function startProcessing() {
    if (selectedFiles.size === 0) {
        showNotification('请先选择要处理的文件', 'warning');
        return;
    }
    
    try {
        const includeAnalysis = document.getElementById('includeAnalysis').checked;
        
        const requestData = {
            filenames: Array.from(selectedFiles),
            include_analysis: includeAnalysis
        };
        
        // 立即显示状态区域，显示初始化状态
        showStatusSection();
        showInitializingStatus();
        
        const response = await fetch('/api/process', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestData)
        });
        
        if (!response.ok) {
            throw new Error('处理请求失败');
        }
        
        const data = await response.json();
        currentTaskId = data.task_id;
        
        showNotification('开始处理文件，请稍候...', 'success');
        
        // 开始轮询状态
        startStatusPolling();
        
    } catch (error) {
        console.error('开始处理失败:', error);
        showNotification('开始处理失败: ' + error.message, 'error');
        showErrorStatus(error.message);
    }
}

// 显示状态区域
function showStatusSection() {
    document.getElementById('statusSection').style.display = 'block';
    document.getElementById('statusSection').scrollIntoView({ behavior: 'smooth' });
}

// 开始状态轮询
function startStatusPolling() {
    if (!currentTaskId) return;
    
    const pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/status/${currentTaskId}`);
            if (!response.ok) {
                clearInterval(pollInterval);
                return;
            }
            
            const status = await response.json();
            updateStatusDisplay(status);
            
            if (status.status === 'completed' || status.status === 'failed') {
                clearInterval(pollInterval);
                
                if (status.status === 'completed') {
                    showResults();
                    showExportActions();
                }
            }
        } catch (error) {
            console.error('状态轮询失败:', error);
            clearInterval(pollInterval);
        }
    }, 2000);
}

// 更新状态显示
function updateStatusDisplay(status) {
    const statusContent = document.getElementById('statusContent');
    
    // 清空之前的内容并显示最新状态
    statusContent.innerHTML = '';
    
    // 创建进度条容器
    const progressContainer = document.createElement('div');
    progressContainer.className = 'progress-container';
    
    // 如果有进度信息，显示进度条
    if (status.progress) {
        const progress = status.progress;
        progressContainer.innerHTML = `
            <div class="progress-header">
                <span class="progress-step">${progress.current_step}</span>
                <span class="progress-percentage">${progress.percentage}%</span>
            </div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: ${progress.percentage}%"></div>
            </div>
            <div class="progress-details">
                <span class="progress-file-count">${progress.current_file}/${progress.total_files} 文件</span>
                ${progress.current_file_name ? `<span class="progress-file-name">${progress.current_file_name}</span>` : ''}
            </div>
        `;
    }
    
    // 创建状态信息
    const statusItem = document.createElement('div');
    statusItem.className = `status-item ${status.status}`;
    
    const timestamp = new Date().toLocaleTimeString();
    
    statusItem.innerHTML = `
        <div class="status-text">${status.message}</div>
        <div class="status-time">${timestamp}</div>
    `;
    
    statusContent.appendChild(progressContainer);
    statusContent.appendChild(statusItem);
}

// 显示导出操作
function showExportActions() {
    const exportPlaceholder = document.getElementById('exportPlaceholder');
    const exportActions = document.getElementById('exportActions');
    
    if (exportPlaceholder) {
        exportPlaceholder.style.display = 'none';
    }
    if (exportActions) {
        exportActions.style.display = 'flex';
    }
    
    // 同时生成预览
    generateMarkdownPreview();
}

// 生成Markdown预览
async function generateMarkdownPreview() {
    if (!currentTaskId) return;
    
    try {
        // 先获取结果数据
        const response = await fetch(`/api/results/${currentTaskId}`);
        if (!response.ok) return;
        
        const data = await response.json();
        
        // 生成markdown内容（简化版本，用于预览）
        let markdownContent = [];
        
        markdownContent.push('# MP3转文字笔记\n');
        
        const transcriptionResults = data.transcription_results || [];
        const analysisResults = data.analysis_results || [];
        
        for (let i = 0; i < transcriptionResults.length; i++) {
            const result = transcriptionResults[i];
            const filename = result.filename || `文件${i+1}`;
            
            markdownContent.push(`## 📁 ${filename}\n`);
            
            // 转写文本
            if (result.text && result.text.trim()) {
                markdownContent.push('### 📝 转写文本\n');
                markdownContent.push(result.text.trim() + '\n');
            }
            
            // 查找对应的分析结果
            const analysis = analysisResults.find(a => a.filename === filename);
            if (analysis) {
                if (analysis.summary && analysis.summary.trim()) {
                    markdownContent.push('### 📋 课程摘要\n');
                    markdownContent.push(analysis.summary + '\n');
                }
                
                if (analysis.key_points && analysis.key_points.length > 0) {
                    markdownContent.push('### 💡 核心知识点\n');
                    analysis.key_points.forEach(point => {
                        markdownContent.push(`- ${point}`);
                    });
                    markdownContent.push('');
                }
            }
            
            markdownContent.push('---\n');
        }
        
        // 显示预览
        showMarkdownPreview(markdownContent.join('\n'));
        
    } catch (error) {
        console.error('生成预览失败:', error);
    }
}

// 显示markdown预览
function showMarkdownPreview(markdownText) {
    const previewContent = document.getElementById('previewContent');
    
    // 简单的markdown到HTML转换（基础功能）
    let html = markdownText
        .replace(/^# (.*$)/gm, '<h1>$1</h1>')
        .replace(/^## (.*$)/gm, '<h2>$1</h2>')
        .replace(/^### (.*$)/gm, '<h3>$1</h3>')
        .replace(/^\*\*(.*)\*\*/gm, '<strong>$1</strong>')
        .replace(/^- (.*$)/gm, '<li>$1</li>')
        .replace(/^---$/gm, '<hr>')
        .replace(/\n\n/g, '</p><p>')
        .replace(/^(.+)$/gm, (match, p1) => {
            if (p1.startsWith('<h') || p1.startsWith('<li') || p1.startsWith('<hr') || p1.trim() === '') {
                return p1;
            }
            return `<p>${p1}</p>`;
        });
    
    // 处理列表
    html = html.replace(/(<li>.*<\/li>)/gms, '<ul>$1</ul>');
    html = html.replace(/<\/ul>\s*<ul>/g, '');
    
    previewContent.innerHTML = `<div class="markdown-preview">${html}</div>`;
}

// 刷新预览
function refreshPreview() {
    generateMarkdownPreview();
}

// 显示结果
async function showResults() {
    try {
        const response = await fetch(`/api/results/${currentTaskId}`);
        if (!response.ok) {
            throw new Error('获取结果失败');
        }
        
        const data = await response.json();
        
        document.getElementById('resultsSection').style.display = 'block';
        renderResults(data);
        
        document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' });
        
    } catch (error) {
        console.error('获取结果失败:', error);
        showNotification('获取结果失败: ' + error.message, 'error');
    }
}

// 渲染结果
function renderResults(data) {
    const resultsContent = document.getElementById('resultsContent');
    resultsContent.innerHTML = '';
    
    if (data.transcription_results) {
        data.transcription_results.forEach(result => {
            const resultCard = createResultCard(result);
            resultsContent.appendChild(resultCard);
        });
    }
    
    if (data.analysis_results) {
        data.analysis_results.forEach(analysis => {
            const analysisCard = createAnalysisCard(analysis);
            resultsContent.appendChild(analysisCard);
        });
    }
}

// 创建转写结果卡片
function createResultCard(result) {
    const card = document.createElement('div');
    card.className = 'result-card';
    
    const confidence = (result.confidence * 100).toFixed(1);
    
    card.innerHTML = `
        <div class="result-header">
            <div class="result-filename">${result.filename}</div>
            <div class="result-confidence">置信度: ${confidence}%</div>
        </div>
        <div class="result-content">
            <div class="result-section">
                <h4><i class="fas fa-file-alt"></i> 转写文本</h4>
                <div class="result-text">${result.text || '无内容'}</div>
            </div>
            <div class="result-section">
                <h4><i class="fas fa-info-circle"></i> 处理信息</h4>
                <div class="result-text">
                    处理时间: ${result.processing_time.toFixed(2)}秒<br>
                    创建时间: ${new Date(result.created_at).toLocaleString()}
                </div>
            </div>
        </div>
    `;
    
    return card;
}

// 创建分析结果卡片
function createAnalysisCard(analysis) {
    const card = document.createElement('div');
    card.className = 'result-card';
    
    const keyPointsHtml = analysis.key_points.map(point => 
        `<li>${point}</li>`
    ).join('');
    
    const topicsHtml = analysis.topics.map(topic => 
        `<li>${topic}</li>`
    ).join('');
    
    card.innerHTML = `
        <div class="result-header">
            <div class="result-filename">${analysis.filename} - AI分析</div>
            <div class="result-confidence">难度: ${analysis.difficulty_level}</div>
        </div>
        <div class="result-content">
            <div class="result-section">
                <h4><i class="fas fa-lightbulb"></i> 课程摘要</h4>
                <div class="result-text">${analysis.summary}</div>
            </div>
            <div class="result-section">
                <h4><i class="fas fa-star"></i> 核心知识点</h4>
                <ul class="key-points-list">${keyPointsHtml}</ul>
            </div>
            <div class="result-section">
                <h4><i class="fas fa-tags"></i> 主要话题</h4>
                <ul class="key-points-list">${topicsHtml}</ul>
            </div>
            <div class="result-section">
                <h4><i class="fas fa-info-circle"></i> 处理信息</h4>
                <div class="result-text">
                    处理时间: ${analysis.processing_time.toFixed(2)}秒<br>
                    创建时间: ${new Date(analysis.created_at).toLocaleString()}
                </div>
            </div>
        </div>
    `;
    
    return card;
}

// 显示统计摘要
async function showSummary() {
    try {
        const response = await fetch('/api/summary');
        if (!response.ok) {
            return;
        }
        
        const summary = await response.json();
        
        if (summary.message) {
            return; // 没有分析结果
        }
        
        document.getElementById('summarySection').style.display = 'block';
        renderSummary(summary);
        
    } catch (error) {
        console.error('获取摘要失败:', error);
    }
}

// 渲染统计摘要
function renderSummary(summary) {
    const summaryContent = document.getElementById('summaryContent');
    summaryContent.innerHTML = '';
    
    const summaryCards = [
        {
            number: summary.total_files,
            label: '总文件数',
            description: '处理的音频文件总数'
        },
        {
            number: summary.successful_analyses,
            label: '成功分析',
            description: '成功完成AI分析的文件数'
        },
        {
            number: (summary.success_rate * 100).toFixed(1) + '%',
            label: '成功率',
            description: 'AI分析的成功率'
        },
        {
            number: summary.top_topic,
            label: '热门话题',
            description: '出现频率最高的话题'
        },
        {
            number: summary.average_processing_time.toFixed(2) + 's',
            label: '平均处理时间',
            description: '每个文件的平均处理时间'
        }
    ];
    
    summaryCards.forEach(card => {
        const summaryCard = document.createElement('div');
        summaryCard.className = 'summary-card';
        summaryCard.innerHTML = `
            <div class="summary-number">${card.number}</div>
            <div class="summary-label">${card.label}</div>
            <div class="summary-description">${card.description}</div>
        `;
        summaryContent.appendChild(summaryCard);
    });
}

// 导出Markdown笔记
async function exportResults() {
    if (!currentTaskId) {
        showNotification('没有可导出的结果', 'warning');
        return;
    }
    
    try {
        const response = await fetch('/api/export', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                task_id: currentTaskId,
                format: 'markdown'
            })
        });
        
        if (!response.ok) {
            throw new Error('导出失败');
        }
        
        const data = await response.json();
        
        // 显示导出成功信息和下载选项
        showExportSuccess(data, 'Markdown笔记');
        
    } catch (error) {
        console.error('导出失败:', error);
        showNotification('导出失败: ' + error.message, 'error');
    }
}

// 导出JSON数据
async function exportJSON() {
    if (!currentTaskId) {
        showNotification('没有可导出的结果', 'warning');
        return;
    }
    
    try {
        const response = await fetch('/api/export', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                task_id: currentTaskId,
                format: 'json'
            })
        });
        
        if (!response.ok) {
            throw new Error('导出失败');
        }
        
        const data = await response.json();
        
        // 显示导出成功信息和下载选项
        showExportSuccess(data, 'JSON数据');
        
    } catch (error) {
        console.error('导出失败:', error);
        showNotification('导出失败: ' + error.message, 'error');
    }
}

// 显示导出成功并提供下载选项
function showExportSuccess(data, fileType) {
    const fileName = data.export_file.split('/').pop();
    
    showModal('导出成功', `
        <div class="export-success-content">
            <div class="success-icon">
                <i class="fas fa-check-circle"></i>
            </div>
            <h4>${fileType}导出成功！</h4>
            <p>文件名: <strong>${fileName}</strong></p>
            <div class="download-options">
                <button class="btn btn-primary btn-large" onclick="downloadFile('${data.download_url}', '${fileName}')">
                    <i class="fas fa-download"></i> 立即下载
                </button>
                <button class="btn btn-outline" onclick="viewFile('${data.download_url}')">
                    <i class="fas fa-eye"></i> 预览文件
                </button>
            </div>
            <div class="file-info">
                <small>文件已保存到服务器，您可以随时下载</small>
            </div>
        </div>
    `);
}

// 下载文件
function downloadFile(downloadUrl, fileName) {
    const link = document.createElement('a');
    link.href = downloadUrl;
    link.download = fileName;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showNotification('开始下载: ' + fileName, 'success');
    closeModal();
}

// 预览文件
function viewFile(downloadUrl) {
    window.open(downloadUrl, '_blank');
    closeModal();
}

// 清空结果
function clearResults() {
    if (!currentTaskId) return;
    
    if (confirm('确定要清空当前结果吗？')) {
        // 重置状态显示
        const statusContent = document.getElementById('statusContent');
        if (statusContent) {
            statusContent.innerHTML = `
                <div class="status-placeholder">
                    <i class="fas fa-info-circle"></i>
                    <span>选择文件后点击"开始处理"开始转写和分析</span>
                </div>
            `;
        }
        
        // 重置导出区域
        const exportPlaceholder = document.getElementById('exportPlaceholder');
        const exportActions = document.getElementById('exportActions');
        if (exportPlaceholder) {
            exportPlaceholder.style.display = 'flex';
        }
        if (exportActions) {
            exportActions.style.display = 'none';
        }
        
        // 重置当前任务
        currentTaskId = null;
        
        showNotification('结果已清空', 'success');
    }
}

// 显示加载遮罩
function showLoadingOverlay() {
    document.getElementById('loadingOverlay').style.display = 'flex';
}

// 隐藏加载遮罩
function hideLoadingOverlay() {
    document.getElementById('loadingOverlay').style.display = 'none';
}

// 显示通知
function showNotification(message, type = 'info') {
    // 创建通知元素
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <i class="fas fa-${getNotificationIcon(type)}"></i>
        <span>${message}</span>
    `;
    
    // 添加到页面
    document.body.appendChild(notification);
    
    // 显示动画
    setTimeout(() => notification.classList.add('show'), 100);
    
    // 自动隐藏
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// 获取通知图标
function getNotificationIcon(type) {
    const icons = {
        success: 'check-circle',
        error: 'exclamation-circle',
        warning: 'exclamation-triangle',
        info: 'info-circle'
    };
    return icons[type] || 'info-circle';
}

// 格式化文件大小
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 格式化时长
function formatDuration(seconds) {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.floor(seconds % 60);
    return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
}

// 关闭模态框
function closeModal() {
    document.getElementById('modal').style.display = 'none';
}

// 显示模态框
function showModal(title, content) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalBody').innerHTML = content;
    document.getElementById('modal').style.display = 'block';
}

// 添加通知样式
const notificationStyles = `
    .notification {
        position: fixed;
        top: 20px;
        right: 20px;
        background: white;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 5px 20px rgba(0, 0, 0, 0.15);
        display: flex;
        align-items: center;
        gap: 10px;
        z-index: 1002;
        transform: translateX(100%);
        transition: transform 0.3s ease;
        max-width: 400px;
    }
    
    .notification.show {
        transform: translateX(0);
    }
    
    .notification-success {
        border-left: 4px solid #56ab2f;
        color: #2c3e50;
    }
    
    .notification-error {
        border-left: 4px solid #e74c3c;
        color: #2c3e50;
    }
    
    .notification-warning {
        border-left: 4px solid #f39c12;
        color: #2c3e50;
    }
    
    .notification-info {
        border-left: 4px solid #3498db;
        color: #2c3e50;
    }
    
    .notification i {
        font-size: 1.2rem;
    }
    
    .notification-success i {
        color: #56ab2f;
    }
    
    .notification-error i {
        color: #e74c3c;
    }
    
    .notification-warning i {
        color: #f39c12;
    }
    
    .notification-info i {
        color: #3498db;
    }
`;

// 注入通知样式
const styleSheet = document.createElement('style');
styleSheet.textContent = notificationStyles;
document.head.appendChild(styleSheet);

// 初始化可调整面板功能
function initResizablePanels() {
    const resizeHandles = document.querySelectorAll('.resize-handle');
    
    resizeHandles.forEach(handle => {
        let isResizing = false;
        let startY = 0;
        let startX = 0;
        let startHeight = 0;
        let startWidth = 0;
        let targetPanel = null;
        
        handle.addEventListener('mousedown', function(e) {
            isResizing = true;
            startY = e.clientY;
            startX = e.clientX;
            
            // 找到目标面板
            if (handle.dataset.resize === 'vertical') {
                targetPanel = handle.closest('.resizable-sub-panel');
                if (targetPanel) {
                    startHeight = targetPanel.offsetHeight;
                }
            } else if (handle.dataset.resize === 'horizontal') {
                targetPanel = handle.closest('.resizable-panel');
                if (targetPanel) {
                    startWidth = targetPanel.offsetWidth;
                }
            }
            
            // 添加拖拽样式
            document.body.classList.add('resizing');
            handle.classList.add('active');
            
            e.preventDefault();
        });
        
        document.addEventListener('mousemove', function(e) {
            if (!isResizing || !targetPanel) return;
            
            if (handle.dataset.resize === 'vertical') {
                const deltaY = e.clientY - startY;
                const newHeight = Math.max(150, Math.min(600, startHeight + deltaY));
                targetPanel.style.height = newHeight + 'px';
                targetPanel.style.flex = 'none';
            } else if (handle.dataset.resize === 'horizontal') {
                const deltaX = e.clientX - startX;
                const newWidth = Math.max(200, Math.min(800, startWidth + deltaX));
                targetPanel.style.width = newWidth + 'px';
                
                // 更新CSS Grid布局
                const layout = document.getElementById('threeColumnLayout');
                if (layout) {
                    const columns = layout.style.gridTemplateColumns || '260px 1fr 340px';
                    const columnArray = columns.split(' ');
                    
                    if (targetPanel.classList.contains('left-column')) {
                        columnArray[0] = newWidth + 'px';
                    } else if (targetPanel.classList.contains('right-column')) {
                        columnArray[2] = newWidth + 'px';
                    }
                    
                    layout.style.gridTemplateColumns = columnArray.join(' ');
                }
            }
        });
        
        document.addEventListener('mouseup', function() {
            if (isResizing) {
                isResizing = false;
                document.body.classList.remove('resizing');
                handle.classList.remove('active');
                targetPanel = null;
            }
        });
    });
    
    // 添加双击重置功能
    resizeHandles.forEach(handle => {
        handle.addEventListener('dblclick', function() {
            const targetPanel = handle.closest('.resizable-sub-panel') || handle.closest('.resizable-panel');
            if (targetPanel) {
                // 重置尺寸
                targetPanel.style.height = '';
                targetPanel.style.width = '';
                targetPanel.style.flex = '';
                
                // 重置Grid布局
                const layout = document.getElementById('threeColumnLayout');
                if (layout) {
                    layout.style.gridTemplateColumns = '260px 1fr 340px';
                }
            }
        });
    });
}
