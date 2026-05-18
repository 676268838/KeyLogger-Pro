#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
记录管理器 - 整合键盘监听、窗口追踪、剪贴板监控和数据存储
支持记录完整输入内容和粘贴内容
"""

from datetime import datetime
from keyboard_listener import KeyboardListener
from window_tracker import WindowTracker
from clipboard_monitor import ClipboardMonitor
from data_store import DataStore


class RecordManager:
    """
    记录管理器
    协调键盘监听、窗口信息获取、剪贴板监控和数据存储
    支持记录完整输入内容和粘贴内容
    """
    
    def __init__(self, log_dir='logs'):
        """
        初始化记录管理器
        
        Args:
            log_dir: 日志保存目录
        """
        # 创建各组件
        self.keyboard = KeyboardListener(self._on_key_press)
        self.window = WindowTracker()
        self.clipboard = ClipboardMonitor(self._on_clipboard_change)
        self.store = DataStore(log_dir)
        
        # 统计信息
        self.key_count = 0
        self.start_time = None
        
        # 输入缓冲区 - 用于累积完整输入内容
        self.input_buffer = []
        self.last_key_time = None
        self.input_timeout = 2.0  # 输入超时时间（秒）
        
        # 当前窗口信息（用于检测窗口变化）
        self.current_window = None
    
    def start(self):
        """
        开始记录
        启动键盘监听和剪贴板监控，记录开始时间
        """
        self.start_time = datetime.now()
        self.keyboard.start()
        self.clipboard.start()
        print("记录已启动（含剪贴板监控）")
    
    def stop(self):
        """
        停止记录
        停止键盘监听和剪贴板监控，关闭数据存储
        """
        # 保存最后未完成的输入
        self._flush_input_buffer()
        
        self.keyboard.stop()
        self.clipboard.stop()
        self.store.close()
        print("记录已停止")
    
    def _on_key_press(self, key_str):
        """
        按键处理回调函数
        
        Args:
            key_str: 按键字符串
        """
        # 增加按键计数
        self.key_count += 1
        
        # 获取当前窗口信息
        window_info = self.window.get_active_window_info()
        window_id = f"{window_info['process_name']}_{window_info['window_title']}"
        
        # 检测窗口变化，如果窗口变化，保存之前的输入
        if self.current_window and self.current_window != window_id:
            self._flush_input_buffer()
        
        self.current_window = window_id
        
        # 检测输入超时，如果超时，保存之前的输入
        current_time = datetime.now()
        if self.last_key_time:
            time_diff = (current_time - self.last_key_time).total_seconds()
            if time_diff > self.input_timeout and self.input_buffer:
                self._flush_input_buffer()
        
        self.last_key_time = current_time
        
        # 处理按键
        # 如果是回车或Tab，保存当前输入并开始新的输入
        if key_str in ['Return', 'Tab']:
            self.input_buffer.append(key_str)
            self._flush_input_buffer()
        # 如果是退格，删除最后一个字符
        elif key_str == 'Backspace':
            if self.input_buffer:
                self.input_buffer.pop()
        # 如果是普通字符，添加到缓冲区
        elif len(key_str) == 1 or key_str in ['Space']:
            if key_str == 'Space':
                self.input_buffer.append(' ')
            else:
                self.input_buffer.append(key_str)
        # Ctrl+V 粘贴（检测 Ctrl+V 组合）
        elif key_str == 'Ctrl_L' or key_str == 'Ctrl_R':
            # 只是按下 Ctrl，等待后续按键
            pass
        # 其他特殊键，保存当前输入
        else:
            if self.input_buffer:
                self._flush_input_buffer()
        
        # 创建单条按键记录
        record = {
            'timestamp': current_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'key': key_str,
            'window_title': window_info['window_title'],
            'process_name': window_info['process_name'],
            'input_text': ''.join(self.input_buffer) if self.input_buffer else '',
            'type': 'keypress'
        }
        
        # 保存记录
        self.store.save_record(record)
    
    def _on_clipboard_change(self, content):
        """
        剪贴板变化回调函数
        
        Args:
            content: 剪贴板内容
        """
        # 获取当前窗口信息
        window_info = self.window.get_active_window_info()
        
        # 创建剪贴板记录
        record = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'key': '[CLIPBOARD]',
            'window_title': window_info['window_title'],
            'process_name': window_info['process_name'],
            'input_text': content,
            'type': 'clipboard'
        }
        
        # 保存记录
        self.store.save_clipboard(record)
        
        print(f"剪贴板内容已记录: {content[:50]}..." if len(content) > 50 else f"剪贴板内容已记录: {content}")
    
    def _flush_input_buffer(self):
        """
        将输入缓冲区的内容保存为完整输入记录
        """
        if self.input_buffer:
            input_text = ''.join(self.input_buffer)
            if input_text.strip():  # 只保存非空内容
                # 获取当前窗口信息
                window_info = self.window.get_active_window_info()
                
                # 创建完整输入记录
                full_input_record = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
                    'key': '[FULL_INPUT]',
                    'window_title': window_info['window_title'],
                    'process_name': window_info['process_name'],
                    'input_text': input_text,
                    'type': 'full_input'
                }
                
                # 保存完整输入记录
                self.store.save_full_input(full_input_record)
            
            # 清空缓冲区
            self.input_buffer = []
    
    def get_stats(self):
        """
        获取统计信息
        
        Returns:
            dict: 包含 key_count（按键次数）和 duration（记录时长）
        """
        if self.start_time:
            # 计算记录时长
            duration = datetime.now() - self.start_time
            total_seconds = int(duration.total_seconds())
            
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            
            if hours > 0:
                duration_str = f'{hours}小时 {minutes}分钟'
            else:
                duration_str = f'{minutes}分钟'
            
            return {
                'key_count': self.key_count,
                'duration': duration_str
            }
        
        return {'key_count': 0, 'duration': '0分钟'}
