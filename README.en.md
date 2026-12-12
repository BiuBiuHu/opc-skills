# OPC Skills

[中文说明](README.zh-CN.md) | [Hub README](README.md)

Current version: `v0.7.0`

`opc-skills` is a skill for coding agents that delivers consumer-facing apps, Web apps, mini programs, and their supporting operator consoles. Documented surfaces include Codex, Cursor, Claude, and `.agents`. It is aimed at solo builders / one-person companies (OPC) and small teams that ship both the user product and the ops console.

It is designed for the full delivery loop: clarify the user goal, write the PRD, design UI and architecture, implement in controlled steps, verify with real pages and real clients, integrate, then release only after staging evidence, review, and production regression. After a completed release, it can optionally produce bilingual articles. The short map is in [README.md](README.md); agent rules live in [SKILL.md](SKILL.md).

## Installation

One-liner (creates `~/.codex/skills` if needed):

```bash
npx opc-skills install
```

```bash
curl -fsSL https://raw.githubusercontent.com/BiuBiuHu/opc-skills/main/scripts/install.sh | bash
```

`npx opc-skills update` uses a verified Git source cache and synchronizes the installed skill snapshots. Existing `.agents`, Cursor and Claude skill surfaces are included; per-install local edits use a verified baseline and three-way merge. Any conflict leaves all installations unchanged, with backups retained. `doctor` checks provenance, versions and local overrides rather than requiring `.git` in the installed directory. Git and Python 3.9+ are required; see [local installation](references/local-installation.md) for adoption, isolated tests and current CLI availability.

Optional Codex Agent Plugin install (`codex plugin marketplace add BiuBiuHu/opc-skills`, then `codex plugin add opc-skills@opc-skills`) is documented in [docs/skills-hub.md](docs/skills-hub.md), together with `$skill-installer` prompts. `openai/skills` curated listing is deprecated; this repo is not in the public Plugins Directory.

