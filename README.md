# ЛР5. Сетевые утилиты на Python

Андросенко Александр Владимирович · ПТ 16:30 · вариант 2

Python 3.12+. Сторонних библиотек нет. Docker и Minikube для этой работы не нужны.
Открой PowerShell в папке проекта. Если русские буквы в параметрах и выводе искажены,
используй Windows Terminal / PowerShell 7. Команды ниже рассчитаны на PowerShell.

| Файл | Назначение |
| --- | --- |
| netcalc.py | Калькулятор IPv4, меню, VLSM, CSV |
| audit.py | Проверки E1–E7 и W1 |
| netdiag.py | Диагностика сети и журнал |
| services.py | Последовательная и параллельная проверка TCP |
| netkit.py | Общая команда с пятью подкомандами |

## Команды

```powershell
python netkit.py -h
python netkit.py vlsm -h
python netkit.py calc '10.0.0.5/26'
python netkit.py calc '10.0.0.5 255.255.255.192'
python netcalc.py
python netkit.py vlsm 172.16.5.0/24 'Студенты=110' 'Преподаватели=40' 'Деканат=14' --growth 10 --csv plan_v2.csv
python netkit.py audit plan_v2.csv devices.csv --report audit_report.csv
$LASTEXITCODE
python netkit.py diag
python netkit.py services --parallel --workers 10 --timeout 3
python -m unittest -v
```

В меню пункт 3: нажми Enter на трёх запросах, чтобы взять значения варианта.
В плане выделено 224 адреса, свободно 32. В аудите 15 устройств,
7 ошибок, 1 предупреждение и 7 устройств без замечаний. Код 1 у аудита
и списка сервисов ожидаем, когда обнаружены проблемы.

## Скриншоты и эксперименты

- Меню: проверь все примеры из задания 2, включая wildcard 0.0.0.255.
- VLSM: повтори команду с `--growth 0 --csv plan_v2_zero.csv`. Затем задай
  `Студенты=230` при 10%: получится подсказка `172.16.4.0/23`.
  Для проверки пересечения в PowerShell:
  `python -c "import netcalc as n; from ipaddress import IPv4Network as N; p=n.vlsm('10.0.0.0/24', {'A':100,'B':50}); p[1]['subnet']=N('10.0.0.64/26'); print(n.check_plan('10.0.0.0/24',p))"`
- Диагностика: сначала обычный запуск, затем `python netkit.py diag --gateway 192.168.250.1`,
  `python netkit.py diag --domain no-such-host.example`, запуск с временно отключённым подключением
  и запуск в другой сети. Перед сменой сети сохрани результаты и запомни время запуска для
  сопоставления строк в diag_log.csv. Если ICMP блокируется раньше DNS, журнал покажет реальный
  ранний FAIL. Для отдельного опыта DNS нужна сеть, где первые четыре шага проходят.
- TCP: в отдельном окне `python -m http.server 8020 --bind 127.0.0.1`. Запусти
  `python netkit.py services --benchmark` (или `python services.py`).
  Запиши шесть замеров. Останови сервер через Ctrl+C и повтори проверку в параллельном режиме.
- Тесты: чтобы показать падение, временно замени `reverse=True` на `reverse=False`
  в функции vlsm, выполни `python -m unittest -v` и сразу верни `reverse=True`.
  Повтори тесты после восстановления.

Статусы и время внешних сервисов зависят от сети. В отчёте заполни замеры из своего
терминала, вставь скриншоты и ссылку GitHub. Документ в архиве.


## GitHub

В архиве есть lab5-history.bundle с историей проекта. Чтобы перенести её,
в родительской папке выполни:
  git clone .\lab5_network\lab5-history.bundle lab5-publish
Добавь в lab5-publish свой отчёт, сделай коммит, затем подключи созданный
пустой репозиторий GitHub и выполни git push -u origin main.
Коммиты имеют фактические даты подготовки проекта.
