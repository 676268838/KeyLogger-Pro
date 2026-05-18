#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
键盘监听模块 - 使用 pynput 监听全局键盘事件
"""

from pynput import keyboard


class KeyboardListener:
    """
    键盘监听器
    使用 pynput 库实现全局键盘监听
    """
    
    def __init__(self, callback):
        """
        初始化键盘监听器
        
        Args:
            callback: 回调函数，接收按键字符串作为参数
        """
        self.callback = callback
        self.listener = None
        self.is_running = False
    
    def start(self):
        """
        开始监听键盘事件
        在单独线程中运行
        """
        if not self.is_running:
            self.listener = keyboard.Listener(on_press=self._on_press)
            self.listener.start()
            self.is_running = True
    
    def stop(self):
        """
        停止监听键盘事件
        """
        if self.listener and self.is_running:
            self.listener.stop()
            self.is_running = False
    
    def _on_press(self, key):
        """
        按键按下回调函数
        
        Args:
            key: pynput.keyboard.Key 对象
        """
        try:
            # 将按键转换为字符串
            key_str = self._key_to_string(key)
            # 调用用户回调函数
            if self.callback:
                self.callback(key_str)
        except Exception as e:
            print(f"处理按键出错: {e}")
    
    def _key_to_string(self, key):
        """
        将 pynput 按键对象转换为可读的字符串
        
        Args:
            key: pynput.keyboard.Key 或 KeyCode 对象
            
        Returns:
            str: 按键的字符串表示
        """
        # 处理特殊按键（如空格、回车等）
        if isinstance(key, keyboard.Key):
            # 特殊按键映射表
            key_map = {
                keyboard.Key.space: 'Space',
                keyboard.Key.enter: 'Return',
                keyboard.Key.tab: 'Tab',
                keyboard.Key.backspace: 'Backspace',
                keyboard.Key.delete: 'Delete',
                keyboard.Key.esc: 'Escape',
                keyboard.Key.shift: 'Shift',
                keyboard.Key.shift_l: 'Shift_L',
                keyboard.Key.shift_r: 'Shift_R',
                keyboard.Key.ctrl: 'Ctrl',
                keyboard.Key.ctrl_l: 'Ctrl_L',
                keyboard.Key.ctrl_r: 'Ctrl_R',
                keyboard.Key.alt: 'Alt',
                keyboard.Key.alt_l: 'Alt_L',
                keyboard.Key.alt_r: 'Alt_R',
                keyboard.Key.cmd: 'Win',
                keyboard.Key.cmd_l: 'Win_L',
                keyboard.Key.cmd_r: 'Win_R',
                keyboard.Key.up: 'Up',
                keyboard.Key.down: 'Down',
                keyboard.Key.left: 'Left',
                keyboard.Key.right: 'Right',
                keyboard.Key.home: 'Home',
                keyboard.Key.end: 'End',
                keyboard.Key.page_up: 'PageUp',
                keyboard.Key.page_down: 'PageDown',
                keyboard.Key.insert: 'Insert',
                keyboard.Key.print_screen: 'PrintScreen',
                keyboard.Key.scroll_lock: 'ScrollLock',
                keyboard.Key.pause: 'Pause',
                keyboard.Key.num_lock: 'NumLock',
                keyboard.Key.caps_lock: 'CapsLock',
                keyboard.Key.f1: 'F1',
                keyboard.Key.f2: 'F2',
                keyboard.Key.f3: 'F3',
                keyboard.Key.f4: 'F4',
                keyboard.Key.f5: 'F5',
                keyboard.Key.f6: 'F6',
                keyboard.Key.f7: 'F7',
                keyboard.Key.f8: 'F8',
                keyboard.Key.f9: 'F9',
                keyboard.Key.f10: 'F10',
                keyboard.Key.f11: 'F11',
                keyboard.Key.f12: 'F12',
            }
            return key_map.get(key, key.name)
        
        # 处理普通字符按键
        else:
            # 去掉引号，如 'a' -> a
            key_str = str(key).replace("'", "")
            return key_str
