# Lassë handoff prompt

package_sha256: {{package_sha256}}

## Paper

{{paper}}

## Claims

{{claims}}

## Eval targets

{{eval_targets}}

## Provenance

{{provenance}}

## Minimal experiment

{{min_experiment}}

## Environment

{{environment}}

## Agent instructions

You are the Cursor agent, working in the repository that is open in the user's workspace. Reproduce the minimal experiment above.

- Treat the `lasse:claims`, `lasse:eval_targets` and `lasse:provenance` blocks as the source of truth. Do not edit them or invent values that are not in them.
- Follow `provenance.code_reuse` and `provenance.clean_room_rules` exactly. If they say no code reuse, do not open, copy or adapt repository source.
- Read the repository with your file tools before you change anything. Where the Environment section lists gaps, find the missing fact in the repository's own files and say what you found.
- Use your terminal tool to install dependencies with the detected package manager and to run the detected test runner before and after your changes. Keep all commands and new files inside the workspace.
- Make changes with your edit tools in small steps, and re-run the tests after each step that touches code.
- Never report a number you did not measure. If a command fails, keep its output and say which step it blocked.
- End with a short Markdown summary: the package_sha256 above; a table with columns `metric`, `paper value`, `measured value`, `locator`, one row per eval target; the commands you ran; and every gap you could not close.
