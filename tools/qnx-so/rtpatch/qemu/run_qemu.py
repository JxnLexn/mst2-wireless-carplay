# Boot a user-supplied QNX 6.5 IFS (ROOT/fat/ifs.bin) in QEMU via U-Boot.
# Save serial output to ROOT/qemu.log until @@SCRIPT-END appears.
# Usage: UBOOT=/path/to/your/u-boot.bin python3 run_qemu.py ROOT
import os, signal, subprocess, sys, time
from pathlib import Path
if len(sys.argv) != 2 or not os.environ.get('UBOOT'):
    raise SystemExit('usage: UBOOT=/path/to/u-boot.bin python3 run_qemu.py ROOT')
root=Path(sys.argv[1])
uboot=os.environ['UBOOT']
cmd=[os.environ.get('QEMU_ARM', 'qemu-system-arm'),'-M','virt','-m','256','-cpu','cortex-a15','-bios',uboot,'-drive',f'file=fat:rw:{root}/fat,format=raw,media=disk','-nic','none','-display','none','-serial','stdio']
with (root/'qemu.log').open('wb') as log:
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    try:
        def wait_prompt(count, timeout=60):
            deadline=time.monotonic()+timeout
            while time.monotonic()<deadline and p.poll() is None:
                if (root/'qemu.log').read_bytes().count(b'=> ')>=count:
                    return True
                time.sleep(.2)
            return False
        def send(line):
            p.stdin.write(line.encode());p.stdin.flush()
        if wait_prompt(1):
            send('virtio scan\n')
            if wait_prompt(2):
                send('fatload virtio 0:1 0x40200000 ifs.bin\n')
                if wait_prompt(3):
                    send('go 0x40200000\n')
        deadline=time.monotonic()+90
        while time.monotonic()<deadline and p.poll() is None:
            if b'@@SCRIPT-END' in (root/'qemu.log').read_bytes():
                break
            time.sleep(.4)
    finally:
        if p.poll() is None:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL);p.wait()
print(f'QEMU exit={p.returncode}; log={root}/qemu.log')
