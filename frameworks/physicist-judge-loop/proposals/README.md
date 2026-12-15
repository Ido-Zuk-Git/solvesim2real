# Improvement proposals

At the end of a run, `pjl/improve.py` collects what the run learned about this framework (the
generalised lessons, the roles' `framework_feedback` lines, `BLOCKED.md` reasons, and the user's own
suggestions) into one file here, `<date>-<run>.md`, on a local branch of the user's checkout. The
user reviews it and, only if they choose to, opens a pull request from their own account.

A proposal holds no simulation-specific private data: general rules and tool or instruction
defects only. Concrete changes to the role files or tools are welcome in the same pull request;
this folder keeps what is not concrete yet. Maintainers fold accepted proposals into the framework
and delete the file.
