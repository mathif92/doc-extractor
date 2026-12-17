---
description: Verify acceptance criteria, run checks, update progress, write summary
---

We are closing out `tasks/$ARGUMENTS.md`.

1. Re-read the acceptance criteria. For each one, show concrete evidence (test name, command output, or a manual check you actually ran). If any criterion is not met, say so plainly and stop.
2. Run `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app`, and `uv run pytest -q`, and show the output.
3. Update `README.md` run instructions if they changed, and update `PROGRESS.md`.
4. Ensure `.env.example` is current and no secrets are committed.
5. Write the end-of-task summary from AGENTS.md: what was built, how to run it, what was skipped, risks and decisions to review.
6. Add the "Defend it" section: five questions a client might ask about this part, with short answers.

Do not start the next task.
