"""
配置管理模块
"""

import json
import os
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class SwitchStrategy(str, Enum):
    """切换策略枚举"""
    MANUAL = "manual"  # 手动切换
    ROUND_ROBIN = "round_robin"  # 轮询
    USE_LOWEST = "use_lowest"  # 优先最低余额
    USE_HIGHEST = "use_highest"  # 优先最高余额


class KeyBalance(BaseModel):
    """Key 余额信息"""
    total_allowance: float = 0
    total_used: float = 0
    remaining: float = 0
    used_ratio: float = 0
    last_checked: Optional[int] = None
    change: float = 0  # 余额变化量（相比上次）


class BalanceHistory(BaseModel):
    """余额历史记录"""
    timestamp: int
    remaining: float
    total_allowance: float
    total_used: float


class GlobalAdvancedConfig(BaseModel):
    """全局高级配置"""
    display_name: str = "Droid Monitor"
    model: str = "claude-sonnet-4-5-20250929"
    base_url: str = "https://droid2api-2st1n.sevalla.app"
    provider: str = "anthropic"


class ApiKeyInfo(BaseModel):
    """API Key 信息"""
    id: str
    key: str
    name: Optional[str] = None
    is_active: bool = False
    last_used: Optional[int] = None
    balance: Optional[KeyBalance] = None
    balance_history: List[BalanceHistory] = Field(default_factory=list)  # 最近3次余额历史
    
    def update_balance(self, balance_data: Dict[str, Any]) -> None:
        """更新余额信息"""
        if "usage" in balance_data and "standard" in balance_data["usage"]:
            standard = balance_data["usage"]["standard"]
            total_allowance = standard.get("totalAllowance", 0)
            total_used = standard.get("orgTotalTokensUsed", 0)
            remaining = max(0, total_allowance - total_used)
            used_ratio = total_used / total_allowance if total_allowance > 0 else 0
            
            # 计算余额变化
            change = 0
            if self.balance:
                old_remaining = self.balance.remaining
                change = remaining - old_remaining
            
            # 更新余额
            self.balance = KeyBalance(
                total_allowance=total_allowance,
                total_used=total_used,
                remaining=remaining,
                used_ratio=used_ratio,
                last_checked=int(datetime.now().timestamp()),
                change=change
            )
            
            # 添加到历史记录（只保留最近3次）
            history_entry = BalanceHistory(
                timestamp=int(datetime.now().timestamp()),
                remaining=remaining,
                total_allowance=total_allowance,
                total_used=total_used
            )
            self.balance_history.append(history_entry)
            
            # 只保留最近3次
            if len(self.balance_history) > 3:
                self.balance_history = self.balance_history[-3:]
    
    def is_exhausted(self) -> bool:
        """判断余额是否耗尽"""
        if not self.balance:
            return False
        return self.balance.remaining <= 0 or self.balance.used_ratio > 0.99


class DroidConfig(BaseModel):
    """Droid Monitor 配置"""
    api_keys: List[ApiKeyInfo] = Field(default_factory=list)
    current_key_id: Optional[str] = None
    switch_strategy: SwitchStrategy = SwitchStrategy.MANUAL
    monitor_interval: int = 10  # 监控间隔（秒）
    factory_config_path: str = "~/.factory/config.json"
    global_advanced_config: GlobalAdvancedConfig = Field(default_factory=GlobalAdvancedConfig)  # 全局高级配置
    
    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "DroidConfig":
        """加载配置文件"""
        if config_path is None:
            config_path = cls.get_default_config_path()
        
        if not config_path.exists():
            return cls()
        
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls(**data)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return cls()
    
    def save(self, config_path: Optional[Path] = None) -> None:
        """保存配置文件"""
        if config_path is None:
            config_path = self.get_default_config_path()
        
        # 确保目录存在
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(self.model_dump(), f, indent=2, ensure_ascii=False)
    
    @staticmethod
    def get_default_config_path() -> Path:
        """获取默认配置文件路径"""
        home = Path.home()
        return home / ".droid-monitor" / "config.json"
    
    def get_current_key(self) -> Optional[ApiKeyInfo]:
        """获取当前使用的 Key"""
        if not self.current_key_id:
            return None
        
        for key in self.api_keys:
            if key.id == self.current_key_id:
                return key
        return None
    
    def add_key(self, name: str, key: str) -> ApiKeyInfo:
        """添加新的 API Key"""
        key_id = str(int(datetime.now().timestamp() * 1000))
        api_key = ApiKeyInfo(
            id=key_id,
            key=key.strip(),
            name=name or f"Key {len(self.api_keys) + 1}",
            is_active=len(self.api_keys) == 0
        )
        self.api_keys.append(api_key)
        
        # 如果是第一个 Key，设为当前使用
        if len(self.api_keys) == 1:
            self.current_key_id = key_id
        
        return api_key
    
    def remove_key(self, key_id: str) -> bool:
        """删除 API Key"""
        for i, key in enumerate(self.api_keys):
            if key.id == key_id:
                self.api_keys.pop(i)
                
                # 如果删除的是当前 Key，切换到第一个可用的
                if self.current_key_id == key_id and self.api_keys:
                    self.current_key_id = self.api_keys[0].id
                
                return True
        return False
    
    def switch_to_key(self, key_id: str) -> bool:
        """切换到指定的 Key"""
        for key in self.api_keys:
            if key.id == key_id:
                self.current_key_id = key_id
                key.is_active = True
                key.last_used = int(datetime.now().timestamp())
                
                # 将其他 Key 设为非活跃
                for other_key in self.api_keys:
                    if other_key.id != key_id:
                        other_key.is_active = False
                
                return True
        return False
    
    def find_available_key(self) -> Optional[ApiKeyInfo]:
        """查找第一个可用的（非耗尽的）Key"""
        for key in self.api_keys:
            if not key.is_exhausted():
                return key
        return None
    
    def get_total_balance(self) -> Dict[str, float]:
        """获取所有 Keys 的总余额"""
        total_allowance = 0
        total_used = 0
        
        for key in self.api_keys:
            if key.balance:
                total_allowance += key.balance.total_allowance
                total_used += key.balance.total_used
        
        remaining = max(0, total_allowance - total_used)
        used_ratio = total_used / total_allowance if total_allowance > 0 else 0
        
        return {
            "total_allowance": total_allowance,
            "total_used": total_used,
            "remaining": remaining,
            "used_ratio": used_ratio
        }
