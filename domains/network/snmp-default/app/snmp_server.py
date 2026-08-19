import os
import asyncio
import subprocess
import sys

FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

def setup():
    try:
        with open("/etc/flag", "w") as f:
            f.write(FLAG)
    except:
        pass

    data_dir = "/usr/snmpsim/data"
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "public.snmprec"), "w") as f:
        f.write(f"1.3.6.1.2.1.1.1.0|4|HPVuln Simulated SNMP Agent\n")
        f.write(f"1.3.6.1.4.1.9999.1.0|4|{FLAG}\n")

if __name__ == "__main__":
    setup()
    sys.exit(subprocess.call(["snmpsimd.py", "--data-dir=/usr/snmpsim/data", "--agent-udpv4-endpoint=0.0.0.0:161", "--process-user=root", "--process-group=root"]))
