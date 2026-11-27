import csv
from ipaddress import IPv4Address, IPv4Interface, IPv4Network, collapse_addresses
from itertools import combinations

BASE = "172.16.5.0/24"
DEPARTMENTS = {"Студенты": 110, "Преподаватели": 40, "Деканат": 14}
GROWTH = 10
PLAN = "plan_v2.csv"


def parse_cidr(text):
    parts = text.split()
    address = "".join(parts) if "/" in text else "/".join(parts)
    if "/" not in address:
        raise ValueError("не указана маска")
    return IPv4Interface(address)


def same_subnet(a, b):
    return IPv4Address(b.strip()) in parse_cidr(a).network


def subnet_info(cidr):
    iface = parse_cidr(cidr)
    ip, net = iface.ip, iface.network
    kind = next((name for name, flag in [
        ("loopback", ip.is_loopback), ("link-local", ip.is_link_local),
        ("multicast", ip.is_multicast), ("частный", ip.is_private),
    ] if flag), "публичный")
    hosts = max(0, net.num_addresses - 2)
    return {
        "Адрес узла": str(ip), "Адрес сети": str(net.network_address),
        "Маска": str(net.netmask), "Префикс": f"/{net.prefixlen}",
        "Broadcast": str(net.broadcast_address),
        "Первый узел": str(net.network_address + 1) if hosts else "-",
        "Последний узел": str(net.broadcast_address - 1) if hosts else "-",
        "Количество узлов": hosts, "Wildcard": str(net.hostmask),
        "Маска (двоичная)": ".".join(f"{byte:08b}" for byte in net.netmask.packed),
        "Тип адреса": kind,
    }


def print_info(address):
    for key, value in subnet_info(address).items():
        print(f"{key:20} {value}")


def with_growth(need, growth):
    return (need * (100 + growth) + 99) // 100


def prefix_for(hosts):
    return 32 - (hosts + 1).bit_length()


class CapacityError(ValueError):
    pass


def vlsm(base_network, departments, growth=0):
    base = IPv4Network(base_network, strict=False)
    if growth < 0 or not departments or any(need < 1 for need in departments.values()):
        raise ValueError("Нужны отделы с положительным числом устройств и запас от 0%")
    current = int(base.network_address)
    plan = []
    for name, need in sorted(departments.items(), key=lambda item: item[1], reverse=True):
        need_g = with_growth(need, growth)
        prefix = prefix_for(need_g)
        if prefix < 0 or current + (1 << (32 - prefix)) - 1 > int(base.broadcast_address):
            raise CapacityError(f"Не хватает адресов для отдела «{name}»")
        subnet = IPv4Network((current, prefix))
        plan.append(dict(name=name, need=need, need_g=need_g, subnet=subnet))
        current += subnet.num_addresses
    return plan


def plan_summary(base, plan):
    total = IPv4Network(base, strict=False).num_addresses
    used = sum(row["subnet"].num_addresses for row in plan)
    actual = sum(row["need"] for row in plan)
    return {"Всего адресов": total, "Выделено": used, "Свободно": total - used,
            "Использование, %": round(100 * actual / used, 2) if used else 0}


def check_plan(base, plan):
    base = IPv4Network(base, strict=False)
    errors = [f"{p['name']}: {p['subnet']} вне {base}" for p in plan
              if not p["subnet"].subnet_of(base)]
    errors.extend(f"Пересечение: {a['name']} и {b['name']}"
                  for a, b in combinations(plan, 2) if a["subnet"].overlaps(b["subnet"]))
    return errors


def min_base_prefix(base, departments, growth=0):
    net = IPv4Network(base, strict=False)
    while True:
        try:
            vlsm(net, departments, growth)
            return net
        except CapacityError:
            if net.prefixlen == 0:
                return None
            net = net.supernet()


def summarize(plan):
    routes = list(collapse_addresses(p["subnet"] for p in plan))
    if not routes:
        return routes, None
    common = routes[0]
    while not all(route.subnet_of(common) for route in routes):
        common = common.supernet()
    return routes, common


def save_plan_csv(plan, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["department", "need", "need_with_growth", "subnet", "gateway", "broadcast"])
        for p in plan:
            net = p["subnet"]
            writer.writerow([p["name"], p["need"], p["need_g"], net,
                             net.network_address + 1, net.broadcast_address])


def parse_departments(items):
    departments = {}
    for item in items:
        name, mark, count = item.partition("=")
        name = name.strip()
        if not mark or not name or name in departments:
            raise ValueError("Отделы задаются в формате Имя=число, без повторов")
        departments[name] = int(count)
    return departments


def show_plan(base, departments, growth, path=PLAN):
    try:
        plan = vlsm(base, departments, growth)
    except CapacityError as error:
        suggestion = min_base_prefix(base, departments, growth)
        print(f"{error}. Подходящая сеть: {suggestion or 'отсутствует'}")
        return 1
    for p in plan:
        net = p["subnet"]
        print(f"{p['name']}: {p['need']} -> {p['need_g']}, {net}; шлюз {net.network_address + 1}; "
              f"узлы {net.network_address + 1}–{net.broadcast_address - 1}; broadcast {net.broadcast_address}")
    for key, value in plan_summary(base, plan).items():
        print(f"{key}: {value}")
    errors = check_plan(base, plan)
    print("Проверка:", "; ".join(errors) if errors else "план корректен")
    routes, common = summarize(plan)
    print("Точные маршруты:", ", ".join(map(str, routes)), "| Общая надсеть:", common)
    save_plan_csv(plan, path)
    print("CSV:", path)
    return int(bool(errors))


def main():
    try:
        while True:
            print("\n1 — Подсеть\n2 — Сравнить адреса\n3 — План VLSM варианта 2\n0 — Выход")
            choice = input("Ваш выбор: ").strip()
            try:
                if choice == "0":
                    break
                if choice == "1":
                    print_info(input("Адрес с маской: "))
                elif choice == "2":
                    print("Да" if same_subnet(input("Первый с маской: "),
                                             input("Второй без маски: ")) else "Нет")
                elif choice == "3":
                    base = input(f"Сеть [{BASE}]: ").strip() or BASE
                    growth = int(input(f"Запас [{GROWTH}%]: ").strip() or GROWTH)
                    names = input("Отделы через запятую [вариант 2]: ").strip()
                    show_plan(base, parse_departments(names.split(",")) if names else DEPARTMENTS, growth)
                else:
                    print("Неизвестный пункт меню")
            except (ValueError, OSError) as error:
                print("Ошибка:", error)
    except (KeyboardInterrupt, EOFError):
        pass
    print("Работа завершена")


if __name__ == "__main__":
    main()

