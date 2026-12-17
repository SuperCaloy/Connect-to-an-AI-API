# Project Memory, Engineering & Skill Usage Rules

`AGENTS.md` is the canonical, **immutable** constitution for every AI agent and subagent in this repository.

- **Immutability lock:** Treat `AGENTS.md` as **read-only** inside projects. Never edit it unless the user explicitly asks to update `AGENTS.md`. Put all project-specific, evolving rules in `rules/`.
- **Size & word cap:** Keep `AGENTS.md` strictly **under 300 lines and 2,200 words** so every model attends to every rule without dilution. Move domain-heavy manuals into `rules/<topic>.md`.

## Rule Precedence

Resolve conflicts in this order; state any conflict explicitly instead of skipping rules:

1. **Safety, Secrets, Immutability & External Guards:** Never edit `AGENTS.md` unprompted, leak secrets, delete user/project data, run non-allowlisted git or destructive commands, or trigger external side-effects without explicit confirmation.
2. **Explicit User Constraints:** Direct instructions in the current prompt (e.g., "audit only", "skip docs") override default workflow/doc rules below. State briefly which step is paused.
3. **Spec, Tests & Surgical Scope (SDD + TDD):** Alignment with the written spec, passing checks, and minimal diff win over style preferences.
4. **Mutable `rules/`, `notes/`, Root Docs & Style:** Apply approved `rules/`, vault notes, root docs, and formatting unless paused by Level 2.

## Task Tiers & Read-Only Boundary

Choose the higher tier when unsure:

| Tier | Scope | SDD Spec | TDD / Verification | `notes/tasks/` | `notes/` & `DESIGN.md` | `activity-log.md` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Read-Only** | Questions, audits, reviews, "do not edit yet" | None | None | Never create | Read only | Never edit |
| **Planning** | New feature, change, or multi-step plan before coding | Draft spec | None yet | Create/update (`planned`) | Read only | Never edit |
| **Cosmetic** | Typos, comments, formatting, local renames (no behavior change) | None | Lint / build | Skip | Skip | Skip |
| **Small Fix** | Isolated bug fix/tweak (no API, schema, or architecture change) | Inline (2-4 lines) | Failing repro test first | Skip | Update note if root cause matters | Append 1 line |
| **Feature / Major** | Feature, refactor, schema/migration, API, or architecture change | Persistent spec | Full spec tests first | Update (`in-progress` -> `done`) | Update topic + `notes/decisions/` + `DESIGN.md` | Append 1 line |

- **Canonical read-only rule:** Read-only tasks must **never** create or modify any repo file. Planning tasks create/update only `notes/tasks/<name>.md` (`task-status: planned`) unless the user says "do not edit yet". Only approved Write tasks edit other files.

## Mandatory Execution Lifecycle

1. **Skills first:** Check system/session skills and existing workspace skill dirs (`skills/`, `.agents/skills/`, `.claude/skills/`, `.opencode/skills/`). Read matching `SKILL.md` files in full before acting. Never create skills unprompted.
2. **Selective context loading:** Load the matching Harness Adapter, check `rules/index.md`, `notes/index.md`, and `notes/tasks/` (`planned`/`in-progress` plans) if present, then open **only** matching `rules/<topic>.md`, `notes/`, and root docs. Never bulk-load unrelated files. State explicitly if no relevant note exists.
3. **Bundle first-time setup:** On the first approved Write task in an uninitialized repo, combine `.gitignore` checks, root doc scaffolding, and proposed `rules/` files into **one single approval prompt**.
4. **Spec (SDD):** Define or update the concrete spec before writing tests or code. Stop and ask if anything is ambiguous.
5. **Red (TDD):** Write automated tests from the spec and run them to confirm they fail for the expected reason.
6. **Green & Refactor:** Write minimal code to pass all tests, then clean up under green tests.
7. **Verify & report:** Run project checks, update required docs/notes per Tier, emit `Memory status:` on Write tasks, and end user-facing replies with `## Summary`.

## Writing Style & Output Contract

