# Pi News • практический набор 01

![Архив, щит и лупа](poster.png)

**Проверка резервной копии и восстановление одного вымышленного файла.** Бесплатное занятие на 10 минут; опубликовано 26.12.2026.

- [Весь ZIP-комплект](Pi-News-Backup-Check-Kit-01.zip) (44 377 байт)
- [Инструкция в PDF (2 страницы)](GUIDE.pdf)
- [Контрольные суммы SHA-256](SHA256SUMS.txt)
- [Страница набора](https://dima02121976-ui.github.io/pi-news-feed/resources/backup-check-kit/)

Внутри: README, PDF, CSV-чек-лист, ZIP с тремя вымышленными файлами, эталонный manifest, учебный practice.py, QA.json и SOURCES.md. Используются только файлы набора; программа проверяет известный SHA-256 маленького учебного ZIP **перед** чтением записей. --restore создаёт уникальную папку и один файл example.txt, не заменяет оригиналы.

```bash
python3 practice.py --check
python3 practice.py --restore
```

В Windows при установленном Python: `py -3 practice.py --check` и `py -3 practice.py --restore`. Python 3.10+; Windows не тестировался.

10/10 тестов на Linux x86_64 (Python 3.12.16). Тот же ZIP дополнительно успешно проверен на Raspberry Pi ARM64 (Python 3.13.5, Linux 6.18.65): CRC, восстановление с совпадением SHA-256, повтор без перезаписи, отказ повреждённой учебной копии. Реальные бэкапы, работающие сервисы и базы данных не затрагивались.

Учебный пример не доказывает восстановимость производственной системы. Не извлекайте неизвестные архивы и не восстанавливайте файлы поверх рабочих данных. Если контрольная сумма не совпадает — остановитесь. Проверенный SHA-256 из того же пакета не удостоверяет автора.

Источники: [Python zipfile](https://docs.python.org/3/library/zipfile.html), [Python hashlib](https://docs.python.org/3/library/hashlib.html), [CISA StopRansomware Guide, стр. 5](https://www.cisa.gov/sites/default/files/2025-03/StopRansomware-Guide%20508.pdf#page=5); проверены 26.12.2026.

[Pi Backup Inspector 1.0-rc1](../../tools/pi-backup-inspector/) — отдельная локальная программа. Этот комплект бесплатен для использования как упражнение; отдельная лицензия распространения учебных материалов не заявлена.
