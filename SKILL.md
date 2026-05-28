---
name: repo-to-agent-skill
description: Use when the user gives a GitHub repository URL and asks to create, update, or package a Codex/Claude-style AI-agent skill from that repository. This skill guides repository investigation, workflow extraction, resource selection, and final skill validation.
---

# Repo to Agent Skill

Create a practical AI-agent skill from a GitHub repository. Treat the target repo as source material, not as content to blindly summarize. The output should help a future agent perform real work with that repo.

## Inputs

Expect one of:

- A GitHub repo URL.
- A GitHub repo URL plus a desired skill name, destination path, or target agent.
- A local clone path, only if the user explicitly provides it.

Ask a question only when the destination or scope is ambiguous enough to change the deliverable. Otherwise, choose a reasonable skill name and create the skill in the current workspace.

## Workflow

1. **Analyze the repository.** Run the bundled analyzer:

   ```bash
   python scripts/analyze_github_repo.py https://github.com/owner/repo
   ```

   Read the generated `analysis.md`. Use the `clone_path` printed by the script for deeper inspection with `rg`, `find`, `sed`, tests, examples, and docs.

2. **Inspect beyond the summary.** Review the README, docs, manifests, examples, tests, and public APIs directly. If the repo references external official docs that materially affect usage, browse or fetch those sources and cite them in your reasoning to the user when relevant.

3. **Design the skill.** Decide:

   - exact trigger description;
   - 3-5 concrete workflows the future agent should perform;
   - which details belong in `SKILL.md` vs `references/`;
   - whether deterministic scripts or reusable assets are warranted.

   Load `references/repo-to-skill-playbook.md` when choosing the skill structure or translating repo findings into agent instructions.

4. **Create the skill folder.** Use a lowercase hyphen-case name under 64 characters. Minimum structure:

   ```text
   skill-name/
   ├── SKILL.md
   └── references/
       └── repo-guide.md
   ```

   Add `scripts/` only for deterministic operations that an agent would otherwise rewrite repeatedly. Add `assets/templates/` only when the target repo has stable boilerplate or config templates worth reusing.

5. **Keep progressive disclosure.** Keep `SKILL.md` lean and action-oriented. Put detailed APIs, command maps, architecture notes, and examples in references. Every reference must be linked from `SKILL.md` with when-to-load guidance.

6. **Validate.** Run:

   ```bash
   python scripts/validate_skill.py path/to/skill-name
   ```

   Then manually check that generated instructions are repo-specific, accurate, and useful to an agent.

## Output Rules

- Do not create marketing copy or a tutorial for humans unless the user asks.
- Do not include unrelated repo history, badges, contribution policy, or full README mirrors.
- Do not include secrets, vendored dependency dumps, minified files, build artifacts, or large generated files.
- Do not overfit to one README example; inspect implementation and tests before finalizing workflows.
- Prefer concise commands and exact file references over broad descriptions.
- Package only the final skill folder if the user requests a ZIP.

## Quality Bar

A good generated skill lets a fresh agent answer: when to use it, where to look first, what commands are safe to run, what workflows matter, what common mistakes to avoid, and which references to load for deeper details.
