# php-package-toolkit

The toolchain behind the [public `rasuvaeff/*` PHP packages](https://packagist.org/packages/rasuvaeff/)
maintained by one person in a single workspace: the templates every package is
cut from, the batch tooling that operates on all of them at once, the machine
audit that keeps them uniform, and the written rulebook — including a catalogue
of every gotcha that cost real time.

## Read this first

This is a **showcase, not a product.**

- There is no installer and no configuration layer. `bin/dev` and friends assume
  a specific layout: a workspace root whose direct children are package
  directories, each its own git repository with a `composer.json` and a
  `Makefile`.
- Nothing here is on Packagist. There is no versioning, no backwards-compatibility
  promise, and no support commitment.
- It is published because the interesting part is not the code — it is the
  answer to "how does one person keep 112 packages consistent, statically clean,
  mutation-tested and release-safe?" That answer is a process, and this is the
  process, verbatim.
- **It is a snapshot, last refreshed 2026-12-26, not a mirror.** The working copy lives in
  a private monorepo and keeps moving; this repository is not expected to track
  it. Read it as a record of how the packages were built, not as the current
  state of anyone's build system. The packages themselves are the living
  artefacts.

Copy anything you find useful. Expect to adapt it.

## What's inside

| Path | What it is |
|---|---|
| [`AGENTS.md`](AGENTS.md) | The rulebook. File set, code style, test conventions, CI requirements, security rules, naming, and the four end-to-end processes (create / build / review / publish a package) |
| [`docs/evolved-rules.md`](docs/evolved-rules.md) | `ER-001` … `ER-051` — a numbered catalogue of concrete engineering gotchas found in production work: CI traps, static-analysis conflicts, mutation-testing quirks, DI wiring pitfalls, release-process incidents. Each entry records what broke, why, and the rule that came out of it |
| [`DEV-TOOL.md`](DEV-TOOL.md) | How to drive `bin/dev` |
| [`templates/`](templates/) | The skeleton a new package is cut from: `composer.json`, psalm/rector/infection/php-cs-fixer configs, `Makefile`, hardened GitHub Actions workflows, branch-protection payload, doc stubs |
| [`templates/optional/`](templates/optional/) | What a package takes only when it needs it: the shipped agent-skill stub, a property-test generator provider, the `*-db` cross-database migration test and its ungated `database-integration` job, and the documentation-site CI (Pages build, external-link checker, Vale config) |
| [`docs/mutation-blind-spots.md`](docs/mutation-blind-spots.md) | The report behind `ER-003`, regenerated from the live workspace: every `src/` type named in no `#[Covers]`, and therefore carrying zero mutants, split into "real logic" and "nothing to mutate anyway" |
| [`docs/mutation-honest-msi.md`](docs/mutation-honest-msi.md) | The audit that changed the mutation gate: `infection --with-uncovered` across every package showed 19% of all mutants had never existed, and only 4 of 75 packages met their own `minMsi` once they did |
| [`docs/package-families.md`](docs/package-families.md) | The map: which packages are cores, which are backends, which primitives everything else depends on, and the `bin/dev` selector for each family |
| [`bin/dev`](bin/dev) + [`bin/dev-lib/`](bin/dev-lib/) | Batch operations across packages — parallel `exec`/`build`/`test`/`psalm`, batch git with `--dry-run`, batch CHANGELOG entries, template replication |
| [`bin/package-audit`](bin/package-audit) | Deterministic per-package audit: required files, `@api`/`@internal` on every type, `#[Covers]` on every test class, no psalm suppressions, docs mention every public type, the English and Russian READMEs have the same structure, lower dependency bounds are free of known advisories, examples actually run |
| [`bin/readme_sync_check.py`](bin/readme_sync_check.py) + [`bin/docs_review.py`](bin/docs_review.py) | Two levels of keeping a bilingual README honest: a structural check that fails the audit, and `bin/dev docs-review`, which lays out suspicious section pairs in full for a reviewer |
| [`bin/floor_audit.php`](bin/floor_audit.php) | Checks the lowest version each `require` constraint allows against security advisories. Composer refuses to install a vulnerable version, so no CI job ever tests that minimum |
| [`bin/build-digest`](bin/build-digest) | Runs a composer script in Docker and prints one `PASS`/`FAIL` line instead of several hundred — the difference between a usable and an unusable agent session |
| [`bin/config-merge-harness`](bin/config-merge-harness) | Merges a family of `config-plugin` packages the way a real Yii3 application does, and fails on a `yiisoft/config` duplicate key — the cross-package error no package-level test can see |
| [`bin/verify-clean-clone`](bin/verify-clean-clone) | Clones a published package into a temp dir and builds it there, so "works on my machine" is never the claim |
| [`bin/dist-smoke`](bin/dist-smoke) | Installs a package the way a consumer does — from `git archive HEAD`, through a path repository onto the extraction — and checks that the archive holds no dev directory or tooling config and that its public types load. The one tree no other gate reads (`ER-050`) |
| [`bin/covers_audit.py`](bin/covers_audit.py) + [`bin/covers_report.py`](bin/covers_report.py) | Finds the `src/` types that no `#[Covers]` names, which is the set Infection generates no mutants for, and triages them into real logic and trivia |
| [`bin/hooks-self-test`](bin/hooks-self-test) | Feeds synthetic `PreToolUse` payloads to the hooks in `.claude/hooks/` — green before any change to them |
| [`bin/backfill-releases`](bin/backfill-releases) | Creates a GitHub Release for every tag predating `release.yml`, idempotently and without ever touching an existing one |
| [`bin/dev-self-test`](bin/dev-self-test) | A self-test suite for the batch tooling itself, run against a fixture workspace in `/tmp` |
| [`.claude/`](.claude/) | The agent layer: six skills (create / build / review / publish / raise mutation score / contribute upstream), a package-builder subagent, and two `PreToolUse` hooks — a bash-command guard and a pre-commit audit |
| [`replicate/manifest.bash`](replicate/manifest.bash) | The short list of files that are meant to be byte-identical across packages. It is short on purpose — most template files diverge deliberately |

## The gates a package has to pass

`make build` is one command and it is the gate. It fails on any of:

| Check | Tool | Setting |
|---|---|---|
| Manifest validity | `composer validate` + `ergebnis/composer-normalize` | strict |
| Undeclared dependencies | `maglnet/composer-require-checker` | any import not in `composer.json` fails |
| Code style | `friendsofphp/php-cs-fixer` | dry-run, diff on failure |
| Static analysis | `vimeo/psalm` | **`errorLevel="1"`**, no baseline, `@psalm-suppress` banned outright |
| Tests | [`testo/testo`](https://php-testo.github.io) | every public class needs a test class carrying `#[Covers]` |

Outside the build gate, because they need a coverage driver or a previous tag:

| Check | Tool | Setting |
|---|---|---|
| Mutation testing | `infection/infection` via `testo/bridge-infection` | run with `--with-uncovered`, so code outside every `#[Covers]` still gets mutants; `minMsi` starts at 85, is raised as a package matures, and is lowered only by the owner as a recorded last resort, never below 85 |
| Backwards compatibility | `roave/backward-compatibility-check` | required status check; a release declaring an intentional compatibility boundary (a major, or a minor while below 1.0) in the CHANGELOG is the only one that may carry breaks |
| Automated refactoring | `rector/rector` | dry run in CI (`static-analysis.yml`) and in `release-check` — it used to run nowhere but a human's terminal, and was red under green builds for five releases of one family |

CI is hardened rather than convenient: every `uses:` is pinned to a 40-character
commit SHA with a `# vN` trailing comment, workflows declare
`permissions: { contents: read }`, every checkout sets `persist-credentials: false`,
and `zizmor --persona=auditor` must report no `unpinned-uses`,
`excessive-permissions` or `artipacked` findings. Updates come through
Dependabot, which bumps SHA pins in place.

Published packages run with protected `master`: pull request required, status
checks required, no direct pushes. The exact payload is
[`templates/branch-protection.json`](templates/branch-protection.json).

A tag is not trusted either. Before publishing a GitHub Release,
`templates/.github/workflows/release.yml` checks that the tagged commit is an
ancestor of `master` and that its `PHP *` matrix check-runs concluded
`success`, waiting up to 15 minutes for a build still in flight — a pending
check-run is not a verdict. Packagist publishes off the tag itself, so this
cannot unpublish anything; what it enforces is the one invariant the release
process rests on, that a tag sits on a merged commit whose CI passed.

## How it is actually used

```bash
# what will a selector touch, before touching it
bin/dev list @outbox

# green build across a whole package family, in parallel
bin/dev build @outbox

# one package, hundreds of lines of output reduced to one
bin/build-digest outbox build

# conventions check that does not need a human
bin/package-audit outbox

# what a consumer actually downloads
bin/dist-smoke outbox

# which types the mutation gate says nothing about
bin/covers_audit.py build/covers-audit.json
bin/covers_report.py build/covers-audit.json docs/mutation-blind-spots.md

# coordinated change across a family
bin/dev git:checkout -b feat/thing @outbox
bin/dev changelog:add "Add thing." --type=added @outbox
bin/dev git:commit "Add thing" @outbox --dry-run
bin/dev git:push @outbox
```

The `Makefile` wraps every command in the `composer:2` Docker image, so no host
PHP or Composer installation is required.

Releases are deliberately **not** batched. Tagging is a single-package,
single-shot step, because Packagist blocks re-tagged versions permanently; the
full sequence, and the reasoning, are in `AGENTS.md`.

## Why `docs/evolved-rules.md` is the interesting file

The rulebook says what to do. The evolved rules say what happened when it went
wrong. A sample of what is in there:

- A `$` anchor in a validation whitelist matches before a trailing newline, so
  `"…\n"` passes a regex meant to reject it (`ER-001`).
- `#[Covers]`-driven mutant mapping means a test that exercises another class's
  code kills none of its mutants — the coverage number lies in a specific,
  predictable way (`ER-003`).
- `[BC] SKIPPED` from the backwards-compatibility checker means the symbol was
  never actually compared — and it fails in both directions: sometimes it passes
  silently while checking nothing (`ER-016`), and on an enum-case or `new`
  expression used as the default of a promoted readonly property it is counted
  as a breaking change, turning a required status check permanently red for
  every future pull request (`ER-046`).
- `yiisoft/db-migration` matches PSR-4 namespaces by string prefix, lands in the
  wrong package, and returns "0 migrations" without an error (`ER-044`).
- A literal `DEFAULT` on a `TEXT` column makes `migrate:up` create no table at
  all on MySQL — while SQLite, the only driver in `require-dev`, accepts the
  same DDL and keeps CI green (`ER-049`).
- No gate reads the tree a consumer downloads: `composer build`, psalm, testo,
  infection and the audit all read the working tree, and a forgotten
  `export-ignore` line is visible only from the archive (`ER-050`).
- A dev tool can become uninstallable on one PHP version overnight, when an
  advisory covers every version of an abandoned dependency and no patch will ever
  come (`ER-051`).
- A fatal inside a test dies with a soundless `exit 255` — the runner's output
  buffer swallows the error, and "the runner cannot do X" is the wrong
  conclusion to write into the commit message (`ER-047`).

Every entry carries its source and a status, and superseded entries stay in the
file rather than being deleted.

## License

BSD-3-Clause. See [LICENSE.md](LICENSE.md).
