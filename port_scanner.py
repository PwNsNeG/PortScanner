#!/usr/bin/env python3
"""
Port Scanner - Scans a target host for open ports
"""

import socket
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Tuple
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


def scan_port(host: str, port: int, timeout: float = 1.0) -> Tuple[int, bool, str]:
    """Scan a single port on the target host."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            try:
                service = socket.getservbyport(port)
            except OSError:
                service = "unknown"
            return (port, True, service)
        return (port, False, "")
    except Exception as e:
        return (port, False, f"Error: {str(e)}")


def scan_ports(host: str, ports: List[int], max_workers: int = 100, timeout: float = 1.0) -> List[Tuple[int, bool, str]]:
    """Scan multiple ports on a target host using threading."""
    open_ports = []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task(f"[cyan]Scanning {host}...", total=len(ports))
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_port = {executor.submit(scan_port, host, port, timeout): port for port in ports}
            
            for future in as_completed(future_to_port):
                port, is_open, service = future.result()
                progress.update(task, advance=1)
                if is_open:
                    open_ports.append((port, True, service))
    
    return sorted(open_ports, key=lambda x: x[0])


def parse_port_range(port_range: str) -> List[int]:
    """Parse port range string (e.g., '80-100' or '80,443,8080')."""
    ports = []
    for part in port_range.split(','):
        if '-' in part:
            start, end = map(int, part.split('-'))
            ports.extend(range(start, end + 1))
        else:
            ports.append(int(part))
    return sorted(set(ports))


def main():
    parser = argparse.ArgumentParser(description='Port Scanner - Scan target host for open ports')
    parser.add_argument('host', help='Target host (IP address or hostname)')
    parser.add_argument('-p', '--ports', default='1-1000', 
                       help='Port range to scan (e.g., 80-100 or 80,443,8080). Default: 1-1000')
    parser.add_argument('-t', '--timeout', type=float, default=1.0,
                       help='Connection timeout in seconds (default: 1.0)')
    parser.add_argument('-w', '--workers', type=int, default=100,
                       help='Number of worker threads (default: 100)')
    
    args = parser.parse_args()
    
    try:
        ports = parse_port_range(args.ports)
        console.print(f"[bold green]Starting port scan on {args.host}[/bold green]")
        console.print(f"[dim]Scanning {len(ports)} ports...[/dim]\n")
        
        open_ports = scan_ports(args.host, ports, args.workers, args.timeout)
        
        if open_ports:
            table = Table(title=f"Open Ports on {args.host}")
            table.add_column("Port", style="cyan", no_wrap=True)
            table.add_column("Status", style="green")
            table.add_column("Service", style="yellow")
            
            for port, _, service in open_ports:
                table.add_row(str(port), "OPEN", service)
            
            console.print("\n")
            console.print(table)
            console.print(f"\n[bold green]Found {len(open_ports)} open port(s)[/bold green]")
        else:
            console.print(f"\n[bold red]No open ports found on {args.host}[/bold red]")
            
    except KeyboardInterrupt:
        console.print("\n[yellow]Scan interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {str(e)}[/bold red]")


if __name__ == "__main__":
    main()


