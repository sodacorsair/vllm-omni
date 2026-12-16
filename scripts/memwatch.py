"""Sample the physical footprint of a server's process tree on macOS (includes Metal memory). Stdlib only.
usage: memwatch.py ROOT_PID OUT.jsonl [interval]   stops when ROOT_PID exits"""
import ctypes, json, os, subprocess, sys, time
lib = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True)
F = '''user_time system_time pkg_idle_wkups interrupt_wkups pageins wired_size resident_size phys_footprint proc_start_abstime proc_exit_abstime child_user_time child_system_time child_pkg_idle_wkups child_interrupt_wkups child_pageins child_elapsed_abstime diskio_bytesread diskio_byteswritten cpu_time_qos_default cpu_time_qos_maintenance cpu_time_qos_background cpu_time_qos_utility cpu_time_qos_legacy cpu_time_qos_user_initiated cpu_time_qos_user_interactive billed_system_time serviced_system_time logical_writes lifetime_max_phys_footprint instructions cycles billed_energy serviced_energy interval_max_phys_footprint runnable_time'''.split()
class R(ctypes.Structure): _fields_ = [('uuid', ctypes.c_uint8 * 16)] + [(f, ctypes.c_uint64) for f in F]
def usage(pid):
    r = R()
    return None if lib.proc_pid_rusage(pid, 4, ctypes.byref(r)) else r
def tree(root):
    kids, cmd = {}, {}
    for l in subprocess.run(['ps', '-axo', 'pid=,ppid=,command='], capture_output=True, text=True).stdout.splitlines():
        a = l.split(None, 2)
        if len(a) == 3: kids.setdefault(int(a[1]), []).append(int(a[0])); cmd[int(a[0])] = a[2]
    out, q = [], [root]
    while q:
        p = q.pop(); out.append(p); q += kids.get(p, [])
    return [(p, cmd.get(p, '')) for p in out if p in cmd]
if __name__ == '__main__':
    root, out = int(sys.argv[1]), open(sys.argv[2], 'a', buffering=1); dt = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5; n = 0; swap = ''
    while True:
        try: os.kill(root, 0)
        except OSError: break
        if n % 10 == 0: swap = subprocess.run(['sysctl', '-n', 'vm.swapusage'], capture_output=True, text=True).stdout.split()[5]
        rows = []
        for p, c in tree(root):
            u = usage(p)
            if u: rows.append(dict(pid=p, cmd=c[:110], mb=round(u.phys_footprint / 1048576), peak_mb=round(u.lifetime_max_phys_footprint / 1048576)))
        out.write(json.dumps(dict(t=round(time.time(), 2), swap=swap, total_mb=sum(r['mb'] for r in rows), procs=rows)) + '\n'); n += 1; time.sleep(dt)
