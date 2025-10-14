from setuptools import setup, find_packages

setup(
    name="droid-monitor",
    version="1.0.0",
    description="Factory AI Droid balance monitor and auto-switcher",
    author="",
    packages=find_packages(),
    install_requires=[
        "requests>=2.31.0",
        "pydantic>=2.0.0",
        "click>=8.1.0",
        "rich>=13.0.0",
        "python-dateutil>=2.8.0",
    ],
    entry_points={
        "console_scripts": [
            "droid-monitor=droid_monitor.cli:main",
        ],
    },
    python_requires=">=3.8",
)