Manual clone:

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/BiuBiuHu/opc-skills.git ~/.codex/skills/opc-skills
```

Or clone it elsewhere and symlink it into `~/.codex/skills/opc-skills`.

## Usage

In a coding agent, use one of these intents:

```text
Start OPC Skills
Start the consumer app delivery workflow
Run the full consumer app + operator console loop
Use opc-skills to analyze this mobile requirement
Use opc-skills to design this consumer feature
Use opc-skills to design the matching ops console
Generate Chinese and English tech article drafts from this release
```

Chinese trigger phrases are listed in [README.zh-CN.md](README.zh-CN.md).

After activation, the main agent reads `SKILL.md` and enters the relevant mode: requirement validation, UI, architecture, implementation, testing, integration, release, or `post-release-content`.

## Further reading

Related notes from One PC:

- [One Person Can Ship a Product Too: My OPC Software Development Practice](https://www.peak-lake.com/en/blog/opc-software-practice/) ([中文](https://www.peak-lake.com/blog/opc-software-practice/)) — How a solo builder runs the product loop; opc-skills is that delivery flow.
- [Loop Engineering Has No Silver Bullet: Vertical Skills + spec/TDD](https://www.peak-lake.com/en/blog/mslj4f6g/) ([中文](https://www.peak-lake.com/blog/mslj4f6g/)) — Vertical Skills + spec/TDD; the post links to this repo.

## Recent Updates

- Packaged a skills-only Agent Plugin at `plugins/opc-skills/` plus `.agents/plugins/marketplace.json`. Install with `codex plugin marketplace add BiuBiuHu/opc-skills` then `codex plugin add opc-skills@opc-skills`. Not listed in the public Plugins Directory.
- Rewrote `docs/skills-hub.md`: npx/curl first, then `$skill-installer`, then the marketplace; `openai/skills` curated is deprecated.
- Added the `npx opc-skills` CLI (`install` / `update` / `doctor` / `path`), sharing install rules with `scripts/install.sh`.
- Added `docs/skills-hub.md` for Codex `$skill-installer` copy-paste install. This skill is not in the openai curated list.
- Added `scripts/install.sh` one-click install, and moved install docs to the first section after the intro.
- Aligned README with the main rules in `SKILL.md` and clarified when subagents are appropriate.
- Added `agents/`, `templates/subagent-task-brief-template.md`, `templates/subagent-result-template.md`, and `references/subagent-orchestration.md`.
- Clarified that a skill cannot call subagents directly; the main agent must use runtime tools when the user explicitly allows multi-agent work.
- Strengthened guidance for B-side pages, local mocks, Mermaid call graphs, staging gates, and production release gates.
- Added confirmation rules for expensive batch operations, including cost, cache, retry, and overwrite strategies.
- Added runtime entry inventory gates so project-specific domains, accounts, service aliases, deployment IDs, and callback URLs stay in project documentation instead of the generic skill.
- Added Release PR lifecycle guidance, production synthetic probes, deployment drift checks, and post-release default-branch reset gates.
- Added a Chinese-by-default PR rule for new Code PRs, Release PRs, documentation PRs, titles, bodies, and checklists.
- Refined testing scope rules: choose the smallest sufficient test set from changed files, call chains, shared contracts, and risk; full test runs are an explicit escalation, not the default.
- Added release-integrity gates for bidirectional impact closure, per-system release decisions, candidate freezing, and missed-system review.
- Production deployments must come from a remote default-branch merge commit, or from a traceable build artifact that maps back to source commit and build job.
- Added `references/release-integrity.md` and `scripts/check_release_integrity.sh` for candidate, deployment commit, and worktree reconciliation checks.
- After a task finishes, if no hard gate applies, the main agent automatically revisits Inbox/Todo and continues with the next item instead of waiting for the user to say "continue".
- Added optional post-release content production through `Content Agent`, including source manifests, topic suggestions, bilingual drafts, SEO/GEO checks, review, and publishing states.

## When To Use It

- Consumer apps: mobile apps, Web apps, mini programs, desktop apps, sign-in, browsing, creation, payments, sharing, notifications, and offline flows.
- Consumer experience work: navigation, forms, dialogs, lists, media, gestures, animation, performance, empty/error/loading states, and real-device verification.
- B-side operator consoles: operations, review, content generation, configuration, customer-support debugging, release control, and data repair tools.
- Full-stack delivery: client, primary API/BFF, authentication, AI/worker services, database, object storage, third-party services, staging, production, and rollback.
- Post-release content: technical articles, release retrospectives, Chinese/English drafts, SEO/GEO metadata, Mermaid diagrams, and redacted visual plans.

## Core Capabilities

- Consumer journey first: start from users, scenarios, entry points, core paths, and success criteria.
- Operator console support: design configuration, review, generation, troubleshooting, rework, and release workflows without turning the UI into a database viewer.
- Full-stack contracts: clients call only the primary API or API server; internal services are orchestrated behind that boundary.
- Cost protection: preview and review AI/generative work before expensive batch generation; reuse cache and object storage.
- Evidence loop: real pages, real clients, staging validation, test reports, code review, production regression, and observation windows.
- Documentation persistence: product, UI, architecture, engineering, testing, integration, and operations decisions are written to `docs/<FEATURE_NAME>/`.
- Optional content sidecar: after a completed release, produce `suggest`, `draft`, or `publish` outputs without blocking the page release; publishing is never silent by default.
- Subagent orchestration: split work only when the user explicitly allows it and the task boundaries are clear enough to improve speed or review quality.

## Workflow

```text
Goal clarification
-> Requirement validation
-> Product PRD
-> Consumer experience design / B-side console prototype
-> Architecture diagram and call graph
-> Change impact analysis
-> Implementation plan
-> Local mock / client automation verification
-> Staging integration and real API verification
-> Test report and code review
-> Release plan review and related-system sign-off
-> Default-branch merge commit freeze
-> Production release and smoke test
-> Production-domain regression
-> Worktree reconciliation and release-integrity closeout
-> Observation window and release closeout
-> Optional: topic suggestions / bilingual drafts / content review / article publishing
```

The default planning mode is `manual-gated`; it waits for missing authorization or an explicit plan-review gate, and reuses existing implementation/release authorization for the same scope.

Post-release content has three independent modes:

- `suggest`: produce 3-5 topics grounded in first-party delivery evidence.
- `draft`: produce Chinese and English drafts under `docs/<FEATURE_NAME>/07-content/`, or in the blog directory defined by the project facts.
- `publish`: after content review, run the project's documented blog build and publishing workflow.

Prepare a source manifest for a completed release with:

```bash
./scripts/prepare_post_release_content.sh \
  /path/to/project feature-name <base-commit> <head-commit>
