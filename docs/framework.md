# Agent Framework — Code Review Agent

## One-liner

My agent helps a software engineer review a set of changed files in a GitHub repo,
replacing the manual back-and-forth of separately checking for bugs, security holes, and
missing tests before opening a PR. It reads the code and drafts a prioritized findings report
on its own using 3 specialist review agents plus an orchestrator (4 LLM-calling components),
hands off to the engineer to approve before the report is written to disk, and I'll know it
works when an engineer can get a report that surfaces every seeded critical vulnerability in a
sample file in under 2 minutes.

Validated on the actual build: reviewing 3 real files (from OWASP's PyGoat training app,
~180-460 lines each) surfaced all 4 seeded critical vulnerabilities (SQL injection, insecure
deserialization, command injection, `eval()` RCE) plus the hardcoded secret key and DEBUG=True
misconfiguration, across 52 total findings, in one run.

## Framework

| Field | Answer |
|---|---|
| **Agent goal** | Takes a set of code files and produces a single prioritized code-review report covering bugs, security vulnerabilities, and test-coverage gaps. |
| **Where do people use it?** | CLI today (`python -m src.cli <files>`); the same graph is the natural core of a GitHub Action or PR-comment bot later. |
| **What steps does it take, in order?** | 1) Load the target files from disk. 2) Run the bugs, security, and test-coverage agents in parallel, one LLM call per file per agent. 3) Orchestrator merges all findings, sorts by severity, and renders a Markdown report. 4) Pause and show the report to a human. 5) On approval, write the report to `outputs/`; on rejection, discard it. |
| **What can it actually do?** | (read) Read files from disk. (read) Call an LLM to analyze a file for bugs/anti-patterns. (read) Call an LLM to analyze a file for security vulnerabilities. (read) Call an LLM to analyze a file for missing test coverage. (read) Merge and prioritize findings into a report. (**write**) Save the approved report to `outputs/review_report.md`. |
| **What does it need to remember?** | Nothing across sessions — each review run is independent. Within a single run, LangGraph's checkpointer (`MemorySaver`, keyed by a thread id) holds the in-progress state only long enough to pause at the human-approval interrupt and resume after the reviewer answers. |
| **What should it never do?** | Never write/overwrite the report file without an explicit human approval. Never execute or `eval()` any code from the files under review (the agents only ever read file contents as text sent to the LLM, never run them). Never silently drop a finding because one analysis call failed. |
| **Human-in-the-loop** | After the orchestrator drafts the report (a read-only pipeline), the graph interrupts and shows the full report to the reviewer before the one write action (saving to disk). The reviewer approves or rejects; nothing is written on rejection. |
| **What happens when something breaks?** | Each per-file, per-agent LLM call is retried once. If it still fails, that specific agent's findings for that file are skipped (not the whole run), and the failure is recorded in an `errors` map that gets printed at the top of the final report so the reviewer knows the review is incomplete for that file/agent rather than silently missing findings. |
| **How do you know it worked?** | On the 3-sample PyGoat test set, the agent surfaced 100% of the seeded critical vulnerabilities (SQL injection, insecure deserialization, command injection, eval-based RCE) with correct severity and file/line attribution, with zero unhandled crashes. |

## Why LangGraph over n8n

The pipeline needs true parallel fan-out/fan-in (3 independent agents joining at one
orchestrator node) and an explicit pause-for-approval step with resumable state — LangGraph's
`interrupt()` + checkpointer models this directly. It also keeps the whole thing in Python,
which is where a code-review tool's natural audience (engineers) already lives.
