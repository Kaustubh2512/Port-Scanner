import argparse
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

SCAN_TIMEOUT = 1
MAX_WORKERS = 200

def get_service_name(port):
    try:
        return socket.getservbyport(port)
    except OSError:
        return "unknown"

def scan_port(target, port, timeout):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            result = sock.connect_ex((target, port))
            return port, result == 0
    except socket.error:
        return port, False

def parse_args():
    parser = argparse.ArgumentParser(
        description="Multi-threaded TCP port scanner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python port_scanner.py 127.0.0.1 1 1024
  python port_scanner.py example.com 80
  python port_scanner.py example.com 20 100 --timeout 2
        """,
    )
    parser.add_argument("target", help="Hostname or IP address to scan")
    parser.add_argument("start", type=int, help="Starting port number")
    parser.add_argument("end", nargs="?", type=int, default=None, help="Ending port number (default: same as start)")
    parser.add_argument("--timeout", type=float, default=SCAN_TIMEOUT, help=f"Connection timeout in seconds (default: {SCAN_TIMEOUT})")
    parser.add_argument("--workers", type=int, default=MAX_WORKERS, help=f"Max concurrent threads (default: {MAX_WORKERS})")
    return parser.parse_args()

def validate_ports(start, end):
    if not (1 <= start <= 65535) or not (1 <= end <= 65535):
        raise ValueError("Ports must be between 1 and 65535")
    if start > end:
        raise ValueError(f"Start port ({start}) cannot be greater than end port ({end})")

def main():
    args = parse_args()
    if args.end is None:
        args.end = args.start

    try:
        validate_ports(args.start, args.end)
    except ValueError as e:
        print(f"Error: {e}")
        return

    try:
        target_ip = socket.gethostbyname(args.target)
    except socket.gaierror as e:
        print(f"Error: Could not resolve '{args.target}': {e}")
        return

    total_ports = args.end - args.start + 1
    start_time = time.perf_counter()

    print(f"\n{'='*50}")
    print(f" Target    : {args.target} ({target_ip})")
    print(f" Ports     : {args.start} - {args.end} ({total_ports} ports)")
    print(f" Timeout   : {args.timeout}s")
    print(f" Workers   : {args.workers}")
    print(f" Started   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}\n")

    open_ports = []
    lock = threading.Lock()

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(scan_port, target_ip, port, args.timeout): port
            for port in range(args.start, args.end + 1)
        }
        for i, future in enumerate(as_completed(futures), 1):
            port, is_open = future.result()
            if is_open:
                with lock:
                    open_ports.append(port)
            if i % max(1, total_ports // 20) == 0 or i == total_ports:
                pct = i / total_ports * 100
                print(f"\r  Progress: [{i}/{total_ports}] {pct:.0f}%", end="")

    print(f"\r  Progress: [{total_ports}/{total_ports}] 100%")
    elapsed = time.perf_counter() - start_time
    open_ports.sort()

    print(f"\nScan finished in {elapsed:.2f}s — {len(open_ports)} open port(s) found.\n")
    if open_ports:
        print(f"  {'PORT':<8} {'SERVICE':<12} {'STATUS'}")
        print(f"  {'-'*8} {'-'*12} {'-'*6}")
        for port in open_ports:
            service = get_service_name(port)
            print(f"  {port:<8} {service:<12} OPEN")
    else:
        print("  No open ports found in this range.")

if __name__ == "__main__":
    main()