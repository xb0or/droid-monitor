# Droid Monitor

Factory AI Droid 余额监控和智能切换工具

## 功能特性

- **多 API Key 管理**：同时管理多个 Factory AI API Key
- **实时余额监控**：自动刷新并可视化显示余额状态
- **智能自动切换**：支持多种切换策略
  - **手动**：用户手动选择，余额耗尽时自动查找可用 Key
  - **轮询**：余额耗尽时按顺序切换到下一个可用 Key
  - **优先最低**：切换到余额最少但大于 0 的 Key（节省高额度 Key）
  - **优先最高**：切换到余额最多的 Key（充分利用高额度 Key）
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

4. **自动切换设置**
   - 在"切换策略"下拉框选择策略
   - 启用"自动切换"选项
   - 设置余额检查间隔（秒）

### 命令行模式

```bash
# 查看所有 API Keys 余额
python -m droid_monitor.cli balance

# 添加新的 API Key
python -m droid_monitor.cli add --name "主要Key" --key "fk-..."

# 切换到指定 Key
python -m droid_monitor.cli switch --name "主要Key"

# 启动自动监控（后台运行）
python -m droid_monitor.cli monitor --interval 10 --strategy round_robin
```

## 切换策略说明

| 策略 | 说明 | 适用场景 |
|------|------|----------|
| 手动 | 用户手动选择，余额耗尽时自动查找可用 Key | 需要精确控制使用哪个 Key |
| 轮询 | 余额耗尽时按顺序切换到下一个可用 Key | 平均分配使用各个 Key |
| 优先最低 | 切换到余额最少但大于 0 的 Key | 节省高额度 Key，优先用完低额度 Key |
| 优先最高 | 切换到余额最多的 Key | 充分利用高额度 Key |

## 配置文件

程序配置文件位于：`C:\Users\<用户名>\.droid-monitor\config.json`

Factory AI 配置文件位于：`C:\Users\<用户名>\.factory\config.json`

## 系统要求

- Windows 10/11
- Python 3.8+ (如果使用源码运行)

## 项目结构

```
droid-monitor/
├── droid_monitor/          # 核心模块
│   ├── api.py             # Factory API 客户端
│   ├── config.py          # 配置管理
│   ├── monitor.py         # 余额监控核心
│   ├── switcher.py        # 自动切换逻辑
│   ├── factory_config.py  # Factory config.json 管理
│   └── cli.py             # 命令行接口
├── gui.py                  # GUI 主程序
├── run_gui.py             # GUI 启动脚本
├── examples/              # 示例代码
├── tests/                 # 测试用例
└── requirements.txt       # 依赖列表
```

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

**Q: 自动切换不工作？**  
A: 确保已启用"自动切换"选项，并检查切换策略设置是否正确。

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

## 支持

如有问题或建议，请在 [Issues](../../issues) 页面提出。
