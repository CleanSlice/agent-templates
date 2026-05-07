# Template Manifest Specification — v1

The manifest file (`template.yaml`) describes everything a Ranch agent template ships with. It lives at the root of every template folder and is the single source of truth for the marketplace UI and the install machinery.

## Top-level fields

```yaml
apiVersion: ranch/v1
kind: AgentTemplate

metadata: { ... }       # what the marketplace renders
requirements: { ... }   # platform compatibility
files: { ... }          # paths to .agent and .paddock relative to template.yaml
skills: [ ... ]         # skills the agent gets
mcp: [ ... ]            # MCP servers attached to the agent
params: [ ... ]         # values the operator fills in at install time (UI form)
secrets: [ ... ]        # secrets requested at install time (UI form, never written to files)
paddock: { ... }        # how the install treats .paddock contents
permissions: { ... }    # security surface declarations
hooks: { ... }          # optional install lifecycle scripts
```

## `metadata`

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string | yes | unique within the registry, becomes template id in DB if `template-` prefix is added by the install layer |
| `name` | string | yes | human-readable, shown in the card |
| `version` | semver | yes | matches the git tag of this template |
| `description` | string | yes | one-liner for the card |
| `author` | string | no | publisher |
| `homepage` | url | no | external link |
| `license` | spdx | no | e.g. `MIT`, `Apache-2.0`, `proprietary` |
| `tags` | string[] | no | for search and filtering |

## `requirements`

```yaml
requirements:
  ranchRuntime: ">=1.4.0 <2"   # range, not exact
  ranch: ">=2.0.0"
```

If the host's runtime/ranch version doesn't satisfy the range, install must refuse with a clear error. Do not auto-migrate.

## `files`

```yaml
files:
  agent: ./.agent              # copied verbatim into the agent's S3 prefix
  paddock: ./.paddock          # used as scenario source; see `paddock` section
```

Paths are relative to `template.yaml`.

## `skills`

```yaml
skills:
  - id: ranch/memory@^1.0.0       # reference to a skill in the global registry
  - id: custom/ticket-lookup
    source: ./skills/ticket-lookup  # bundled inside this template (escape hatch for private skills)
```

Default reference style: `<scope>/<name>@<semver-range>`. Bundled skills declare a relative `source` path; the install layer registers them under the agent's namespace.

For `default` template `skills: []` — operator picks skills via the UI after install.

## `mcp`

```yaml
mcp:
  - id: ranch                              # by id from MCP registry
    source: ranch://mcp/ranch@^1
    config:
      botName: "{{ params.botName }}"
  - id: zendesk
    source: https://github.com/x/zendesk-mcp@v0.4.1
    config:
      apiKey: "{{ secrets.ZENDESK_API_KEY }}"
```

Templating: `{{ params.<name> }}` and `{{ secrets.<name> }}` are substituted at install time. Params land in files; secrets go into the agent's secret store and are referenced at runtime — never written to disk.

## `params`

User-facing inputs collected by the install wizard. Substituted into rendered `.agent` files (e.g. into `SOUL.md`, `agent.config.json`) and into MCP `config` blocks.

```yaml
params:
  - name: language
    type: enum
    values: [en, ru]
    default: en
    description: Default reply language
    required: true
  - name: botName
    type: string
    pattern: "^[A-Za-z][A-Za-z0-9_-]{1,30}$"
    required: true
```

Supported `type`: `string`, `number`, `boolean`, `enum`. Validation: `pattern` (regex, strings only), `required` (bool, default `true`).

## `secrets`

```yaml
secrets:
  - name: ZENDESK_API_KEY
    description: Zendesk API token
    pattern: "^zd_[A-Za-z0-9]{32}$"
    required: true
```

Stored in the agent's secret store. **Never written to template files.** Referenced via `{{ secrets.NAME }}` only inside `mcp[].config` and at runtime via `process.env.<NAME>`.

## `paddock`

```yaml
paddock:
  seedScenarios: true     # copy scenarios into DB at install
  runOnInstall: false     # run them as a smoke test before marking the agent ready
```

If `seedScenarios: true` and an existing agent already has scenarios in the DB, install must skip seeding (do not auto-merge) per the platform's strict-ensure rule.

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
3. **Runtime version mismatch.** Refuse install with an explicit message; never coerce.
4. **Re-install on top of existing agent.** Treat as an upgrade flow — never silently overwrite user-edited `.agent/*.md`. Use 3-way merge or fork model; this spec does not pick one.
5. **Atomic install.** Stage in temp, atomic move, rollback on failure. Partial state is forbidden.
6. **Paddock already seeded.** Skip — do not re-seed or merge.
7. **Uninstall.** Remove agent files and DB rows; preserve memory/state unless operator explicitly purges.
8. **Unsigned templates.** Hooks may execute arbitrary code — require operator consent banner before install.

## What this spec deliberately does **not** cover

- Payments, licensing enforcement, signing keys — out of scope for v1.
- Distribution mechanism (git URL vs central registry vs OCI) — orthogonal; install layer decides.
- Hot-reload / live updates of running agents — install is offline + restart only.