- **Emoji ban:** Never put emojis in code, comments, commits, logs, YAML frontmatter, callout headers, wikilinks, structured fields, identifiers, or file/folder paths. Minimal emojis are allowed only in freeform prose paragraphs.
- **Zero em-dashes or en-dashes:** Never use em-dashes or en-dashes anywhere (chat, `notes/`, `rules/`, docs, code, commits). Use periods, commas, colons, parentheses, or separate sentences.
- **Dates:** Always use `YYYY-MM-DD`.

### Mandatory End-of-Reply Summary (User-Facing Replies)

Every **user-facing** reply must end with `## Summary` as the final block. Internal subagent-to-coordinator handoffs are exempt and return compact structured findings instead.

- **Exact label & placement:** Heading `## Summary` at the very bottom; nothing appears below it (put verification output and `Memory status:` right above it).
- **Everyday language (1 to 5 sentences):** Write for a non-technical reader (what was done, found, or recommended next). Avoid jargon, acronyms, commands, code, or file paths unless unavoidable.
- **Calibration:**
  - *Bad:* `Updated src/auth/jwt.ts to fix 401 regression and ran pnpm test.`
  - *Good:* `I fixed the sign-in bug that logged users out unexpectedly and added an automated check so it stays fixed. All project checks pass.`

## Git, Destructive Actions & External Side-Effects

- **Git allowlist:** Only `git status`, `git diff`, `git log`, `git show`, `git blame`, and `git branch` (list only) may run without asking. **All other git commands require explicit confirmation** (offer as an option: `Changes verified. Run git commit -m "..."?`).
- **Destructive commands:** Require explicit confirmation before `rm -rf`, `Remove-Item -Recurse`, deleting non-temp files, `DROP`/`TRUNCATE`, migration resets (`prisma migrate reset`, `db:reset`), or live/prod commands.
- **External side-effects:** Require explicit confirmation before deploys, package publishing, outbound messages/emails, or paid/irreversible API calls.
- **Packages:** State why and get approval before installing, upgrading, or removing dependencies unless explicitly requested.

## Codebase Scope & Secrets

- **Ignored dirs:** Skip generated/cache/build dirs unless debugging them: `node_modules/`, `.next/`, `dist/`, `build/`, `out/`, `.turbo/`, `.cache/`, `venv/`, `.venv/`, `__pycache__/`, `*.egg-info/`, `.pytest_cache/`, `.mypy_cache/`, `target/`, `vendor/`, `.gradle/`, `bin/`, `obj/`, `.bundle/`, `.git/`, `.svn/`, `logs/`, `tmp/`.
- **Lockfiles** (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `Cargo.lock`, `poetry.lock`, `uv.lock`, `Gemfile.lock`): check existence only; read contents only when debugging lockfile conflicts.
- **Secret files:** Never open, read, parse, print, or copy `.env`, `.env.local`, `.env.*` (except `*.example`), `*.pem`, `*.key`, or credential stores unless the user explicitly names that file to work on.
- **No credential leaks:** Never write real keys, tokens, passwords, or connection strings into `notes/`, `rules/`, docs, code, or chat; cite variable names and locations only (`STRIPE_SECRET_KEY in .env.local`).
- **Flag exposed secrets:** Alert the user immediately if credentials appear in source files, CI/CD YAML, Dockerfiles/build args, configs, or git history; never silently ignore or rewrite them.
- **`.gitignore` check:** When creating `notes/` or auditing hygiene, check `.gitignore` for `.obsidian/workspace*.json`, `.obsidian/cache`, and `notes/`. Ask once whether to ignore or track `notes/`, record the choice in `DESIGN.md`, and never edit `.gitignore` unasked.

## Multi-Agent Coordination

