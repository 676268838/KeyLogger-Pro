# KeyLogger Pro 🦐

一个集成键盘记录和剪贴板管理的 Windows 桌面工具。

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)

## ✨ 功能特性

### 📝 键盘记录
- 实时记录所有键盘按键
- 记录按键时间戳、当前窗口标题、进程名
- 智能识别连续输入的文本内容
- 支持 JSON 和纯文本双格式存储

### 📋 剪贴板管理
- 自动监控剪贴板变化
- 支持文本、图片、文件路径记录
- 图片缩略图预览
- 剪贴板历史搜索功能

### 🖥️ 界面功能
- 双标签页设计（键盘记录 / 剪贴板）
- 系统托盘最小化
- 实时统计信息显示
- 一键打开数据文件夹

## 📦 安装使用

### 方式一：直接运行 EXE
1. 下载 `KeyLoggerPro.exe`
2. 双击运行即可

### 方式二：从源码运行
```bash
# 克隆仓库
git clone https://github.com/yourusername/KeyLoggerPro.git
cd KeyLoggerPro

# 安装依赖
pip install -r requirements.txt

# 运行
python src/integrated_keylogger.py
```

## 🛠️ 打包 EXE

```bash
pip install pyinstaller
pyinstaller KeyLoggerPro.spec
```

打包后的文件位于 `dist/KeyLoggerPro.exe`

## 📁 项目结构

```
KeyLoggerPro/
├── src/
│   ├── integrated_keylogger.py  # 主程序（集成版）
│   ├── clipboard_tool.py        # 剪贴板工具
│   ├── clipboard_monitor.py     # 剪贴板监控模块
│   ├── keyboard_listener.py     # 键盘监听模块
│   └── ...
├── requirements.txt             # 依赖列表
├── KeyLoggerPro.spec           # PyInstaller 配置
└── README.md                   # 本文件
```

## 📝 数据存储

数据默认保存在程序目录下的 `data/` 文件夹中：

```
data/
├── keylog_YYYY-MM-DD.json      # 键盘记录（JSON格式）
├── keylog_YYYY-MM-DD.txt       # 键盘记录（文本格式）
└── clipboard.pkl               # 剪贴板历史
```

## ⚠️ 免责声明

**本工具仅供个人在自有设备上使用，用于：**
- 个人键盘使用习惯分析
- 个人输入历史记录
- 剪贴板内容管理

**禁止用于：**
- 记录他人键盘输入
- 窃取密码、账号等敏感信息
- 任何侵犯隐私的用途

用户需确保仅在个人设备上使用，遵守当地法律法规，对使用后果承担全部责任。

## 📄 许可证

MIT License

---

Made with 🦐 by 虾腿子
