# Чем проверять SHA-256 файла? Вторая лаборатория Pi News

**26 декабря 2026 г., Raspberry Pi, Linux aarch64.** Реальный воспроизводимый эксперимент на синтетических данных.

В редакционных инструкциях часто встречается SHA-256. Это 64 шестнадцатеричных символа, по которым удобно сверить полученный файл с контрольной суммой, опубликованной доверенным разработчиком. Совпадение не доказывает, что программа безопасна: важно, чтобы сам эталон был из доверенного источника, например официального подписанного релиза.

Продолжение [лаборатории сравнения архиваторов](pinews-compression-bench-20261226.md).

## Тест
Одна машина: Raspberry Pi 4, ядро 6.18.65+rpt-rpi-v8; GNU coreutils 9.7, OpenSSL 3.5.10, Python 3.13.5. Создан временный файл ровно 8 МиБ (8 388 608 байт): последовательность байтов 0…255, повторённая 32768 раз. Каждый инструмент сначала прогрет, затем 5 отдельных запусков в чередующемся порядке. Измерено время процесса целиком (включая запуск и чтение, тёплый файловый кэш), CPU user+system из Linux wait4. Ни один личный файл не использован; временные данные автоматически удалены.

| Инструмент | Медиана, мс | Мин–макс, мс | CPU, медиана мс | Удобство |
|---|---:|---:|---:|---|
| sha256sum | 58.52 | 58.441–59.774 | 58.2 | Один файл/список, встроенная сверка -c |
| OpenSSL | 64.541 | 64.498–65.26 | 64.234 | Выбор алгоритмов, отдельные функции подписи |
| Python | 112.374 | 112.139–113.028 | 111.985 | Удобно встроить в собственный скрипт |

**15 из 15 результатов совпали**: `7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f`. После изменения ровно одного бита в байте по смещению 12345 все три инструмента выдали новый хэш: `dbd9a3afd29e783cacdfa0ba5ae0f107623f74c5dc223142ab4950194c592293`. GNU sha256sum -c вернула код 0 на оригинале, 1 на изменённой копии. Температура на начале/конце: 36.998/35.537 °C, автоматическое прекращение при >=48 °C.

На этой нехолодной кэшированной задаче sha256sum оказался быстрее, но универсальный рейтинг из пяти повторов на одном размере не следует. Python запускается отдельным процессом; в работающем скрипте накладные расходы иные. Пиковая RSS, полученная wait4, во всех случаях одинакова и включает унаследованный высокий watermark управляющего Python; не ранжируем память по этому показателю. Для файлов на медленном накопителе ограничением может стать I/O. Тест не оценивает безопасность конкретных загружаемых программ.

## Проверить свой файл безопасно (команды только читают файл)

```bash
sha256sum -- file.bin
openssl dgst -sha256 file.bin
python3 -c 'import hashlib; f=open("file.bin","rb"); print(hashlib.file_digest(f,"sha256").hexdigest()); f.close()'
```

Команды запускаются из папки файла. Сравните результат с хэшем на официальном сайте разработчика; не доверяйте контрольной сумме из того же непроверенного архива. **Не удаляйте файл и не запускайте подозрительные программы при расхождении.**

