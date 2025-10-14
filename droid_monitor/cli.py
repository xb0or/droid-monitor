"""
命令行接口模块
"""

import click
import time
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from .monitor import DroidMonitor
from .config import SwitchStrategy


console = Console()


@click.group()
@click.version_option(version="1.0.0")
def main():
    """Droid Monitor - Factory AI Droid 余额监控和自动切换工具"""
    pass


@main.command()
def status():
    """查看监控器状态"""
    monitor = DroidMonitor()
    status = monitor.get_status()
    
    console.print("\n[bold cyan]监控器状态[/bold cyan]")
    console.print(f"  监控状态: {'[green]运行中[/green]' if status['monitoring'] else '[yellow]已停止[/yellow]'}")
    console.print(f"  监控间隔: {status['interval']} 秒")
    console.print(f"  切换策略: {status['strategy']}")
    console.print(f"  API Keys: {status['total_keys']} 个")
    console.print(f"  当前Key: {status['current_key']}")
    
    if status['current_key_exhausted']:
        console.print("  [red]⚠️  当前 Key 余额已耗尽[/red]")
    
    total_balance = status['total_balance']
    console.print(f"\n[bold cyan]总余额统计[/bold cyan]")
    console.print(f"  总额度: {total_balance['total_allowance']:,.0f}")
    console.print(f"  已使用: {total_balance['total_used']:,.0f}")
    console.print(f"  剩余: {total_balance['remaining']:,.0f}")
    console.print(f"  使用率: {total_balance['used_ratio']*100:.2f}%\n")


@main.command()
def balance():
    """查看所有 API Keys 的余额"""
    monitor = DroidMonitor()
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("正在查询余额...", total=None)
        balances = monitor.fetch_all_balances()
        progress.update(task, completed=True)
    
    # 创建表格
    table = Table(title="API Keys 余额信息", show_header=True, header_style="bold magenta")
    table.add_column("Key 名称", style="cyan")
    table.add_column("状态", style="green")
    table.add_column("总额度", justify="right")
    table.add_column("已使用", justify="right")
    table.add_column("剩余", justify="right")
    table.add_column("使用率", justify="right")
    
    current_key = monitor.config.get_current_key()
    
    for key in monitor.config.api_keys:
        name = key.name
        if current_key and key.id == current_key.id:
            name = f"⭐ {name}"
        
        balance = balances.get(key.name)
        
        if balance:
            # 状态指示器
            remaining = balance['remaining']
            used_ratio = balance['used_ratio']
            
            if remaining <= 0:
                status = "⚠️"
            elif used_ratio < 0.5:
                status = "🟢"
            elif used_ratio < 0.8:
                status = "🟡"
            else:
                status = "🔴"
            
            table.add_row(
                name,
                status,
                f"{balance['total_allowance']:,.0f}",
                f"{balance['total_used']:,.0f}",
                f"{balance['remaining']:,.0f}",
                f"{used_ratio*100:.2f}%"
            )
        else:
            table.add_row(name, "❌", "查询失败", "-", "-", "-")
    
    console.print("\n")
    console.print(table)
    console.print("\n")


@main.command()
@click.option("--name", "-n", prompt="Key 名称", help="API Key 的名称")
@click.option("--key", "-k", prompt="API Key", help="Factory AI API Key")
def add(name: str, key: str):
    """添加新的 API Key"""
    monitor = DroidMonitor()
    
    try:
        api_key = monitor.add_key(name, key)
        console.print(f"[green]✓[/green] 成功添加 API Key: {api_key.name}")
        
        # 获取余额
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("正在查询余额...", total=None)
            balance = monitor.fetch_balance(api_key.id)
            progress.update(task, completed=True)
        
        if balance:
            console.print(f"  剩余额度: {balance['remaining']:,.0f}")
    except Exception as e:
        console.print(f"[red]✗[/red] 添加失败: {e}")


@main.command()
@click.option("--id", "-i", help="要删除的 Key ID")
@click.option("--name", "-n", help="要删除的 Key 名称")
def remove(id: str, name: str):
    """删除 API Key"""
    if not id and not name:
        console.print("[red]错误: 必须指定 --id 或 --name[/red]")
        return
    
    monitor = DroidMonitor()
    
    # 查找 Key
    key_to_remove = None
    if id:
        for key in monitor.config.api_keys:
            if key.id == id:
                key_to_remove = key
                break
    elif name:
        for key in monitor.config.api_keys:
            if key.name == name:
                key_to_remove = key
                break
    
    if not key_to_remove:
        console.print("[red]✗[/red] 未找到指定的 Key")
        return
    
    if click.confirm(f"确认删除 Key '{key_to_remove.name}'?"):
        if monitor.remove_key(key_to_remove.id):
            console.print(f"[green]✓[/green] 已删除: {key_to_remove.name}")
        else:
            console.print("[red]✗[/red] 删除失败")


