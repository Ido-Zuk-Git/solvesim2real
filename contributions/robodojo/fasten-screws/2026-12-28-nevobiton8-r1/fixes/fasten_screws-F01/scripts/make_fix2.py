"""make_fix2.py TEMPLATE PARTS_DIR DIFF SHA OUT   fix.md from its template: {SHA} {DIFF} {SUITE} {GEN} {CONV} {RESETKG} {COST} {CORR} {BAL}, then pr_text ({PRCOST}) and review_answers ({A2}); the parts are files *.md in PARTS_DIR"""
import sys
from pathlib import Path
t, p, d, sha, out = sys.argv[1:]; p = Path(p); r = lambda n: (p / f"{n}.md").read_text().strip(); t = Path(t).read_text().rstrip()
t += "\n\n## pr_text\n" + r("pr").replace("{PRCOST}", r("prcost")) + "\n\n## review_answers\n" + r("answers").replace("{A2}", r("a2")) + "\n"
V = dict(SHA=sha, SUITE='it stops with "pytest itself failed", because pytest finds nothing: its log says "no tests ran".', GEN=r("gen"), CONV="3 stock runs two have the hash 7dfdcf31c950aeb2 and one 903b69e974a56a20; of 4 fixed runs three have 7dfdcf31c950aeb2 and one 4fe27a520f0a5327. So the fix can give exactly the stock states, and the spread is the task's own.", RESETKG="0.25 kg", COST=r("cost"), CORR=r("corr"), BAL=r("bal"), DIFF=Path(d).read_text().rstrip())
for k, v in V.items(): t = t.replace("{" + k + "}", v)
Path(out).write_text(t)
