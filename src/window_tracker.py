#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
窗口追踪模块 - 获取当前活动窗口信息
"""

import win32gui
import win32process
import psutil


class WindowTracker:
    """
    窗口信息追踪器
    获取当前活动窗口的标题和进程信息
    """
    
    def __init__(self):
        """初始化窗口追踪器"""
        pass
    
    def get_active_window_info(self):
        """
        获取当前活动窗口的信息
        
        Returns:
            dict: 包含 window_title 和 process_name 的字典
        """
        try:
            # 获取当前活动窗口的句柄
            hwnd = win32gui.GetForegroundWindow()
            
            # 获取窗口标题
            window_title = win32gui.GetWindowText(hwnd)
            
            # 获取窗口所属的线程ID和进程ID
            thread_id, process_id = win32process.GetWindowThreadProcessId(hwnd)
            
            # 获取进程名
            try:
                process = psutil.Process(process_id)
                process_name = process.name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                process_name = 'Unknown'
            
            return {
                'window_title': window_title if window_title else '无标题',
                'process_name': process_name
            }
            
        except Exception as e:
            # 出错时返回默认值
            return {
                'window_title': 'Unknown',
                'process_name': 'Unknown'
            }
