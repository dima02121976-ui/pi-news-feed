# Зависимости и лицензии собственных инструментов Pi News

Проверено по исходному коду, опубликованным README и лицензиям репозитория 30 декабря 2026 года. Сведения относятся к конкретным версиям инструментов, а не ко всем материалам каталога. Публичный исходный код сам по себе не означает наличия открытой лицензии.

| Инструмент | Версия | Среда исполнения | Внешние программные зависимости | Лицензия |
|---|---|---|---|---|
| JPEG Metadata Check | 1.0 | Современный браузер с JavaScript-модулями и Canvas | Нет; `app.mjs` импортирует только собственный `core.mjs` | [MIT](metadata-check/LICENSE) |
| Disk Check | 1.0.0 | Linux, Python 3.8+ | Нет; стандартная библиотека | [MIT](scripts/disk-check/LICENSE) |
| Pi News Local Toolkit | 1.0 | Современный браузер с JavaScript-модулями; для SHA-256 — HTTPS или защищённый локальный контекст | Нет; собственный `core.mjs`, браузерные API | Отдельная лицензия в каталоге инструмента не найдена; не считать MIT по умолчанию |
| Pi Backup Inspector | 1.0-rc1 | Python 3.10+; локальный браузер для интерфейса | Нет; стандартная библиотека и собственный `core.py` | [MIT](tools/pi-backup-inspector/LICENSE) |
| Снимок температуры (Thermal Snapshot) | 0.1 | Raspberry Pi OS / Linux, Python 3.9+ | Python — стандартная библиотека; режим Pi требует штатный `vcgencmd` и доступ к нему, Linux — доступ к thermal sysfs | [MIT](scripts/thermal-snapshot/LICENSE) |
| JSON Guard | 0.1.0 | Python 3.9+ | Нет; стандартная библиотека | [MIT](utilities/json-guard/LICENSE) |
| Stamp Bridge | 0.1.0 | Python 3.9+ с `zoneinfo` | Установленная база IANA (системная либо пакет `tzdata`, если системная недоступна); иных пакетов не требует | [MIT](utilities/stamp-bridge/LICENSE) |
| Table Shape | 0.1.0 | Python 3.9+ | Нет; стандартная библиотека | [MIT](utilities/table-shape/LICENSE) |
| Name Preflight | 0.1.0 | Python 3.9+ | Нет; стандартная библиотека | [MIT](utilities/name-preflight/LICENSE) |
| Local Asset Preflight | 0.1.0 | Linux / Raspberry Pi OS, Python 3.9+ с POSIX `dir_fd`, `O_DIRECTORY`, `O_NOFOLLOW` и `stat(..., follow_symlinks=False)` | Нет; стандартная библиотека, требуются указанные файловые возможности ОС | [MIT](utilities/local-asset-preflight/LICENSE) |
| Transfer ETA | 0.1.0 | Python 3.9+ | Нет; стандартная библиотека | [MIT](utilities/transfer-eta/LICENSE) |
| LineEnding Audit | 0.1.0 | Python 3.10+ | Стандартная библиотека | [MIT](utilities/line-ending-audit/LICENSE) |
| CIDR Compare | 1.0.0 | Python 3.10+ | Стандартная библиотека | [MIT](utilities/cidr-compare/LICENSE) |
| CSV Formula Risk Scan | 1.0.0 | Python 3.10+ | Стандартная библиотека | [MIT](utilities/csv-formula-risk-scan/LICENSE) |

## JPEG Metadata Check
- [Описание и ограничения](metadata-check/README.md), [интерфейс](metadata-check/index.html), [сценарий](metadata-check/app.mjs), [анализатор](metadata-check/core.mjs).
- Анализирует доступные сегменты JPEG, не все сведения файла. Вход до 25 МБ; создание отдельной копии использует перекодирование Canvas (до 24 Мп / 8000 px по стороне); абсолютная анонимность не гарантируется.
- Документировано 14 тестов на искусственных JPEG; физические телефоны не тестировались. Для тестов нужен Node.js с встроенным `node:test`, это не зависимость пользовательского интерфейса.

