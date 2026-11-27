import socket
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

PORT = 8020
SERVICES = [
    ("Google HTTPS", "google.com", 443),
    ("GitHub SSH", "github.com", 22),
    ("Google DNS", "8.8.8.8", 53),
    ("Cloudflare DNS", "1.1.1.1", 53),
    ("Локальный веб-сервер", "127.0.0.1", PORT),
    ("Закрытый локальный порт", "127.0.0.1", PORT + 1),
    ("Несуществующий домен", "no-such-host.example", 80),
    ("Тестовый адрес", "10.255.255.1", 80),
    ("Satbayev University", "satbayev.university", 443),
    ("Gmail IMAP", "imap.gmail.com", 993),
    ("Python HTTPS", "python.org", 443),
    ("Microsoft HTTPS", "microsoft.com", 443),
]


def check_service(name, host, port, timeout=3):
    start = perf_counter()
    result = dict(name=name, host=host, port=port, addresses=[])
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        result["addresses"] = sorted({info[4][0] for info in infos})
        with socket.create_connection((host, port), timeout):
            status = "OPEN"
    except socket.gaierror:
        status = "DNS-ERROR"
    except ConnectionRefusedError:
        status = "REFUSED"
    except TimeoutError:
        status = "TIMEOUT"
    except OSError:
        status = "ERROR"
    return dict(result, status=status, ms=round((perf_counter() - start) * 1000, 1))


def check_all_sequential(services, timeout=3):
    return [check_service(*service, timeout) for service in services]


def check_all_parallel(services, workers=10, timeout=3):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda service: check_service(*service, timeout), services))


def print_table(results):
    print(f"{'Сервис':25} {'Узел':22} {'Порт':>5} {'Статус':10} {'мс':>8} Адресов")
    for r in results:
        print(f"{r['name']:25} {r['host']:22} {r['port']:5} {r['status']:10} "
              f"{r['ms']:8} {len(r['addresses'])}")


def main(parallel=False, workers=10, timeout=3, benchmark=False):
    rounds = [None, 1, 2, 5, 10, 20] if benchmark else [workers if parallel else None]
    failed = False
    for index, size in enumerate(rounds):
        start = perf_counter()
        if size is None:
            results = check_all_sequential(SERVICES, timeout)
        else:
            results = check_all_parallel(SERVICES, size, timeout)
        elapsed = perf_counter() - start
        if index == 0:
            print_table(results)
        print(f"{'Последовательно' if size is None else f'workers={size}'}: {elapsed:.2f} с")
        failed |= any(r["status"] != "OPEN" for r in results)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main(benchmark=True))
