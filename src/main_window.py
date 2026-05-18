#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口模块 - PyQt5 主界面
支持键盘记录和剪贴板工具
"""

import os
import subprocess
import sys
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QLabel, 
                             QPushButton, QHBoxLayout, QApplication, QMessageBox,
                             QShortcut)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QKeySequence


class MainWindow(QMainWindow):
    """
    应用程序主窗口
    显示记录状态和统计信息
    支持打开剪贴板工具
    """
    
    def __init__(self, record_manager):
        """
        初始化主窗口
        
        Args:
            record_manager: RecordManager 实例
        """
        super().__init__()
        self.record_manager = record_manager
        self.clipboard_process = None  # 剪贴板工具进程
        self.init_ui()
        self.start_timer()
        self.setup_shortcuts()  # 设置快捷键
    
    def init_ui(self):
        """初始化用户界面"""
        # 设置窗口属性
        self.setWindowTitle('KeyLogger - 键盘记录工具')
        self.setGeometry(100, 100, 450, 400)
        self.setFixedSize(450, 400)  # 固定窗口大小
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # 标题
        title = QLabel('📝 KeyLogger')
        title.setStyleSheet('''
            font-size: 20px;
            font-weight: bold;
            color: #333;
            padding: 5px;
        ''')
        layout.addWidget(title)
        
        # 状态标签
        self.status_label = QLabel('状态: ● 记录中')
        self.status_label.setStyleSheet('''
            font-size: 16px;
            font-weight: bold;
            color: #00aa00;
            padding: 5px;
        ''')
        layout.addWidget(self.status_label)
        
        # 分隔线
        line = QLabel()
        line.setFrameShape(QLabel.HLine)
        line.setStyleSheet('background-color: #cccccc;')
        line.setFixedHeight(1)
        layout.addWidget(line)
        
        # 统计标签
        self.stats_label = QLabel('今日统计:\n按键次数: 0\n记录时长: 0分钟')
        self.stats_label.setStyleSheet('''
            font-size: 14px;
            line-height: 1.8;
            padding: 15px;
            background-color: #f8f9fa;
            border-radius: 5px;
        ''')
        self.stats_label.setMinimumHeight(80)
        layout.addWidget(self.stats_label)
        
        # 添加弹性空间
        layout.addStretch()
        
        # 功能按钮布局
        func_layout = QHBoxLayout()
        func_layout.setSpacing(10)
        
        # 打开剪贴板工具按钮
        self.clipboard_btn = QPushButton('📋 打开剪贴板工具')
        self.clipboard_btn.setStyleSheet('''
            QPushButton {
                padding: 12px 20px;
                font-size: 13px;
                background-color: #9b59b6;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        ''')
        self.clipboard_btn.clicked.connect(self.open_clipboard_tool)
        func_layout.addWidget(self.clipboard_btn)
        
        layout.addLayout(func_layout)
        
        # 操作按钮布局
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        # 打开日志文件夹按钮
        self.open_btn = QPushButton('📁 日志文件夹')
        self.open_btn.setStyleSheet('''
            QPushButton {
                padding: 10px 15px;
                font-size: 12px;
                background-color: #4a90d9;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
        ''')
        self.open_btn.clicked.connect(self.open_log_folder)
        btn_layout.addWidget(self.open_btn)
        
        # 退出按钮
        self.exit_btn = QPushButton('✕ 退出')
        self.exit_btn.setStyleSheet('''
            QPushButton {
                padding: 10px 15px;
                font-size: 12px;
                background-color: #e74c3c;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        ''')
        self.exit_btn.clicked.connect(self.quit_app)
        btn_layout.addWidget(self.exit_btn)
        
        layout.addLayout(btn_layout)
        
        # 快捷键提示
        shortcut_label = QLabel('快捷键: Ctrl+Q 打开剪贴板工具 | Ctrl+W 隐藏窗口')
        shortcut_label.setStyleSheet('color: #999; font-size: 11px; padding: 8px;')
        shortcut_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(shortcut_label)
    
    def setup_shortcuts(self):
        """设置快捷键"""
        # Ctrl+Q 打开剪贴板工具
        clipboard_shortcut = QShortcut(QKeySequence('Ctrl+Q'), self)
        clipboard_shortcut.activated.connect(self.open_clipboard_tool)
        
        # Ctrl+W 隐藏窗口
        hide_shortcut = QShortcut(QKeySequence('Ctrl+W'), self)
        hide_shortcut.activated.connect(self.hide)
    
    def start_timer(self):
        """启动定时器，每秒更新统计信息"""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(1000)  # 每秒更新一次
    
    def update_stats(self):
        """更新统计显示"""
        stats = self.record_manager.get_stats()
        self.stats_label.setText(
            f'今日统计:\n'
            f'按键次数: {stats["key_count"]}\n'
            f'记录时长: {stats["duration"]}'
        )
    
    def open_clipboard_tool(self):
        """打开剪贴板工具"""
        try:
            # 获取剪贴板工具路径（优先使用exe，否则使用py）
            current_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(current_dir)
            
            # 尝试找exe文件
            clipboard_exe = os.path.join(parent_dir, 'dist', 'ClipboardTool.exe')
            clipboard_py = os.path.join(current_dir, 'clipboard_tool.py')
            
            if os.path.exists(clipboard_exe):
                clipboard_tool_path = clipboard_exe
                use_exe = True
            elif os.path.exists(clipboard_py):
                clipboard_tool_path = clipboard_py
                use_exe = False
            else:
                QMessageBox.warning(self, '错误', '剪贴板工具文件不存在')
                return
            
            # 如果剪贴板工具已经在运行，先关闭
            if self.clipboard_process and self.clipboard_process.poll() is None:
                try:
                    self.clipboard_process.terminate()
                    self.clipboard_process.wait(timeout=2)
                except:
                    self.clipboard_process.kill()
            
            # 启动剪贴板工具
            if use_exe:
                # 直接运行exe
                self.clipboard_process = subprocess.Popen([clipboard_tool_path])
            else:
                # 使用Python运行py文件
                python_exe = sys.executable
                self.clipboard_process = subprocess.Popen(
                    [python_exe, clipboard_tool_path],
                    creationflags=subprocess.CREATE_NEW_CONSOLE
                )
            
            print(f"剪贴板工具已启动，PID: {self.clipboard_process.pid}")
            
        except Exception as e:
            QMessageBox.warning(self, '错误', f'启动剪贴板工具失败: {e}')
    
    def open_log_folder(self):
        """打开日志文件夹"""
        log_dir = os.path.abspath(self.record_manager.store.log_dir)
        if os.path.exists(log_dir):
            os.startfile(log_dir)
        else:
            print(f"日志目录不存在: {log_dir}")
    
    def quit_app(self):
        """退出应用程序"""
        # 关闭剪贴板工具进程
        if self.clipboard_process and self.clipboard_process.poll() is None:
            self.clipboard_process.terminate()
            self.clipboard_process.wait()
        
        self.record_manager.stop()
        QApplication.quit()
    
    def closeEvent(self, event):
        """
        窗口关闭事件
        不退出程序，而是最小化到系统托盘
        """
        event.ignore()  # 忽略关闭事件
        self.hide()     # 隐藏窗口
