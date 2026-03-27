# 碧蓝档案语音爬取工具

用于从 [GameKee 碧蓝档案 WIKI](https://www.gamekee.com/ba) 爬取角色语音数据并生成数据集。

## 功能特性

- 支持同时下载多个角色的语音
- 同时获取日文和中文配音及文本
- 音频自动转换为 44.1kHz、单声道 WAV 格式
- 音频开始和结束处自动添加 0.5 秒空白
- 生成训练数据（无情绪标注版本）

## 项目结构

```
ba_voice_collection/
├── src/
│   └── ba_voice_crawler.py    # 主程序
├── venv/                       # 虚拟环境（自动创建）
├── ba_voices/                  # 默认输出目录
│   ├── audio/                  # 音频文件
│   ├── training_data.json      # 训练数据（JSON格式）
│   ├── training_data.txt       # 训练数据（文本格式）
│   └── metadata.json           # 元数据
├── README.md
└── .gitignore
```

## 环境配置

### 1. 创建虚拟环境

**Windows:**
```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate

# 退出虚拟环境
deactivate
```

**macOS/Linux:**
```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 退出虚拟环境
deactivate
```

### 2. 安装依赖

```bash
# 确保虚拟环境已激活
pip install requests tqdm playwright

# 安装 Playwright 浏览器
playwright install chromium
```

### 3. Playwright 浏览器配置

如果你的 Chrome 浏览器不在默认位置，需要修改代码开头的配置：

打开 `src/ba_voice_crawler.py`，找到 **配置区域**：

```python
# ==================== 配置区域 ====================
# Playwright浏览器配置路径
# 请根据你的系统修改此路径：
BROWSER_EXECUTABLE_PATH = r"C:\Program\Files\Google\Chrome\Application\chrome.exe"

# 浏览器通道配置 (可选值: "chrome", "msedge", "chromium", None)
BROWSER_CHANNEL = "chrome"

# 是否使用无头模式
BROWSER_HEADLESS = True
# ==================== 配置区域结束 ====================
```

#### 常见浏览器路径

**Windows:**
- Chrome: `r"C:\Program Files\Google\Chrome\Application\chrome.exe"`
- Edge: `r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"`

**macOS:**
- Chrome: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`
- Edge: `"/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"`

**Linux:**
- Chrome: `"/usr/bin/google-chrome"`
- Chromium: `"/usr/bin/chromium-browser"`

#### 不配置浏览器路径（使用默认）

如果你想让 Playwright 自动下载管理浏览器，可以将配置改为：

```python
BROWSER_EXECUTABLE_PATH = None  # 使用 Playwright 自带的浏览器
BROWSER_CHANNEL = None
```

然后运行：
```bash
playwright install chromium
```

## 使用方法

### 1. 激活虚拟环境

```bash
# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 2. 运行程序

```bash
# 进入源码目录
cd src

# 下载单个角色
python ba_voice_crawler.py --roles 90627

# 下载多个角色
python ba_voice_crawler.py --roles 90627 59934 67658

# 不添加静音（快速模式）
python ba_voice_crawler.py --roles 90627 --no-silence

# 只获取文本，不下载音频
python ba_voice_crawler.py --roles 90627 --no-download

# 指定输出目录
python ba_voice_crawler.py --roles 90627 --output ./my_voices
```

### 3. 输出文件说明

运行后会生成以下文件：

```
ba_voices/
├── audio/                          # 音频文件目录
│   ├── 90627_jp_000_标题.wav       # 日文语音
│   └── 90627_cn_000_标题.wav       # 中文语音
├── training_data.json              # JSON格式训练数据
├── training_data.txt               # FishSpeech格式训练数据
└── metadata.json                   # 元数据（角色信息等）
```

#### training_data.txt 格式

```
audio/90627_jp_000_标题.wav||ブルーアーカイブ。
audio/90627_cn_000_标题.wav||蔚蓝档案。
```

格式说明：`audio_path|emotion|text`
- `audio_path`: 音频文件相对路径
- `emotion`: 情绪标签（为空，需手动标注）
- `text`: 对应文本

## 常见问题

### 1. 提示找不到 Chrome 浏览器

修改 `src/ba_voice_crawler.py` 中的 `BROWSER_EXECUTABLE_PATH` 为你系统中的正确路径，或设置为 `None` 使用 Playwright 自带的浏览器。

### 2. Playwright 安装失败

```bash
# 尝试重新安装
pip uninstall playwright
pip install playwright
playwright install chromium
```

### 3. ffmpeg 未找到

如需自动添加静音效果，需要安装 ffmpeg：

**Windows:**
1. 下载 ffmpeg: https://ffmpeg.org/download.html
2. 解压并将 bin 目录添加到系统 PATH

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt-get install ffmpeg
```

### 4. 音频下载失败（567错误）

工具会自动使用 Playwright 作为备选下载方式。如果仍然失败，可以尝试：
1. 检查网络连接
2. 稍后重试
3. 使用 `--no-download` 只获取文本

## 依赖清单

- Python 3.8+
- requests
- tqdm
- playwright
- ffmpeg（可选，用于添加静音）

## 许可证

本项目仅供学习研究使用。
