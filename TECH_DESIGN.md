# KeyLogger - 技术设计文档

## 1. 技术栈

### 1.1 开发语言
- **主要语言：** Python 3.8+
- **GUI框架：** PyQt5
- **系统交互：** ctypes, pywin32

### 1.2 依赖库
```
pynput>=1.7.6          # 键盘监听
PyQt5>=5.15.0          # GUI界面
pywin32>=227           # Windows API (获取窗口信息)
```

## 2. 系统架构

### 2.1 整体架构
```
┌─────────────────────────────────────────┐
│              用户界面层 (UI)              │
│         ┌─────────────────┐             │
│         │    主窗口        │             │
│         └─────────────────┘             │
│                   │                     │
│         ┌─────────────────┐             │
│         │   系统托盘       │             │
│         └─────────────────┘             │
└─────────────────────────────────────────┘
                    │
┌─────────────────────────────────────────┐
│              业务逻辑层                  │
│         ┌─────────────────┐             │
│         │   记录管理器     │             │
│         └─────────────────┘             │
│                   │                     │
│         ┌─────────────────┐             │
│         │   数据存储器     │             │
│         └─────────────────┘             │
└─────────────────────────────────────────┘
                    │
┌─────────────────────────────────────────┐
│              核心功能层                  │
│  ┌─────────────┐    ┌─────────────┐     │
│  │  键盘监听    │    │  窗口追踪    │     │
│  └─────────────┘    └─────────────┘     │
└─────────────────────────────────────────┘
```

### 2.2 模块设计

#### 2.2.1 键盘监听模块 (keyboard_listener.py)
```python
from pynput import keyboard

class KeyboardListener:
    """键盘监听器"""
    
    def __init__(self, callback):
        self.callback = callback
        self.listener = None
    
    def start(self):
        """开始监听"""
        self.listener = keyboard.Listener(on_press=self._on_press)
        self.listener.start()
    
    def stop(self):
        """停止监听"""
        if self.listener:
            self.listener.stop()
    
    def _on_press(self, key):
        """按键回调"""
        key_str = self._key_to_string(key)
        self.callback(key_str)
    
    def _key_to_string(self, key):
        """将按键对象转换为字符串"""
        if isinstance(key, keyboard.Key):
            return key.name
        else:
            return str(key).replace("'", "")
```

#### 2.2.2 窗口追踪模块 (window_tracker.py)
```python
import win32gui
import win32process
import psutil

class WindowTracker:
    """窗口信息追踪器"""
    
    def get_active_window_info(self):
        """获取当前活动窗口信息"""
        try:
            # 获取活动窗口句柄
            hwnd = win32gui.GetForegroundWindow()
            
            # 获取窗口标题
            window_title = win32gui.GetWindowText(hwnd)
            
            # 获取进程ID
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            
            # 获取进程名
            process_name = psutil.Process(pid).name()
            
            return {
                'window_title': window_title,
                'process_name': process_name
            }
        except Exception:
            return {
                'window_title': 'Unknown',
                'process_name': 'Unknown'
            }
```