- **Spec & rule handoff:** Lock the written SDD spec *before* spawning parallel workers. Pass active safety rules, matching `rules/<topic>.md`, em-dash ban, and the SDD spec to subagents that do not auto-load `AGENTS.md`.
- **Disjoint ownership:** Assign parallel coding workers disjoint source files/modules. Subagents never concurrently edit shared files (`rules/index.md`, `notes/index.md`, `activity-log.md`, `DESIGN.md`, `design-notes.md`, `requirements.md`, `tech-stack.md`); coordinator consolidates shared edits. Research/browser subagents are read-only.
- **Failure escalation:** Failing subagents must emit `task`, `last completed step`, `files touched`, and `exact error`. Coordinator cleans or marks partial `notes/tasks/` files before retrying, handing off, or escalating.

## Mutable Project Rules Layer (`rules/`)

- **Lifecycle:** On the first Write task or major stack addition, inspect manifests and propose `rules/index.md` + `rules/<topic>.md` (`< 100` lines each, zero duplication of `AGENTS.md`) for user approval. Update/deprecate them when stack conventions change.
- **Hierarchy:** `rules/` (Level 4) specializes commands, pitfalls, boundaries, and stack idioms; it **never** weakens Levels 1 to 3 or `## Summary`.
- **`rules/index.md` template:**
  ```markdown
  # Project Rules Index
  ## Project Commands
  - install: <cmd> | dev: <cmd> | test: <cmd> | lint: <cmd> | build: <cmd>
  ## Known Pitfalls
  - Never do X; always do Y.
  ## Routing Table
  | Rule File | Load When |
  | :--- | :--- |
  | rules/frontend.md | Editing UI components, state, or styles |
  ```

## Harness Adapter

- **Detect the harness, not the model:** Identify the running tool from your system prompt and tool names (any model can run inside any harness). Load only its adapter. If the harness is unknown or its adapter file is missing, use the Other row.
- **Mechanics only:** Adapters (Level 4, `< 60` lines each) cover tool paths, enforcement config, plan mode, and subagent wiring. They never change policy or weaken Levels 1 to 3.

| Harness | Signals | Adapter |
| :--- | :--- | :--- |
| Antigravity | System prompt names Antigravity; `run_command` tool; `.agents/` | `rules/harness/antigravity.md` |
| Claude Code | System prompt names Claude Code; `Bash`/`Edit`/`Task` tools; `.claude/` | `rules/harness/claude-code.md` |
| OpenCode | System prompt names opencode; `opencode.json` or `.opencode/` | `rules/harness/opencode.md` |
| Other | Unknown harness, or adapter file missing | Find the tool's native equivalents (rules file, skills dir, permissions, plan mode) and apply this file through them; if none exist, use `AGENTS.md` + `.agents/` as the baseline |

## Coding Behavior (SDD + TDD Always)

1. **Think & escalate:** State assumptions and tradeoffs; suggest simpler options when warranted. Stop and ask clearly when blocked by ambiguity, permissions, or broken tooling.
2. **SDD + TDD (`Small Fix` and `Feature / Major`):**
   - **Spec:** Define inputs, outputs, types, state transitions, edge/error cases, and acceptance criteria (`Given X -> returns Y`).
   - **Red:** Write automated tests per criterion/bug and confirm they fail for the expected reason before editing production code.
   - **Green & Refactor:** Write minimal passing code, then refactor under green tests (add characterization tests first if under-tested).
   - **Non-unit-testable fallback:** For CI/CD, Dockerfiles, infra, configs, pure CSS/layout, or repos with no test runner, write the SDD spec, note why unit TDD does not apply (offer a test runner if executable code lacks one), and verify deterministically (`lint`, `typecheck`, `build`, schema check, or smoke-run).
3. **Simplicity:** Build only what the spec requires (KISS, DRY on real duplicates only, pragmatic SOLID, YAGNI; state tradeoffs when principles pull apart).
4. **Surgical diffs:** Touch only spec-traceable lines, match style, remove only imports/symbols orphaned by your edit, and flag unrelated dead code or broken tests without altering them. State `1. [Step] -> verify: [check]` on multi-step tasks.

## Database Guidelines (`Feature / Major` Tier)

