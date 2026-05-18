# -*- mode: python ; coding: utf-8 -*-

import sys
sys.path.insert(0, 'src')

a = Analysis(
    ['src/main.py'],
    pathex=['src'],
    binaries=[],
    datas=[],
    hiddenimports=[
        'record_manager',
        'keyboard_listener',
        'window_tracker',
        'data_store',
        'main_window',
        'tray_icon',
        'clipboard_monitor',
        'clipboard_tool',
        'pynput',
        'pynput.keyboard',
        'win32gui',
        'win32process',
        'win32clipboard',
        'win32con',
        'psutil',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='KeyLogger',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
