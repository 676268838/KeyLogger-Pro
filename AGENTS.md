# KeyLogger - 代理配置文档

## 1. 项目信息

- **项目名称：** KeyLogger
- **项目类型：** Windows 桌面应用程序
- **开发语言：** Python 3.8+
- **GUI框架：** PyQt5
- **项目路径：** `C:\Users\Administrator\.openclaw\workspace\keylogger\`

## 2. 开发规范

### 2.1 代码风格
- 遵循 PEP 8 规范
- 使用 4 空格缩进
- 函数/变量使用 snake_case
- 类名使用 PascalCase

### 2.2 模块依赖
```
src/
├── main.py              (入口，依赖所有模块)
├── keyboard_listener.py (依赖: pynput)
├── window_tracker.py    (依赖: pywin32, psutil)
├── data_store.py        (依赖: json, os, datetime)
├── record_manager.py    (依赖: keyboard_listener, window_tracker, data_store)
├── main_window.py       (依赖: PyQt5, record_manager)
└── tray_icon.py         (依赖: PyQt5, main_window)
```

## 3. 开发任务

### Phase 1: 核心模块（按顺序实现）
1. **data_store.py** - 数据存储模块
   - 实现 JSON 和 TXT 双格式存储
   - 按日期分文件
   - 追加写入模式

2. **keyboard_listener.py** - 键盘监听模块
   - 使用 pynput 库
   - 按键转字符串
   - 回调函数接口

3. **window_tracker.py** - 窗口追踪模块
   - 获取活动窗口标题
   - 获取进程名
   - 异常处理

4. **record_manager.py** - 记录管理器
   - 整合键盘监听和窗口追踪
   - 调用数据存储
   - 统计信息

### Phase 2: UI模块
5. **main_window.py** - 主窗口
   - 状态显示
   - 统计更新
   - 按钮功能

6. **tray_icon.py** - 系统托盘
   - 托盘菜单
   - 双击显示
   - 最小化到托盘

### Phase 3: 入口程序
7. **main.py** - 程序入口
   - 初始化各模块
   - 启动记录
   - 事件循环

## 4. 关键实现细节

### 4.1 按键转字符串
```python
def key_to_string(key):
    """将 pynput 按键对象转为字符串"""
    from pynput.keyboard import Key
    
    if isinstance(key, Key):
        # 特殊按键
        key_map = {
            Key.space: 'Space',
            Key.enter: 'Return',
            Key.tab: 'Tab',
            Key.backspace: 'Backspace',
            Key.delete: 'Delete',
            Key.esc: 'Escape',
        }
        return key_map.get(key, key.name)
    else:
        # 普通字符按键
        return str(key).replace("'", "")
```

### 4.2 窗口信息获取
```python
def get_window_info():
    """获取当前活动窗口信息"""
    import win32gui
    import win32process
    import psutil
    
    try:
        hwnd = win32gui.GetForegroundWindow()
        title = win32gui.GetWindowText(hwnd)
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        name = psutil.Process(pid).name()
        return {'title': title, 'process': name}
    except:
        return {'title': 'Unknown', 'process': 'Unknown'}
```

### 4.3 双格式存储
```python
def save_both_formats(record):
    """同时保存 JSON 和 TXT"""
    # JSON 格式（结构化）
    json_data['records'].append(record)
    with open(f'{date}.json', 'w') as f:
        json.dump(json_data, f, indent=2)
    
    # TXT 格式（可读）
    line = f"[{timestamp}] [{process}] [{window}] {key}\n"
    with open(f'{date}.txt', 'a') as f:
        f.write(line)
```

## 5. 测试要点

### 5.1 单元测试
- 按键是否能正确捕获
- 窗口信息是否能正确获取
- 数据是否能正确写入文件
- 统计信息是否正确

### 5.2 集成测试
- 打开软件 → 按键 → 查看文件是否有记录
- 最小化到托盘 → 按键 → 文件继续记录
- 跨天记录 → 是否生成新文件
- 退出软件 → 文件是否正常关闭

## 6. 常见问题

### Q1: pynput 安装失败
**解决：** 安装 Visual C++ Redistributable

### Q2: pywin32 导入错误
**解决：** `pip install pywin32` 后执行 `python Scripts/pywin32_postinstall.py`

### Q3: 杀毒软件拦截
**解决：** 添加白名单或关闭实时保护（开发时）

### Q4: 中文窗口标题乱码
**解决：** 确保文件使用 UTF-8 编码

## 7. 打包命令

```bash
# 安装 pyinstaller
pip install pyinstaller

# 打包为单文件exe
pyinstaller --onefile --windowed src/main.py

# 打包（带图标）
pyinstaller --onefile --windowed --icon=app.ico src/main.py
```

## 8. 法律声明

本工具仅供个人在自有设备上使用。开发者需确保：
- 不用于非法用途
- 不侵犯他人隐私
- 用户自行承担使用责任

---

**文档版本：** v1.0  
**创建日期：** 2026-05-18  
**作者：** 虾腿子 🦐
