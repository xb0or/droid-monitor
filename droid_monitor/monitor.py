"""
核心监控模块
"""

import time
import threading
from typing import Optional, Dict, Callable, List
from pathlib import Path

from .config import DroidConfig, SwitchStrategy, ApiKeyInfo
from .api import DroidAPIClient
from .switcher import KeySwitcher
from .factory_config import FactoryConfigManager


class DroidMonitor:
    """Droid 余额监控器"""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config = DroidConfig.load(config_path)
        self.api_client = DroidAPIClient()
        self.switcher = KeySwitcher(self.config)
        self.factory_manager = FactoryConfigManager(self.config.factory_config_path)
        
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._callbacks: List[Callable] = []
    
    def add_key(self, name: str, key: str) -> ApiKeyInfo:
        """添加新的 API Key"""
        api_key = self.config.add_key(name, key)
        self.save_config()
        
        # 立即获取余额
        try:
            self.fetch_balance(api_key.id)
        except Exception as e:
            print(f"获取余额失败: {e}")
        
        return api_key
    
    def remove_key(self, key_id: str) -> bool:
        """删除 API Key"""
        result = self.config.remove_key(key_id)
        if result:
            self.save_config()
        return result
    
    def switch_to_key(self, key_id: str, update_factory: bool = True) -> bool:
        """
        切换到指定的 Key
        
        Args:
            key_id: 要切换到的 Key ID
            update_factory: 是否更新 Factory 配置
        
        Returns:
            是否切换成功
        """
        result = self.config.switch_to_key(key_id)
        if result:
            self.save_config()
            
            if update_factory:
                self.update_factory_config()
        
        return result
    
    def set_strategy(self, strategy: SwitchStrategy) -> None:
        """设置切换策略"""
        self.config.switch_strategy = strategy
        self.save_config()
    
    def fetch_balance(self, key_id: str) -> Optional[Dict]:
        """
        获取指定 Key 的余额
        
        Args:
            key_id: API Key ID
        
        Returns:
            余额信息字典
        """
        for key in self.config.api_keys:
            if key.id == key_id:
                try:
                    balance_data = self.api_client.fetch_balance(key.key)
                    key.update_balance(balance_data)
                    self.save_config()
                    
                    if key.balance:
                        return {
                            "total_allowance": key.balance.total_allowance,
                            "total_used": key.balance.total_used,
                            "remaining": key.balance.remaining,
                            "used_ratio": key.balance.used_ratio
                        }
                except Exception as e:
                    print(f"获取余额失败 ({key.name}): {e}")
                    return None
        
        return None
    
    def fetch_all_balances(self) -> Dict[str, Optional[Dict]]:
        """
        获取所有 Keys 的余额
        
        Returns:
            Key 名称到余额信息的映射
        """
        api_keys = [key.key for key in self.config.api_keys]
        balance_data_list = self.api_client.fetch_multiple_balances(api_keys)
        
        results = {}
        for i, key in enumerate(self.config.api_keys):
            if i < len(balance_data_list) and balance_data_list[i]:
                key.update_balance(balance_data_list[i])
                if key.balance:
                    results[key.name] = {
                        "total_allowance": key.balance.total_allowance,
                        "total_used": key.balance.total_used,
                        "remaining": key.balance.remaining,
                        "used_ratio": key.balance.used_ratio,
                        "change": key.balance.change
                    }
            else:
                results[key.name] = None
        
        self.save_config()
        return results
    
    def check_and_switch(self) -> Optional[str]:
        """
        检查当前 Key 状态并根据策略自动切换
        
        Returns:
            切换后的 Key 名称，如果没有切换则返回 None
        """
        current_key = self.config.get_current_key()
        
        if not current_key:
            return None
        
        # 检查是否需要切换
        if not self.switcher.should_switch(current_key):
            return None
        
        # 执行自动切换
        next_key = self.switcher.auto_switch()
        
        if next_key:
            self.save_config()
            self.update_factory_config()
            
            # 触发回调
            self._trigger_callbacks({
                "event": "key_switched",
                "from_key": current_key.name,
                "to_key": next_key.name,
                "strategy": self.config.switch_strategy
            })
            
            return next_key.name
        else:
            # 所有 Key 都耗尽了
            self._trigger_callbacks({
                "event": "all_keys_exhausted"
            })
            return None
    
    def update_factory_config(self) -> bool:
        """
        更新 Factory 配置文件（仅在切换Key时调用）
        
        Returns:
            是否更新成功
        """
        current_key = self.config.get_current_key()
        
        if not current_key:
            return False
        
        try:
            # 获取余额信息
            balance_info = None
            if current_key.balance:
                balance_info = {
                    "remaining": current_key.balance.remaining,
                    "used_ratio": current_key.balance.used_ratio
                }
            
            # 获取全局高级配置
            global_config = self.config.global_advanced_config.model_dump()
            
            # 使用新的切换更新方法
            self.factory_manager.update_factory_config_on_switch(
                api_key=current_key.key,
                key_name=current_key.name,
                global_config=global_config,
                balance_info=balance_info
            )
            
            return True
        except Exception as e:
            print(f"更新 Factory 配置失败: {e}")
            return False
    
    def start_monitoring(self, interval: Optional[int] = None, callback: Optional[Callable] = None) -> None:
        """
        启动自动监控
        
        Args:
            interval: 监控间隔（秒），如果为 None 则使用配置中的值
            callback: 每次检查后的回调函数
        """
        if self._monitoring:
            print("监控已在运行中")
            return
        
        if interval:
            self.config.monitor_interval = interval
        
        if callback:
            self.add_callback(callback)
        
        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        
        print(f"开始监控，间隔: {self.config.monitor_interval}秒")
    
    def stop_monitoring(self) -> None:
        """停止自动监控"""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        print("监控已停止")
    
    def _monitor_loop(self) -> None:
        """监控循环（内部方法）"""
        while self._monitoring:
            try:
                # 获取当前 Key 的余额
                current_key = self.config.get_current_key()
                if current_key:
                    self.fetch_balance(current_key.id)
                    
                    # 检查并自动切换
                    switched_to = self.check_and_switch()
                    
                    if switched_to:
                        print(f"自动切换到: {switched_to}")
                
                # 等待下一次检查
                time.sleep(self.config.monitor_interval)
            
            except Exception as e:
                print(f"监控循环出错: {e}")
                time.sleep(self.config.monitor_interval)
    
    def add_callback(self, callback: Callable) -> None:
        """添加事件回调函数"""
        if callback not in self._callbacks:
            self._callbacks.append(callback)
    
    def remove_callback(self, callback: Callable) -> None:
        """移除事件回调函数"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)
    
    def _trigger_callbacks(self, event_data: Dict) -> None:
        """触发所有回调函数"""
        for callback in self._callbacks:
            try:
                callback(event_data)
            except Exception as e:
                print(f"回调执行失败: {e}")
    
    def save_config(self) -> None:
        """保存配置到文件"""
        self.config.save()
    
    def get_status(self) -> Dict:
        """
        获取监控器状态
        
        Returns:
            状态信息字典
        """
        current_key = self.config.get_current_key()
        total_balance = self.config.get_total_balance()
        
        return {
            "monitoring": self._monitoring,
            "interval": self.config.monitor_interval,
            "strategy": self.config.switch_strategy,
            "total_keys": len(self.config.api_keys),
            "current_key": current_key.name if current_key else None,
            "current_key_exhausted": current_key.is_exhausted() if current_key else False,
            "total_balance": total_balance
        }
