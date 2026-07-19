# Template Manifest Specification — v1

The manifest file (`agent.yaml`) describes everything a Ranch agent template ships with. It lives at the root of every template folder and is the single source of truth for the marketplace UI and the install machinery.

> v1 is the canonical spec. It absorbs the additive ideas explored in the v2 draft (rich UI hints for params/secrets, paddock trust signal, prefix reference syntax, i18n, compliance slot) **without** breaking changes. Truly disruptive changes (nested `spec:`, JSON Schema replacing hand-rolled params) are deferred to a future v2 if/when they earn their cost. See `## Future v2 directions (deferred)` at the bottom.

## Top-level fields

```yaml
apiVersion: ranch/v1
kind: AgentTemplate

metadata: { ... }       # what the marketplace renders (with optional i18n)
requirements: { ... }   # platform compatibility + service/env declarations
files: { ... }          # paths to .agent and .paddock relative to agent.yaml
skills: [ ... ]         # skills the agent gets
mcp: [ ... ]            # MCP servers attached to the agent
params: [ ... ]         # values the operator fills in at install time (UI form)
secrets: [ ... ]        # secrets requested at install time (UI form, never written to files)
paddock: { ... }        # how the install treats .paddock contents + trust signal
permissions: { ... }    # security surface declarations
compliance: { ... }     # forward-compat slot for compliance packs (informational in v1)
hooks: { ... }          # optional install lifecycle scripts
```

## `metadata`

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string | yes | lowercase kebab-case slug, unique within the registry, becomes template id in DB |
| `name` | string | yes | human-readable, shown in the card |
| `version` | semver | yes | strict semantic version, matches the git tag of this template |
| `description` | string | yes | one-liner for the card |
| `author` | string | no | publisher |
| `homepage` | url | no | external link |
| `license` | spdx | no | e.g. `MIT`, `Apache-2.0`, `proprietary` |
| `tags` | string[] | no | for search and filtering |
| `i18n` | map | no | per-locale `name`/`description` for marketplace cards |

```yaml
metadata:
  id: support-bridle
  name: Customer Support Bridle
  version: 1.2.3
  description: Triages support tickets via Telegram.
  author: cleanslice
  license: MIT
  tags: [support, telegram]
  i18n:
    ru:
      name: Бот поддержки
      description: Сортирует тикеты в Telegram.
```

## `requirements`

```yaml
requirements:
  ranchRuntime: ">=1.4.0 <2"   # range, not exact — install warns if mismatch
  ranch: ">=2.0.0"
  services: [postgres, redis]  # optional — declarative; runtime check pending
  env: [RANCH_API_URL]         # optional — declarative; runtime check pending
```

`ranchRuntime`/`ranch` mismatch produces a warning, not a failure (operators may know their compat better than the manifest). `services` and `env` are declarative in v1 — install does not yet enforce them.

## `files`

```yaml
files:
  agent: ./.agent
  paddock: ./.paddock
```

Paths are relative to `agent.yaml`.

## `skills`

```yaml
skills:
  - id: ranch/memory@^1.0.0       # reference to a skill in the global registry
  - id: custom/ticket-lookup
    source: ./skills/ticket-lookup  # bundled inside this template (escape hatch)
    github: https://github.com/owner/skill-repo/blob/HEAD/SKILL.md  # upstream origin
```

| Field | Required | Notes |
|---|---|---|
| `id` | yes | skill identifier — name/slug for bundled skills, `<scope>/<name>@<range>` for registry refs |
| `source` | no | relative path to the bundled SKILL.md folder inside this template |
| `github` | no | upstream URL the skill was imported from (informational; export populates this from the DB skill record) |

For `default` template `skills: []` — operator picks skills via the UI after install.

## `mcp`

```yaml
mcp:
  - id: ranch
    source: ranch://mcp/ranch@^1
    config:
      botName: $param:botName
  - id: zendesk
    source: https://github.com/x/zendesk-mcp@v0.4.1
    config:
      apiKey: $secret:ZENDESK_API_KEY
      viewId: $env:ZENDESK_VIEW_ID
```

## Reference syntax

Two prefix forms; both supported simultaneously. New manifests should prefer the compact form.

| Prefix | Resolved at | Where it can appear |
|---|---|---|
| `$param:NAME` | install time | rendered into `.agent/*` text files (md, json, yaml, txt) |
| `$secret:NAME` | runtime | `mcp[].config` only — **never written to files** |
| `$env:NAME` | runtime | `mcp[].config` — runtime env passthrough |
| `{{ params.NAME }}` | install time | legacy form, equivalent to `$param:NAME` (kept for back-compat) |

`$secret:` and `$env:` are not substituted at install time — they pass through to the runtime, which resolves them when the agent boots. Unknown references are left as-is, so install never silently strips content.

## `params`

User-facing inputs collected by the install wizard. Substituted into `.agent/*` files and `mcp[].config` at install time.

```yaml
params:
  - name: language
    type: enum
    values: [en, ru]
    default: en
    required: false
    label: Default language
    hint: Fallback when the user's language is ambiguous.
    groupId: locale
    groupLabel: Localization
  - name: botName
    type: string
    pattern: "^[A-Za-z][A-Za-z0-9_-]{1,30}$"
    required: true
    label: Bot display name
    placeholder: SupportBot
    groupId: branding
    groupLabel: Branding
```