@main.command()
@click.option("--id", "-i", help="要切换到的 Key ID")
@click.option("--name", "-n", help="要切换到的 Key 名称")
def switch(id: str, name: str):
    """切换到指定的 API Key"""
    if not id and not name:
        console.print("[red]错误: 必须指定 --id 或 --name[/red]")
        return
    
    monitor = DroidMonitor()
    
    # 查找 Key
    key_to_switch = None
    if id:
        for key in monitor.config.api_keys:
            if key.id == id:
                key_to_switch = key
                break
    elif name:
        for key in monitor.config.api_keys:
            if key.name == name:
                key_to_switch = key
                break
    
    if not key_to_switch:
        console.print("[red]✗[/red] 未找到指定的 Key")
        return
    
    if monitor.switch_to_key(key_to_switch.id):
        console.print(f"[green]✓[/green] 已切换到: {key_to_switch.name}")
    else:
        console.print("[red]✗[/red] 切换失败")


@main.command()
@click.option("--strategy", "-s", type=click.Choice(["manual", "round_robin", "use_lowest", "use_highest"]), help="切换策略")
def set_strategy(strategy: str):
    """设置切换策略"""
    if not strategy:
        console.print("\n[bold cyan]可用策略:[/bold cyan]")
        console.print("  [cyan]manual[/cyan]      - 手动切换")
        console.print("  [cyan]round_robin[/cyan] - 轮询使用")
        console.print("  [cyan]use_lowest[/cyan]  - 优先最低余额")
        console.print("  [cyan]use_highest[/cyan] - 优先最高余额\n")
        return
    
    monitor = DroidMonitor()
    strategy_enum = SwitchStrategy(strategy)
    monitor.set_strategy(strategy_enum)
    console.print(f"[green]✓[/green] 已设置切换策略: {strategy}")


@main.command()
@click.option("--interval", "-i", default=10, help="监控间隔（秒）")
@click.option("--strategy", "-s", type=click.Choice(["manual", "round_robin", "use_lowest", "use_highest"]), help="切换策略")
def monitor(interval: int, strategy: str):
    """启动自动监控（前台运行）"""
    monitor_obj = DroidMonitor()
    
    if strategy:
        strategy_enum = SwitchStrategy(strategy)
        monitor_obj.set_strategy(strategy_enum)
    
    console.print(f"[green]开始监控[/green]")
    console.print(f"  间隔: {interval} 秒")
    console.print(f"  策略: {monitor_obj.config.switch_strategy}")
    console.print(f"  按 Ctrl+C 停止\n")
    
    def on_event(event_data):
        event_type = event_data.get("event")
        
        if event_type == "key_switched":
            console.print(
                f"[yellow]⚠️  自动切换:[/yellow] {event_data['from_key']} → [green]{event_data['to_key']}[/green]"
            )
        elif event_type == "all_keys_exhausted":
            console.print("[red]⚠️  所有 API Keys 余额都已耗尽！[/red]")
    
    monitor_obj.add_callback(on_event)
    
    try:
        monitor_obj.start_monitoring(interval=interval)
        
        # 保持运行
        while True:
            time.sleep(1)
    
    except KeyboardInterrupt:
        console.print("\n[yellow]停止监控...[/yellow]")
        monitor_obj.stop_monitoring()


@main.command()
def list():
    """列出所有 API Keys"""
    monitor = DroidMonitor()
    
    table = Table(title="API Keys 列表", show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim")
    table.add_column("名称", style="cyan")
    table.add_column("状态", style="green")
    table.add_column("API Key", style="yellow")
    
    current_key = monitor.config.get_current_key()
    
    for key in monitor.config.api_keys:
        status = "⭐ 使用中" if current_key and key.id == current_key.id else ""
        masked_key = f"{key.key[:10]}...{key.key[-6:]}"
        
        table.add_row(key.id, key.name, status, masked_key)
    
    console.print("\n")
    console.print(table)
    console.print(f"\n总计: {len(monitor.config.api_keys)} 个 Keys\n")


if __name__ == "__main__":
    main()
