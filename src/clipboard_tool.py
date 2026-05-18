#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
剪贴板工具 - 带图片预览的剪贴板历史管理器
"""

import sys
import os
import pickle
import hashlib
import io
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QListWidget, QListWidgetItem, QLineEdit,
                             QLabel, QPushButton, QMessageBox, QSystemTrayIcon,
                             QMenu, QAction, QDialog, QTextEdit, QShortcut,
                             QListView, QStyledItemDelegate, QStyleOptionViewItem,
                             QStyle)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject, QSize
from PyQt5.QtGui import QIcon, QKeySequence, QPixmap, QImage, QColor
import win32clipboard
import win32con
import threading
import time


class ClipboardItem:
    """剪贴板项目"""
    
    def __init__(self, content_type, content, timestamp=None, image_data=None):
        self.content_type = content_type  # 'text', 'html', 'rtf', 'image', 'files'
        self.content = content
        self.timestamp = timestamp or datetime.now()
        self.hash = self._calculate_hash()
        self.image_data = image_data  # 图片的二进制数据
        self.image_preview = None  # 图片预览（QPixmap）
    
    def _calculate_hash(self):
        """计算内容哈希用于去重"""
        if isinstance(self.content, bytes):
            return hashlib.md5(self.content).hexdigest()
        else:
            return hashlib.md5(str(self.content).encode('utf-8')).hexdigest()
    
    def get_preview(self, max_length=50):
        """获取内容预览"""
        if self.content_type == 'text':
            text = self.content.replace('\n', ' ').replace('\r', '')
            if len(text) > max_length:
                return text[:max_length] + '...'
            return text
        elif self.content_type == 'html':
            return '[HTML] ' + str(self.content)[:max_length] + '...'
        elif self.content_type == 'rtf':
            return '[富文本] ' + str(self.content)[:max_length] + '...'
        elif self.content_type == 'image':
            return '[图片]'
        elif self.content_type == 'files':
            files = self.content if isinstance(self.content, list) else [self.content]
            return '[文件] ' + ', '.join(str(f) for f in files[:3])
        return '[未知]'
    
    def get_display_time(self):
        """获取显示时间"""
        return self.timestamp.strftime('%H:%M:%S')
    
    def get_image_pixmap(self, max_size=200):
        """获取图片的QPixmap预览"""
        if self.content_type != 'image' or not self.image_data:
            return None
        
        if self.image_preview is None:
            try:
                image = QImage()
                image.loadFromData(self.image_data)
                if not image.isNull():
                    # 缩放图片
                    scaled_image = image.scaled(max_size, max_size, 
                                                Qt.KeepAspectRatio, 
                                                Qt.SmoothTransformation)
                    self.image_preview = QPixmap.fromImage(scaled_image)
            except Exception as e:
                print(f"图片预览生成失败: {e}")
        
        return self.image_preview


class ClipboardMonitor(QObject):
    """剪贴板监控器"""
    
    clipboard_changed = pyqtSignal(object)
    
    def __init__(self):
        super().__init__()
        self.is_running = False
        self.monitor_thread = None
        self.last_content_hash = None
        self.check_interval = 0.5
    
    def start(self):
        """开始监控"""
        if not self.is_running:
            self.is_running = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
    
    def stop(self):
        """停止监控"""
        self.is_running = False
    
    def _monitor_loop(self):
        """监控循环"""
        while self.is_running:
            try:
                item = self._get_clipboard_item()
                if item and item.hash != self.last_content_hash:
                    self.last_content_hash = item.hash
                    self.clipboard_changed.emit(item)
            except Exception as e:
                print(f"剪贴板监控错误: {e}")
            
            time.sleep(self.check_interval)
    
    def _get_clipboard_item(self):
        """获取剪贴板内容"""
        try:
            win32clipboard.OpenClipboard()
            
            try:
                # 检查Unicode文本
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
                    try:
                        text = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
                        if text and isinstance(text, str) and text.strip():
                            win32clipboard.CloseClipboard()
                            return ClipboardItem('text', text)
                    except:
                        pass
                
                # 检查普通文本
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_TEXT):
                    try:
                        text = win32clipboard.GetClipboardData(win32con.CF_TEXT)
                        if text:
                            if isinstance(text, bytes):
                                try:
                                    text = text.decode('utf-8')
                                except:
                                    text = text.decode('gbk', errors='ignore')
                            if text.strip():
                                win32clipboard.CloseClipboard()
                                return ClipboardItem('text', text)
                    except:
                        pass
                
                # 检查文件路径
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_HDROP):
                    try:
                        files = win32clipboard.GetClipboardData(win32con.CF_HDROP)
                        if files:
                            win32clipboard.CloseClipboard()
                            return ClipboardItem('files', files)
                    except:
                        pass
                
                # 检查图片（DIB格式）
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_DIB):
                    try:
                        # 获取DIB数据
                        dib_data = win32clipboard.GetClipboardData(win32con.CF_DIB)
                        if dib_data:
                            # 尝试转换为图片
                            image_data = self._dib_to_image(dib_data)
                            if image_data:
                                win32clipboard.CloseClipboard()
                                return ClipboardItem('image', '[图片]', image_data=image_data)
                    except Exception as e:
                        print(f"读取图片失败: {e}")
                
                # 检查位图
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_BITMAP):
                    win32clipboard.CloseClipboard()
                    return ClipboardItem('image', '[位图]', image_data=None)
                    
            finally:
                try:
                    win32clipboard.CloseClipboard()
                except:
                    pass
            
            return None
            
        except Exception as e:
            try:
                win32clipboard.CloseClipboard()
            except:
                pass
            return None
    
    def _dib_to_image(self, dib_data):
        """将DIB数据转换为图片字节"""
        try:
            # DIB数据转换为BMP格式
            if isinstance(dib_data, bytes):
                # 创建BMP文件头
                bmp_header = b'BM'
                file_size = len(dib_data) + 14
                bmp_header += file_size.to_bytes(4, 'little')
                bmp_header += b'\x00\x00\x00\x00'  # 保留
                bmp_header += (14 + 40).to_bytes(4, 'little')  # 数据偏移
                
                # 组合BMP文件
                bmp_data = bmp_header + dib_data
                return bmp_data
        except Exception as e:
            print(f"DIB转换失败: {e}")
        return None


class ClipboardStorage:
    """剪贴板存储管理器"""
    
    def __init__(self, data_dir='clipboard_data'):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.data_file = os.path.join(data_dir, 'clipboard_history.pkl')
        self.items = []
        self.load()
    
    def load(self):
        """加载历史记录"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'rb') as f:
                    self.items = pickle.load(f)
            except Exception as e:
                print(f"加载历史记录失败: {e}")
                self.items = []
        else:
            self.items = []
    
    def save(self):
        """保存历史记录"""
        try:
            with open(self.data_file, 'wb') as f:
                pickle.dump(self.items, f)
        except Exception as e:
            print(f"保存历史记录失败: {e}")
    
    def add_item(self, item):
        """添加项目（自动去重）"""
        for existing in self.items:
            if existing.hash == item.hash:
                existing.timestamp = item.timestamp
                self.items.remove(existing)
                self.items.insert(0, existing)
                self.save()
                return False
        
        self.items.insert(0, item)
        self.save()
        return True
    
    def get_items(self, search_text=None):
        """获取项目列表"""
        if search_text:
            search_lower = search_text.lower()
            return [item for item in self.items 
                    if search_lower in item.get_preview(1000).lower()]
        return self.items
    
    def clear(self):
        """清空历史"""
        self.items = []
        self.save()


