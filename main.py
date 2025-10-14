"""
主入口文件 - 用于 PyInstaller 打包
"""

import sys
from droid_monitor.cli import main

if __name__ == "__main__":
    sys.exit(main())
