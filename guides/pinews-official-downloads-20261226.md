# 10 внешних программ: где брать официально и что проверять

Дата сверки 26.12.2026. Список ссылок на издателей, не зеркало программ. Лицензия проекта может отличаться для отдельных файлов, платформ и зависимостей. Бинарные файлы в этой проверке не загружались и не выполнялись; наличие источника/хэша не является гарантией безопасности.

| Программа и издатель | Официальная выдача | Лицензия по издателю | Сведения о проверке |
|---|---|---|---|
| LocalSend / LocalSend Team | [сайт](https://localsend.org/download), [релизы](https://github.com/localsend/localsend/releases) | Apache-2.0 ([сайт](https://localsend.org/download?os=android)) | В официальных GitHub Releases отображаются SHA256 для конкретных assets |
| ShareX / ShareX Team | [загрузки](https://getsharex.com/downloads.html) | Репозиторий обозначен GPL-3.0, [LICENSE](https://github.com/ShareX/ShareX/blob/develop/LICENSE.txt); лицензию отдельного файла читать отдельно | [История подписей](https://getsharex.com/changelog-classic.html); актуальный хэш конкретного файла не установлен |
| SumatraPDF / SumatraPDF project | [Windows](https://www.sumatrapdfreader.org/download-free-pdf-viewer) | [COPYING](https://github.com/sumatrapdfreader/sumatrapdf/blob/master/COPYING), (A)GPLv3 и часть BSD по [README](https://github.com/sumatrapdfreader/sumatrapdf) | Хэш конкретного установщика в проверенной странице не подтверждён |
| Meld / GNOME project | [сайт](https://meldmerge.org/) | GPLv2 или позднее, если не указано иное (раздел License) | Официальный путь и исходники найдены; конкретный опубликованный хэш не подтверждён |
| WinDirStat / WinDirStat Team | [Downloads](https://windirstat.net/download) | GPLv3 или более поздняя по текущей странице скачивания | Там же файл WinDirStat-Hashes.txt |
| Syncthing / Syncthing project | [Downloads](https://syncthing.net/downloads/) | MPL-2.0, [LICENSE](https://github.com/syncthing/syncthing/blob/main/LICENSE) | [Инструкция](https://syncthing.net/security/): PGP-подпись списка SHA256, затем сверка архива |
| 7-Zip / Igor Pavlov & contributors | [Downloads](https://www.7-zip.org/download.html) | GNU LGPL и ограничения unRAR частей кода, [FAQ](https://www.7-zip.org/faq.html) | Официальная выдача и архитектуры подтверждены; хэш конкретного файла не подтверждён |
| OpenSCAD / OpenSCAD project | [Downloads](https://openscad.org/downloads.html) | GPLv2 [About](https://openscad.org/about.html) | На странице опубликован ключ/отпечаток репозитория; для конкретного пакета выбирать подходящий механизм проверки |
| VLC / VideoLAN | [официальный сайт](https://www.videolan.org/vlc/), [архив издателя](https://download.videolan.org/pub/videolan/vlc/) | GPLv2 или позднее; libVLC LGPLv2 или позднее, возможны нюансы зависимостей [README](https://github.com/videolan/vlc/blob/master/README.md) | Проверена выдача отдельной .asc подписи для релиза 3.0.21, актуальную подпись выбранной версии сверять отдельно |
| GIMP / GIMP Team | [Downloads](https://www.gimp.org/downloads/) | GPLv3+ [FAQ](https://www.gimp.org/docs/userfaq.html) | Опубликованы SHA256 для отдельных файлов, выбирать по точному имени версии/архитектуры |

Например, для GIMP 3.2.8 официальная страница указывала SHA256 файла gimp-3.2.8-setup.exe: 1d78874295661d791eaf149982e9b3564888631ea29186da5ff99e8114020a5b. Это пример на дату проверки, не универсальная сумма для других версий. Сначала уточните актуальный хэш прямо у издателя. Сверка файла в Windows:

```powershell
Get-FileHash -LiteralPath 'C:\Downloads\example.exe' -Algorithm SHA256
```

В GNU/Linux: `sha256sum 'example.exe'`. Сравнить **именно** с суммой выбранной официальной версии; при несовпадении не запускать. Никаких обходов защиты, платных обёрток и перепаковки.
