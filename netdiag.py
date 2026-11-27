import argparse
import csv
from datetime import datetime
from ipaddress import IPv4Address
from pathlib import Path
import platform
import re
import socket
import subprocess
from time import perf_counter

SYSTEM = platform.system()
WINDOWS = SYSTEM == "Windows"
LOG_FILE = "diag_log.csv"
DNS = "google.com"


def run(command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=15,
                              encoding="cp866" if WINDOWS else "utf-8",
                              errors="replace").stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def ping(host, count=3):
    if not host:
        return False, None
    out = run(["ping", "-n" if WINDOWS else "-c", str(count), host])
    matches = re.findall(r"(?:time|время)\s*([=<])\s*(\d+(?:[.,]\d+)?)\s*(?:ms|мс)", out, re.I)
    times = [float(value.replace(",", ".")) * (0.5 if op == "<" else 1)
             for op, value in matches]
    return bool(times), round(sum(times) / len(times), 2) if times else None


def get_default_gateway():
    if WINDOWS:
        out = run(["route", "print", "-4", "0.0.0.0"])
        routes = re.findall(r"^\s*0\.0\.0\.0[ \t]+0\.0\.0\.0[ \t]+(\d+(?:\.\d+){3})[ \t]+\S+[ \t]+(\d+)", out, re.M)
        return min(routes, key=lambda route: int(route[1]))[0] if routes else None
    if SYSTEM == "Darwin":
        match = re.search(r"gateway:\s+(\S+)", run(["route", "-n", "get", "default"]))
    else:
        match = re.search(r"default via\s+(\S+)", run(["ip", "route"]))
    return match[1] if match else None


def get_local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
        except OSError:
            return None


def resolve(domain):
    try:
        return socket.gethostbyname(domain)
    except socket.gaierror:
        return None


def tcp_check(host, port, timeout=3):
    start = perf_counter()
    try:
        with socket.create_connection((host, port), timeout):
            return True, round((perf_counter() - start) * 1000, 2)
    except OSError:
        return False, None


ADVICE = {
    "Собственный интерфейс": ("Проверь IP: ipconfig /all", "Проверь Wi-Fi: netsh wlan show interfaces"),
    "Шлюз по умолчанию": ("Проверь маршрут: route print -4", "Проверь ARP: arp -a"),
    "Внешняя сеть": ("Проверь путь: tracert -d 8.8.8.8", "Сравни TCP: Test-NetConnection 1.1.1.1 -Port 443"),
    "DNS": ("Проверь DNS: nslookup google.com", "Посмотри DNS-кэш: ipconfig /displaydns"),
    "Веб-сервис": ("Проверь порт: Test-NetConnection google.com -Port 443", "Проверь HTTP: curl.exe -I https://google.com"),
}


def log_result(step, ok, ms, local_ip, path=LOG_FILE):
    path = Path(path)
    header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if header:
            writer.writerow(["datetime", "computer", "local_ip", "step", "status", "ms"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), socket.gethostname(),
                         local_ip, step, "OK" if ok else "FAIL", ms])


def main(gateway=None, domain=DNS):
    if gateway is not None:
        gateway = str(IPv4Address(gateway))
    else:
        gateway = get_default_gateway()
    local_ip = get_local_ip()
    print(f"Локальный IP: {local_ip or 'нет'} | Шлюз: {gateway or 'не определён'}")
    steps = [
        ("Стек TCP/IP", lambda: ping("127.0.0.1")),
        ("Собственный интерфейс", lambda: ping(local_ip)),
        ("Шлюз по умолчанию", lambda: ping(gateway)),
        ("Внешняя сеть", lambda: ping("8.8.8.8")),
        ("DNS", lambda: (resolve(domain) is not None, None)),
        ("Веб-сервис", lambda: tcp_check(domain, 443)),
    ]
    for step, check in steps:
        ok, ms = check()
        log_result(step, ok, ms, local_ip)
        print(f"[{'OK' if ok else 'FAIL'}] {step}" + (f" — {ms} мс" if ms is not None else ""))
        if not ok:
            print("Диагностика остановлена:", step)
            for tip in ADVICE.get(step, ()):
                print("-", tip)
            return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gateway", type=IPv4Address)
    parser.add_argument("--domain", default=DNS)
    args = parser.parse_args()
    raise SystemExit(main(args.gateway, args.domain))
