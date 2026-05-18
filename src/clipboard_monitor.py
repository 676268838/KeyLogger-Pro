#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
剪贴板监控模块 - 监控复制粘贴操作
"""

import win32clipboard
import win32con
from datetime import datetime
import threading
import time


class ClipboardMonitor:
    """
    剪贴板监控器
    监控剪贴板内容变化，记录复制的内容
    """
    
    def __init__(self, callback):
        """
        初始化剪贴板监控器
        
        Args:
            callback: 回调函数，接收剪贴板内容作为参数
        """
        self.callback = callback
        self.last_content = None
        self.is_running = False
        self.monitor_thread = None
        self.check_interval = 0.5  # 检查间隔（秒）
    
    def start(self):
        """开始监控剪贴板"""
        if not self.is_running:
            self.is_running = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
    
    def stop(self):
        """停止监控剪贴板"""
        self.is_running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1)
    
    def _monitor_loop(self):
        """监控循环"""
        while self.is_running:
            try:
                content = self._get_clipboard_content()
                if content and content != self.last_content:
                    self.last_content = content
                    if self.callback:
                        self.callback(content)
            except Exception as e:
                print(f"剪贴板监控错误: {e}")
            
            time.sleep(self.check_interval)
    
    def _get_clipboard_content(self):
        """
        获取剪贴板内容
        
        Returns:
            str: 剪贴板文本内容，如果不是文本则返回 None
        """
        try:
            # 打开剪贴板
            win32clipboard.OpenClipboard()
            
            # 检查是否有文本内容
            if win32clipboard.IsClipboardFormatAvailable(win32con.CF_TEXT) or \
               win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
                # 获取 Unicode 文本
                content = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
                return content
            
            return None
            
        except Exception as e:
            return None
            
        finally:
            try:
                # 关闭剪贴板
                win32clipboard.CloseClipboard()
            except:
                pass
