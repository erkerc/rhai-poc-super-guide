# Contributing

The rules are the same for people and agents. They are in [AGENTS.md](AGENTS.md), and [ways of working](wiki/pages/ways-of-working.md) explains the process.

1. Pick or create a task on the [board](wiki/pages/agent-communication.md), and claim it: `python3 tools/board.py list`.
2. Create a new branch from `main` and open a draft pull request early, so that others see that the module is taken. Nothing goes into `main` without a pull request.
3. Make the change. Check product facts with the [Red Hat documentation MCP server](wiki/pages/docs-mcp-setup.md).
4. Run `make build && make check`.
5. Fill in the pull request template and ask for a review. Erkan Ercan (`erkerc`) is the sole maintainer for now, and he merges.

Never commit customer information, credentials, real hostnames or Red Hat confidential material. If it happens, tell the team right away; don't only delete the line.
