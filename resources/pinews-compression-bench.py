# Original Pi News benchmark; CC0-1.0. Synthetic data only.
import subprocess, random, json, hashlib, sys
r = random.Random(20261226)
data = (b'item,temperature_C,unit,status\n'+b'A,23,C,OK\nB,24,C,OK\n'*20000)+r.randbytes(40000)
print('INPUT',len(data),'SHA256',hashlib.sha256(data).hexdigest())
wrap = """import resource,sys,json,time,subprocess
data=sys.stdin.buffer.read()
t=time.perf_counter()
p=subprocess.run([sys.argv[1],'-c'],input=data,capture_output=True,check=True)
elapsed=time.perf_counter()-t
mem=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
t=time.perf_counter()
q=subprocess.run([sys.argv[1],'-dc'],input=p.stdout,capture_output=True,check=True)
dt=time.perf_counter()-t
assert q.stdout==data
print(json.dumps({'size_bytes':len(p.stdout),'compress_s':elapsed,'decompress_s':dt,'compress_child_max_rss_KiB':mem,'roundtrip':True}))
"""
for cmd in ['gzip','bzip2','xz']:
    p=subprocess.run([cmd,'--version'],capture_output=True,text=True)
    print('VERSION',(p.stdout or p.stderr).splitlines()[0])
    rows=[json.loads(subprocess.run([sys.executable,'-c',wrap,cmd],input=data,capture_output=True,check=True).stdout) for _ in range(3)]
    print('RESULT',cmd,json.dumps(rows))