```

Article publishing requires a separate approval by default. A completed page release never implies that an article was publicly published.

## Repository Structure

```text
opc-skills/
├── SKILL.md
├── README.md
├── README.zh-CN.md
├── README.en.md
├── VERSION
├── CHANGELOG.md
├── package.json
├── LICENSE
├── CONTRIBUTING.md
├── SECURITY.md
├── bin/
│   └── opc-skills.js
├── agents/
│   ├── explorer-agent.md
│   ├── frontend-agent.md
│   ├── backend-agent.md
│   ├── qa-agent.md
│   ├── integration-agent.md
│   ├── devops-agent.md
│   └── content-agent.md
├── references/
│   ├── agent-workflow.md
│   ├── auth-login-e2e.md
│   ├── b-side-ui-guidance.md
│   ├── document-standard.md
│   ├── open-source-stack.md
│   ├── post-release-content.md
│   ├── release-integrity.md
│   ├── release-pr-lifecycle.md
│   ├── subagent-orchestration.md
│   └── testing-guidance.md
├── .agents/plugins/marketplace.json
├── plugins/opc-skills/
│   ├── plugin.json
│   └── skills/opc-skills/          # generated from the root skill
├── docs/
│   ├── skills-hub.md
│   ├── subagent-optimization-plan.md
│   └── subagent-runtime-invocation-design.md
├── scripts/
│   ├── install.sh
│   ├── sync-plugin-skill.sh
│   ├── check_release_integrity.sh
│   ├── prepare_post_release_content.sh
│   ├── check_project_coupling.sh
│   └── start_rnd.sh
└── templates/
    ├── architecture-template.md
    ├── backlog-template.md
    ├── change-impact-template.md
    ├── content-production-template.md
    ├── debug-report-template.md
    ├── evidence-manifest-template.md
    ├── implementation-plan-template.md
    ├── ops-runbook-template.md
    ├── prd-template.md
    ├── release-plan-template.md
    ├── requirement-validation-template.md
    ├── subagent-result-template.md
    ├── subagent-task-brief-template.md
    ├── test-strategy-template.md
    └── ui-prototype-template.md
```

## Key Principles

- Save the current code state before editing.
- Generic skill files must not store project-specific accounts, domains, service names, deployment IDs, or one-off business rules.
- Goal clarification is mandatory.
- Consumer-facing work follows the core user journey, not a field list.
- B-side operator pages optimize decision speed and operational flow.
- Long lists need pagination, total counts, filters, loading states, empty states, and error states.
- ASCII sketches must stay close to the interaction flow they describe.
- AI/generative features must preview cheaply before expensive generation.
- Clients must not call internal services directly.
- Production release requires staging, a test report, code review, release plan review, production smoke, production regression, and an observation window.
- Release integrity and default-branch reconciliation are one hard gate: production candidates must be merged into the remote default branch and mapped to the actual deployment or artifact commit.
- After production closeout, affected repositories must record default branch, merge commit, deployment commit, local/remote HEAD, and worktree state.
- Post-release articles must use Git, code, and verification evidence; bilingual drafts are the default and must pass sensitive-information review.
- Article publishing is an independent workflow with its own target, preview, deployment, and rollback record. A failed article publish never rolls back the page release.
- New PRs default to Chinese unless repository policy or the user explicitly requires another language.
- Test scope must be selected from impact and risk; full test suites are used only when the escalation criteria are met.
- Subagents are used only when explicitly allowed by the user and when ownership boundaries are clear.

## Useful Commands

Install or check this skill:

```bash
npx opc-skills install
npx opc-skills update
npx opc-skills doctor
```

Initialize feature documents from templates:

```bash
./scripts/start_rnd.sh /path/to/project account-linking
```

Check for project-specific coupling before publishing generic skill changes:

```bash
./scripts/check_project_coupling.sh
```

Check release candidate ancestry, deployment commit mapping, and worktree reconciliation:

```bash
./scripts/check_release_integrity.sh /path/to/repo <candidate-commit> [default-branch] [deployment-commit] \
  --release-matrix /path/to/repo/docs/feature/06-ops/release-matrix.json --stage preflight
```

Preflight does not permit completion; run `--stage complete` before sign-off. See the [multi-client matrix gate](references/release-matrix-gate.md) for input files and scoped exceptions.

Prepare a post-release content source manifest:

```bash
./scripts/prepare_post_release_content.sh \
  /path/to/project feature-name <base-commit> <head-commit>
```

## Security

This repository intentionally avoids project-specific facts. Real project names, paths, accounts, domains, cloud projects, deployment IDs, database hosts, schema names, credential values, and business-specific state machines should live in the relevant project documentation, not in this generic skill.

See [SECURITY.md](SECURITY.md) for reporting and handling sensitive information.

## License

MIT
