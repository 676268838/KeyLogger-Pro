#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据存储模块 - 负责保存键盘记录到 JSON 和 TXT 文件
支持记录完整输入内容
"""

import json
import os
from datetime import datetime


class DataStore:
    """数据存储管理器 - 同时保存 JSON 和 TXT 两种格式"""
    
    def __init__(self, log_dir='logs'):
        """
        初始化数据存储
        
        Args:
            log_dir: 日志文件保存目录，默认为 'logs'
        """
        self.log_dir = log_dir
        # 创建日志目录（如果不存在）
        os.makedirs(log_dir, exist_ok=True)
        
        self.current_date = None
        self.json_data = {'date': '', 'records': [], 'full_inputs': [], 'clipboard': []}
        self.txt_file = None
        self.full_input_file = None
    
    def start_new_day(self):
        """
        开始新的一天记录
        如果日期变化，关闭旧文件，创建新文件
        """
        today = datetime.now().strftime('%Y-%m-%d')
        
        # 如果日期变化，需要切换文件
        if today != self.current_date:
            # 关闭旧文件
            self._close_files()
            
            # 初始化新文件
            self.current_date = today
            self.json_data = {'date': today, 'records': [], 'full_inputs': [], 'clipboard': []}
            
            json_path = os.path.join(self.log_dir, f'keylog_{today}.json')
            txt_path = os.path.join(self.log_dir, f'keylog_{today}.txt')
            full_input_path = os.path.join(self.log_dir, f'full_input_{today}.txt')
            
            # 如果 JSON 文件已存在，加载已有数据
            if os.path.exists(json_path):
                try:
                    with open(json_path, 'r', encoding='utf-8') as f:
                        self.json_data = json.load(f)
                        # 确保有 full_inputs 和 clipboard 字段
                        if 'full_inputs' not in self.json_data:
                            self.json_data['full_inputs'] = []
                        if 'clipboard' not in self.json_data:
                            self.json_data['clipboard'] = []
                except Exception as e:
                    print(f"加载已有数据失败: {e}")
            
            # 打开文本文件（追加模式）
            self.txt_file = open(txt_path, 'a', encoding='utf-8')
            
            # 打开完整输入文件（追加模式）
            self.full_input_file = open(full_input_path, 'a', encoding='utf-8')
            
            # 如果是新文件（大小为0），写入头部信息
            if os.path.getsize(txt_path) == 0:
                self.txt_file.write(f'=== 键盘记录日志 ===\n')
                self.txt_file.write(f'日期: {today}\n\n')
                self.txt_file.flush()
            
            # 如果是新的完整输入文件，写入头部
            if os.path.getsize(full_input_path) == 0:
                self.full_input_file.write(f'=== 完整输入内容记录 ===\n')
                self.full_input_file.write(f'日期: {today}\n')
                self.full_input_file.write(f'格式: [时间] [应用程序] [窗口标题]\n')
                self.full_input_file.write(f'内容: <输入的完整文本>\n\n')
                self.full_input_file.flush()
    
    def save_record(self, record):
        """
        保存单条记录到文件
        
        Args:
            record: 字典，包含 timestamp, key, window_title, process_name, input_text
        """
        # 确保日期正确
        self.start_new_day()
        
        # 添加到 JSON 数据结构
        self.json_data['records'].append(record)
        
        # 保存 JSON 文件（覆盖写入，确保数据完整）
        json_path = os.path.join(self.log_dir, f'keylog_{self.current_date}.json')
        try:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(self.json_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存 JSON 失败: {e}")
        
        # 写入文本文件（追加模式）
        if self.txt_file:
            timestamp = record['timestamp']
            process = record['process_name']
            window = record['window_title']
            key = record['key']
            input_text = record.get('input_text', '')
            
            # 格式化为一行文本
            if input_text:
                line = f'[{timestamp}] [{process}] [{window}] {key} | 当前输入: "{input_text}"\n'
            else:
                line = f'[{timestamp}] [{process}] [{window}] {key}\n'
            
            try:
                self.txt_file.write(line)
                self.txt_file.flush()  # 立即刷新到磁盘
            except Exception as e:
                print(f"写入 TXT 失败: {e}")
    
    def save_full_input(self, record):
        """
        保存完整输入内容
        
        Args:
            record: 字典，包含完整输入内容
        """
        # 确保日期正确
        self.start_new_day()
        
        # 添加到 JSON 数据结构
        if 'full_inputs' not in self.json_data:
            self.json_data['full_inputs'] = []
        self.json_data['full_inputs'].append(record)
        
        # 保存 JSON 文件
        json_path = os.path.join(self.log_dir, f'keylog_{self.current_date}.json')
        try:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(self.json_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存 JSON 失败: {e}")
        
        # 写入完整输入文件
        if self.full_input_file:
            timestamp = record['timestamp']
            process = record['process_name']
            window = record['window_title']
            input_text = record['input_text']
            
            # 格式化完整输入记录
            line = f'[{timestamp}] [{process}] [{window}]\n'
            content = f'{input_text}\n'
            separator = '-' * 60 + '\n\n'
            
            try:
                self.full_input_file.write(line)
                self.full_input_file.write(content)
                self.full_input_file.write(separator)
                self.full_input_file.flush()
            except Exception as e:
                print(f"写入完整输入失败: {e}")
    
    def save_clipboard(self, record):
        """
        保存剪贴板内容
        
        Args:
            record: 字典，包含剪贴板内容
        """
        # 确保日期正确
        self.start_new_day()
        
        # 添加到 JSON 数据结构
        if 'clipboard' not in self.json_data:
            self.json_data['clipboard'] = []
        self.json_data['clipboard'].append(record)
        
        # 保存 JSON 文件
        json_path = os.path.join(self.log_dir, f'keylog_{self.current_date}.json')
        try:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(self.json_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存 JSON 失败: {e}")
        
        # 写入文本文件（追加到主日志）
        if self.txt_file:
            timestamp = record['timestamp']
            process = record['process_name']
            window = record['window_title']
            content = record['input_text']
            
            # 格式化剪贴板记录（显示内容预览）
            content_preview = content.replace('\n', '\\n').replace('\r', '\\r')
            if len(content_preview) > 100:
                content_preview = content_preview[:100] + '...'
            
            line = f'[{timestamp}] [{process}] [{window}] [CLIPBOARD] "{content_preview}"\n'
            
            try:
                self.txt_file.write(line)
                self.txt_file.flush()
            except Exception as e:
                print(f"写入剪贴板记录失败: {e}")
    
    def _close_files(self):
        """关闭当前打开的文件"""
        if self.txt_file:
            try:
                self.txt_file.close()
            except Exception as e:
                print(f"关闭文件失败: {e}")
            finally:
                self.txt_file = None
        
        if self.full_input_file:
            try:
                self.full_input_file.close()
            except Exception as e:
                print(f"关闭完整输入文件失败: {e}")
            finally:
                self.full_input_file = None
    
    def close(self):
        """
        关闭存储，清理资源
        应在程序退出时调用
        """
        self._close_files()