| Field | Required | Notes |
|---|---|---|
| `name` | yes | identifier used in references |
| `type` | yes | `string`, `number`, `boolean`, `enum` |
| `values` | yes if `type=enum` | allowed values |
| `default` | no | applied when operator omits the value |
| `required` | no | default `true` |
| `pattern` | no | regex for `string` validation |
| `description` | no | long form, accessible help |
| **UI hints (all optional):** | | |
| `label` | no | short visible label (falls back to `name`) |
| `hint` | no | inline help text |
| `placeholder` | no | input placeholder |
| `groupId` | no | groups multiple fields into one wizard section |
| `groupLabel` | no | section title |
| `groupHint` | no | section help text |
| `docsUrl` | no | external link for "learn more" |

Installer fallback: if no UI hints are provided, fields render in declared order with `name` as label.

## `secrets`

Stored in the agent's secret store. **Never written to template files.** Referenced via `$secret:NAME` (or legacy `{{ secrets.NAME }}`) in `mcp[].config` and at runtime via `process.env.<NAME>`.

```yaml
secrets:
  - name: ZENDESK_API_KEY
    required: true
    pattern: "^zd_[A-Za-z0-9]{32}$"
    label: API token
    hint: Zendesk admin → Settings → API → New token
    placeholder: zd_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
    groupId: zendesk
    groupLabel: Zendesk
    groupHint: Token from your Zendesk admin panel.
    docsUrl: https://developer.zendesk.com/api-reference/
```

Secret `name`, `description`, `pattern`, `required` are the validation contract. UI hint fields (`label`, `hint`, `placeholder`, `groupId`, `groupLabel`, `groupHint`, `docsUrl`) are presentational and all optional.

## `paddock`

```yaml
paddock:
  seedScenarios: true        # copy scenarios into DB at install
  runOnInstall: false        # run smoke eval before marking the agent ready
  passThreshold: 0.85        # manifest-level override of .paddock/config.json
  requiredFor:
    install: false           # block install if smoke run < threshold (needs runOnInstall: true)
    publish: true            # block marketplace publish if eval < threshold (publisher CI)
```

Semantics:
- `seedScenarios: true` + existing scenarios in DB → install skips seeding (strict-ensure rule).
- `passThreshold` at the manifest level **overrides** `.paddock/config.json` if both are present (manifest wins — it's the version-bound contract).
- `runOnInstall: true` + `requiredFor.install: true` makes install fail when smoke run misses the threshold. Default both `false` — install fast, evaluate later.
- `requiredFor.publish: true` is a marketplace publisher contract — the registry runs paddock before accepting the template and rejects on miss. Stored as a trust signal (e.g. "passes its own paddock at 92%") even when `false`.

## `permissions`

Declarative security surface — shown to the operator before install for trust signal.

```yaml
permissions:
  network:                 # outbound hosts the agent will talk to
    - api.telegram.org
    - api.zendesk.com
  adminTools: false        # whether the template wants RANCH_ADMIN=true
```

Install must show this in the consent dialog. No enforcement at runtime in v1 — informational only.

## `compliance`

Forward-compatible slot — v1 is informational. Runtime will gain enforcement of named compliance packs when that machinery lands. List the packs your template intends to satisfy so the marketplace can show badges.

```yaml
compliance:
  packs:
    - owasp-llm-top10
    - memory-hygiene
```

## `hooks`

```yaml
hooks:
  preInstall: ./hooks/pre.ts     # validate environment before any state change
  postInstall: ./hooks/post.ts   # smoke-test, send welcome message, etc.
```

Hooks are arbitrary code — install must:
- run them in a sandboxed context (worker thread or subprocess),
- require operator consent if the template is unsigned,
- support rollback if `postInstall` fails (delete the agent, undo seed).

For v1, prefer templates without hooks. The `default` template has none.

## Edge cases that the install layer must handle

1. **Skill version conflicts across agents.** Skills are scoped per agent — no global skill table mutation.
2. **MCP instance conflicts.** Each MCP attachment gets a unique instance id; templates do not assume singleton.
3. **Runtime version mismatch.** Warn, do not fail (operators know better than the manifest sometimes).
4. **Re-install on top of existing agent.** Treat as an upgrade flow — never silently overwrite user-edited `.agent/*.md`. Use 3-way merge or fork model; this spec does not pick one.
5. **Atomic install.** Stage in temp, atomic move, rollback on failure. Partial state is forbidden.
6. **Paddock already seeded.** Skip — do not re-seed or merge.
7. **Uninstall.** Remove agent files and DB rows; preserve memory/state unless operator explicitly purges.
8. **Unsigned templates.** Hooks may execute arbitrary code — require operator consent banner before install.

## What this spec deliberately does **not** cover

- Payments, licensing enforcement, signing keys — out of scope for v1.
- Distribution mechanism (git URL vs central registry vs OCI) — orthogonal; install layer decides.
- Hot-reload / live updates of running agents — install is offline + restart only.

## Future v2 directions (deferred)

These changes were considered and intentionally left out of v1 because they are breaking and not yet justified by current scale.

| Idea | Cost | Trigger to revisit |
|---|---|---|
| Nest non-identity fields under `spec:` (AgentSpec convention) | breaks every existing parser/manifest | when we have a second consumer of the manifest beyond Ranch's installer |
| Replace hand-rolled `params[]` with JSON Schema (`params.schema`) | new dep (ajv), parser rewrite | when a template ships >5 params with dependent fields, or when the install wizard wants to auto-generate forms |
| `$file:./path` inlining | new resolver, size cap policy | when bundled prompts get large enough to deserve cross-file references |
