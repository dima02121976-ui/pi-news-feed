# Pi News — снимок температуры v0.1

Локальная утилита для Raspberry Pi OS и Linux. Код MIT; Python 3.9+ без сторонних пакетов. Ничего не устанавливает, не отправляет в сеть, не меняет службы, частоты, охлаждение или настройки. Не является системой защиты.

Проверка без оборудования:
`python3 pinews_thermal_snapshot.py --demo`
Данные помечены как синтетические. У владельца устройства:
* `python3 pinews_thermal_snapshot.py --pi` — штатные команды vcgencmd measure_temp и get_throttled, каждая с тайм-аутом 3 с. Важны права доступа и установка vcgencmd; sudo автоматически не вызывается.
* `python3 pinews_thermal_snapshot.py --linux` — чтение type/temp thermal_zone*, миллиградусы → °C. Не все зоны относятся к CPU; не все датчики доступны. На Raspberry Pi для SoC предпочтительна команда vcgencmd.
* `python3 -m unittest -v test_thermal_snapshot.py` — тесты на синтетике, без обращений к устройству.

JSON: source, observed_at (UTC), показания или null, complete, текущие и исторические признаки отдельно, неизвестные биты не теряются. 0 — данные получены без устанавливаемых фирменных флагов (не гарантия нормальной температуры), 1 — текущие/исторические/неизвестные флаги, 2 — неполные данные. Linux-режим не определяет универсальных порогов.

Синтетическое 0x50000 означает произошедшую ранее просадку напряжения и ограничение производительности; текущих флагов нет. Не означает неисправность сейчас. При предупреждении сравните показатели при обычной нагрузке, проверьте документацию модели; не отключайте защитные механизмы. Реальные показания платы, точность датчиков и все варианты прошивки не тестировались.

Источники (проверены 28.12.2026):
- Raspberry Pi OS, vcgencmd: https://www.raspberrypi.com/documentation/computers/os.html
- Raspberry Pi computer hardware: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html
- Linux thermal sysfs: https://docs.kernel.org/driver-api/thermal/sysfs-api.html