#### 2.2.3 数据存储模块 (data_store.py)
```python
import json
import os
from datetime import datetime

class DataStore:
    """数据存储管理器"""
    
    def __init__(self, log_dir='logs'):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        self.current_date = None
        self.json_data = {'date': '', 'records': []}
        self.txt_file = None
    
    def start_new_day(self):
        """开始新的一天记录"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        if today != self.current_date:
            # 关闭旧文件
            self._close_files()
            
            # 初始化新文件
            self.current_date = today
            self.json_data = {'date': today, 'records': []}
            
            json_path = os.path.join(self.log_dir, f'keylog_{today}.json')
            txt_path = os.path.join(self.log_dir, f'keylog_{today}.txt')
            
            # 如果文件已存在，加载已有数据
            if os.path.exists(json_path):
                with open(json_path, 'r', encoding='utf-8') as f:
                    self.json_data = json.load(f)
            
            # 打开文本文件（追加模式）
            self.txt_file = open(txt_path, 'a', encoding='utf-8')
            
            # 如果是新文件，写入头部
            if os.path.getsize(txt_path) == 0:
                self.txt_file.write(f'=== 键盘记录日志 ===\n')
                self.txt_file.write(f'日期: {today}\n\n')
                self.txt_file.flush()
    
    def save_record(self, record):
        """保存单条记录"""
        self.start_new_day()
        
        # 添加到JSON数据
        self.json_data['records'].append(record)
        
        # 保存JSON文件
        json_path = os.path.join(self.log_dir, f'keylog_{self.current_date}.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.json_data, f, ensure_ascii=False, indent=2)
        
        # 写入文本文件
        timestamp = record['timestamp']
        process = record['process_name']
        window = record['window_title']
        key = record['key']
        
        line = f'[{timestamp}] [{process}] [{window}] {key}\n'
        self.txt_file.write(line)
        self.txt_file.flush()
    
    def _close_files(self):
        """关闭文件"""
        if self.txt_file:
            self.txt_file.close()
            self.txt_file = None
    
    def close(self):
        """关闭存储"""
        self._close_files()
```

#### 2.2.4 记录管理器 (record_manager.py)
```python
from datetime import datetime
from keyboard_listener import KeyboardListener
from window_tracker import WindowTracker
from data_store import DataStore

class RecordManager:
    """记录管理器"""
    
    def __init__(self, log_dir='logs'):
        self.keyboard = KeyboardListener(self._on_key_press)
        self.window = WindowTracker()
        self.store = DataStore(log_dir)
        self.key_count = 0
        self.start_time = None
    
    def start(self):
        """开始记录"""
        self.start_time = datetime.now()
        self.keyboard.start()
    
    def stop(self):
        """停止记录"""
        self.keyboard.stop()
        self.store.close()
    
    def _on_key_press(self, key_str):
        """按键处理"""
        self.key_count += 1
        
        # 获取窗口信息
        window_info = self.window.get_active_window_info()
        
        # 创建记录
        record = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'key': key_str,
            'window_title': window_info['window_title'],
            'process_name': window_info['process_name']
        }
        
        # 保存记录
        self.store.save_record(record)
    
    def get_stats(self):
        """获取统计信息"""
        if self.start_time:
            duration = datetime.now() - self.start_time
            hours = int(duration.total_seconds() // 3600)
            minutes = int((duration.total_seconds() % 3600) // 60)
            return {
                'key_count': self.key_count,
                'duration': f'{hours}小时 {minutes}分钟'
            }
        return {'key_count': 0, 'duration': '0分钟'}
```

#### 2.2.5 主窗口 (main_window.py)
```python
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QLabel, 
                             QPushButton, QApplication)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon
import os

class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self, record_manager):
        super().__init__()
        self.record_manager = record_manager
        self.init_ui()
        self.start_timer()
    
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle('KeyLogger - 键盘记录工具')
        self.setGeometry(100, 100, 400, 250)
        
        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # 状态标签
        self.status_label = QLabel('状态: ● 记录中')
        self.status_label.setStyleSheet('font-size: 16px; color: #00aa00;')
        layout.addWidget(self.status_label)
        
        # 统计标签
        self.stats_label = QLabel('今日统计:\n按键次数: 0\n记录时长: 0分钟')
        self.stats_label.setStyleSheet('font-size: 14px;')
        layout.addWidget(self.stats_label)
        
        layout.addStretch()
        
        # 按钮
        btn_layout = QHBoxLayout()
        
        self.open_btn = QPushButton('打开日志文件夹')
        self.open_btn.clicked.connect(self.open_log_folder)
        btn_layout.addWidget(self.open_btn)
        
        self.exit_btn = QPushButton('退出')
        self.exit_btn.clicked.connect(self.quit_app)
        btn_layout.addWidget(self.exit_btn)
        
        layout.addLayout(btn_layout)
    
    def start_timer(self):
        """启动定时器更新统计"""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(1000)  # 每秒更新
    
    def update_stats(self):
        """更新统计显示"""
        stats = self.record_manager.get_stats()
        self.stats_label.setText(
            f'今日统计:\n'
            f'按键次数: {stats["key_count"]}\n'
            f'记录时长: {stats["duration"]}'
        )
    
    def open_log_folder(self):
        """打开日志文件夹"""
        log_dir = os.path.abspath(self.record_manager.store.log_dir)
        os.startfile(log_dir)
    
    def quit_app(self):
        """退出应用"""
        self.record_manager.stop()
        QApplication.quit()
    
    def closeEvent(self, event):
        """关闭事件 - 最小化到托盘"""
        event.ignore()
        self.hide()
```