## Disk Check
- [Документация](scripts/disk-check/README.md), [исходник](scripts/disk-check/disk_check.py).
- Использует `os.statvfs`, не устанавливает пакеты и не изменяет файлы. Не поддерживает Windows, не оценивает здоровье накопителя/индивидуальные квоты.
- Импорты: argparse, json, os, sys, pathlib. Документировано 8 тестов на Linux, включая Raspberry Pi 4B; тесты через стандартный `unittest`.

## Pi News Local Toolkit
- [Документация](tools/local-toolkit/README.md), [интерфейс](tools/local-toolkit/index.html), [приложение](tools/local-toolkit/app.mjs), [ядро](tools/local-toolkit/core.mjs).
- SHA-256, кодировки, JSON, diff, cron, права Linux, systemd, расчёт резервов, предварительное обезличивание, копия изображений, STL, филамент, Markdown. Ограничения каждого инструмента описаны в README; это не гарантия приватности или корректности конфигурации.
- Для воспроизводимой сборки и 14 тестов нужен Node.js (контрольный запуск v24.24.0, встроенные модули, npm-пакеты не нужны). Для работы опубликованного интерфейса Node.js не нужен. Физические мобильные устройства не проверены.

## Pi Backup Inspector 1.0-rc1
- [Документация](tools/pi-backup-inspector/README.md), [ZIP с исходниками](tools/pi-backup-inspector/Pi-Backup-Inspector-1.0-rc1.zip), [SHA-256](tools/pi-backup-inspector/SHA256SUMS.txt).
- Локальное чтение папок, ZIP и TAR; CRC/SHA-256 и сравнение, CLI либо браузер через 127.0.0.1. Стандартные модули включают http.server, pathlib, hashlib, tarfile, zipfile, gzip, lzma, zlib, json, csv; не использует сторонние пакеты. Не извлекает и не изменяет источники.
- Релиз-кандидат: 18/18 синтетических тестов на ARM64 и x86_64 Linux. Ранее подтверждён браузерный тест v3; для RC1 повторный браузерный тест не подтверждён. Windows не проверялся, готового EXE нет. Не означает доказанного восстановления.

## Thermal Snapshot
- [Документация](scripts/thermal-snapshot/README.md), [исходник](scripts/thermal-snapshot/pinews_thermal_snapshot.py), [ZIP](scripts/thermal-snapshot/Pi-News-Thermal-Snapshot-0.1.zip).
- Стандартные модули argparse, datetime, json, pathlib, re, subprocess. Режим Pi вызывает `vcgencmd` с тайм-аутом; Linux читает thermal sysfs. Ничего не устанавливает, не вызывает sudo, не меняет службы и параметры.
- Документировано 22 синтетических теста; точность датчиков, фактическое оборудование и все версии прошивок не подтверждены. Не система защиты.

## JSON Guard
- [Документация](utilities/json-guard/README.md), [исходник](utilities/json-guard/json_guard.py), [ZIP](utilities/json-guard/JSON-Guard-0.1.0.zip).
- Стандартные модули argparse, json, os, stat, sys. Локальная проверка грамматики и строгого профиля совместимости JSON до 4 МиБ, без вывода ключей и значений; не JSON Schema и не семантическая проверка настроек.
- 24 синтетических теста документированы на Raspberry Pi Linux; Windows отдельно не проверялся.

## Stamp Bridge
- [Документация](utilities/stamp-bridge/README.md), [исходник](utilities/stamp-bridge/stamp_bridge.py).
- Стандартные модули argparse, datetime, json, re, zoneinfo. Преобразование только заданного времени; база IANA может отсутствовать, тогда нужна системная база или `tzdata`. Будущие и исторические смещения зависят от версии базы.
- 29 синтетических тестов на Raspberry Pi Linux; Windows не проверялся. Не источник времени публикации.

## Table Shape
- [Документация](utilities/table-shape/README.md), [исходник](utilities/table-shape/table_shape.py).
- Стандартные модули argparse, csv, io, json, os, pathlib, stat. Структура UTF-8 CSV/TSV до 4 МиБ с явно указанным разделителем; не анализ формул или бизнес-правил, не XLSX.
- 28 синтетических тестов на Raspberry Pi Linux; Windows не проверялся. Не изменяет исходник, не выводит значения ячеек.

