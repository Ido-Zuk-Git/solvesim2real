# Shared agent templates

Frameworks start coding agents non-interactively. This folder is a **shared library** of how to do
that for known agent CLIs; it does not choose an agent. Each framework asks the user which agent
and model fill each of its agent slots, and may use these templates (the Physicist–Judge Loop does,
through `pjl/choose_agents.py`).

**Safety.** The templates start agents unattended, with permission to run shell commands, edit
files and use the web without asking (for example `--permission-mode acceptEdits` and an allowed
tool list). An agent can do anything your user account can. Run a workspace in a container, a
virtual machine or a separate user account with no access to your other files and credentials.

- `agents.json`: one entry per agent CLI: `id`, `name`, `program`, `template` (one command line,
  split like a shell would, no shell used), `output` (how to find the final message), `model_hint`, `small_model_hint` (optional: a small, cheap model of the same agent, used for checks such as the Physicist–Judge Loop's first-year reader),
  `tested`, `notes`. Placeholders: `{prompt}` (the whole prompt, one argument), `{model}`,
  `{workspace}` (absolute path), `{final}` (a file for the final message; optional).
- `agentlib.py`: builds the command from a template, runs it with a lock and numbered log files
  (`<phase>-NN.jsonl/.err/.txt`), and appends one line per launch to `launches.jsonl` (phase,
  agent, model, whether the template is tested, start, end, seconds, exit code, cost and tokens when
  the agent reports them). `python3 agents/agentlib.py list` shows the known agents.

| Agent | Template | Status |
|---|---|---|
| Claude Code (`claude -p`) | `claude -p {prompt} --model {model} --output-format stream-json --verbose --permission-mode acceptEdits --allowedTools=...` | **tested** (the Physicist–Judge Loop's first runs) |
| OpenAI Codex CLI (`codex exec`) | `codex exec --json -m {model} -C {workspace} -s workspace-write --skip-git-repo-check -o {final} {prompt}` | **untested** (flags checked only against `codex exec --help`; its sandbox may block network access) |
| Google Gemini CLI (`gemini -p`) | `gemini -p {prompt} -m {model} --output-format stream-json --approval-mode yolo --skip-trust` | **untested** (flags checked against Gemini CLI docs, source and binary; `--approval-mode yolo --skip-trust` auto-approves all tool/shell calls and trusts the workspace) |

Adding an agent is a welcome contribution: add an entry with `"tested": false`; set it to `true`
only in a pull request that reports a real framework run with it. A framework may also accept a
custom template from the user (`pjl/choose_agents.py --template ID='mycli --model {model} {prompt}'`).