class ImagePreviewDialog(QDialog):
    """图片预览对话框"""
    
    def __init__(self, pixmap, parent=None):
        super().__init__(parent)
        self.setWindowTitle('图片预览')
        self.setMinimumSize(400, 300)
        
        layout = QVBoxLayout(self)
        
        # 图片标签
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setPixmap(pixmap)
        layout.addWidget(self.image_label)
        
        # 关闭按钮
        close_btn = QPushButton('关闭')
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)


class ClipboardToolWindow(QMainWindow):
    """剪贴板工具主窗口"""
    
    def __init__(self):
        super().__init__()
        self.storage = ClipboardStorage()
        self.monitor = ClipboardMonitor()
        self.monitor.clipboard_changed.connect(self.on_clipboard_changed)
        self.tray_icon = None
        
        self.init_ui()
        self.init_tray()
        self.monitor.start()
        self.refresh_list()
    
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle('剪贴板工具')
        self.setGeometry(100, 100, 600, 700)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # 标题
        title = QLabel('📋 剪贴板历史')
        title.setStyleSheet('font-size: 18px; font-weight: bold; padding: 5px;')
        layout.addWidget(title)
        
        # 搜索框
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText('🔍 搜索...')
        self.search_box.textChanged.connect(self.on_search)
        layout.addWidget(self.search_box)
        
        # 列表（使用图标模式显示图片）
        self.list_widget = QListWidget()
        self.list_widget.setViewMode(QListView.ListMode)
        self.list_widget.setIconSize(QSize(100, 100))
        self.list_widget.setStyleSheet('''
            QListWidget {
                border: 1px solid #ddd;
                border-radius: 5px;
                font-size: 13px;
            }
            QListWidget::item {
                padding: 10px;
                border-bottom: 1px solid #eee;
                min-height: 50px;
            }
            QListWidget::item:selected {
                background-color: #4a90d9;
                color: white;
            }
        ''')
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        self.list_widget.itemDoubleClicked.connect(self.on_item_double_clicked)
        layout.addWidget(self.list_widget)
        
        # 按钮栏
        btn_layout = QHBoxLayout()
        
        self.copy_btn = QPushButton('📋 复制')
        self.copy_btn.clicked.connect(self.copy_selected)
        btn_layout.addWidget(self.copy_btn)
        
        self.preview_btn = QPushButton('👁️ 预览图片')
        self.preview_btn.clicked.connect(self.preview_image)
        btn_layout.addWidget(self.preview_btn)
        
        self.edit_btn = QPushButton('✏️ 编辑')
        self.edit_btn.clicked.connect(self.edit_selected)
        btn_layout.addWidget(self.edit_btn)
        
        self.delete_btn = QPushButton('🗑️ 删除')
        self.delete_btn.clicked.connect(self.delete_selected)
        btn_layout.addWidget(self.delete_btn)
        
        layout.addLayout(btn_layout)
        
        # 第二行按钮
        btn_layout2 = QHBoxLayout()
        
        self.clear_btn = QPushButton('清空全部')
        self.clear_btn.clicked.connect(self.clear_history)
        btn_layout2.addWidget(self.clear_btn)
        
        self.hide_btn = QPushButton('隐藏到托盘')
        self.hide_btn.clicked.connect(self.hide)
        btn_layout2.addWidget(self.hide_btn)
        
        layout.addLayout(btn_layout2)
        
        # 状态栏
        self.status_label = QLabel('就绪')
        self.status_label.setStyleSheet('color: #666; font-size: 12px;')
        layout.addWidget(self.status_label)
        
        # 快捷键
        QShortcut(QKeySequence('Escape'), self).activated.connect(self.hide)
        QShortcut(QKeySequence('Delete'), self).activated.connect(self.delete_selected)
    
    def init_tray(self):
        """初始化系统托盘"""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon.fromTheme('edit-paste', QIcon()))
        self.tray_icon.setToolTip('剪贴板工具')
        
        menu = QMenu()
        
        show_action = QAction('显示窗口', self)
        show_action.triggered.connect(self.show_window)
        menu.addAction(show_action)
        
        menu.addSeparator()
        
        quit_action = QAction('退出', self)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()
    
    def on_tray_activated(self, reason):
        """托盘图标激活"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_window()
    
    def show_window(self):
        """显示窗口"""
        self.show()
        self.raise_()
        self.activateWindow()
        self.refresh_list()
    
    def quit_app(self):
        """退出应用"""
        self.monitor.stop()
        self.tray_icon.hide()
        QApplication.quit()
    
    def refresh_list(self, search_text=None):
        """刷新列表"""
        self.list_widget.clear()
        items = self.storage.get_items(search_text)
        
        for item in items:
            time_str = item.get_display_time()
            
            if item.content_type == 'image' and item.image_data:
                # 图片项 - 显示缩略图
                pixmap = item.get_image_pixmap(80)
                if pixmap:
                    list_item = QListWidgetItem()
                    list_item.setIcon(QIcon(pixmap))
                    list_item.setText(f'[{time_str}] [图片]')
                    list_item.setData(Qt.UserRole, item)
                    self.list_widget.addItem(list_item)
                else:
                    list_item = QListWidgetItem(f'[{time_str}] [图片]')
                    list_item.setData(Qt.UserRole, item)
                    self.list_widget.addItem(list_item)
            else:
                # 文本项
                preview = item.get_preview(60)
                display_text = f'[{time_str}] {preview}'
                list_item = QListWidgetItem(display_text)
                list_item.setData(Qt.UserRole, item)
                self.list_widget.addItem(list_item)
        
        self.status_label.setText(f'共 {len(items)} 条记录')
    
    def on_clipboard_changed(self, item):
        """剪贴板变化"""
        if self.storage.add_item(item):
            self.refresh_list(self.search_box.text())
    
    def on_search(self, text):
        """搜索"""
        self.refresh_list(text)
    
    def on_item_clicked(self, item):
        """单击项目"""
        clipboard_item = item.data(Qt.UserRole)
        if clipboard_item:
            self.status_label.setText(f'类型: {clipboard_item.content_type} | 时间: {clipboard_item.get_display_time()}')
    
    def on_item_double_clicked(self, item):
        """双击项目"""
        clipboard_item = item.data(Qt.UserRole)
        if clipboard_item and clipboard_item.content_type == 'image':
            self.preview_image()
        else:
            self.copy_selected()
    
    def preview_image(self):
        """预览图片"""
        current_item = self.list_widget.currentItem()
        if not current_item:
            QMessageBox.information(self, '提示', '请先选择一张图片')
            return
        
        clipboard_item = current_item.data(Qt.UserRole)
        if not clipboard_item or clipboard_item.content_type != 'image':
            QMessageBox.information(self, '提示', '选中的不是图片')
            return
        
        pixmap = clipboard_item.get_image_pixmap(600)
        if pixmap:
            dialog = ImagePreviewDialog(pixmap, self)
            dialog.exec_()
        else:
            QMessageBox.information(self, '提示', '无法预览此图片')
    
    def copy_selected(self):
        """复制选中项"""
        current_item = self.list_widget.currentItem()
        if not current_item:
            QMessageBox.information(self, '提示', '请先选择一项')
            return
        
        clipboard_item = current_item.data(Qt.UserRole)
        if not clipboard_item:
            return
        
        try:
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            
            if clipboard_item.content_type == 'text':
                win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, clipboard_item.content)
            elif clipboard_item.content_type == 'image' and clipboard_item.image_data:
                # 复制图片数据回剪贴板
                win32clipboard.SetClipboardData(win32con.CF_DIB, clipboard_item.image_data[14:])  # 去掉BMP头
            else:
                win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, str(clipboard_item.content))
            
            win32clipboard.CloseClipboard()
            self.status_label.setText('✓ 已复制')
        except Exception as e:
            QMessageBox.warning(self, '错误', f'复制失败: {e}')
    
    def edit_selected(self):
        """编辑选中项"""
        current_item = self.list_widget.currentItem()
        if not current_item:
            QMessageBox.information(self, '提示', '请先选择一项')
            return
        
        clipboard_item = current_item.data(Qt.UserRole)
        if not clipboard_item or clipboard_item.content_type != 'text':
            QMessageBox.information(self, '提示', '只有文本可以编辑')
            return
        
        dialog = QDialog(self)
        dialog.setWindowTitle('编辑内容')
        dialog.setGeometry(200, 200, 500, 300)
        
        layout = QVBoxLayout(dialog)
        
        text_edit = QTextEdit()
        text_edit.setPlainText(clipboard_item.content)
        layout.addWidget(text_edit)
        
        btn_layout = QHBoxLayout()
        
        save_btn = QPushButton('保存')
        save_btn.clicked.connect(lambda: self.save_edit(dialog, text_edit, clipboard_item))
        btn_layout.addWidget(save_btn)
        
        cancel_btn = QPushButton('取消')
        cancel_btn.clicked.connect(dialog.reject)
        btn_layout.addWidget(cancel_btn)
        
        layout.addLayout(btn_layout)
        dialog.exec_()
    
    def save_edit(self, dialog, text_edit, clipboard_item):
        """保存编辑"""
        new_content = text_edit.toPlainText()
        if new_content != clipboard_item.content:
            clipboard_item.content = new_content
            clipboard_item.timestamp = datetime.now()
            clipboard_item.hash = clipboard_item._calculate_hash()
            self.storage.save()
            self.refresh_list(self.search_box.text())
            self.status_label.setText('✓ 已更新')
        dialog.accept()
    
    def delete_selected(self):
        """删除选中项"""
        current_row = self.list_widget.currentRow()
        if current_row >= 0:
            self.storage.items.pop(current_row)
            self.storage.save()
            self.refresh_list(self.search_box.text())
            self.status_label.setText('已删除')
    
    def clear_history(self):
        """清空历史"""
        reply = QMessageBox.question(self, '确认', '确定清空所有记录？')
        if reply == QMessageBox.Yes:
            self.storage.clear()
            self.refresh_list()
            self.status_label.setText('已清空')
    
    def closeEvent(self, event):
        """关闭事件"""
        event.ignore()
        self.hide()


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    window = ClipboardToolWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
