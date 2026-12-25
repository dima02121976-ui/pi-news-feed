#!/usr/bin/env python3
"""Pi News: read-only local capacity / inode snapshot (Linux / Raspberry Pi)."""
from __future__ import annotations
import argparse
import json
import os
import sys
from pathlib import Path

VERSION = "1.0.0"

def capacity(total: int, free: int, available: int, scale: int, threshold: int):
    if total <= 0 or scale <= 0 or not 0 <= free <= total or not 0 <= available <= free:
        return None
    used = total - free
    denominator = used + available
    # Unlike reserved capacity, available capacity is usable by ordinary processes.
    percent = 100.0 * used / denominator if denominator else None
    return {
        "total": total * scale, "used": used * scale, "available": available * scale,
        "reserved": (free - available) * scale,
        "used_percent_of_user_capacity": round(percent, 1) if percent is not None else None,
        "status": "full" if available == 0 else
        "warning" if percent is not None and percent >= threshold else "ok"
    }

def snapshot(path: str, threshold: int = 90, reader=os.statvfs):
    st = reader(path)
    blocks = capacity(st.f_blocks, st.f_bfree, st.f_bavail, st.f_frsize or st.f_bsize, threshold)
    inodes = capacity(st.f_files, st.f_ffree, st.f_favail, 1, threshold)
    return {"path": path, "blocks_bytes": blocks, "inodes": inodes,
            "threshold_percent": threshold, "readonly": bool(st.f_flag & getattr(os, "ST_RDONLY", 1))}

def human_bytes(v):
    scale = 1024
    for name in ("B","KiB","MiB","GiB","TiB","PiB"):
        if v < scale or name == "PiB":
            return f"{v:.1f} {name}"
        v /= scale

def format_text(info):
    lines = [f"Путь: {info['path']}", f"Только чтение файловой системы: {'да' if info['readonly'] else 'нет'}"]
    for title,key in (("Дисковое пространство","blocks_bytes"),("Индексы файлов (inode)","inodes")):
        v=info[key]
        if v is None:
            lines.append(f"{title}: статистика не предоставлена")
            continue
        f = human_bytes if key=="blocks_bytes" else str
        state={"full":"НЕТ ДОСТУПНОГО РЕСУРСА","warning":"ВНИМАНИЕ","ok":"в пределах порога"}[v["status"]]
        pct=v["used_percent_of_user_capacity"]
        lines.append(f"{title}: {state}; занято {f(v['used'])}, доступно {f(v['available'])}, "+(f"{pct:.1f}%" if pct is not None else "процент недоступен"))
        if v["reserved"]:
            lines.append(f"  Не доступно обычному пользователю: {f(v['reserved'])}")
    return "\n".join(lines)

def main(argv=None):
    p=argparse.ArgumentParser(description="Pi News: свободные блоки и inode, только чтение")
    p.add_argument("paths",nargs="*",help="Пути к существующим файлам или папкам (по умолчанию .)")
    p.add_argument("--threshold",type=int,default=90,help="Порог занятости, 1–100%%")
    p.add_argument("--json",action="store_true",help="JSON вместо текста")
    p.add_argument("--version",action="version",version=VERSION)
    a=p.parse_args(argv)
    if not 1<=a.threshold<=100:p.error("Порог должен быть от 1 до 100")
    if len(a.paths)>16:p.error("Не более 16 путей")
    result=[]; status=0
    for path in a.paths or ["."]:
        try:
            v=snapshot(path,a.threshold)
            if v["readonly"] or any(x is not None and x["status"]!="ok" for x in (v["blocks_bytes"],v["inodes"])):
                status=max(status,1)
            if v["blocks_bytes"] is None:status=2
            result.append(v)
        except (OSError,ValueError,TypeError) as e:
            status=2;result.append({"path":path,"error":f"{type(e).__name__}: {e}"})
    if a.json: print(json.dumps({"version":VERSION,"results":result},ensure_ascii=False,indent=2))
    else:
        for v in result:print(format_text(v) if "error" not in v else f"Путь: {v['path']}\nОшибка: {v['error']}",end="\n\n")
        print("Снимок не учитывает индивидуальные квоты, здоровье накопителя и причины заполнения. Ничего не изменено.")
    return status

if __name__=="__main__":
    sys.exit(main())
