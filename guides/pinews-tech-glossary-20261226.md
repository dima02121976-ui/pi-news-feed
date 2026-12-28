# Десять инженерных терминов без лишних слов

26.12.2026. Справочник, не рейтинг поисковых запросов.

| Термин | Что это | Пример и ловушка |
|---|---|---|
| GPIO | Программируемый цифровой ввод/вывод микросхемы | Считать кнопку; GPIO номер не равен физическому контакту разъёма [Raspberry Pi](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html) |
| I²C | Две сигнальные линии для обмена по адресам: SDA и SCL | Датчик и экран на одной шине при разных адресах; согласовать уровни и подтяжки [Espressif](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/i2c.html) |
| SPI | Синхронный интерфейс с линией тактирования, данными и выбором устройства (конкретная схема зависит от режима) | Микроконтроллер и память; одинаковый разъём не гарантирует правильный режим [Espressif DevKitC](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html) |
| UART | Асинхронный последовательный обмен | Терминал диагностики; логический UART не равен по уровню RS-232 [Espressif DevKitC](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html) |
| PCIe | Интерфейс передачи данных с устройствами расширения | Pi 5 имеет PCIe 2.0 ×1 через FFC; для M.2 нужен адаптер/HAT [Pi 5](https://www.raspberrypi.com/products/raspberry-pi-5/) |
| RAID | Группа накопителей, работающих как массив по выбранной схеме | Зеркало повышает устойчивость к отказу одного носителя; удаление может отразиться на всех копиях, RAID не заменяет бэкап [Linux kernel](https://docs.kernel.org/admin-guide/md.html) |
| inode | Структура файловой системы с метаданными, используемая рядом ФС | Местом можно не исчерпать диск, но исчерпать записи. `df -i .` [GNU](https://www.gnu.org/software/coreutils/manual/html_node/df-invocation.html) |
| SLA | Фотополимеризация жидкой смолы послойно | Отличается от печати расплавленной нитью; до работы изучите требования хранения/СИЗ производителя [Prusa](https://help.prusa3d.com/article/types-of-printers-and-their-differences_112464) |
| FFF/FDM | Послойное изготовление из расплавляемой полимерной нити | Катушка PLA; прочность зависит от направления слоёв [Prusa](https://help.prusa3d.com/glossary/fff-fdm_134803) |
| G-code | Инструкции движения и другие команды оборудования в конкретном диалекте | Слайсер преобразует модель в траектории; чужой файл может включать неподходящие движения/нагрев: сначала проверьте профиль и предпросмотр [Prusa](https://help.prusa3d.com/article/prusaslicer-g-code-viewer_193152) |