## Источники
Проверено 26.12.2026 около 13:57 МСК: документация GNU Coreutils (раздел Summarizing files, https://www.gnu.org/software/coreutils/manual/coreutils.pdf), OpenSSL 3.5 openssl-dgst (https://docs.openssl.org/3.5/man1/openssl-dgst/), Python 3.13 hashlib (https://docs.python.org/3.13/library/hashlib.html). Цифры не из документации, а из собственного теста.

## Воспроизведение
[Скачать проверенный Python-сценарий](../resources/pinews-sha256-bench.py).

Скопируйте этот код в `sha256_bench.py`, запустите `python3 sha256_bench.py` на Linux с Python >=3.11, sha256sum и openssl. Код только создаёт и удаляет собственную временную папку, не устанавливает пакетов и не использует файлы пользователя. На другой системе результаты будут отличаться. 
```python
import hashlib, json, os, platform, random, re, shutil, statistics, subprocess, sys, tempfile, time
from pathlib import Path
def temp():
    try: return int(Path('/sys/class/thermal/thermal_zone0/temp').read_text())/1000
    except (OSError,ValueError): return None
def output(cmd):
    return subprocess.check_output(cmd,text=True,timeout=10).splitlines()[0]
def benchmark():
    t0=temp()
    if t0 is not None and t0 >= 48: raise SystemExit('temperature too high; retry later')
    for exe in ('sha256sum','openssl'):
        if not shutil.which(exe): raise SystemExit('missing executable '+exe)
    versions={'coreutils':output(['sha256sum','--version']),'openssl':output(['openssl','version']),'python':platform.python_version()}
    with tempfile.TemporaryDirectory(prefix='pinews-sha256-fixture-') as work:
        d=Path(work); fixture=d/'fixture.bin'; n=8*1024*1024
        # A deterministic synthetic sequence, no personal files.
        pattern=bytes(range(256))*4096
        with fixture.open('wb') as f:
            for i in range(8): f.write(pattern)
        expected=hashlib.sha256(pattern*8).hexdigest()
        python_code="import hashlib,sys; f=open(sys.argv[1],'rb'); print(hashlib.file_digest(f,'sha256').hexdigest()); f.close()"
        commands={
          'sha256sum':['sha256sum',str(fixture)],
          'openssl':['openssl','dgst','-sha256',str(fixture)],
          'python':['python3','-c',python_code,str(fixture)],
        }
        def one(name, command):
            stdout=d/'result.txt'; stderr=d/'stderr.txt'
            actions=[(os.POSIX_SPAWN_OPEN,1,str(stdout),os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),(os.POSIX_SPAWN_OPEN,2,str(stderr),os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)]
            start=time.perf_counter()
            pid=os.posix_spawnp(command[0],command,os.environ,file_actions=actions)
            _,status,usage=os.wait4(pid,0)
            elapsed=(time.perf_counter()-start)*1000
            assert os.waitstatus_to_exitcode(status)==0,(name,stderr.read_text())
            out=stdout.read_text()
            h=re.findall(r'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])',out.lower())
            assert len(h)==1,(name,out)
            return {'ms':round(elapsed,3),'rss_kib_launcher_included':usage.ru_maxrss,'cpu_ms':round((usage.ru_utime+usage.ru_stime)*1000,3),'sha256':h[0]}
        for k,cmd in commands.items(): assert one(k,cmd)['sha256']==expected
        samples={k:[] for k in commands}
        names=list(commands)
        for rep in range(5):
            if temp() is not None and temp()>=48: raise SystemExit('temperature limit reached; no publication')
            for k in names[rep%3:]+names[:rep%3]:
                row=one(k,commands[k])
                assert row['sha256']==expected, (k,row)
                samples[k].append(row)
        altered=d/'altered.bin'; shutil.copyfile(fixture,altered)
        with altered.open('r+b') as f: f.seek(12345); original=f.read(1); f.seek(12345); f.write(bytes([original[0]^1]))
        altered_hash={}
        for k,cmd in commands.items():
            row=one(k,cmd[:-1]+[str(altered)]); altered_hash[k]=row['sha256']
            assert row['sha256']!=expected
        assert len(set(altered_hash.values()))==1
        check=d/'checksums.txt'; check.write_text(expected+'  fixture.bin\n')
        p1=subprocess.run(['sha256sum','-c','checksums.txt'],cwd=d,capture_output=True,text=True,timeout=10)
        check.write_text(expected+'  altered.bin\n')
        p2=subprocess.run(['sha256sum','-c','checksums.txt'],cwd=d,capture_output=True,text=True,timeout=10)
        assert p1.returncode==0 and p2.returncode!=0
        result={'fixture_bytes':n,'sha256':expected,'altered_sha256':next(iter(altered_hash.values())), 'platform':platform.machine(),'kernel':platform.release(),'versions':versions,'thermal_c_start':t0,'thermal_c_end':temp(),'warm_cache':True,'runs_per_tool':5,'samples':samples,'summary':{k:{'median_ms':round(statistics.median(x['ms'] for x in rows),3),'range_ms':[min(x['ms'] for x in rows),max(x['ms'] for x in rows)],'median_cpu_ms':round(statistics.median(x['cpu_ms'] for x in rows),3),'median_rss_kib_launcher_included':statistics.median(x['rss_kib_launcher_included'] for x in rows)} for k,rows in samples.items()}, 'checks':{'all_15_hashes_equal':True,'all_three_detect_single_byte_change':True,'sha256sum_check_original':p1.returncode,'sha256sum_check_changed':p2.returncode}, 'personal_files_used':0}
        print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__': benchmark()
```

## Результат запуска (JSON, без персональных данных)
```json
{
  "fixture_bytes": 8388608,
  "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f",
  "altered_sha256": "dbd9a3afd29e783cacdfa0ba5ae0f107623f74c5dc223142ab4950194c592293",
  "platform": "aarch64",
  "kernel": "6.18.65+rpt-rpi-v8",
  "versions": {
    "coreutils": "sha256sum (GNU coreutils) 9.7",
    "openssl": "OpenSSL 3.5.10 1 Dec 2026 (Library: OpenSSL 3.5.10 1 Dec 2026)",
    "python": "3.13.5"
  },
  "thermal_c_start": 36.998,
  "thermal_c_end": 35.537,
  "warm_cache": true,
  "runs_per_tool": 5,
  "samples": {
    "sha256sum": [
      {
        "ms": 58.497,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 58.2,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 58.441,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 58.151,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 58.805,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 58.513,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 59.774,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 59.435,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 58.52,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 58.176,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      }
    ],
    "openssl": [
      {
        "ms": 64.507,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 64.206,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 64.541,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 64.225,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 64.663,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 64.373,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 64.498,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 64.234,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 65.26,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 64.856,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      }
    ],
    "python": [
      {
        "ms": 112.139,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 111.858,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 112.397,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 112.062,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 112.374,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 111.985,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 113.028,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 112.725,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      },
      {
        "ms": 112.2,
        "rss_kib_launcher_included": 27516,
        "cpu_ms": 111.861,
        "sha256": "7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f"
      }
    ]
  },
  "summary": {
    "sha256sum": {
      "median_ms": 58.52,
      "range_ms": [
        58.441,
        59.774
      ],
      "median_cpu_ms": 58.2,
      "median_rss_kib_launcher_included": 27516
    },
    "openssl": {
      "median_ms": 64.541,
      "range_ms": [
        64.498,
        65.26
      ],
      "median_cpu_ms": 64.234,
      "median_rss_kib_launcher_included": 27516
    },
    "python": {
      "median_ms": 112.374,
      "range_ms": [
        112.139,
        113.028
      ],
      "median_cpu_ms": 111.985,
      "median_rss_kib_launcher_included": 27516
    }
  },
  "checks": {
    "all_15_hashes_equal": true,
    "all_three_detect_single_byte_change": true,
    "sha256sum_check_original": 0,
    "sha256sum_check_changed": 1
  },
  "personal_files_used": 0
}
```
