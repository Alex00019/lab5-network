import csv
import sys
from ipaddress import IPv4Address, IPv4Network


def load_devices(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_plan(path):
    return {row["department"]: IPv4Network(row["subnet"]) for row in load_devices(path)}


def audit(plan, devices):
    problems, seen = [], {}
    for row in devices:
        host = row["hostname"]
        addresses = {}
        for field in ("ip", "gateway"):
            try:
                addresses[field] = IPv4Address(row[field].strip())
            except ValueError:
                problems.append((host, "E1", f"Неверный {field}: {row[field]}"))
        ip, gateway = addresses.get("ip"), addresses.get("gateway")
        if ip is not None:
            if ip in seen:
                problems.append((host, "E5", f"Дубликат {ip}, уже у {seen[ip]}"))
            seen.setdefault(ip, host)
        net = plan.get(row["department"])
        if net is None:
            problems.append((host, "E2", f"Неизвестный отдел: {row['department']}"))
            continue
        if ip is not None and ip not in net:
            problems.append((host, "E3", f"{ip} вне {net}"))
        if ip in (net.network_address, net.broadcast_address):
            problems.append((host, "E4", f"{ip} — адрес сети или broadcast"))
        if gateway is None:
            continue
        if gateway not in net or gateway in (net.network_address, net.broadcast_address):
            problems.append((host, "E6", f"Шлюз {gateway} непригоден в {net}"))
        elif gateway == ip:
            problems.append((host, "E7", f"Шлюз совпадает с IP {ip}"))
        elif gateway != net.network_address + 1:
            problems.append((host, "W1", f"Шлюз {gateway} не первый адрес подсети"))
    return problems


def main(plan="plan_v2.csv", devices="devices.csv", report="audit_report.csv"):
    rows = load_devices(devices)
    problems = audit(load_plan(plan), rows)
    for host, code, message in problems:
        print(f"[{code}] {host:15} {message}")
    errors = sum(code.startswith("E") for _, code, _ in problems)
    clean = len(rows) - len({host for host, _, _ in problems})
    print(f"Проверено устройств: {len(rows)}, ошибок: {errors}, "
          f"предупреждений: {len(problems) - errors}, без замечаний: {clean}")
    with open(report, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["hostname", "code", "message"])
        writer.writerows(problems)
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
