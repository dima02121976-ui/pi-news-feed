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
