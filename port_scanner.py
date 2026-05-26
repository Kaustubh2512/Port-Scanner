import socket
import threading
import sys
from datetime import datetime

def scan_port(target, port, open_ports):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((target, port))
        if result == 0:
            open_ports.append(port)
        sock.close()
    except socket.error:
        pass

def main():
    if len(sys.argv) != 4:
        print("Usage: python port_scanner.py   ")
        sys.exit(1)

    target = socket.gethostbyname(sys.argv[1])
    start_port = int(sys.argv[2])
    end_port = int(sys.argv[3])

    print(f"\n{'='*50}")
    print(f"Target   : {target}")
    print(f"Ports    : {start_port} - {end_port}")
    print(f"Started  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}\n")

    open_ports = []
    threads = []

    for port in range(start_port, end_port + 1):
        t = threading.Thread(target=scan_port, args=(target, port, open_ports))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    open_ports.sort()
    print(f"Scan complete. {len(open_ports)} open port(s) found.\n")
    if open_ports:
        for port in open_ports:
            print(f"  [OPEN]  Port {port}")
    else:
        print("  No open ports found in this range.")

if __name__ == "__main__":
    main()