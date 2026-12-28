#!/usr/bin/env python3
"""shift.py OFFSET CMD... --seed N ...: run CMD with seed N + OFFSET (flip.py gives every scene the same seed numbers;
this lets one test take target 20-39 and pretrain 10-19, the Investigator's third of both)."""
import os, sys
off, a = int(sys.argv[1]), sys.argv[2:]
i = a.index("--seed") + 1; a[i] = str(int(a[i]) + off)
os.execvp(a[0], a)
