#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统托盘模块 - PyQt5 系统托盘图标
"""

from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction, QApplication
from PyQt5.QtGui import QIcon


class TrayIcon(QSystemTrayIcon):
    """
    系统托盘图标
    提供托盘菜单和快捷操作
    """
    
    def __init__(self, main_window):
        """
        初始化托盘图标
        
        Args:
            main_window: MainWindow 实例
        """
        super().__init__()
        self.main_window = main_window
        self.init_ui()
    
    def init_ui(self):
        """初始化托盘界面"""
        # 设置托盘图标（使用系统默认键盘图标）
        self.setIcon(QIcon.fromTheme('input-keyboard', QIcon()))
        self.setToolTip('KeyLogger - 记录中')
        
        # 创建右键菜单
        menu = QMenu()
        
        # 显示主窗口
        show_action = QAction('显示主窗口', self)
        show_action.triggered.connect(self.show_main_window)
        menu.addAction(show_action)
        
        # 打开日志文件夹
        open_action = QAction('打开日志文件夹', self)
        open_action.triggered.connect(self.main_window.open_log_folder)
        menu.addAction(open_action)
        
        # 分隔线
        menu.addSeparator()
        
        # 退出
        quit_action = QAction('退出', self)
        quit_action.triggered.connect(self.main_window.quit_app)
        menu.addAction(quit_action)
        
        # 设置菜单
        self.setContextMenu(menu)
        
        # 连接激活信号（双击托盘图标）
        self.activated.connect(self.on_activated)
    
    def on_activated(self, reason):
        """
        托盘图标激活事件
        
        Args:
            reason: 激活原因
        """
        # 双击托盘图标时显示主窗口
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_main_window()
    
    def show_main_window(self):
        """显示主窗口"""
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()
