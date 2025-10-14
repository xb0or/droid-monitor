"""
自动切换逻辑模块
"""

from typing import Optional, List
from .config import DroidConfig, SwitchStrategy, ApiKeyInfo


class KeySwitcher:
    """API Key 自动切换器"""
    
    def __init__(self, config: DroidConfig):
        self.config = config
    
    def find_next_key(self, current_key: ApiKeyInfo) -> Optional[ApiKeyInfo]:
        """
        根据策略查找下一个可用的 Key
        
        Args:
            current_key: 当前使用的 Key
        
        Returns:
            下一个可用的 Key，如果没有则返回 None
        """
        strategy = self.config.switch_strategy
        
        if strategy == SwitchStrategy.MANUAL:
            return self._find_manual(current_key)
        elif strategy == SwitchStrategy.ROUND_ROBIN:
            return self._find_round_robin(current_key)
        elif strategy == SwitchStrategy.USE_LOWEST:
            return self._find_lowest_balance()
        elif strategy == SwitchStrategy.USE_HIGHEST:
            return self._find_highest_balance()
        else:
            return None
    
    def _find_manual(self, current_key: ApiKeyInfo) -> Optional[ApiKeyInfo]:
        """
        手动模式：只在当前 Key 耗尽时查找第一个可用的 Key
        """
        if not current_key.is_exhausted():
            return None
        
        # 查找第一个非耗尽的 Key
        for key in self.config.api_keys:
            if key.id != current_key.id and not key.is_exhausted():
                return key
        
        return None
    
    def _find_round_robin(self, current_key: ApiKeyInfo) -> Optional[ApiKeyInfo]:
        """
        轮询模式：切换到下一个有余额的 Key
        """
        if not current_key.is_exhausted():
            return None
        
        # 找到当前 Key 的索引
        current_index = -1
        for i, key in enumerate(self.config.api_keys):
            if key.id == current_key.id:
                current_index = i
                break
        
        if current_index == -1:
            return None
        
        # 从下一个开始查找
        for i in range(1, len(self.config.api_keys)):
            next_index = (current_index + i) % len(self.config.api_keys)
            next_key = self.config.api_keys[next_index]
            
            if not next_key.is_exhausted():
                return next_key
        
        return None
    
    def _find_lowest_balance(self) -> Optional[ApiKeyInfo]:
        """
        优先最低：选择余额最少但大于0的 Key
        """
        available_keys = [
            key for key in self.config.api_keys
            if not key.is_exhausted() and key.balance
        ]
        
        if not available_keys:
            return None
        
        # 按剩余余额排序，选择最少的
        available_keys.sort(key=lambda k: k.balance.remaining)
        return available_keys[0]
    
    def _find_highest_balance(self) -> Optional[ApiKeyInfo]:
        """
        优先最高：选择余额最多的 Key
        """
        available_keys = [
            key for key in self.config.api_keys
            if not key.is_exhausted() and key.balance
        ]
        
        if not available_keys:
            return None
        
        # 按剩余余额排序，选择最多的
        available_keys.sort(key=lambda k: k.balance.remaining, reverse=True)
        return available_keys[0]
    
    def should_switch(self, current_key: Optional[ApiKeyInfo]) -> bool:
        """
        判断是否应该切换 Key
        
        Args:
            current_key: 当前使用的 Key
        
        Returns:
            是否需要切换
        """
        if not current_key:
            return True
        
        # 手动模式只在耗尽时切换
        if self.config.switch_strategy == SwitchStrategy.MANUAL:
            return current_key.is_exhausted()
        
        # 其他策略在耗尽时切换
        return current_key.is_exhausted()
    
    def auto_switch(self) -> Optional[ApiKeyInfo]:
        """
        自动切换到下一个 Key
        
        Returns:
            切换后的新 Key，如果无法切换则返回 None
        """
        current_key = self.config.get_current_key()
        
        if not self.should_switch(current_key):
            return current_key
        
        next_key = self.find_next_key(current_key)
        
        if next_key:
            self.config.switch_to_key(next_key.id)
            return next_key
        
        return None
