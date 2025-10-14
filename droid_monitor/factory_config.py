"""
Factory AI config.json 管理模块
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime


class FactoryConfigManager:
    """Factory AI 配置文件管理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        if config_path:
            self.config_path = Path(config_path).expanduser()
        else:
            self.config_path = Path.home() / ".factory" / "config.json"
    
    def read_config(self) -> Dict[str, Any]:
        """读取 Factory 配置文件"""
        if not self.config_path.exists():
            return {
                "custom_models": [],
                "default_model": None,
                "enable_cost_tracking": None,
                "enable_prompt_caching": None
            }
        
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"读取 Factory 配置失败: {e}")
            return {"custom_models": []}
    
    def write_config(self, config: Dict[str, Any]) -> None:
        """写入 Factory 配置文件"""
        # 确保目录存在
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建备份
        if self.config_path.exists():
            backup_path = self.config_path.with_suffix(".json.bak")
            try:
                with open(self.config_path, "r") as src:
                    with open(backup_path, "w") as dst:
                        dst.write(src.read())
            except Exception as e:
                print(f"创建备份失败: {e}")
        
        # 写入配置
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    
    def get_custom_models(self) -> List[Dict[str, Any]]:
        """获取所有自定义模型"""
        config = self.read_config()
        return config.get("custom_models", [])
    
    def get_droid_models(self) -> List[Dict[str, Any]]:
        """获取所有 Droid 模型（包含 [droid] 或 [D] 标记的）"""
        models = self.get_custom_models()
        return [
            model for model in models
            if "[droid]" in model.get("model_display_name", "").lower() or
               "[d]" in model.get("model_display_name", "").lower()
        ]
    
    def remove_all_droid_models(self) -> int:
        """移除所有 Droid 模型"""
        config = self.read_config()
        original_count = len(config.get("custom_models", []))
        
        # 过滤掉 Droid 模型
        config["custom_models"] = [
            model for model in config.get("custom_models", [])
            if "[droid]" not in model.get("model_display_name", "").lower() and
               "[d]" not in model.get("model_display_name", "").lower()
        ]
        
        self.write_config(config)
        removed_count = original_count - len(config["custom_models"])
        return removed_count
    
    def add_droid_model(
        self,
        api_key: str,
        model_name: str = "claude-sonnet-4-5-20250929",
        display_name: Optional[str] = None,
        base_url: str = "https://droid2api-2st1n.sevalla.app",
        balance_info: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        添加 Droid 模型到 Factory 配置
        
        Args:
            api_key: API Key
            model_name: 模型名称
            display_name: 显示名称（如果提供了余额信息会自动附加）
            base_url: API 基础 URL
            balance_info: 余额信息（用于生成显示名称）
        
        Returns:
            添加的模型配置
        """
        # 生成显示名称
        if not display_name:
            if model_name == "claude-opus-4-1-20250805":
                base_display = "Opus 4.1"
            else:
                base_display = "Sonnet 4.5"
            
            display_name = base_display
        
        # 如果有余额信息，附加到显示名称
        if balance_info:
            remaining = balance_info.get("remaining", 0)
            used_ratio = balance_info.get("used_ratio", 0)
            
            if remaining <= 0:
                display_name = f"{display_name} [D] ⚠️ 额度耗尽"
            else:
                remaining_m = remaining / 1_000_000
                # 选择状态指示器
                if used_ratio < 0.5:
                    indicator = "🟢"
                elif used_ratio < 0.8:
                    indicator = "🟡"
                else:
                    indicator = "🔴"
                display_name = f"{display_name} [D] {indicator} {remaining_m:.1f}M"
        else:
            display_name = f"{display_name} [D]"
        
        # 创建模型配置
        droid_model = {
            "model_display_name": display_name,
            "model": model_name,
            "base_url": base_url,
            "api_key": api_key,
            "provider": "anthropic",
            "max_tokens": None,
            "supports_prompt_caching": None
        }
        
        # 读取当前配置
        config = self.read_config()
        
        # 移除旧的 Droid 模型
        self.remove_all_droid_models()
        
        # 重新读取配置（因为刚才写入了）
        config = self.read_config()
        
        # 添加新模型
        if "custom_models" not in config:
            config["custom_models"] = []
        config["custom_models"].append(droid_model)
        
        # 写入配置
        self.write_config(config)
        
        return droid_model
    
    def update_droid_model_display_name(self, new_display_name: str) -> bool:
        """
        更新当前 Droid 模型的显示名称
        
        Args:
            new_display_name: 新的显示名称
        
        Returns:
            是否更新成功
        """
        config = self.read_config()
        
        # 查找并更新 Droid 模型
        updated = False
        for model in config.get("custom_models", []):
            display_name = model.get("model_display_name", "")
            if "[droid]" in display_name.lower() or "[d]" in display_name.lower():
                model["model_display_name"] = new_display_name
                updated = True
                break
        
        if updated:
            self.write_config(config)
        
        return updated
    
    def update_factory_config_on_switch(
        self,
        api_key: str,
        key_name: str,
        global_config: Dict[str, Any],
        balance_info: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        切换Key时更新Factory配置（替换现有配置而不是新增）
        
        Args:
            api_key: API Key
            key_name: Key名称
            global_config: 全局高级配置
            balance_info: 余额信息
        
        Returns:
            更新后的模型配置
        """
        # 获取全局配置
        display_name = global_config.get("display_name", "Droid Monitor")
        model_name = global_config.get("model", "claude-sonnet-4-5-20250929")
        provider = global_config.get("provider", "anthropic")
        base_url = global_config.get("base_url", "https://droid2api-2st1n.sevalla.app")
        
        # 生成model_display_name格式：[显示名称] 模型简称 (余额)
        # 根据模型名称生成简称
        if "opus" in model_name.lower():
            model_short = "Opus"
        elif "sonnet" in model_name.lower():
            model_short = "Sonnet"
        else:
            model_short = model_name.split("-")[1] if "-" in model_name else model_name[:10]
        
        # 组合显示名称
        if balance_info:
            remaining = balance_info.get("remaining", 0)
            if remaining > 0:
                remaining_m = remaining / 1_000_000
                model_display_name = f"[{display_name}] {model_short} ({remaining_m:.1f}M)"
            else:
                model_display_name = f"[{display_name}] {model_short} (已耗尽)"
        else:
            model_display_name = f"[{display_name}] {model_short}"
        
        # 创建模型配置
        droid_model = {
            "model_display_name": model_display_name,
            "model": model_name,
            "base_url": base_url,
            "api_key": api_key,
            "provider": provider,
            "max_tokens": None,
            "supports_prompt_caching": None
        }
        
        # 读取当前配置
        config = self.read_config()
        
        # 查找是否已存在Droid相关配置（根据显示名称或模型名称）
        found_index = -1
        for i, model in enumerate(config.get("custom_models", [])):
            model_display = model.get("model_display_name", "").lower()
            # 查找包含相同模型名称或相同显示名称前缀的配置
            if (model_name.lower() in model_display or 
                display_name.lower() in model_display or
                "[droid]" in model_display or 
                "[d]" in model_display):
                found_index = i
                break
        
        # 如果找到现有配置就替换，否则添加新配置
        if "custom_models" not in config:
            config["custom_models"] = []
        
        if found_index >= 0:
            # 替换现有配置
            config["custom_models"][found_index] = droid_model
        else:
            # 添加新配置
            config["custom_models"].append(droid_model)
        
        # 写入配置
        self.write_config(config)
        
        return droid_model
    
    def add_custom_droid_model(
        self,
        api_key: str,
        model_name: str = "claude-sonnet-4-5-20250929",
        display_name: str = "Sonnet 4.5 [D]",
        base_url: str = "https://app.factory.ai/api/llm/a",
        provider: str = "anthropic",
        balance_info: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        添加自定义 Droid 模型到 Factory 配置（完全自定义）
        
        Args:
            api_key: API Key
            model_name: 模型名称
            display_name: 显示名称
            base_url: API 基础 URL
            provider: 提供商（anthropic, openai, custom）
            balance_info: 余额信息（用于生成显示名称）
        
        Returns:
            添加的模型配置
        """
        if not api_key:
            raise ValueError("API Key is required.")
        
        # 如果有余额信息，附加到显示名称
        if balance_info:
            remaining = balance_info.get("remaining", 0)
            used_ratio = balance_info.get("used_ratio", 0)
            
            if remaining <= 0:
                display_name = f"{display_name} ⚠️ 额度耗尽"
            else:
                remaining_m = remaining / 1_000_000
                # 选择状态指示器
                if used_ratio < 0.5:
                    indicator = "🟢"
                elif used_ratio < 0.8:
                    indicator = "🟡"
                else:
                    indicator = "🔴"
                display_name = f"{display_name} {indicator} {remaining_m:.1f}M"
        
        # 创建模型配置
        droid_model = {
            "model_display_name": display_name,
            "model": model_name,
            "base_url": base_url,
            "api_key": api_key,
            "provider": provider,
            "max_tokens": None,
            "supports_prompt_caching": None
        }
        
        # 读取当前配置
        config = self.read_config()
        
        # 移除旧的 Droid 模型
        self.remove_all_droid_models()
        
        # 重新读取配置（因为刚才写入了）
        config = self.read_config()
        
        # 添加新模型
        if "custom_models" not in config:
            config["custom_models"] = []
        config["custom_models"].append(droid_model)
        
        # 写入配置
        self.write_config(config)
        
        return droid_model