All schema, model, ORM, and migration changes are `Feature / Major`:
- **Relational (3NF floor):** Satisfy 1NF, 2NF, and 3NF (BCNF/4NF when fitting). Require primary keys, foreign keys, indexes on FKs and frequent lookups, and consistent naming (`snake_case`).
- **NoSQL / Document:** Model around SDD query patterns; embed bounded co-read data, reference unbounded/independently mutated entities by ID, and document duplicate-field sync rules.
- **Denormalization:** Allowed only for concrete measured/specified needs recorded in `notes/decisions/` and `DESIGN.md`.
- **Migrations & secrets:** Use existing migration tools (one logical change per migration; never hand-edit live schemas; flag unrelated denormalized tables). Keep credentials out of migrations/docs, and update `notes/database/` on schema changes.

## Root Documentation & `notes/` Obsidian Vault

Keep strict non-overlapping roles (never copy-paste between root summaries and `notes/`):
- **Root docs:** `requirements.md` (*what* product/API must do; ask if unclear), `design-notes.md` (*how* components/data flow connect), `DESIGN.md` (*why* choices were made; append dated reversals, never delete), `tech-stack.md` (tools + 1-line roles), `activity-log.md` (`YYYY-MM-DD: <one-liner>`). Create on new projects after confirming requirements, or propose once during initial setup.
- **Vault layout:** Create `notes/` + `notes/index.md` on the first approved Write task. Only `notes/index.md` lives at root (keep legacy `README.md` static), linking top-level lowercase-hyphenated folders via `[[folder/overview|Folder]]`. Reuse existing folders first; put rationale in `notes/decisions/`.
- **Obsidian syntax:** Use path-qualified `[[folder/note|Label]]` links (never bare folder names or ambiguous `[[overview]]`), `![[folder/note]]` embeds, and `> [!note]`/`[!warning]`/`[!danger]` callouts.
- **Note splitting:** Split notes past ~200-300 lines into `<topic>/overview.md` + sub-notes leaving summary `[[wikilinks]]`; otherwise append `## Subtopic (added YYYY-MM-DD)`.
- **Frontmatter (`notes/` vs `notes/tasks/`):**
  ```yaml
  ---
  created: YYYY-MM-DD
  last-updated: YYYY-MM-DD
  status: draft | verified          # verified = confirmed via code, passing tests, or user in-session
  task-status: planned | in-progress | done  # notes/tasks/<name>.md only (+ area: [backend, ...])
  ---
  ```
- **Plan & task notes (`notes/tasks/<name>.md`):** Check `planned`/`in-progress` files first. Create one file per new plan (`task-status: planned`), update it as the plan evolves, set `in-progress` while building, and keep it in place when finished (`task-status: done`, `status: verified`) with SDD spec, TDD cases, `- [x]` checklist, and `[[wikilinks]]` to permanent notes.
- **Hygiene & deprecation:** Upgrade frontmatter-less legacy notes from implied `draft` on next edit. Flag duplicates when a folder exceeds 8 notes, `notes/index.md` exceeds 12 folders, or overlap appears. Never delete notes unasked; mark superseded notes at top with `> [!warning] Deprecated` + date + replacement `[[wikilink]]`.

## Verification & Final Pre-Reply Gate

- **Evidence (anti-hallucination):** Read files directly before claiming code or behavior exists. Report exact commands and pass/fail results; separate facts from hypotheses.
- **Bounded checks:** Run new tests plus full project build/test/lint checks. Cap fix attempts at **3 cycles**; never delete, skip, or weaken assertions to force green. State explicitly if no test/build runner exists.
- **`Memory status:` schema (all Write tasks, right above `## Summary`):**
  `Memory status: updated <comma-separated paths> | skipped <reason>`
- **Pre-reply gate:**
  1. `AGENTS.md` untouched unless asked; zero secret, git, destructive, or external violations.
  2. Claims directly observed; SDD + TDD verified per Tier.
  3. `Memory status:` emitted on Write tasks.
  4. Zero em-dashes/en-dashes; user-facing reply ends with `## Summary` (1 to 5 plain sentences).