#### 2.2.6 系统托盘 (tray_icon.py)
```python
from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction, QApplication
from PyQt5.QtGui import QIcon

class TrayIcon(QSystemTrayIcon):
    """系统托盘图标"""
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()
    
    def init_ui(self):
        """初始化托盘"""
        # 设置图标（使用默认图标或自定义图标）
        self.setIcon(QIcon.fromTheme('input-keyboard'))
        self.setToolTip('KeyLogger - 记录中')
        
        # 创建菜单
        menu = QMenu()
        
        show_action = QAction('显示主窗口', self)
        show_action.triggered.connect(self.show_main_window)
        menu.addAction(show_action)
        
        open_action = QAction('打开日志文件夹', self)
        open_action.triggered.connect(self.main_window.open_log_folder)
        menu.addAction(open_action)
        
        menu.addSeparator()
        
        quit_action = QAction('退出', self)
        quit_action.triggered.connect(self.main_window.quit_app)
        menu.addAction(quit_action)
        
        self.setContextMenu(menu)
        
        # 双击托盘图标显示主窗口
        self.activated.connect(self.on_activated)
    
    def on_activated(self, reason):
        """托盘图标激活事件"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_main_window()
    
    def show_main_window(self):
        """显示主窗口"""
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()
```

## 3. 程序入口 (main.py)
```python
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from main_window import MainWindow
from tray_icon import TrayIcon
from record_manager import RecordManager

def main():
    # 启用高分屏支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # 关闭窗口不退出
    
    # 创建记录管理器
    record_manager = RecordManager(log_dir='logs')
    record_manager.start()
    
    # 创建主窗口
    main_window = MainWindow(record_manager)
    
    # 创建系统托盘
    tray_icon = TrayIcon(main_window)
    tray_icon.show()
    
    # 显示主窗口
    main_window.show()
    
    # 运行应用
    exit_code = app.exec_()
    
    # 清理
    record_manager.stop()
    
    sys.exit(exit_code)

if __name__ == '__main__':
    main()
```

## 4. 文件结构

```
keylogger/
├── PRD.md                    # 产品需求文档
├── TECH_DESIGN.md            # 技术设计文档
├── AGENTS.md                 # 代理配置文档
├── requirements.txt          # Python依赖
├── src/
│   ├── __init__.py
│   ├── main.py              # 程序入口
│   ├── keyboard_listener.py  # 键盘监听
│   ├── window_tracker.py     # 窗口追踪
│   ├── data_store.py         # 数据存储
│   ├── record_manager.py     # 记录管理
│   ├── main_window.py        # 主窗口
│   └── tray_icon.py          # 系统托盘
└── logs/                     # 日志目录（自动创建）
```

## 5. 部署说明

### 5.1 安装依赖
```bash
pip install pynput PyQt5 pywin32 psutil
```

### 5.2 运行程序
```bash
python src/main.py
```

### 5.3 打包为exe
```bash
pyinstaller --onefile --windowed --add-data "logs;logs" src/main.py
```

---

**文档版本：** v1.0  
**创建日期：** 2026-05-18  
**作者：** 虾腿子 🦐
