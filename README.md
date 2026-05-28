# Repo to Agent Skill

`repo-to-agent-skill` is a Codex/Claude-style skill for creating other AI-agent skills from GitHub repositories.

Give an agent a GitHub repository URL, invoke this skill, and it will guide the agent through cloning, inspecting, summarizing, designing, writing, and validating a new skill for that repository.

This repository is not a Streamlit app and does not ship executables. It is a self-contained skill folder plus small deterministic helper scripts.

## What It Does

- Clones a GitHub repository with a shallow checkout.
- Summarizes repository metadata, manifests, docs, languages, and tree structure.
- Produces an investigation artifact for the agent: `analysis.md` and `analysis.json`.
- Guides the agent in turning repo findings into a practical `SKILL.md`.
- Provides templates for generated skills.
- Validates generated skill folders before delivery.

## Install

Clone this repository into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
git clone <your-new-repo-url> ~/.codex/skills/repo-to-agent-skill
```

Or copy the folder manually:

```bash
cp -R repo-to-agent-skill ~/.codex/skills/repo-to-agent-skill
```

Validate the installed skill:

```bash
python3 ~/.codex/skills/repo-to-agent-skill/scripts/validate_skill.py \
  ~/.codex/skills/repo-to-agent-skill
```

## Usage

In Codex, ask:

```text
Use $repo-to-agent-skill to create a Codex skill from this GitHub repository: https://github.com/owner/repo
```

The skill instructs the agent to run:

```bash
python scripts/analyze_github_repo.py https://github.com/owner/repo
```

The analyzer writes:

```text
.repo-skill-work/<owner>_<repo>/analysis.md
.repo-skill-work/<owner>_<repo>/analysis.json
.repo-skill-work/<owner>_<repo>/repo/
```

The agent then inspects the cloned repo directly, reads the playbook, creates the target skill folder, and validates it.

## Repository Structure

```text
SKILL.md                                  Main skill instructions
agents/openai.yaml                        Codex UI metadata
references/repo-to-skill-playbook.md      Guidance for designing repo-derived skills
scripts/analyze_github_repo.py            GitHub clone and analysis helper
scripts/validate_skill.py                 Basic skill validator
assets/templates/SKILL.md.template        Starter SKILL.md for generated skills
assets/templates/repo-guide.md.template   Starter reference guide for generated skills
```

## Helper Scripts

Analyze a repository:

```bash
python3 scripts/analyze_github_repo.py https://github.com/owner/repo
```

Analyze into a custom work directory:

```bash
python3 scripts/analyze_github_repo.py https://github.com/owner/repo \
  --output .repo-skill-work \
  --force
```

Validate a skill:

```bash
python3 scripts/validate_skill.py path/to/skill-folder
```

## Safety Notes

- Only HTTPS GitHub URLs are accepted.
- Clones are shallow and skip submodules.
- Common dependency/build directories are skipped during analysis.
- Work output is ignored by Git via `.gitignore`.
- The analyzer does not execute repository code.
- Generated skills should still be reviewed before use.

## Preparing a New GitHub Repository

This checkout has no remote configured after cleanup. Create a new empty GitHub repository, then run:

```bash
git status
git add .
git commit -m "Create repo-to-agent-skill"
git branch -M main
git remote add origin https://github.com/<your-user>/<your-new-repo>.git
git push -u origin main
```

Do not add the original downloaded repository as a remote.

## Validation

Before committing:

```bash
python3 -m compileall scripts
python3 scripts/validate_skill.py .
git diff --check
```
