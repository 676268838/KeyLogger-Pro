#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本 - 诊断剪贴板工具问题
"""

import sys
import os

print("=" * 60)
print("Clipboard Tool Diagnostic Test")
print("=" * 60)

# Test 1: Python version
print(f"\n1. Python version: {sys.version}")

# Test 2: Check dependencies
print("\n2. Checking dependencies:")
try:
    from PyQt5.QtWidgets import QApplication
    print("   [OK] PyQt5 installed")
except ImportError as e:
    print(f"   [FAIL] PyQt5 import failed: {e}")

try:
    import win32clipboard
    import win32con
    print("   [OK] pywin32 installed")
except ImportError as e:
    print(f"   [FAIL] pywin32 import failed: {e}")

# Test 3: Check files
print("\n3. Checking files:")
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
clipboard_tool_path = os.path.join(src_dir, 'clipboard_tool.py')

print(f"   Current dir: {current_dir}")
print(f"   Src dir: {src_dir}")
print(f"   Clipboard tool path: {clipboard_tool_path}")
print(f"   File exists: {os.path.exists(clipboard_tool_path)}")

# Test 4: Try importing clipboard tool module
print("\n4. Trying to import clipboard tool:")
sys.path.insert(0, src_dir)
try:
    from clipboard_tool import ClipboardToolWindow, ClipboardMonitor, ClipboardStorage
    print("   [OK] Clipboard tool module imported successfully")
except Exception as e:
    print(f"   [FAIL] Import failed: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Test clipboard reading
print("\n5. Testing clipboard reading:")
try:
    import win32clipboard
    import win32con
    
    win32clipboard.OpenClipboard()
    
    if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
        text = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
        print(f"   [OK] Clipboard text: {text[:50]}...")
    else:
        print("   [OK] No text in clipboard")
    
    win32clipboard.CloseClipboard()
except Exception as e:
    print(f"   [FAIL] Clipboard read failed: {e}")

print("\n" + "=" * 60)
print("Diagnostic complete")
print("=" * 60)
