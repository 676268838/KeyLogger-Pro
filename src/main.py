#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
程序入口 - KeyLogger 主程序
"""

import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from record_manager import RecordManager
from main_window import MainWindow
from tray_icon import TrayIcon


def main():
    """
    主函数
    初始化应用程序，启动记录，运行事件循环
    """
    # 启用高分屏支持（解决高DPI显示器模糊问题）
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    
    # 创建应用程序
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # 关闭窗口不退出程序（因为有托盘）
    
    # 创建记录管理器并启动记录
    record_manager = RecordManager(log_dir='logs')
    record_manager.start()
    
    # 创建主窗口
    main_window = MainWindow(record_manager)
    
    # 创建系统托盘图标
    tray_icon = TrayIcon(main_window)
    tray_icon.show()
    
    # 显示主窗口
    main_window.show()
    
    # 运行应用程序事件循环
    exit_code = app.exec_()
    
    # 清理资源
    record_manager.stop()
    
    # 退出程序
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
