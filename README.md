# Droid Monitor

[![License: MIT-ODS-1.0](https://img.shields.io/badge/License-MIT--ODS--1.0-4D6BFE?style=flat)](./LICENSE)

Factory AI Droid 余额监控和智能切换工具

## 功能特性

- **多 API Key 管理**：同时管理多个 Factory AI API Key
- **实时余额监控**：自动刷新并可视化显示余额状态
- **GUI 界面**：友好的图形界面，支持系统托盘后台运行
- **Factory 配置集成**：直接管理 Factory AI 的 config.json 文件

## 快速开始

### 方式一：直接运行（需要 Python 环境）

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 启动 GUI：
```bash
python run_gui.py
```

### 方式二：使用可执行文件（无需 Python）

从 [Releases](../../releases) 页面下载 `droid-monitor-gui.exe`，双击运行即可。

## 使用说明

### GUI 界面操作

1. **添加 API Key**
   - 点击"添加 API Key"按钮
   - 输入 Key 名称和完整的 API Key
   - 点击"保存"

2. **查看余额**
   - 界面自动显示所有 Key 的余额
   - 可点击"刷新余额"按钮手动更新

3. **切换 API Key**
   - 在列表中选择要使用的 Key
   - 点击"切换到此Key"按钮
   - 系统会自动更新 Factory 配置

## 配置文件

程序配置文件位于：`C:\Users\<用户名>\.droid-monitor\config.json`

Factory AI 配置文件位于：`C:\Users\<用户名>\.factory\config.json`



## 从源码构建

如果需要自己编译可执行文件：

```bash
# 安装 PyInstaller
pip install pyinstaller

# 构建可执行文件
pyinstaller droid-monitor-gui.spec --clean --noconfirm

# 生成的 exe 文件位于 dist/ 目录
```

## 常见问题

**Q: 如何找到我的 Factory API Key？**  
A: 登录 Factory AI，在设置页面中可以查看和生成 API Key。

**Q: 程序无法启动怎么办？**  
A: 确保已安装所有依赖项，可以尝试删除配置文件后重新启动。

**Q: 余额显示不准确？**  
A: 点击"刷新余额"按钮手动更新，或检查 API Key 是否有效。


## 许可证

本项目采用 [MIT-ODS-1.0](./LICENSE)（MIT Only DeepSeek License）发布，完整条款见 [LICENSE](./LICENSE)，中文参考译文见 [LICENSE.zh-CN.md](./LICENSE.zh-CN.md)。


