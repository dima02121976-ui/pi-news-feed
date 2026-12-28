#!/usr/bin/env python3
"""Pi News thermal snapshot. Read-only; no networking or configuration changes."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

FLAGS = {0:"undervoltage",1:"arm_frequency_capped",2:"throttled",3:"soft_temperature_limit"}
MASK = 0x000F000F
def parse_milli(text):
    if not re.fullmatch(r"[+-]?[0-9]{1,9}", text.strip()):
        raise ValueError("invalid_millidegrees")
    n=int(text)
    if not -273150 <= n <= 300000:
        raise ValueError("out_of_plausible_range")
    return n/1000

def parse_pi_temp(text):
    m=re.fullmatch(r"temp=([+-]?[0-9]{1,3}(?:\.[0-9]{1,3})?)'?C",text.strip())
    if not m:
        raise ValueError("invalid_temperature")
    n=float(m.group(1))
    if not -273.15 <= n <= 300:
        raise ValueError("out_of_plausible_range")
    return n

def parse_throttle(text):
    m=re.fullmatch(r"throttled=0[xX]([0-9a-fA-F]{1,8})",text.strip())
    if not m:
        raise ValueError("invalid_throttle_mask")
    n=int(m.group(1),16)
    return {"hex":f"0x{n:08x}",
            "current":[name for i,name in FLAGS.items() if n&(1<<i)],
            "historical":[name for i,name in FLAGS.items() if n&(1<<(i+16))],
            "unknown_bits":f"0x{n&~MASK:08x}"}

def read_text(path):
    with path.open("r",encoding="ascii") as f:
        return f.read(257)

def linux_snapshot(root):
    rows=[]
    for p in sorted(root.glob("thermal_zone*")):
        if not re.fullmatch(r"thermal_zone[0-9]+", p.name):
            continue
        row={"zone":p.name,"type":None,"celsius":None,"error":None}
        try:
            label=read_text(p/"type").strip()
            if re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}",label):
                row["type"]=label
            else:
                row["error"]="invalid_zone_type"
        except (OSError,UnicodeError):
            row["error"]="zone_type_unavailable"
        try:
            row["celsius"]=parse_milli(read_text(p/"temp"))
        except (OSError, UnicodeError, ValueError):
            row["error"]="temperature_unavailable_or_invalid"
        rows.append(row)
    return {"source":"linux_thermal_sysfs","zones":rows,
            "complete":bool(rows) and all(r["error"] is None for r in rows),
            "note":"No universal safety threshold is inferred."}

def fixed_command(name):
    result=subprocess.run(["vcgencmd",name],check=True,capture_output=True,
                          text=True,encoding="ascii",timeout=3)
    return result.stdout

def pi_snapshot(run=fixed_command):
    out={"source":"raspberry_pi_vcgencmd","soc_celsius":None,"throttle":None,"errors":[]}
    for cmd,key,parser in (("measure_temp","soc_celsius",parse_pi_temp),
                            ("get_throttled","throttle",parse_throttle)):
        try:
            out[key]=parser(run(cmd))
        except (OSError,UnicodeError,ValueError,subprocess.SubprocessError):
            out["errors"].append(cmd+"_unavailable_or_invalid")
    out["complete"]=not out["errors"]
    return out

def code(out):
    if not out["complete"]:
        return 2
    t=out.get("throttle")
    if t and (t["current"] or t["historical"] or t["unknown_bits"]!="0x00000000"):
        return 1
    return 0

def demo():
    values={"measure_temp":"temp=52.4'C","get_throttled":"throttled=0x50000"}
    out=pi_snapshot(values.__getitem__)
    out["source"]="synthetic_demo_not_a_measurement"
    return out

def main(argv=None):
    p=argparse.ArgumentParser(description="Pi News: read-only temperature snapshot, JSON output")
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo",action="store_true",help="synthetic example, no hardware reads")
    mode.add_argument("--pi",action="store_true",help="two read-only vcgencmd queries")
    mode.add_argument("--linux",action="store_true",help="read Linux sysfs thermal zones")
    args=p.parse_args(argv)
    out=demo() if args.demo else pi_snapshot() if args.pi else linux_snapshot(Path("/sys/class/thermal"))
    out["observed_at"]=datetime.now(timezone.utc).isoformat()
    print(json.dumps(out,indent=2,ensure_ascii=False))
    return code(out)

if __name__=="__main__":
    raise SystemExit(main())
