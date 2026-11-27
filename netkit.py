import argparse
import math

import audit
import netcalc
import netdiag
import services


def main():
    parser = argparse.ArgumentParser(description="Сетевые утилиты ЛР5, вариант 2")
    commands = parser.add_subparsers(dest="command", required=True)
    calc = commands.add_parser("calc", help="калькулятор IPv4")
    calc.add_argument("address", help="адрес/префикс или 'адрес маска'")
    vlsm = commands.add_parser("vlsm", help="план адресации")
    vlsm.add_argument("base")
    vlsm.add_argument("departments", nargs="+", help="Отдел=число")
    vlsm.add_argument("--growth", type=int, default=0)
    vlsm.add_argument("--csv", default=netcalc.PLAN)
    audit_cmd = commands.add_parser("audit", help="аудит устройств")
    audit_cmd.add_argument("plan")
    audit_cmd.add_argument("devices")
    audit_cmd.add_argument("--report", default="audit_report.csv")
    diag = commands.add_parser("diag", help="диагностика сети")
    diag.add_argument("--gateway")
    diag.add_argument("--domain", default=netdiag.DNS)
    service = commands.add_parser("services", help="проверка доступности сервисов")
    service.add_argument("--parallel", action="store_true")
    service.add_argument("--workers", type=int, default=10)
    service.add_argument("--timeout", type=float, default=3)
    service.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "calc":
            netcalc.print_info(args.address)
            return 0
        if args.command == "vlsm":
            return netcalc.show_plan(args.base, netcalc.parse_departments(args.departments),
                                     args.growth, args.csv)
        if args.command == "audit":
            return audit.main(args.plan, args.devices, args.report)
        if args.command == "diag":
            return netdiag.main(args.gateway, args.domain)
        if args.workers < 1 or args.timeout <= 0 or not math.isfinite(args.timeout):
            raise ValueError("Таймаут и число потоков должны быть положительными")
        return services.main(args.parallel, args.workers, args.timeout, args.benchmark)
    except (ValueError, OSError, KeyError) as error:
        print("Ошибка:", error)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