## Name Preflight
- [Документация](utilities/name-preflight/README.md), [исходник](utilities/name-preflight/name_preflight.py).
- Стандартные модули argparse, collections, json, os, re, unicodedata. Предварительная проверка имён одной папки перед переносом в Windows; не полная модель NTFS, не переименование, не проверка содержимого.
- 28 синтетических тестов на Raspberry Pi Linux; Windows не проверялся. По умолчанию только счётчики; режим `--show-names` явно показывает имена.

## Local Asset Preflight
- [Документация](utilities/local-asset-preflight/README.md), [исходник](utilities/local-asset-preflight/local_asset_preflight.py), [тесты](utilities/local-asset-preflight/test_local_asset_preflight.py).
- Стандартные модули argparse, collections, html.parser, json, os, pathlib, re, stat, sys, urllib.parse. Требуются POSIX-возможности: `dir_fd`, `O_DIRECTORY`, `O_NOFOLLOW`, `stat(..., follow_symlinks=False)`; при их отсутствии утилита прекращает работу. Сторонние пакеты не нужны.
- Проверяет существование обычных локальных файлов для `img src` и `link rel=stylesheet` в одном доверенном HTML-файле; до 1 МиБ и 5000 ссылок. Не открывает содержимое ресурсов, не обращается к сети, не меняет файлы; не HTML-валидатор, не проверяет все ссылки сайта и не гарантирует безопасность.
- 43 синтетических теста подтверждены на Raspberry Pi Linux Python 3.13.5. Windows напрямую не поддерживается; другие системы отдельно не тестировались.

## Transfer ETA
- [Документация](utilities/transfer-eta/README.md), [исходник](utilities/transfer-eta/transfer_eta.py), [тесты](utilities/transfer-eta/test_transfer_eta.py).
- Стандартные модули argparse, fractions, json, re, sys. Точная расчётная длительность передачи по заданным объёму, скорости и условной доле скорости; SI/IEC и бит/байт различаются. Округление вверх до секунды, ограниченные числовые входы. Не измеряет сеть, не читает пользовательские файлы и не изменяет данные.
- 39 синтетических тестов и четыре примера CLI на Raspberry Pi Linux Python 3.13.5. Windows и другие системы отдельно не тестировались. Это модель, не гарантия фактического времени.

## LineEnding Audit
- [Документация](utilities/line-ending-audit/README.md), [исходник](utilities/line-ending-audit/line_ending_audit.py), [тесты](utilities/line-ending-audit/test_line_ending_audit.py).
- Проверка LF, CRLF и CR в локальном UTF-8 файле до 4 МиБ без исправлений. Только стандартная библиотека Python.

## CIDR Compare
- [Документация](utilities/cidr-compare/README.md), [исходник](utilities/cidr-compare/cidr_compare.py), [тесты](utilities/cidr-compare/test_cidr_compare.py).
- Проверка пересечения двух сетей одного семейства IPv4 или IPv6 без сетевых запросов. Только стандартная библиотека Python.

## CSV Formula Risk Scan
- [Документация](utilities/csv-formula-risk-scan/README.md), [исходник](utilities/csv-formula-risk-scan/csv_formula_risk_scan.py), [тесты](utilities/csv-formula-risk-scan/test_scan.py).
- Стандартные модули argparse, csv, json и re. Эвристика для локальных CSV в UTF-8. Возможны пропуски и ложные сигналы.

## Отдельный учебный комплект

[Проверка резервной копии](resources/backup-check-kit/README.md) — практическое занятие на вымышленных файлах, не полноценная программа резервирования. Для учебного Python-кода требуется 3.10+, стандартная библиотека (argparse, hashlib, io, json, pathlib, stat, tempfile, zipfile); Windows не проверялся. Комплект бесплатен для использования, отдельная лицензия распространения не заявлена.

Лицензии сторонних программ, о которых рассказывает каталог, определяются отдельно их правообладателями. При обновлении собственных инструментов этот перечень должен быть сверен с новыми импортами и лицензиями.
