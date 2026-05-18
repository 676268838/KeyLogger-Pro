#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KeyLogger Pro - 集成键盘记录和剪贴板管理
一体化设计，直接显示图片预览
"""

import sys
import os
import json
import pickle
import hashlib
import threading
import time
from datetime import datetime
from io import BytesIO

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTabWidget, QListWidget, QListWidgetItem,
                             QLabel, QPushButton, QLineEdit, QMessageBox, 
                             QSystemTrayIcon, QMenu, QAction, QDialog, QTextEdit,
                             QShortcut, QSplitter, QFrame)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject, QSize
from PyQt5.QtGui import QIcon, QKeySequence, QPixmap, QImage

from pynput import keyboard
import win32gui
import win32process
import win32clipboard
import win32con
import psutil


# ==================== 数据模型 ====================

class KeyboardRecord:
    """键盘记录项"""
    def __init__(self, key, timestamp, window_title, process_name, input_text=""):
        self.key = key
        self.timestamp = timestamp
        self.window_title = window_title
        self.process_name = process_name
        self.input_text = input_text

class ClipboardRecord:
    """剪贴板记录项"""
    def __init__(self, content_type, content, timestamp, image_data=None):
        self.content_type = content_type  # 'text', 'image', 'files'
        self.content = content
        self.timestamp = timestamp
        self.image_data = image_data
        self.hash = self._calc_hash()
    
    def _calc_hash(self):
        if isinstance(self.content, bytes):
            return hashlib.md5(self.content).hexdigest()
        return hashlib.md5(str(self.content).encode()).hexdigest()
    
    def get_preview_text(self):
        if self.content_type == 'text':
            text = self.content.replace('\n', ' ')[:50]
            return text + '...' if len(self.content) > 50 else text
        elif self.content_type == 'image':
            return '[图片]'
        elif self.content_type == 'files':
            files = self.content if isinstance(self.content, list) else [self.content]
            return '[文件] ' + ', '.join(str(f) for f in files[:2])
        return '[未知]'
    
    def get_pixmap(self, size=100):
        """获取图片预览"""
        if self.content_type != 'image' or not self.image_data:
            return None
        try:
            image = QImage()
            image.loadFromData(self.image_data)
            if not image.isNull():
                scaled = image.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                return QPixmap.fromImage(scaled)
        except Exception as e:
            print(f"图片加载失败: {e}")
        return None


# ==================== 监控器 ====================

class KeyMonitor(QObject):
    """键盘监控器"""
    key_pressed = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.listener = None
        self.running = False
        self.input_buffer = []
        self.last_key_time = None
    
    def start(self):
        self.running = True
        self.listener = keyboard.Listener(on_press=self._on_press)
        self.listener.start()
    
    def stop(self):
        self.running = False
        if self.listener:
            self.listener.stop()
    
    def _on_press(self, key):
        try:
            if isinstance(key, keyboard.Key):
                key_str = key.name
            else:
                key_str = str(key).replace("'", "")
            self.key_pressed.emit(key_str)
        except:
            pass
    
    def get_input_text(self, key_str):
        """累积输入文字"""
        current_time = datetime.now()
        
        # 超时重置
        if self.last_key_time:
            if (current_time - self.last_key_time).total_seconds() > 2:
                self.input_buffer = []
        
        self.last_key_time = current_time
        
        # 处理按键
        if key_str in ['Return', 'Tab']:
            text = ''.join(self.input_buffer)
            self.input_buffer = []
            return text, True
        elif key_str == 'Backspace':
            if self.input_buffer:
                self.input_buffer.pop()
        elif len(key_str) == 1:
            self.input_buffer.append(key_str)
        elif key_str == 'Space':
            self.input_buffer.append(' ')
        
        return ''.join(self.input_buffer), False


class ClipboardMonitor(QObject):
    """剪贴板监控器"""
    content_changed = pyqtSignal(object)
    
    def __init__(self):
        super().__init__()
        self.running = False
        self.last_hash = None
        self.thread = None
    
    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._monitor)
        self.thread.daemon = True
        self.thread.start()
    
    def stop(self):
        self.running = False
    
    def _monitor(self):
        while self.running:
            try:
                record = self._get_clipboard_content()
                if record and record.hash != self.last_hash:
                    self.last_hash = record.hash
                    self.content_changed.emit(record)
            except Exception as e:
                print(f"剪贴板监控错误: {e}")
            time.sleep(0.5)
    
    def _get_clipboard_content(self):
        """获取剪贴板内容"""
        try:
            win32clipboard.OpenClipboard()
            
            # 文本
            if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
                text = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
                win32clipboard.CloseClipboard()
                if text and text.strip():
                    return ClipboardRecord('text', text, datetime.now())
            
            # 文件
            if win32clipboard.IsClipboardFormatAvailable(win32con.CF_HDROP):
                files = win32clipboard.GetClipboardData(win32con.CF_HDROP)
                win32clipboard.CloseClipboard()
                return ClipboardRecord('files', files, datetime.now())
            
            # 图片 - 读取为DIB并转换为BMP
            if win32clipboard.IsClipboardFormatAvailable(win32con.CF_DIB):
                try:
                    dib_data = win32clipboard.GetClipboardData(win32con.CF_DIB)
                    win32clipboard.CloseClipboard()
                    
                    # DIB转BMP
                    if dib_data:
                        bmp_data = b'BM' + (len(dib_data) + 14).to_bytes(4, 'little')
                        bmp_data += b'\x00\x00\x00\x00'
                        bmp_data += (54).to_bytes(4, 'little')  # 14 + 40
                        bmp_data += dib_data
                        
                        return ClipboardRecord('image', '[图片]', datetime.now(), bmp_data)
                except Exception as e:
                    print(f"图片读取失败: {e}")
            
            win32clipboard.CloseClipboard()
        except:
            try:
                win32clipboard.CloseClipboard()
            except:
                pass
        return None


# ==================== 存储 ====================

class DataStorage:
    """数据存储 - 保存为JSON和TXT双格式"""
    def __init__(self, data_dir='data'):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        
        # 文件路径
        date_str = datetime.now().strftime('%Y-%m-%d')
        self.keylog_json = os.path.join(data_dir, f'keylog_{date_str}.json')
        self.keylog_txt = os.path.join(data_dir, f'keylog_{date_str}.txt')
        self.clipboard_file = os.path.join(data_dir, 'clipboard.pkl')
        
        self.keyboard_records = []
        self.clipboard_records = []
        
        self.load()
        self.init_txt_file()
    
    def init_txt_file(self):
        """初始化文本日志文件"""
        if not os.path.exists(self.keylog_txt):
            with open(self.keylog_txt, 'w', encoding='utf-8') as f:
                f.write(f'=== 键盘记录日志 ===\n')
                f.write(f'日期: {datetime.now().strftime("%Y-%m-%d")}\n\n')
    
    def load(self):
        """加载历史记录"""
        # 加载键盘记录（JSON）
        if os.path.exists(self.keylog_json):
            try:
                with open(self.keylog_json, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.keyboard_records = data.get('records', [])
            except:
                self.keyboard_records = []
        
        # 加载剪贴板记录
        if os.path.exists(self.clipboard_file):
            try:
                with open(self.clipboard_file, 'rb') as f:
                    self.clipboard_records = pickle.load(f)
            except:
                self.clipboard_records = []
    
    def save_keyboard(self):
        """保存键盘记录（JSON + TXT）"""
        try:
            # 保存JSON
            with open(self.keylog_json, 'w', encoding='utf-8') as f:
                json.dump({'records': self.keyboard_records}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存JSON失败: {e}")
    
    def append_to_txt(self, record):
        """追加到文本文件"""
        try:
            with open(self.keylog_txt, 'a', encoding='utf-8') as f:
                timestamp = record.get('timestamp', '')
                process = record.get('process', '')
                window = record.get('window', '')
                key = record.get('key', '')
                input_text = record.get('input', '')
                
                if input_text:
                    line = f'[{timestamp}] [{process}] [{window}] {key} | 输入: "{input_text}"\n'
                else:
                    line = f'[{timestamp}] [{process}] [{window}] {key}\n'
                
                f.write(line)
                f.flush()
        except Exception as e:
            print(f"追加TXT失败: {e}")
    
    def save_clipboard(self):
        """保存剪贴板记录"""
        try:
            with open(self.clipboard_file, 'wb') as f:
                pickle.dump(self.clipboard_records, f)
        except Exception as e:
            print(f"保存剪贴板记录失败: {e}")
    
    def add_keyboard_record(self, record):
        """添加键盘记录"""
        self.keyboard_records.append(record)
        self.save_keyboard()
        self.append_to_txt(record)
    
    def add_clipboard_record(self, record):
        """添加剪贴板记录"""
        # 去重
        for existing in self.clipboard_records:
            if existing.hash == record.hash:
                existing.timestamp = record.timestamp
                self.clipboard_records.remove(existing)
                self.clipboard_records.insert(0, existing)
                self.save_clipboard()
                return
        
        self.clipboard_records.insert(0, record)
        self.save_clipboard()


# ==================== 主窗口 ====================

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.storage = DataStorage()
        self.key_monitor = KeyMonitor()
        self.clipboard_monitor = ClipboardMonitor()
        
        self.key_count = 0
        self.start_time = datetime.now()
        
        self.init_ui()
        self.init_tray()
        self.connect_signals()
        
        self.key_monitor.start()
        self.clipboard_monitor.start()
        
        # 加载历史记录到界面
        self.load_history_to_ui()
        self.refresh_clipboard_list()
    
    def init_ui(self):
        self.setWindowTitle('KeyLogger Pro - 键盘与剪贴板记录')
        self.setGeometry(100, 100, 800, 600)
        
        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 标签页
        self.tabs = QTabWidget()
        
        # 键盘记录页
        self.keyboard_tab = self.create_keyboard_tab()
        self.tabs.addTab(self.keyboard_tab, "📝 键盘记录")
        
        # 剪贴板页
        self.clipboard_tab = self.create_clipboard_tab()
        self.tabs.addTab(self.clipboard_tab, "📋 剪贴板")
        
        layout.addWidget(self.tabs)
        
        # 状态栏
        self.status_label = QLabel('就绪')
        layout.addWidget(self.status_label)
        
        # 定时更新
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_status)
        self.timer.start(1000)
    
    def create_keyboard_tab(self):
        """创建键盘记录页面"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 统计信息
        self.keyboard_stats = QLabel('按键次数: 0 | 运行时间: 0分钟')
        layout.addWidget(self.keyboard_stats)
        
        # 记录列表
        self.keyboard_list = QListWidget()
        self.keyboard_list.setStyleSheet('''
            QListWidget {
                font-family: Consolas, monospace;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #eee;
            }
        ''')
        layout.addWidget(self.keyboard_list)
        
        # 按钮
        btn_layout = QHBoxLayout()
        
        open_folder_btn = QPushButton('📁 打开数据文件夹')
        open_folder_btn.clicked.connect(self.open_data_folder)
        btn_layout.addWidget(open_folder_btn)
        
        clear_btn = QPushButton('🗑️ 清空记录')
        clear_btn.clicked.connect(self.clear_keyboard)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return widget
    
    def load_history_to_ui(self):
        """加载历史记录到界面"""
        # 加载键盘记录
        for record in reversed(self.storage.keyboard_records[-100:]):  # 只显示最近100条
            timestamp = record.get('timestamp', '')
            process = record.get('process', '')
            key = record.get('key', '')
            input_text = record.get('input', '')
            
            display = f"[{timestamp}] [{process}] {key}"
            if input_text:
                display += f" | 输入: {input_text[:20]}"
            
            self.keyboard_list.insertItem(0, display)
        
        # 更新计数
        self.key_count = len(self.storage.keyboard_records)
    
    def create_clipboard_tab(self):
        """创建剪贴板页面"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 搜索框
        self.clipboard_search = QLineEdit()
        self.clipboard_search.setPlaceholderText('🔍 搜索剪贴板内容...')
        self.clipboard_search.textChanged.connect(self.refresh_clipboard_list)
        layout.addWidget(self.clipboard_search)
        
        # 记录列表（带图标）
        self.clipboard_list = QListWidget()
        self.clipboard_list.setIconSize(QSize(80, 80))
        self.clipboard_list.setStyleSheet('''
            QListWidget {
                font-size: 13px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #ddd;
                min-height: 60px;
            }
            QListWidget::item:selected {
                background-color: #4a90d9;
                color: white;
            }
        ''')
        self.clipboard_list.itemDoubleClicked.connect(self.on_clipboard_double_click)
        layout.addWidget(self.clipboard_list)
        
        # 按钮
        btn_layout = QHBoxLayout()
        
        copy_btn = QPushButton('📋 复制选中')
        copy_btn.clicked.connect(self.copy_clipboard_item)
        btn_layout.addWidget(copy_btn)
        
        preview_btn = QPushButton('👁️ 预览图片')
        preview_btn.clicked.connect(self.preview_image)
        btn_layout.addWidget(preview_btn)
        
        delete_btn = QPushButton('🗑️ 删除')
        delete_btn.clicked.connect(self.delete_clipboard_item)
        btn_layout.addWidget(delete_btn)
        
        clear_btn = QPushButton('清空全部')
        clear_btn.clicked.connect(self.clear_clipboard)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return widget
    
    def init_tray(self):
        """初始化系统托盘"""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon.fromTheme('input-keyboard', QIcon()))
        self.tray_icon.setToolTip('KeyLogger Pro')
        
        menu = QMenu()
        
        show_action = QAction('显示窗口', self)
        show_action.triggered.connect(self.show)
        menu.addAction(show_action)
        
        menu.addSeparator()
        
        quit_action = QAction('退出', self)
        quit_action.triggered.connect(self.quit)
        menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self.on_tray_click)
        self.tray_icon.show()
    
    def connect_signals(self):
        """连接信号"""
        self.key_monitor.key_pressed.connect(self.on_key_pressed)
        self.clipboard_monitor.content_changed.connect(self.on_clipboard_changed)
    
    def on_key_pressed(self, key_str):
        """处理按键"""
        self.key_count += 1
        
        # 获取窗口信息
        try:
            hwnd = win32gui.GetForegroundWindow()
            window_title = win32gui.GetWindowText(hwnd)
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            process_name = psutil.Process(pid).name()
        except:
            window_title = 'Unknown'
            process_name = 'Unknown'
        
        # 累积输入
        input_text, is_complete = self.key_monitor.get_input_text(key_str)
        
        # 创建记录
        record = {
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'key': key_str,
            'window': window_title,
            'process': process_name,
            'input': input_text
        }
        
        self.storage.add_keyboard_record(record)
        
        # 显示在列表
        display = f"[{record['timestamp']}] [{process_name}] {key_str}"
        if input_text:
            display += f" | 输入: {input_text[:20]}"
        
        self.keyboard_list.insertItem(0, display)
        if self.keyboard_list.count() > 100:
            self.keyboard_list.takeItem(100)
    
    def on_clipboard_changed(self, record):
        """处理剪贴板变化"""
        self.storage.add_clipboard_record(record)
        self.refresh_clipboard_list()
        self.status_label.setText(f'剪贴板更新: {record.get_preview_text()[:30]}')
    
    def refresh_clipboard_list(self):
        """刷新剪贴板列表"""
        search = self.clipboard_search.text().lower()
        self.clipboard_list.clear()
        
        for record in self.storage.clipboard_records:
            # 搜索过滤
            if search and search not in record.get_preview_text().lower():
                continue
            
            time_str = record.timestamp.strftime('%H:%M:%S')
            
            if record.content_type == 'image':
                # 图片项 - 显示缩略图
                pixmap = record.get_pixmap(80)
                if pixmap:
                    item = QListWidgetItem()
                    item.setIcon(QIcon(pixmap))
                    item.setText(f'[{time_str}] [图片]')
                    item.setData(Qt.UserRole, record)
                    self.clipboard_list.addItem(item)
                else:
                    item = QListWidgetItem(f'[{time_str}] [图片-无法预览]')
                    item.setData(Qt.UserRole, record)
                    self.clipboard_list.addItem(item)
            else:
                # 文本项
                preview = record.get_preview_text()
                item = QListWidgetItem(f'[{time_str}] {preview}')
                item.setData(Qt.UserRole, record)
                self.clipboard_list.addItem(item)
    
    def on_clipboard_double_click(self, item):
        """双击剪贴板项"""
        record = item.data(Qt.UserRole)
        if record and record.content_type == 'image':
            self.preview_image()
        else:
            self.copy_clipboard_item()
    
    def copy_clipboard_item(self):
        """复制剪贴板项"""
        item = self.clipboard_list.currentItem()
        if not item:
            QMessageBox.information(self, '提示', '请先选择一项')
            return
        
        record = item.data(Qt.UserRole)
        if not record:
            return
        
        try:
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            
            if record.content_type == 'text':
                win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, record.content)
            elif record.content_type == 'image' and record.image_data:
                # 设置图片数据
                win32clipboard.SetClipboardData(win32con.CF_DIB, record.image_data[14:])
            elif record.content_type == 'files':
                win32clipboard.SetClipboardData(win32con.CF_HDROP, record.content)
            
            win32clipboard.CloseClipboard()
            self.status_label.setText('✓ 已复制到剪贴板')
        except Exception as e:
            QMessageBox.warning(self, '错误', f'复制失败: {e}')
    
    def preview_image(self):
        """预览图片"""
        item = self.clipboard_list.currentItem()
        if not item:
            QMessageBox.information(self, '提示', '请先选择一张图片')
            return
        
        record = item.data(Qt.UserRole)
        if not record or record.content_type != 'image':
            QMessageBox.information(self, '提示', '选中的不是图片')
            return
        
        pixmap = record.get_pixmap(500)
        if not pixmap:
            QMessageBox.information(self, '提示', '无法加载图片预览')
            return
        
        # 创建预览对话框
        dialog = QDialog(self)
        dialog.setWindowTitle('图片预览')
        dialog.setMinimumSize(600, 500)
        
        layout = QVBoxLayout(dialog)
        
        label = QLabel()
        label.setPixmap(pixmap)
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        
        btn = QPushButton('关闭')
        btn.clicked.connect(dialog.accept)
        layout.addWidget(btn)
        
        dialog.exec_()
    
    def delete_clipboard_item(self):
        """删除剪贴板项"""
        row = self.clipboard_list.currentRow()
        if row >= 0:
            self.storage.clipboard_records.pop(row)
            self.storage.save_clipboard()
            self.refresh_clipboard_list()
            self.status_label.setText('已删除')
    
    def clear_clipboard(self):
        """清空剪贴板"""
        reply = QMessageBox.question(self, '确认', '确定清空所有剪贴板记录？')
        if reply == QMessageBox.Yes:
            self.storage.clipboard_records = []
            self.storage.save_clipboard()
            self.refresh_clipboard_list()
            self.status_label.setText('剪贴板已清空')
    
    def clear_keyboard(self):
        """清空键盘记录"""
        reply = QMessageBox.question(self, '确认', '确定清空所有键盘记录？')
        if reply == QMessageBox.Yes:
            self.storage.keyboard_records = []
            self.storage.save_keyboard()
            self.keyboard_list.clear()
            self.status_label.setText('键盘记录已清空')
    
    def open_data_folder(self):
        """打开数据文件夹"""
        os.startfile(os.path.abspath(self.storage.data_dir))
    
    def update_status(self):
        """更新状态"""
        elapsed = datetime.now() - self.start_time
        minutes = int(elapsed.total_seconds() // 60)
        self.keyboard_stats.setText(f'按键次数: {self.key_count} | 运行时间: {minutes}分钟')
    
    def on_tray_click(self, reason):
        """托盘点击"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.show()
            self.raise_()
    
    def closeEvent(self, event):
        """关闭事件"""
        event.ignore()
        self.hide()
        self.status_label.setText('已最小化到托盘')
    
    def quit(self):
        """退出"""
        self.key_monitor.stop()
        self.clipboard_monitor.stop()
        self.tray_icon.hide()
        QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
