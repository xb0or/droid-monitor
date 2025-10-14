"""
Factory AI API 客户端
"""

import requests
from typing import Dict, Any, List
from datetime import datetime


class DroidAPIClient:
    """Factory AI Droid API 客户端"""
    
    BASE_URL = "https://app.factory.ai/api"
    BALANCE_ENDPOINT = "/organization/members/chat-usage"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "*/*"
        })
    
    def fetch_balance(self, api_key: str, timeout: int = 30) -> Dict[str, Any]:
        """
        查询单个 API Key 的余额
        
        Args:
            api_key: Factory AI API Key
            timeout: 请求超时时间（秒）
        
        Returns:
            余额数据字典
        
        Raises:
            requests.RequestException: 请求失败
        """
        headers = {
            "Authorization": f"Bearer {api_key}"
        }
        
        try:
            response = self.session.get(
                f"{self.BASE_URL}{self.BALANCE_ENDPOINT}",
                headers=headers,
                timeout=timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.Timeout:
            raise requests.RequestException(f"Request timeout after {timeout} seconds")
        except requests.ConnectionError as e:
            raise requests.RequestException(f"Connection failed: {e}")
        except requests.HTTPError as e:
            raise requests.RequestException(f"API returned error {response.status_code}: {response.text}")
        except Exception as e:
            raise requests.RequestException(f"Request failed: {e}")
    
    def fetch_multiple_balances(self, api_keys: List[str], timeout: int = 30) -> List[Dict[str, Any]]:
        """
        批量查询多个 API Keys 的余额
        
        Args:
            api_keys: API Key 列表
            timeout: 单个请求超时时间（秒）
        
        Returns:
            余额数据列表，失败的返回 None
        """
        results = []
        
        for api_key in api_keys:
            try:
                data = self.fetch_balance(api_key, timeout)
                results.append(data)
            except Exception as e:
                print(f"查询余额失败 ({api_key[:10]}...): {e}")
                results.append(None)
        
        return results
    
    @staticmethod
    def parse_balance(balance_data: Dict[str, Any]) -> Dict[str, float]:
        """
        解析余额数据
        
        Args:
            balance_data: API 返回的余额数据
        
        Returns:
            格式化的余额信息
        """
        if not balance_data or "usage" not in balance_data:
            return {
                "total_allowance": 0,
                "total_used": 0,
                "remaining": 0,
                "used_ratio": 0
            }
        
        standard = balance_data.get("usage", {}).get("standard", {})
        total_allowance = standard.get("totalAllowance", 0)
        total_used = standard.get("orgTotalTokensUsed", 0)
        remaining = max(0, total_allowance - total_used)
        used_ratio = total_used / total_allowance if total_allowance > 0 else 0
        
        return {
            "total_allowance": total_allowance,
            "total_used": total_used,
            "remaining": remaining,
            "used_ratio": used_ratio
        }
    
    @staticmethod
    def format_balance_display(balance: Dict[str, float]) -> str:
        """
        格式化余额显示
        
        Args:
            balance: 余额信息
        
        Returns:
            格式化的余额字符串
        """
        remaining = balance["remaining"]
        used_ratio = balance["used_ratio"]
        
        # 选择状态指示器
        if remaining <= 0:
            indicator = "⚠️"
        elif used_ratio < 0.5:
            indicator = "🟢"
        elif used_ratio < 0.8:
            indicator = "🟡"
        else:
            indicator = "🔴"
        
        # 格式化余额数字
        if remaining >= 1_000_000:
            remaining_str = f"{remaining / 1_000_000:.1f}M"
        elif remaining >= 1_000:
            remaining_str = f"{remaining / 1_000:.1f}K"
        else:
            remaining_str = f"{remaining:.0f}"
        
        return f"{indicator} {remaining_str} ({used_ratio * 100:.1f}%)"
