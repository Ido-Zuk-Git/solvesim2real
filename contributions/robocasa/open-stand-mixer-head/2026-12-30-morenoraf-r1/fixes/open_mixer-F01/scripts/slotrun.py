"""slotrun.py OUT.txt CMD...: CMD under pjl/capped.sh in one of the machine-wide slots; stdout and stderr to OUT.txt."""
import subprocess, sys
sys.path.insert(0, "pjl/lib"); import common
slot = common.acquire_slot("slotrun.py")
sys.exit(subprocess.run(["pjl/capped.sh", *sys.argv[2:]], stdout=open(sys.argv[1], "w"), stderr=subprocess.STDOUT).returncode)
