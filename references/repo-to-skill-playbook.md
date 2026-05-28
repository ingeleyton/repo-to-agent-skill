# Repo-to-Skill Playbook

Use this reference after the analyzer has produced `analysis.md` and you are deciding what the generated skill should contain.

## Investigation Checklist

Read these sources in priority order:

1. README and quickstart docs.
2. Package manifests: `pyproject.toml`, `package.json`, `go.mod`, `Cargo.toml`, `pom.xml`, `Gemfile`, `Dockerfile`.
3. Docs directories: `docs/`, `examples/`, `samples/`, `tutorials/`.
4. Public API surfaces: exported modules, CLI entrypoints, command handlers, SDK clients.
5. Tests that show intended behavior.
6. Configuration examples and deployment files.

Use `rg` for concepts, commands, entrypoints, config names, and error messages. Avoid reading generated, vendored, lock, minified, binary, and build output files unless they are central to the repo.

## What to Extract

| Repo signal | Skill content to create |
| --- | --- |
| CLI tool | Commands, flags, config files, common workflows, troubleshooting |
| SDK/library | Installation, imports, core objects, call patterns, error handling |
| Framework | Project structure, lifecycle, extension points, conventions |
| App template | Setup path, environment variables, dev/test/deploy commands |
| Data/ML repo | Data contracts, pipeline stages, evaluation commands, artifact layout |
| Infra repo | Providers, state, plans, environments, safety checks |
| Example collection | Catalog of examples by use case and how to adapt them |

## Skill Structure Decision

Keep `SKILL.md` short. It should contain:

- trigger and purpose;
- first commands to run;
- 3-5 core workflows;
- reference file map;
- pitfalls and validation commands.

Move detailed content into references:

- `repo-guide.md`: architecture, commands, APIs, examples, troubleshooting.
- `api-reference.md`: only for SDKs or libraries with many public methods.
- `workflow-map.md`: only when the repo has several independent workflows.

Use scripts only when they are deterministic and reusable, such as:

- scaffolding a config file;
- converting repo output formats;
- validating generated artifacts;
- running a repo-specific inspection command.

Use assets/templates only for stable boilerplate, not for prose examples that belong in references.

## Writing Guidance

Write for an AI coding agent:

- Imperative, concrete instructions.
- Short sections with commands.
- File paths and symbol names from the repo.
- Explicit "load this reference when..." notes.
- Known failure modes and how to verify work.

Avoid:

- broad marketing summaries;
- copying the README into the skill;
- vague phrases like "understand the codebase";
- instructions that assume unstated credentials;
- huge API dumps that consume context without guiding action.

## Validation Pass

Before finalizing:

1. Confirm `SKILL.md` has valid frontmatter with `name` and `description`.
2. Confirm every referenced file exists.
3. Confirm no reference duplicates `SKILL.md` verbatim.
4. Confirm commands are copied from repo docs or verified from manifests.
5. Confirm generated templates are small and directly useful.
6. Run `scripts/validate_skill.py`.
7. Optionally run one realistic prompt mentally: "Use this skill to do X in the target repo." If the path is unclear, revise.
