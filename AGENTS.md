# AGENTS.md — package authoring rules

Instructions for AI agents creating new Composer packages in this monorepo.
File templates live in `templates/`, next to this document.

## Context

Every package is a PHP 8.3+ library published as `rasuvaeff/<name>` on Packagist.
Namespace: `Rasuvaeff\<PascalCaseName>`.
There is no PHP/Composer on the host — everything runs through Docker
(`composer:2` image).

## Required file set

| File | Source | Note |
|---|---|---|
| `composer.json` | `templates/composer.json` | Replace the placeholders |
| `.php-cs-fixer.php` | `templates/.php-cs-fixer.php` | Verbatim |
| `psalm.xml` | `templates/psalm.xml` | Add issueHandlers if needed |
| `infection.json5` | `templates/infection.json5` | Start at `minMsi` = 85, raise it as the package matures |
| `rector.php` | `templates/rector.php` | Verbatim |
| `.editorconfig` | `templates/.editorconfig` | Verbatim |
| `.gitignore` | `templates/.gitignore` | Verbatim |
| `.gitattributes` | `templates/.gitattributes` | Verbatim |
| `LICENSE.md` | `templates/LICENSE.md` | Verbatim |
| `CHANGELOG.md` | `templates/CHANGELOG.md` | Add `## 1.0.0 — YYYY-MM-DD` on release |
| `README.md` | Write from scratch | See "README.md structure" |
| `README.ru.md` | Write from scratch | Russian mirror of `README.md`. **Every edit to README.md must be mirrored here in the same commit** |
| `llms.txt` | Write from scratch | Compact API reference for LLMs |
| `AGENTS.md` | Write from scratch | See "Package AGENTS.md structure" |
| `CLAUDE.md` | Contents: `@AGENTS.md` | A single line |
| `testo.php` | `templates/testo.php` | Verbatim — Unit + Benchmarks suites, `src` for coverage |
| `.github/workflows/build.yml` | `templates/.github/workflows/build.yml` | Replace `{{PHP_EXTENSIONS}}` |
| `.github/workflows/static-analysis.yml` | `templates/.github/workflows/static-analysis.yml` | Replace `{{PHP_EXTENSIONS}}` |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | `templates/.github/ISSUE_TEMPLATE/bug_report.yml` | Unchanged |
| `.github/ISSUE_TEMPLATE/feature_request.yml` | `templates/.github/ISSUE_TEMPLATE/feature_request.yml` | Unchanged |
| `.github/ISSUE_TEMPLATE/config.yml` | `templates/.github/ISSUE_TEMPLATE/config.yml` | Unchanged — no placeholders (Discussions is disabled on every repository) |
| `.github/CODEOWNERS` | `templates/.github/CODEOWNERS` | Verbatim — `* @rasuvaeff` |
| `.github/dependabot.yml` | `templates/.github/dependabot.yml` | Verbatim. The rollout is lazy: a published package without the file gets it in its next PR, whatever that PR is about (owner's decision 2026-11-28; 21 of 99 repositories had it) |
| `src/` | Create | One class = one file |
| `tests/` | Create | `<ClassName>Test.php` for every class |
| `tests/Integration/` | Create | If tests against external services are needed |
| `benchmarks/` | Create | `<ClassName>Bench.php` — one class with `#[Bench]` per CPU-bound operation. **It must reach git**: `testo.php` declares a `Benchmarks` suite, git does not store an empty directory, and the first CI run then fails in every job with `File or directory not found: …/benchmarks`. No CPU-bound operation — commit `benchmarks/.gitkeep` |
| `examples/` | Create | `README.md` plus example scripts |
| `build/` | `.gitkeep` | For coverage reports |
| `src/Migration/` | `*-db` only | `yiisoft/db-migration` migrations live under the package namespace, not in `migrations/`. See "Packages with migrations" |
| `UPGRADE.md` | Majors with manual steps | What the user must do by hand (SQL, config replacement) before upgrading |
| `resources/skills/rasuvaeff-<kebab>/SKILL.md` | `templates/optional/SKILL.md` | The agent skill the package ships to its consumers, wired through `extra.skills.source`. See "extra: the shipped agent skill" |
| `tests/Integration/CrossDatabaseMigrationTest.php` | `templates/optional/tests/Integration/` (`*-db` only) | Applies the real migration to live MySQL/PostgreSQL. See "Packages with migrations" |

## CODEOWNERS: a lazy rollout

The next PR into an existing `rasuvaeff/*` repository, whatever its subject,
also adds `.github/CODEOWNERS` from `templates/.github/CODEOWNERS`. New
repositories get the file at once. There is no separate mass wave.

If the repository already has a CODEOWNERS (in `.github/`, the root or `docs/`),
keep its owners and its specific rules: add `* @rasuvaeff` as the general rule at
the top, and only when no such rule exists. More specific rules must come after
it — GitHub applies the last match.

The file names the owner of every file and triggers automatic review requests.
Requiring the owner's approval is a separate branch-protection setting; this task
touches CODEOWNERS only and leaves branch protection alone.

## Template placeholders

| Placeholder | Description | Example |
|---|---|---|
| `{{PACKAGE_KEBAB}}` | Composer package name | `clickhouse-toolkit` |
| `{{PACKAGE_PASCAL}}` | Namespace segment | `ClickHouseToolkit` |
| `{{DESCRIPTION}}` | Package description | `"ClickHouse toolkit for PHP"` |
| `{{PHP_EXTENSIONS}}` | PHP extensions for CI | `json` or `mbstring, pdo_sqlite` |

## composer.json: conventions

### Required fields

```json
{
    "name": "rasuvaeff/<kebab-case>",
    "type": "library",
    "license": "BSD-3-Clause",
    "php": "8.3 - 8.6",
    "authors": [{"name": "Victor Razuvaev", "email": "rasuvaeff@gmail.com"}],
    "homepage": "https://github.com/rasuvaeff/<kebab-case>",
    "support": {
        "issues": "https://github.com/rasuvaeff/<kebab-case>/issues",
        "source": "https://github.com/rasuvaeff/<kebab-case>"
    }
}
```

### autoload

```json
{
    "autoload": {"psr-4": {"Rasuvaeff\\<Pascal>\\": "src/"}},
    "autoload-dev": {"psr-4": {"Rasuvaeff\\<Pascal>\\Tests\\": "tests/"}}
}
```

### config

```json
{
    "config": {
        "allow-plugins": {
            "ergebnis/composer-normalize": true,
            "infection/extension-installer": true
        },
        "sort-packages": true
    }
}
```

### extra: the shipped agent skill

```json
{
    "extra": {
        "skills": {
            "source": "resources/skills"
        }
    }
}
```

A package ships one skill of its own, at
`resources/skills/rasuvaeff-<kebab>/SKILL.md`, and `extra.skills.source` is
where a consumer's tooling finds it. The file carries YAML front matter with
`name` (`rasuvaeff-<kebab>`) and a `description` that names the public types and
says when the skill applies, then the package's safety rules — the same content
an agent would otherwise have to infer from the README. `.gitattributes` must
NOT export-ignore `resources/`: the skill is part of what the consumer installs.

### Standard dev dependencies

```json
{
    "require-dev": {
        "ergebnis/composer-normalize": "^2.51",
        "friendsofphp/php-cs-fixer": "^3.95",
        "infection/infection": "^0.35",
        "maglnet/composer-require-checker": "^4.17",
        "rasuvaeff/rector-named-literals": "^1.0",
        "rector/rector": "^2.4",
        "roave/backward-compatibility-check": "^8.0",
        "testo/bridge-infection": "^0.1.6",
        "testo/testo": "^0.10.25",
        "vimeo/psalm": "^7.0"
    }
}
```

The `infection/infection` constraint is **one major, not a union**.
`composer build` does not run mutations, so the `Prefer lowest` job pins the
lower bound and never exercises it: `^0.33 || ^0.34 || ^0.35` promises to work
on versions no run ever checks. Published packages carry both forms (Dependabot
widens into a union, a manual PR replaces it) — converge them lazily, while
touching `composer.json` for another reason.

Add extra dev dependencies only when integration tests need them (for example
`yiisoft/db-sqlite` for SQLite tests, `guzzlehttp/guzzle` for HTTP).

If the package contains code with algebraic laws or invariants (see
"Property-based tests"), add `"rasuvaeff/property-testing-testo": "^1.0"` to
`require-dev` and `mbstring` to `extensions:` in every CI job. Install it with
`-W` (`composer require --dev "rasuvaeff/property-testing-testo:^1.0" -W`) — see
the dev-dependency row in "Property-based tests": without `-W` composer cannot
resolve the `testo/testo` bump the adapter pulls in.

### Scripts (identical set)

```
bench       — testo --suite=Benchmarks -vv (benchmarks from benchmarks/)
build       — the full gate: validate → normalize → require-checker → cs → psalm → test
bc-check    — roave-backward-compatibility-check
cs          — php-cs-fixer --dry-run --diff
cs:fix      — php-cs-fixer --diff
mutation    — infection --threads=max --with-uncovered (testFramework: testo, needs the pcov/xdebug extension)
psalm       — psalm --no-cache
rector      — rector process --dry-run
rector:fix  — rector process
release-check — build → rector → bc-check
require-checker — composer-require-checker
test        — testo --suite=Unit
test:coverage — testo --suite=Unit --coverage --coverage-clover=build/coverage.xml
test:coverage:ci — testo --suite=Unit --coverage-clover=build/coverage.xml
```

### Mutation testing: `--with-uncovered` is mandatory

Without the flag Infection creates no mutants for code outside a test's `#[Covers]`: Testo
leaves such code uncovered in the report, and Infection mutates only covered code by default.
The result is `Not Covered: 0` and 97% while more than half of the mutants do not exist
(`json-ld`, 2026-11-01: 1169 mutants without the flag, 2726 with it, 1557 of them
`Not Covered`, total MSI 41%). See `docs/mutation-blind-spots.md`, `docs/mutation-honest-msi.md`,
ER-003.

- New package: `"mutation": "infection --threads=max --with-uncovered"` from
  `templates/composer.json`; `minMsi` is measured against the **total** MSI.
- **Lazy rollout.** Published packages keep the old command until a PR touches their `src/`,
  `tests/` or the mutation gate. Touched it — add the flag and bring the total MSI up to the
  **package's existing `minMsi`** without lowering it: the gap is closed with `#[Covers]` on tests
  that already execute the code, and with new tests. Lowering `minMsi` to the honest number is
  forbidden, except as a last resort on the owner's explicit decision (2026-11-03): after every
  lever is exhausted, never below 85, to a stable value with a ~1.5 pp margin over the worst run,
  with the reason recorded in `infection.json5` and in the status file; the agent never lowers the
  threshold itself.
- `templates/infection.json5` ignores mutants on parameter defaults in signatures through
  `mutators.global-ignoreSourceCodeByRegex` (pattern without `^` and `$`: Infection wraps it in
  `^-\s*REGEX$` itself). Verified on `bulkhead` (6), `circuit-breaker` (13), `json-ld` (19): only
  lines like `private int $x = 100,` are removed; Escaped and Timed Out do not change. This takes
  out of the denominator what cannot be killed and raises MSI by 1–2 pp without new tests: a PR
  states MSI before and after the ignore separately and does not hide the `Ignored` count. Every few
  releases drop the rule for one run and check whether these mutants have become coverable (for
  example after a driver change).
- The `mutation` script in `templates/composer.json` starts with
  `Composer\Config::disableProcessTimeout`: Composer's script timeout is 300 seconds, and a full
  run with the flag on a large package (`json-ld`, 2652 mutants) takes longer.
- `templates/infection.json5` disables the `PublicVisibility` and `ProtectedVisibility` mutators:
  with the flag, their mutants on a parameterless method's signature line are always
  `Not Covered` (there is no executable opcode there) and no `#[Covers]` kills them. Pilot on
  `pinned-http-client` (2026-11-01): 4 of 4 such mutants, 0 killed; total MSI from 93% to 95%,
  `composer mutation` passes twice in a row; for `ProtectedVisibility` (`understudy-phpunit`) —
  4 of 4 `Not Covered`. Defaults in a constructor signature (`Increment/DecrementInteger`) are not
  cured by this.
- `templates/infection.json5` sets `"testFrameworkOptions": "--suite=Unit"`: every package has a
  `Benchmarks` suite (`testo.php`), and Infection's initial run would execute it otherwise; a
  benchmark is timing-sensitive, turns red under load and aborts the whole mutation run (`result`,
  2026-11-03). Verified on `duration` and `retry`: mutant count and MSI are identical with and
  without the option. Already-migrated packages get it lazily when `infection.json5` is touched.
  Testo packages only: a PHPUnit package (`property-testing-phpunit`) keeps `testFramework:
  phpunit`, and this option does not carry over.
- **A local mutation run must match CI.** CI runs with `zend.assertions` off, so `\assert()` in
  `src/` is not compiled and its mutants are `Not Covered` there, while a local image executes and
  kills them: `yii3-feature-flags-ui` gave 95% locally and 93% in CI. Before `infection` in the
  container run `echo 'zend.assertions=-1' > /usr/local/etc/php/conf.d/zz-ci.ini`, and measure the
  margin over `minMsi` on such a run (at least about 1.5 pp). PHP 8.5 locally versus 8.4 in CI made
  no difference to mutation results.
- The picture across all packages comes from a local `--with-uncovered` run (see ER-003), not CI.

`composer.lock` is gitignored (this is a library).

## Config plugin: DI and params (for core + backend pairs)

Rules for packages split into a core and pluggable backends
(`yii3-feature-flags` + `-db`/`-redis`, `yii3-settings` + `-db`). Breaking them
produces a `yiisoft/config` runtime error:
`Duplicate key "<FQCN>" while building "<group>"`.

| Rule | Details |
|---|---|
| The core does NOT bind the pluggable interface | The core binds only the facade (`FeatureFlags`, `Settings`). The interface (`FlagProvider`, `SettingsProvider`) is bound by exactly ONE source: a backend or the application (config-only) |
| One key, one vendor | `yiisoft/config` forbids two vendor packages from defining the same key in the same group (`di`/`params`). This is by design |
| The facade is built from an injection | `Settings`/`FeatureFlags` in the core receive the provider through DI (`static fn (SettingsProvider $p) => ...`) instead of constructing it internally |
| The backend binds its own interface | `-db` binds `FlagProvider`/`SettingsProvider` (plus `WritableSettingsProvider`); it does NOT bind the facade |
| config-only lives in the application | Without a backend the application binds `Interface => Config*Provider` itself in `config/common/di/*.php`. Document this in the core's README |
| App-side escape hatch (if needed) | `config-plugin-options.vendor-override-layer` is read ONLY from the root package; a vendor package cannot add itself there |

The model is the one `yiisoft/cache` uses: the core does not bind the pluggable
`Psr\SimpleCache\CacheInterface`, the backend does. Install the core plus exactly
one backend and it works with no application config. Install two backends at once
and you get a deliberate error (pick one).

Verifying the merge without publishing a new major: `bin/config-merge-harness`:

```bash
bin/config-merge-harness @filestorage --with=yiisoft/cache:^3.2 --with=yiisoft/db-sqlite:^2.0 --with=yiisoft/di:^1.4
bin/config-merge-harness yii3-settings,yii3-settings-db
```

It builds a throwaway application requiring the given packages through path
repositories, lets the config plugin write a real merge plan, and merges the
`params`, `di`, `di-console` groups with the same modifiers `yiisoft/yii-runner`
uses (`RecursiveMerge::groups('params')`). `--with` adds what a real
application supplies itself (a `psr/simple-cache-implementation`
implementation, a `yiisoft/db-implementation` driver); `--keep` leaves
`.config-merge-harness/` behind for inspection.

`config/di.php` and `config/params.php` are covered by neither cs (Finder =
src/tests/examples), nor psalm (src-only), nor testo — `composer build` does
not validate edits to them. Check them with `php -l` + a package-level
`ConfigWiringTest` + this harness: no package-level test can see its
siblings, and "two vendor packages on one key" is precisely an
in-between-packages error.

**The rule for every package with `config-plugin`:**

| When | What to do |
|---|---|
| New package | A `ConfigWiringTest` (its own container) **plus** a `bin/config-merge-harness` run before the first release — right away, not "later" |
| Editing `config/` in a published package | Run the harness in the same PR |
| A family (core + backends) | Run it over the whole family, not one package: the "two vendor packages on one key" error only exists between them |
| A README documents overriding a **foreign** DI key | A test that loads the `config/di.php` of both packages and executes the recipe end to end |

A package-level `ConfigWiringTest` checks that *its own* `di.php` assembles
in a container; it fundamentally cannot see siblings. The last table row is
a separate error class the harness does not catch either: it merges the
vendor layer, while a README recipe lives in the application layer.
`yii3-filestorage-db` documented enabling deduplication through
`StorageInterface::class => fn (DeduplicatingStorageFactory $f) => …`, and
the factory requested `StorageInterface` to get the plain facade — i.e.
itself. Every container answered `CircularReferenceException`, while both
the harness and both `ConfigWiringTest`s were green: each loaded exactly one
`di.php`. Caught by external review (CodeRabbit), 2026-08-08. The harness is
the only place checking what the whole "one key — one vendor" discipline
exists for.

An empty contribution into a foreign top-level key
(`'yiisoft/yii-console' => ['commands' => []]` in a package without
commands) is not a harmless stub: it spends tolerance that exists only
thanks to the runner's recursive `params` merge. Do not declare a key the
package does not fill.

## Packages with migrations (`*-db`)

The full rule table (namespace placement, typed table-name VO, single source of
the name, and so on) plus the pitfalls that come with moving migrations live in
`docs/evolved-rules.md`, ER-027, ER-028, ER-029.

✅ **Registering migrations via `setSourceNamespaces()` works again** — with
`yiisoft/db-migration` `^2.1` (2.1.0 carries our PR #350). Before 2.1.0 it
silently found nothing in all nine `*-db` packages: the PSR-4 map match by
string prefix landed in the core package, and `migrate:up` returned 0 without
creating any tables. Require `^2.1` in `require` and document the recipe
**only** where a test executes it: unit tests build migrations through
`Injector::make()` and never touch that path at all. The reference
implementation — `yii3-filestorage-db/tests/Integration/SqliteIntegrationTest.php`.
Incident details — `docs/evolved-rules.md` ER-044.

⛔ **No literal `DEFAULT` on a `TEXT`/`BLOB`/`JSON` column.** MySQL and MariaDB
reject it with error 1101, and `migrate:up` returns having created no table at
all — on SQLite (the only driver in `require-dev`) and on PostgreSQL the same
DDL passes, so CI is green. Declare a column the package itself writes as
`text NOT NULL`; a column only the consumer writes as `text NULL`. A package
with a migration must carry a `CrossDatabaseMigrationTest` and an ungated
matrix `database-integration` job (MySQL + PostgreSQL service containers). The
details, the shape of the fix (edit the migration in place — the migration
history stores only the name, so an installation that already applied the file
never reads its body again) and the local recipe —
`docs/evolved-rules.md` ER-049.

## Code style

### Mandatory rules

1. `declare(strict_types=1);` in every file, right after `<?php`, then a blank line.
2. `final readonly class` by default. `final class` only when `with*` methods need `clone`.
3. `@api` on every public class/interface. `@internal` on internal utility classes.
4. `#[\Override]` on every implementation of an interface/parent method.
5. Named arguments at call sites: `column: 'age', value: 25, operator: '>'`.
6. Explicit return/param types everywhere.
7. Trailing comma in multiline arrays, arguments, parameters.
8. A blank line before `return`, `throw`, `try`.
9. One class = one file. File name = class name + `.php`.
10. Typed constants: `private const array VALID_OPERATORS = [...]`.
11. Psalm annotations are written up front, not after the first psalm error:
    `non-empty-string`, `int<0, max>`/`positive-int`, `list<T>` (not
    `array<int, T>`), `array{…}` shapes on `toArray()`, `@psalm-type` plus
    `@psalm-import-type` for a recurring shape (a DB row, a JSON payload),
    `@implements IteratorAggregate<int, T>`. Untrusted input is accepted as
    `array<string, mixed>` and narrowed inside. `@psalm-suppress` and baselines
    are forbidden. `@psalm-immutable` is optional and only for leaf VOs with no
    service dependencies; when `@psalm-pure` cascades through third-party code,
    drop the annotation instead of silencing it.

### Class template

```php
<?php

declare(strict_types=1);

namespace Rasuvaeff\PackageName;

use SomeDependency;

/**
 * @api
 */
final readonly class ClassName
{
    public function __construct(
        private string $field,
    ) {}
}
```

### Immutability

| Situation | Approach |
|---|---|
| Fully immutable | `final readonly class` |
| Needs `with*` methods via clone | `final class` + private properties + `clone` in `with*` |
| Builder with a terminal `build()` | `final class` with mutable internals, `private` constructor + `static create()` |

### Validation

- Validate in the constructor (operator whitelist, identifier format, range checks).
- `InvalidArgumentException` with a message that has no trailing period: `'Invalid operator "foo"'`.

## Tests

The framework is [Testo](https://php-testo.github.io) (`testo/testo`). Bench is
built in (`#[Bench]`); infection plugs in through `testo/bridge-infection`.

### Test class structure

```php
<?php

declare(strict_types=1);

namespace Rasuvaeff\PackageName\Tests;

use Rasuvaeff\PackageName\ClassUnderTest;
use Testo\Assert;
use Testo\Codecov\Covers;
use Testo\Data\DataProvider;
use Testo\Lifecycle\BeforeTest;
use Testo\Test;

#[Test]
#[Covers(ClassUnderTest::class)]
final class ClassUnderTestTest
{
    private ClassUnderTest $fixture;

    #[BeforeTest]
    public function setUp(): void
    {
        $this->fixture = ...;
    }

    public function scenarioDescription(): void
    {
        Assert::same($actual, $expected);
    }

    #[DataProvider('methodProvider')]
    public function scenarioWithProvider(mixed $arg1, mixed $arg2): void
    {
        Assert::same($actual, $expected);
    }

    public static function methodProvider(): iterable
    {
        yield 'case name' => [arg1, arg2];
    }
}
```

### Test rules

| Rule | Details |
|---|---|
| `#[Test]` | On the class — every public `void`/`never` method becomes a test |
| `#[Covers(Class::class)]` | On every test class (`Testo\Codecov\Covers`) |
| `#[DataProvider('method')]` | Parameterized tests (`Testo\Data\DataProvider`) |
| `yield 'name' => [...]` | Named cases in data providers |
| `Assert::same($actual, $expected)` | Strict comparison; **the `(actual, expected)` order is the reverse of PHPUnit's** |
| `Assert::false` / `Assert::true` / `Assert::null` | Boolean/null checks |
| `Assert::instanceOf($obj, Class::class)` | Type check (order: `actual, expected`) |
| `Assert::string($s)->contains($n)` | String checks (chains) |
| `Assert::json($body)->isObject()->hasKeys(...)->assertPath('$.a.b', fn(...))` | JSON responses (webhook payloads, JSON-RPC, OTLP export, problem+json) instead of a manual `json_decode` + `Assert::same`; accepts a `string` — cast PSR-7 bodies with `(string) $response->getBody()`. The path is JSONPath-like and must carry the `$`/`.` root (`'a.b'` throws `unexpected character 'a' in path`); indices are `$.a[0].b`. Inside the callback compare via `Assert::same($json->decode(), ...)`: `matchesType()` knows no literal types and `array{...}` is not sealed (extra keys pass), so replacing an exact comparison with a chain is a weakening of the assertion, not a refactor |
| `#[ExpectNoAssertions]` | On tests of the "must not throw" kind (boot, migrations, initialization), so they do not fall into `Risky`. Method-level only (class-level is banned deliberately); do not combine with `Expect::exception()`/`#[ExpectException]` — the combination itself produces `Risky` |
| `#[BeforeTest]`/`#[AfterTest]` | setUp/tearDown through lifecycle hooks (`Testo\Lifecycle`); the method name is free |
| `#[CoversNothing]` | On integration tests |
| `<ClassName>Test` | File name = class name |

With `#[Test]` on the class, public methods returning `array`/`iterable`
(providers) do NOT become tests; neither do private helpers.

### Property-based tests

For code with algebraic laws and invariants, use
`rasuvaeff/property-testing-testo` (a Testo adapter over the framework-agnostic
`rasuvaeff/property-testing-core` — the split family was published 2026-08-09;
the frozen `rasuvaeff/property-testing` 2.x receives no new packages). A
property test generates random inputs, hunts for a counterexample and shrinks
it.

**When to use it** (wherever hand-written cases cannot cover the input space):

| Invariant kind | Examples |
|---|---|
| Algebra / laws | commutativity, associativity, De Morgan, double negation, monad (`map` identity/composition) |
| Round-trip | `decode(encode(x)) == x`, `toMicros` ↔ factory |
| Idempotence | `normalize(normalize(x)) == normalize(x)` |
| Monotonicity / bounds | backoff delay ∈ `[0, cap]` and never decreases; rollout is monotonic in percentage |
| Determinism | hash bucketing: the same subject always yields the same variant |
| Aggregation | worst-of status does not depend on order |
| Stateful / model-based | `Gen::commands()` + `StateMachine::check()` over **your own** code (a config→model factory, a marking store, an audit log) — not over the laws of a library under a wrapper (symfony/workflow and the like) |
| Regex accept/reject | For static format assertions (`assert()`/`assertType()`-style, not VOs): the generator builds both valid and invalid strings from the alphabet without `Assume`; the property — `accept ⇔ preg_match(the same regex, x)` |
| Serialization consistency | When a round-trip is impossible (no `fromArray`/`fromJson`): `json_decode(x->toJson(), true) ≡ x->toArray()`, determinism of two calls, mandatory fields present for any generated object |
| Adapter property | For a bridge between a foreign library and your own interface — not the library's laws, but "the adapter neither loses nor invents the result": `adapter->result(x) ⇔ library->result(x)` |

When the property's input is people (forms, profiles, authorization,
validators, reports), use `rasuvaeff/property-testing-names` (`require-dev`,
`^0.1`) instead of `Gen::string()`: `Names::first()`/`last()`/`middle()` give
the individual parts, `Names::full()`/`person()` — all parts consistent for a
single gender, locale `en`/`ru`, shrinking towards the dataset's shortest
record.

Glue, DI, adapters, UI and plain DB mappers are **not** property-test material
(except the "adapter property" above — that is about preserving the result at
the boundary, not about re-testing the library).

**How to write them** (NOT a separate file — methods go into the existing
`<Class>Test`, so `#[Covers]` is preserved):

```php
use Rasuvaeff\PropertyTesting\ArbitraryInterface;
use Rasuvaeff\PropertyTesting\Gen;
use Rasuvaeff\PropertyTesting\Property;

#[Property(runs: 300)]
public function delayStaysWithinCap(int $base, int $cap, int $attempt): void
{
    Assert::true((new ExponentialBackoff($base, 2.0, $cap))->delayMs($attempt) <= $cap);
}

/** @return array<string, ArbitraryInterface> */
public static function delayStaysWithinCapGenerators(): array
{
    return [
        'base' => Gen::intBetween(0, 10_000),
        'cap' => Gen::intBetween(0, 60_000),
        'attempt' => Gen::intBetween(1, 40),
    ];
}
```

| Rule | Details |
|---|---|
| `#[Property(runs: N)]` | The attribute from `Rasuvaeff\PropertyTesting\Property`; `runs` ≥ 1 (default 100) |
| Generators | A `public static function <testMethod>Generators(): array` returning `['arg' => Gen::...]` keyed by parameter name. **Strictly public static** (rector's `RemoveUnusedPrivateMethodRector` deletes private ones — they are only ever called through reflection; public is untouched by every rule, and it does not become a test because it does not return `void`). `public` without `static` only when the body needs `$this`. There is NO `#[Given]` attribute. Since `-testo` ≥0.5 `generators`/`examples` in `#[Property]` also accept a callable — `[Provider::class, 'method']`, `'Provider::method'`, an invokable object (`new Provider()`) — for sets reused across test classes; a string resolves first as a method of its own class (a local method wins over a same-named global function) |
| `Gen::*` | `int`, `intBetween`, `intPositive`, `float`, `floatBetween`, `bool`, `string`, `stringAscii`, `stringOf`, `stringFrom` (an alphabet without separators — for parser inputs), `bytes` (raw/HMAC), `naughtyString` (ready-made dangerous strings: `"a\n"`, `"\0"`, injections, invalid UTF-8; with `exhaustive: true` — each once), `mixed` (any PHP type, for testing how a `mixed` input is narrowed; inference from a `mixed` signature is still rejected), `arrayOf`, `nonEmptyArrayOf`, `uniqueArrayOf` (ids/keys), `dictOf` (header maps), `record` (typed VOs), `oneOf`, `elements`, `enum`, `frequency` (weighted choice), `nullable`, `map`, `flatMap`, `filter`, `tuple`, `recursive` (trees), `uuid`, `datetime`, `ipv4`, `email`, `url`, `json`, `jsonString`, `regex`/`stringMatching` (a PCRE subset), `commands` (for stateful) |
| `Gen::draw($arb)` | An in-body draw inside the property body for several dependent values (when a nested `flatMap` gets unwieldy). Only valid inside a property run (otherwise `RuntimeException`); it shows up in the counterexample as `draw#N` |
| `<method>Examples()` | A `public static function <testMethod>Examples(): iterable` returning named tuples of arguments, run **before** the random phase. Auto-discovered by name. Pins known edge cases found by mutations or audits — without them the regression holds on the random phase's dice alone |
| `Classify::cover($cond, $label, $minPercent)` | A coverage gate: when the share of runs meeting the condition is below the threshold — `CoverageFailed`, even if every run passed. Required when the property body branches and every branch must be reached (delivery status, error categories, retry outcomes). `Classify::when($cond, $label)` / `Classify::label($label)` merely tag the distribution, no gate |
| `#[Property(timeoutMs: N)]` | A wall-clock deadline for one run. Mandatory for regex/recursion tests — `DeadlineExceededException` catches catastrophic inputs before they hang CI. `budgetMs` is the budget of the whole random phase |
| Construct, do not filter | Build dependent values (`$max = $n + $slack`) instead of discarding them through `Assume::that(...)` — otherwise a third of the runs is thrown away |
| `Assume::that(bool)` | Only when construction is impossible (it warns above 90% discards) |
| Helper generator | **Move it into a provider class `tests/Support/<Name>Generators.php`** (public static methods) and wire it with the callable form `#[Property(generators: [HostGenerators::class, 'verdictFlag'])]`. A `private static function xGenerator(): ArbitraryInterface` inside the test class does not become a test (it returns neither `void` nor `never`), but it **turns rector red**: `LocallyCalledStaticMethodToNonStaticRector` rewrites such a helper into an instance method as soon as a `#[Property]` body calls it — and then the `public static` `<testMethod>Generators()` provider can no longer reach it. It does not surface on `composer build` (which never runs rector) but on `composer release-check` — that is, at release time. Do **not** add a `withSkip` for this rule: not one package in the workspace skips it. Reference — `yii3-webhooks/tests/Support/HostGenerators.php` (2026-08-22) |
| CI: `ext-mbstring` | property-testing requires `mbstring` (plus `random`, core). Add `mbstring` to `extensions:` in every job of `build.yml`/`static-analysis.yml`, otherwise a local `composer build` is green while CI is red |
| dev dependency | `"rasuvaeff/property-testing-testo": "^1.0"` in `require-dev`. `composer require --dev "rasuvaeff/property-testing-testo:^1.0" -W` — without `-W` composer fails with "Your requirements could not be resolved" when a lock file holds `testo/testo` below the version the adapter requires (`^0.10.39 \|\| ^1.0`); `-W` allows bumping `testo/testo` and its satellites by minors. Verified live on `duration`/`retry`/`yii3-ab-testing` 2026-08-09 — `composer build` green without a single PHP-code edit |

### Making the most of the property-testing API

A workspace audit (2026-08-10) showed half of property-testing's public API
unused by any package: `<method>Examples()`, `Gen::regex`/`stringMatching`,
`Gen::datetime`/`bytes`/`uniqueArrayOf`/`record`/`dictOf`, `Gen::commands` +
`StateMachine` (one package only), `Classify::when`/`label` (`cover` only),
`Assume::that`, `#[Property(timeoutMs:`/`budgetMs:`)]. Agents and people use
what they remember — the rest idles. This rule closes the gap.

**Trigger.** When adding a new property test or extending an existing one in
any package with `rasuvaeff/property-testing*` in `require-dev`, walk the
checklist below and apply every fitting feature. Not applying one is allowed
only when the feature is genuinely irrelevant (with a written comment in the
PR saying why).

**The modern forms are the default, not an option.** The family has moved on
while agents write the API they remember from two years ago: hand-rolled
`Gen::record()` boilerplate where `Gen::forClass()` is enough; a provider method
where the parameters are fully described by types and `#[Property(auto: true)]`
does it; a `private static` helper inside the test class where the set belongs in
a provider under `tests/Support/`. Before writing a provider method by hand, run
three questions: parameters expressible as types → `auto: true`; the argument is
a VO/config with a constructor → `Gen::forClass()`; the set is reused across test
classes or called from a property body → a provider class plus
`[Provider::class, 'method']`. A hand-written provider stays for what a type
cannot express — dependent pairs through `flatMap`, narrow float ranges, domain
alphabets.

**Application checklist**:

| Check | Apply when |
|---|---|
| `<method>Examples()` | The property has known edge cases — mutation proofs, manual bugs, boundary values. Each example = one deterministic assertion before the random phase |
| `Classify::cover()` | The property body branches (`if`/`match`/early return) and every branch must be reached. At least 5% each |
| `Classify::when()`/`label()` | The input distribution over categories is useful for debugging (even without a gate). Cheap, adds visibility |
| `#[Property(timeoutMs:`/`budgetMs:`)] | The body involves regex, recursion, network, infinite loops. Protection against catastrophic inputs |
| `Gen::regex`/`stringMatching` | A static format is under test (id, hostname, header pattern). Builds BOTH valid and invalid strings without `Assume` |
| `Gen::datetime` | Dates/times under test (cert expiry, timestamp, schedule) |
| `Gen::bytes` | HMAC, raw binary, hash under test |
| `Gen::uuid` | An event/resource with a UUID id under test |
| `Gen::uniqueArrayOf`/`record`/`dictOf` | Collections with unique keys, typed VOs, maps (headers) |
| `Gen::forClass()` | A property argument is a VO/config with a constructor: the generator is built from the signature (a psalm `@param` beats the native type — `int<0, 100>` yields a range, not the whole `int`), instead of hand-written `Gen::record()` boilerplate. A constructor rejecting a value throws by default; `skipInvalid: true` discards and redraws |
| `#[Property(auto: true)]` (`-phpunit`: the fluent `auto()`) | The property parameters are fully described by psalm `@param`/native types — no provider method is needed at all (generators are derived from the signature through `Gen::forParameters`). A provider under `auto` holds **partial overrides**: list only what a type cannot express (a float range, a dependent pair through `flatMap`), the rest is derived. A provider key that is not a parameter is an error. Strictly opt-in: a bare `int`/`float` yields the full native domain — annotate the narrow ones |
| `#[Property(edgeCases: EdgeCases::None)]` | The body discards boundary values (`0`, range ends) via `Assume` — the default edge-bias spends roughly one run in five on them and pays the discard budget |
| `Gen::commands` + `StateMachine::check()` | The SUT has a lifecycle: state machine, retry cycle, delivery pipeline. The 4-file pattern: Model + Command (implements `Rasuvaeff\PropertyTesting\StateMachine\Command`) + Harness + Test. Test **your own** code, not a foreign library under a wrapper |
| `Assume::that()` | Only when the input is sometimes invalid and cannot be constructed through `flatMap`/`draw` |

**Anti-pattern.** One `#[Property]` + `Gen::int()` + one `Assert::same`
covers a minimal share of the API. A property with an examples method, a
`Classify::cover` gate, several generator variants and the stateful pattern
(where appropriate) yields 3-5x more assertions for the same amount of code —
and regressions are caught deterministically, not "lucky with the random".

**Reference packages.** `yii3-webhooks/tests/WebhookDeliveryStatefulPropertyTest.php`
(StateMachine + Classify::cover/when + Examples), `specification/tests/Integration/CompositionLawsPropertyTest.php`
(Examples + operand catalog), `circuit-breaker/tests/InMemoryStorageTest.php`
(Classify::cover for half-open probe outcomes). Copy the pattern, do not
reinvent it.

### Integration tests

- They live in `tests/Integration/`; `testo.php` gains a `SuiteConfig` with
  `location: ['tests/Integration']`.
- Skip through env: check `getenv(...)` at the top of the test and `return` (or use an attribute).
- Setup is idempotent: `DROP TABLE IF EXISTS` at the start of `#[BeforeTest]`.
- Name: `<Tech>IntegrationTest` (for example `SqliteIntegrationTest`).
- Run: `vendor/bin/testo --suite=Integration`.

## CI/CD

### build.yml

- PHP matrix: `8.3`, `8.4`, `8.5`, `8.6`. `fail-fast: false`.
- Coverage job: PHP `8.4`, `pcov`, mutation testing.
- Prefer-lowest job: `composer update --prefer-lowest --prefer-stable`, then `composer build`.
- Backward compatibility job: `composer bc-check -- --from=<latest-tag>` when a tag exists.
  - **Latent risk:** the job only really runs once a previous tag exists.
    If `composer.json` carries no `bc-check`/`release-check` script and no
    `roave/backward-compatibility-check` dev dependency (plus the
    `ext-bcmath`/`ext-intl` platform pins), the initial release is green (no tag
    yet, so it skips) and the very next push to `master` fails with
    `Command "bc-check" is not defined`. Every package must carry the full set of
    scripts + roave + platform pins (see "composer.json: conventions").
  - **A major will not merge without this step.** `Backward compatibility` is a
    required status check with no `continue-on-error`, and roave exits with code 3
    on a deliberate major. The step in `templates/.github/workflows/build.yml`
    tolerates a non-zero report exactly when the topmost version heading in
    `CHANGELOG.md` declares an intentional compatibility boundary: a major above
    the latest tag, or — while the package is below 1.0 — a minor above the
    latest tag (a pre-1.0 break by SemVer; added 2026-08-15 on
    `property-testing-testo` 0.5.0). Consequence: the release PR must carry
    `## X.Y.0 — date`, not `## Unreleased` — under `Unreleased` a breaking PR
    stays red, which is precisely the behaviour you want outside a release.
- Service containers only when they are needed (ClickHouse, Redis, etc.).
- Triggers: `pull_request` plus `push` to `master`.
- `concurrency` must cancel stale runs on the same branch.
- **Do not gate a matrix job on the `changes` filter.** A matrix job skipped by
  its own `if` does not expand the matrix: GitHub reports ONE check with the
  raw name (`PHP ${{ matrix.php }}`) instead of the expanded `PHP 8.3`/`8.4`.
  When those expanded names are registered as required status checks, the PR
  sits in "Expected — waiting for a status report" forever. Non-matrix jobs
  report under their real names when skipped, so gating them is legitimate.
  In `templates/` the `build` job is already ungated for this reason; the trap
  was hit twice in the wild.
- **Mutations get their own narrow filter** (`templates/`, since 2026-08-09):
  the `changes` job emits two outputs — `run` (a wide list, gating
  `Prefer lowest` / `Backward compatibility`, 20-50s each) and `mutation`
  (`src tests composer.json testo.php infection.json5`), gating only
  `Coverage & Mutation`. A shared filter forced every edit to docs,
  `examples/`, `psalm.xml`, `rector.php` or `build.yml` itself to pay a full
  mutation run (~8 minutes on 2105 mutants in the worst package), though none
  of those files change which mutants exist or which tests kill them. The
  deliberate trade is recorded in a comment at the filter: editing the
  mutation STEP of the workflow no longer re-runs the mutations.
  **The rollout is lazy** — published packages keep the shared filter until
  their `build.yml` is touched for another reason; once touched, split it.
- **A package using property tests → wire the regression corpus into the
  pipeline.** Not in `templates/` (a conditional rule, not for every package) —
  whenever `build.yml` of a package with `rasuvaeff/property-testing*` in
  `require-dev` is edited, check/add all three steps below.
  1. A step before `Test with coverage` in the coverage job — restores the
     corpus from the GitHub Actions cache (the key is unique per run attempt,
     `restore-keys` without a suffix pulls the nearest previous one; the SHA
     is the same pin as `Cache Composer dependencies` in that file):
     ```yaml
     - name: Restore property regression corpus
       uses: actions/cache/restore@<SHA> # vN
       with:
         path: build/property-db
         key: property-db-${{ github.run_id }}-${{ github.run_attempt }}
         restore-keys: property-db-
     ```
  2. `env: PROPERTY_DB: ${{ github.workspace }}/build/property-db` on the
     `Test with coverage` step itself (`composer test:coverage:ci`).
  3. The step right after `Test with coverage` — saves the corpus even when
     coverage failed:
     ```yaml
     - name: Save property regression corpus
       if: ${{ !cancelled() }}
       uses: actions/cache/save@<SHA> # vN
       with:
         path: build/property-db
         key: property-db-${{ github.run_id }}-${{ github.run_attempt }}
     ```
  - **`restore`/`save` are split for a reason.** The combined `actions/cache`
    declares `post-if: "success()"` — the post-save step never runs on a red
    job. And it is exactly the failing run that writes to `PROPERTY_DB`: a
    property falsified → `test:coverage:ci` exits non-zero → the job is red →
    the counterexample is never saved. That breaks the very scenario the
    corpus exists for ("a bug got pinned — the regression is caught forever").
    The upstream escape hatch `save-always: true` is deprecated with exactly
    the recommendation to split `restore`/`save`. Found in a CodeRabbit review,
    2026-08-06.
  - **`run_attempt` in the key is mandatory.** On a re-run the `run_id` is the
    same, the key is already taken, `save` ends with a `Cache already exists`
    warning and again saves nothing.
  - **Without step 1 the corpus does not survive between CI runs.** A
    GitHub-hosted runner is a fresh VM every time; `build/property-db/` is in
    `.gitignore` already (all of `/build/`), but without the cache it simply
    does not exist at the start of the next job — a falsified property
    replays from the corpus only inside a single job (say, between
    `composer test` and a repeat infection run), not between pushes/PRs.
  - Optional: commit the captured corpus into
    `tests/fixtures/property-regressions/` for local reproduction.
- **Corpus migration as a rider on any PR into a package without it.** When a
  PR already touches a published package that has `rasuvaeff/property-testing*`
  in `require-dev` but no restore/`PROPERTY_DB`/save steps in its
  `.github/workflows/build.yml` — add them in that same PR (and migrate the
  frozen `rasuvaeff/property-testing:^2` → `-testo:^0.1` where applicable).
  Corpus migration is a CI edit; it needs no issue-first. **Do not apply when
  the change is strictly orthogonal** (only `README.md`/`README.ru.md`/
  `examples/`/`docs/` with no code) — otherwise the PR mixes unrelated
  changes. The goal: finish the corpus rollout without a separate wave of
  issue-first PRs. No-op when the package already has a corpus or has no
  property tests.
- **Moving to property-testing 1.0 — the same rider, the same laziness.** When a
  PR already touches a package whose `require-dev` holds
  `rasuvaeff/property-testing-testo` / `-phpunit` / `-names` below `^1.0` (or
  `-openapi` below `^0.17`), then in that same PR: (1) raise the constraint to
  `^1.0` (`-openapi` → `^0.17`; and `infection/infection` to `^0.35` while you
  are there, if it is still a union or an older major); (2) `composer update -W`
  (without `-W` composer will not raise `testo/testo`); (3) `composer build`.
  Green with no edits is the normal outcome: six intermediate 0.x minors touched
  no test in `yii3-webhooks`. What the strict 1.0 engine rejects where 0.4–0.6
  swallowed it silently — each one is a bug in the test, fixed there and not in
  the constraint:
  - `Gen::oneOf(Gen::…, Gen::…)` / `Gen::elements([Gen::…])` take **values**, so
    generators became literal data; now `OneOf takes values, not generators` →
    use `Gen::frequency([[1, $a], [1, $b]])`;
  - `#[ExpectException]` next to `#[Property]` is rejected →
    `#[Property(throws: X::class)]`;
  - a provider key that is not a property parameter is rejected even without
    `auto: true` (it used to be ignored silently);
  - a `private static` helper generator inside the test class turns rector red
    on `release-check` (see the "Helper generator" row above).
  A dependency edit; it needs no issue-first. **Do not apply when the change is
  strictly orthogonal** (docs or `examples/` only).
- **PHP 8.6 is a mandatory matrix entry, without `--ignore-platform-req`**
  (owner's decision 2026-11-21). In `templates/`: `"php": "8.3 - 8.6"`, "PHP 8.6"
  in `branch-protection.json`, and on 8.6 the `build` job first runs
  `composer remove --dev --no-update` for `roave/backward-compatibility-check`
  and `maglnet/composer-require-checker` (both require `~8.4.0 || ~8.5.0`), then
  `validate --strict`, `normalize --dry-run`, `psalm`, `test` — without `cs`
  (php-cs-fixer refuses 8.6 syntax) and without require-checker. On 8.3–8.5 it is
  the full `composer build`. The BC job runs on 8.5: roave compares sources
  statically, so one version is enough. **Do not use `--ignore-platform-req`**: it
  drops the upper PHP bound of every dependency and hides a real incompatibility.
  A package is released once all of its `rasuvaeff/*` dependencies, in `require`
  **and** `require-dev`, are out with 8.6 support; packages that depend on a
  yiisoft/* package without 8.6 wait for the yiisoft release. This rollout goes
  as an ordered wave, not lazily (issue-first `enhancement`: the PHP constraint is
  part of the contract). After a package's release, add "PHP 8.6" to its `master`
  protection once the check has reported: a required check that CI does not have
  leaves every PR in "Expected".
- **roave on PHP 8.3: `policy.advisories.ignore-id`, not dropping it and not
  `--ignore-platform-req`.** Two advisories, `PKSA-m8t6-hj2n-hhkz` and
  `PKSA-kg1r-7jcr-ypvg`, cover the whole installable range of the abandoned
  `azjezz/psl`, and there will never be a patch; roave 8.20+ pins
  `php: ~8.4.0 || ~8.5.0`. So on 8.3 `roave ^8.0` has no installable version, and
  the next CI run of any package is red there. The package's `composer.json`
  lists both IDs under `config.policy.advisories.ignore-id` (owner's decision
  2026-12-14; `templates/composer.json` already carries them). The exception is
  deliberately narrow: the vulnerable package exists only in the dev chain of
  roave ≤ 8.19, only on 8.3, only in CI, and a consumer never installs it. The
  limits: only IDs that will never be patched, only dev tools, only by
  enumeration — never a blanket ignore or `policy.advisories.block: false`.
  Composer 2.11 also blocks PAST revisions: a tag with a now-blocked dependency
  does not install in roave's sandbox, and `Backward compatibility` turns red on
  a clean current tree. The BC step in the template therefore copies the
  package's ignore list into the runner's global config. The incident and the
  details are in `docs/evolved-rules.md` ER-051.
- **Moving to Psalm 7 — the same rider, equally lazy** (owner's decision
  2026-11-04). If a PR already touches a package on `"vimeo/psalm": "^6.16"`,
  raise it to `"^7.0"` in that same PR (one major, not a union), run
  `composer update -W`, then `composer build` and `composer rector`. Packages
  that ship a Psalm plugin (`understudy-psalm`) move right away, not lazily: the
  plugin's code runs inside the consumer's Psalm. A dependency edit; it needs no
  issue-first. **Do not apply when the change is strictly orthogonal** (docs or
  `examples/` only).

### release.yml

Publishes a GitHub Release on a `v*` tag push, extracting the section from
`CHANGELOG.md`.

- **The tag must point at validated master history.** Since 2026-08-22 the
  template makes sure, before creating the Release, that the tagged SHA is an
  ancestor of `master` and that its `PHP *` matrix check-runs concluded
  `success`. Without that the workflow published a Release for any tag at all,
  including one placed on a commit whose CI was never green: `build.yml` fires
  on `pull_request` and on a push to `master`, and on a tag — nothing.
- **A pending check-run is not a verdict.** The tag is pushed seconds after the
  merge, while master's own build is still queued. A `conclusion` of `null`
  means "not settled yet" and an empty list means "not dispatched yet"; judging
  either as a failure failed every promptly tagged release. The step waits for
  both, up to 15 minutes, and a re-run of the workflow is enough afterwards —
  the tag does not need to move.
- **The full `release-check` deliberately does not run here.** Packagist
  publishes off the tag itself through its own webhook: by the time this job
  runs the package is already installable, and refusing to create a Release
  cancels nothing. Running the whole set would look like a gate without being
  one, and would cost minutes on every release. What is checked is exactly what
  the process in "Publish a package" rests on: the tag sits on a merged commit
  with a green CI.
- **Lazy rollout.** `release.yml` is NOT in `replicate/manifest.bash`, so
  packages published before the check carry the version without it. There is no
  separate wave: an agent adds the step to a package when a PR for another
  reason already touches that package — exactly like the corpus migration
  above. A CI edit; it needs no issue-first. **Do not apply when the change is
  strictly orthogonal** (docs or `examples/` only).


### static-analysis.yml

- PHP `8.4`, `coverage: none`.
- Two steps: `composer psalm` and `composer rector` (dry run). Rector is part of
  `composer release-check` and used to be run by nobody but a human before a
  tag: it was red under green builds for five releases of one family before
  anyone looked. It lives in the same job so the required check keeps its name.

### PHP extensions

List the minimal set: `json`, `mbstring`, `pdo_sqlite`, and so on.
If the package needs no special extensions, list `json`.

If the package uses property tests (`rasuvaeff/property-testing-testo` or the
still-frozen `rasuvaeff/property-testing` in unmigrated packages), `mbstring` is
mandatory in every job (including `static-analysis.yml`). Without it a local
`composer build` is green (the `composer:2` image ships mbstring) while CI is red.

### Hardening (SHA-pinning)

The `templates/.github/workflows/*.yml` templates already ship hardened CI.
Every new package inherits that state; when creating a package you do **not**
need to touch the workflows, only replace `{{PHP_EXTENSIONS}}`.

| Rule | Details |
|---|---|
| `uses:` → SHA-pin | Every `uses:` references a 40-character commit SHA with a trailing `# vN` comment. Floating `@vN` tags are **forbidden** |
| Updates | Through Dependabot (`.github/dependabot.yml`, ecosystem `github-actions`). Dependabot can bump SHA-pinned lines and preserves the `# vN` comment |
| `permissions` | At workflow level: `permissions: { contents: read }`. Job-level is unnecessary when every job fits within `contents: read` |
| `persist-credentials` | `false` on every `actions/checkout` (protection against `artipacked`: credentials do not settle in `.git/config` and do not leak into artifacts) |
| Audit | `zizmor --persona=auditor .github/` must report no `unpinned-uses`, `excessive-permissions` or `artipacked`. Run it locally before a release whenever workflows change |

Getting the SHA for a new action (when one has to be added):

```bash
get_sha() {
  local repo="$1" tag="$2" t s
  read -r t s < <(gh api "repos/$repo/git/ref/tags/$tag" \
    --jq '[.object.type, .object.sha] | @tsv')
  [ "$t" = "tag" ] && gh api "repos/$repo/git/tags/$s" --jq '.object.sha' || echo "$s"
}
get_sha actions/checkout v4
```

Always dereference an annotated tag down to the commit (through
`git/tags/<sha>`), otherwise zizmor will not accept the pin as valid.

## Documentation

### README.md structure

**The README is bilingual: `README.md` (EN) plus `README.ru.md` (RU).** These are
two versions of one document — every change to README.md (a new section, API,
example, badge) goes into BOTH files in the same commit. A PR that touches only
one version is incomplete.

1. Title `# rasuvaeff/<name>`
2. Badges: Stable Version, Total Downloads, Build, Static analysis, Psalm level, License
3. Description (1-2 sentences)
4. LLM prompt: `> Using an AI coding assistant? [llms.txt](llms.txt) ...`
5. Requirements (PHP version, dependencies)
6. Installation (`composer require rasuvaeff/<name>`)
7. Usage (code examples, method tables)
8. Security (what is safe, what is not)
9. Examples (a link to `examples/`)
   Examples must be runnable, not merely illustrative.
10. Development (`composer build` and friends)
11. License (BSD-3-Clause)

### CHANGELOG.md

```markdown
# Changelog

## X.Y.Z — YYYY-MM-DD

- Description of change.
```

SemVer: breaking → major, feature → minor, fix → patch.

**Exactly one `## Unreleased`, and above every released version.** A new entry
is a bullet under the heading that already exists, not a heading of its own. A
release renames the **first** `## Unreleased` it finds; a second one is passed
over silently, and content that actually shipped in the tag stays marked
unreleased forever — while the release notes rendered from that tag's section
never mention it. That is how `openapi-contract` v0.7.0 lost its header
decision and `yii3-mcp` v2.2.0 lost three server parameters: in both cases the
stranded heading was already inside the tag's tree, so the extractor cut the
section short at it. Both bodies were re-rendered with `gh release edit`
(2026-09-05). `bin/package-audit` fails on both shapes (more than one
`## Unreleased`; an `## Unreleased` below a released version).

### llms.txt

Format: Markdown. Sections:
1. `# package-name`
2. Install (`composer require ...`)
3. Rules (the key constraints)
4. API reference with code examples (self-contained)

### examples/README.md

A table of scripts: Script | Shows | Needs server?
Instructions for running them with environment variables.

## Package AGENTS.md structure

Every package must carry its own `AGENTS.md`:

```markdown
# AGENTS.md — <package-name>

Guidance for AI agents working on this package. Read before changing code.

## What this is

<1-2 paragraphs: what the package does, its public API, its namespace>

## Golden rules

1. **Verification is mandatory.** Never claim "done" without a fresh green
   `composer build`. "Should work" does not count.
2. **No suppressions.** No `@psalm-suppress`, no baseline. Fix the root cause.
3. **Replace rule 3 before the first commit.** It must contain one
   package-specific safety/validation/contract rule.
4. **Preserve the public contract.** Update README + tests with any API change.

## Commands

No PHP/Composer on the host — run in Docker via the `composer:2` image.

```bash
docker run --rm -v "$PWD":/app -w /app composer:2 composer build
docker run --rm -v "$PWD":/app -w /app composer:2 composer cs:fix
docker run --rm -v "$PWD":/app -w /app composer:2 composer psalm
docker run --rm -v "$PWD":/app -w /app composer:2 composer test
docker run --rm -v "$PWD":/app -w /app composer:2 composer release-check
```

Or with Make:

```bash
make build
make cs-fix
make psalm
make test
make test-coverage
make mutation
make release-check
```

`make test-coverage` and `make mutation` bootstrap `pcov` inside the
`composer:2` container because the base image has no coverage driver.

## Invariants & gotchas

- <package-specific invariants>
- Code: `declare(strict_types=1)`, `final readonly class`, `#[\Override]`,
  explicit types.
- `examples/` is part of the public contract: keep scripts runnable and update
  `examples/README.md` when example usage changes.
- **CI workflows are SHA-pinned.** Every `uses:` in `.github/workflows/*.yml`
  references a 40-char commit SHA with a `# vN` trailing comment
  (e.g. `actions/checkout@<sha> # v4`). Never revert to floating `@vN` tags.
  Updates go through Dependabot, which bumps the SHA and preserves the comment.
  Workflows also carry `permissions: { contents: read }` at workflow level and
  `persist-credentials: false` on every `actions/checkout` step. Verify with
  `zizmor --persona=auditor .github/` — must report no `unpinned-uses`,
  `excessive-permissions`, or `artipacked` findings.

## When you finish

- Update `README.md` **and `README.ru.md`** (both languages, same commit;
  and `examples/` if usage changed); update `CHANGELOG.md` when releasing.
- Re-run `composer build`; if the change affects public API or release safety,
  also run `make release-check`. Paste the output.
```

## Security

| Rule | Details |
|---|---|
| Parameterized queries | Every user value is a bound parameter |
| Identifier validation | Regex whitelist: `/^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?\z/` |
| Type token validation | `/^[A-Za-z0-9_(), ]+\z/` for `{name:Type}` placeholders |
| **Anchor with `\z`, not `$`** | Details and the incident: `docs/evolved-rules.md` ER-001 |
| Allow-list | Fields outside the list are dropped silently |
| Mandatory filters | `withMandatoryFilter()` for ACL/tenant, bypassing the allow-list |
| Raw SQL | Trusted context only; user values go through `$params` |
| Credentials | Through headers/variables, never in the URL |

## Naming

| Entity | Convention | Example |
|---|---|---|
| Package | `rasuvaeff/<kebab-case>` | `rasuvaeff/clickhouse-toolkit` |
| Namespace | `Rasuvaeff\<PascalCase>` | `Rasuvaeff\ClickHouseToolkit` |
| Class | PascalCase | `ComparisonSpecification` |
| Interface | PascalCase, no `I` prefix | `Specification` |
| File | Class name + `.php` | `Specification.php` |
| Method | camelCase | `whereEqual` |
| Fluent setter | `with*` | `withMandatoryFilter()` |
| Getter | `get*` / `is*` / `has*` | `getColumn()` |
| Static factory | semantic name | `equal()`, `create()`, `in()` |
| Private const | UPPER_SNAKE_CASE | `VALID_OPERATORS` |
| Test method | camelCase, descriptive | `throwsOnInvalidOperator` |
| Data provider | `<method>Provider` | `nullAllowedOperatorsProvider` |
| Exception message | English, no trailing period | `'Invalid operator "foo"'` |
| Integration test | `<Tech>IntegrationTest` | `SqliteIntegrationTest` |

## Batch operations: bin/dev

`bin/dev` is the tool for operating on several packages at once (manual:
`DEV-TOOL.md`; help: `bin/dev help`). Package selector: empty = all, a list
`a,b`, a glob `'yii3-outbox*'`, a family alias `@outbox` (full list:
`bin/dev aliases`).

| Command | Purpose |
|---|---|
| `bin/dev exec "<cmd>" [pkgs]` | A shell command in every package, in parallel |
| `bin/dev build` / `test` / `cs-fix` / `psalm` `[pkgs]` | Sugar for `exec "make <target>"` |
| `bin/dev git:status` / `branch` / `checkout` / `commit` / `push` / `pull` `[pkgs]` | Batch git; the mutating ones support `--dry-run` |
| `bin/dev replicate:check` / `files` / `copy-file` | Syncs `templates/` → packages per `replicate/manifest.bash` |
| `bin/dist-smoke <pkg>` | Installs the package the way a consumer does — from `git archive HEAD` through a path repository onto the extraction — and checks that the archive holds no dev directory and no tooling config, and that its public types load from it. The only check that reads the distribution (ER-050). New on 2026-10-28 and run on four packages so far — recommended before a release, not yet a gate |
| `bin/covers_audit.py` + `bin/covers_report.py` | The `src/` types no `#[Covers]` names, which is the set Infection generates no mutants for at all (ER-003). Report: `docs/mutation-blind-spots.md`, library packages only |
| `bin/dev changelog:add "<entry>" [--type=...] [pkgs]` | Writes into the `## Unreleased` section of several `CHANGELOG.md` files |

`bin/dev-self-test` must be green before committing any change to `bin/dev`.

For an LLM agent: `bin/dev` output grows in proportion to the number of packages
in the selector. At `--all`/`@family` scope, run it through a subagent (Agent
tool / Workflow) that returns a compact pass/fail table per package, rather than
reading every package's full log yourself.

## Issue-first for user-facing changes

Before fixing a user-facing bug or adding a feature to an already published
package — file an issue in that package's repository first (`gh issue create`),
then the branch and a PR referencing `Fixes #N`. Not required for: internal
changes (build/psalm/cs, refactoring without a contract change, documentation,
dependencies, CI), packages without a single tag, and work on the honesty of
mutation/audit coverage (see `docs/evolved-rules.md` ER-003) — that is not a
new bug from the user's perspective but the closing of a blind spot in our own
guarantees.

**Why:** issue → PR → merge is visible public tracking of decisions, not a pile
of commits without history.

**How to apply:** before creating a `fix/...`/`feat/...` branch in an already
published package — an issue in that same repository as the first step, right
away with a label and an assignee: `gh issue create --label bug --assignee @me
...` (for a feature — `--label enhancement`).

## New package creation process

1. Create the directory: `mkdir -p <monorepo-root>/<name>`
2. Copy the templates from `templates/` and replace the placeholders.
3. Initialize git: `git init && git add -A && git commit -m "Initial skeleton"`
4. Create `src/` with the classes, following the style rules above.
5. Create `tests/` — one test per public class.
6. Run: `docker run --rm -v "$PWD":/app -w /app composer:2 composer install`
7. Run: `docker run --rm -v "$PWD":/app -w /app composer:2 composer cs:fix`
8. Run: `docker run --rm -v "$PWD":/app -w /app composer:2 composer build`
9. Fix everything until `composer build` is green.
10. Write README.md, llms.txt, AGENTS.md, examples/.
11. Create the GitHub repository and push.
12. Register on Packagist.
13. Push a SemVer tag.

## Process: create a package (create-php-package)

### Inputs

Ask the user for:
- Package name (kebab-case, for example `yii3-form-widgets`)
- A short description
- Runtime dependencies (for example `yiisoft/html`, `psr/log`)
- PHP extensions (for example `json` or `mbstring, pdo_sqlite`)

### Placeholders

| Placeholder | Value |
|---|---|
| `{{PACKAGE_KEBAB}}` | As given (for example `clickhouse-toolkit`) |
| `{{PACKAGE_PASCAL}}` | kebab → PascalCase: split on `-`, ucfirst each segment |
| `{{DESCRIPTION}}` | The description from the user |
| `{{PHP_EXTENSIONS}}` | The extensions from the user |

### Steps

1. Create the directory: `mkdir -p <monorepo-root>/<name>`
2. Copy the templates from `templates/` and replace the placeholders (see the "Required file set" table).
3. Create `src/`, `tests/`, `tests/Integration/`, `examples/`, `build/` (plus `.gitkeep`).
4. Add runtime dependencies to `composer.json` → `require`. Extra dev deps only for integration tests.
5. Write `README.md`, `llms.txt`, `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), `examples/README.md` — from the `templates/` templates.
6. Write `src/` — follow every style rule above.
7. Write `tests/` — `<ClassName>Test.php` for every public class.
8. `git init && git add -A && git commit -m "Initial skeleton"`
9. `docker run --rm -v "$PWD":/app -w /app composer:2 composer install`
10. `docker run --rm -v "$PWD":/app -w /app composer:2 composer cs:fix`
11. `docker run --rm -v "$PWD":/app -w /app composer:2 composer build`
12. Keep fixing until `composer build` is green.

Or through the Makefile (copied from `templates/Makefile`):
```bash
make install && make cs-fix && make build
```

### Acceptance criteria

- `composer build` exits 0
- No `@psalm-suppress`
- Every public class carries `@api`
- Every test class carries `#[Covers]`
- The README documents the entire public API
- `examples/` are runnable and in sync with the README

---

## Process: build a package (build-php-package)

To run across several packages at once, use `bin/dev build [pkgs]` /
`bin/dev exec "<cmd>" [pkgs]` (see "Batch operations: bin/dev").

For a single package, use `bin/build-digest <pkg> <script>` (from the monorepo
root) instead of a bare `docker run`: the full output of
`composer build`/`test`/`psalm` (usually hundreds of lines) goes to
`<pkg>/build/digest-<script>.log`, and the terminal gets one `PASS`/`FAIL` line
(plus the last 30 log lines on failure). `bin/dev build`/`exec` already
parallelizes across packages — `build-digest` does not replace them, it saves an
LLM agent's context on single runs.

### Docker commands

**A persistent COMPOSER_HOME in package Makefiles.** `templates/Makefile` mounts
`~/.composer-docker` as `COMPOSER_HOME`. Without it the dist cache lives in the
container's `/tmp` and every install downloads everything again (18.6s against
2.5–10s warm). The Makefile is excluded from the replication manifest because its
bench and integration targets differ per package, so on ANY PR into a package
replace only the `DOCKER :=` line (and its comment block) from the template; never
copy the whole file. Makefiles with their own image or compose setup are exempt.

Run these from the package root:

```bash
# The full gate
docker run --rm -v "$PWD":/app -w /app composer:2 composer build

# Individual tools
docker run --rm -v "$PWD":/app -w /app composer:2 composer cs:fix
docker run --rm -v "$PWD":/app -w /app composer:2 composer psalm
docker run --rm -v "$PWD":/app -w /app composer:2 composer test
docker run --rm -v "$PWD":/app -w /app composer:2 composer rector:fix
docker run --rm -v "$PWD":/app -w /app composer:2 composer release-check

# After changing composer.json
docker run --rm -v "$PWD":/app -w /app composer:2 sh -c \
  'git config --global --add safe.directory /app; composer update -q; composer normalize'

# Coverage + mutation through the Makefile: it installs and enables pcov temporarily
make test-coverage
make mutation
make release-check
```

`composer build` does NOT run mutation — that is a separate gate.
`make release-check` runs `composer release-check` and then mutation with `pcov`.

Or through the Makefile: `make build`, `make cs-fix`, `make psalm`, `make test`.

### Fixing errors

| Error | Action |
|---|---|
| `composer normalize` fails | `make normalize` |
| `cs` fails | `make cs-fix`, then re-run `cs` |
| `psalm` fails | Fix the root cause. **Never** add `@psalm-suppress`. If a global suppression is unavoidable, put it in `psalm.xml` under `<issueHandlers>` |
| `require-checker` fails | Add the missing dependency to `composer.json` |
| `testo` fails | Read the test output, fix the code |
| `rector` fails | `make rector-fix` |

### Integration tests

- **SQLite** (specification): in-memory, covered by `composer build` automatically.
- **ClickHouse** (clickhouse-toolkit): needs a running ClickHouse, skipped when `CLICKHOUSE_HOST` is unset.
  ```bash
  docker rm -f ch-test 2>/dev/null
  docker run -d --name ch-test -p 8123:8123 -e CLICKHOUSE_PASSWORD=ch_test \
    clickhouse/clickhouse-server:24.8
  for i in $(seq 1 40); do curl -fs -H 'X-ClickHouse-User: default' \
    -H 'X-ClickHouse-Key: ch_test' --data-binary 'SELECT 1' \
    http://127.0.0.1:8123/ | grep -q '^1$' && break; sleep 1; done
  docker run --rm --network host -v "$PWD":/app -w /app \
    -e CLICKHOUSE_HOST=127.0.0.1 -e CLICKHOUSE_PASSWORD=ch_test \
    composer:2 vendor/bin/testo --suite=Integration
  docker rm -f ch-test
  ```

### Golden rules

1. Never say "done" without a fresh green `composer build`. Paste the output.
2. No suppressions — fix the root cause.
3. `composer.lock` is gitignored, do not commit it.
4. `git ... dubious ownership` in the output is harmless noise.

---

## Process: review a package (review-php-package)

### Audit checklist

0. **Machine audit**: `bin/package-audit <pkg>` (from the root) or
   `make audit-package` (from the package). It deterministically checks: the
   required file set, `CLAUDE.md`→`@AGENTS.md`, the absence of
   `@psalm-suppress`/psalm baselines, `@api`/`@internal` on every type in `src/`,
   `#[Covers]`/`#[CoversNothing]` on test classes, that `@api` types are mentioned
   in `README.md`/`llms.txt`, that `README.md` and `README.ru.md` have the same
   structure (sequence of heading levels, code-fence languages, external URLs,
   relative links after `.ru.md` normalisation, number of anchors; the language
   switcher and localised fragments are excluded; drift is an ERROR, a missing
   `README.ru.md` a WARN; `bin/readme_sync_check.py`), lint plus execution of the server-independent
   `examples/*.php`, the absence of stale `make x:y` references in the docs, and
   exactly one `## Unreleased` in `CHANGELOG.md`, above every released version;
   the lower bounds of direct `require` dependencies against security advisories,
   each `||` branch separately (`bin/floor_audit.php`, needs Docker and network;
   WARN, or ERROR with `PKG_AUDIT_FLOORS_STRICT=1`, skipped with
   `PKG_AUDIT_NO_FLOORS=1`; "not checked" does not mean "clean");
   a `src/` type with logic named in no `#[Covers]` (zero mutants; WARN, or ERROR
   with `PKG_AUDIT_COVERS_STRICT=1`; `docs/evolved-rules.md` ER-003).
   `FAIL` is an error (non-zero exit), `WARN` is informational. After that, the
   manual steps below cover only what the script does not.
   Content drift inside a pair of README sections is the second level:
   `bin/dev docs-review` renders the suspicious pairs in full for an agent or a
   human to judge. It skips packages with structural drift; fix level one first.
   Do not add `composer audit` to a library's CI: there is no lock file, and
   Composer 2.9+ does not install vulnerable versions by itself — which is also
   why `Prefer lowest` never tests a vulnerable minimum. Raise the bound lazily,
   when the package is touched (issue-first: it is part of the contract). An
   application with a committed lock file does need
   `composer audit --locked --abandoned=report` in CI.
1. **Read the rules**: the root `AGENTS.md` plus the package `AGENTS.md`.
2. **Files**: check that every file from the "Required file set" table is present.
3. **Build**: `make build` must pass.
   For API changes and release candidates, also run `make release-check`.
4. **Code style**: scan every `src/*.php` and `tests/*.php`:
   - `declare(strict_types=1)` in every file
   - `final readonly class` or `final class` on every class
   - `@api` on every class in `src/` (`@internal` on utility ones)
   - `#[\Override]` on every implementation
   - Named arguments, explicit types, trailing comma
   - No `@psalm-suppress`
5. **composer.json**: name, license, php ^8.3, author, homepage, support, autoload, config, dev deps, scripts.
6. **Tests**: `#[Test]` on the class + `#[Covers]` + `yield` providers + `Assert::same(actual, expected)` + `#[BeforeTest]` for setUp.
7. **Documentation**: README (every section), CHANGELOG, llms.txt, AGENTS.md, CLAUDE.md, examples/.
   Check that `examples/` are not stale and reflect the current public API.
8. **Security** (when SQL is involved): parameterized queries, identifier validation, allow-list, mandatory filters.
9. **CI hardening**: `zizmor --persona=auditor .github/` — no `unpinned-uses`,
   `excessive-permissions`, `artipacked`. Every `uses:` SHA-pinned, with
   `permissions: { contents: read }` and `persist-credentials: false` on every
   checkout (see "CI/CD → Hardening (SHA-pinning)").

### Report format

```
## Review: rasuvaeff/<package-name>

### Status: PASS / FAIL

### Files: X/Y present (list the missing ones)
### Build: PASS / FAIL (output on failure)
### Code style: X issues — file:line — description
### composer.json: X issues
### Tests: X issues
### Documentation: X issues
### Security: X issues
### Summary: X critical, Y warnings
```

---

## Process: publish a package (publish-php-package)

### Pre-flight

```bash
make build  # from the package directory
make release-check  # for a pre-release / API changes
```

Check that:
- [ ] `composer build` is green
- [ ] `make release-check` is green for releases and API changes
- [ ] There is no `@psalm-suppress` (grep)
- [ ] Every public class carries `@api`
- [ ] Every test carries `#[Covers]`
- [ ] The README is up to date
- [ ] `examples/` are current and runnable
- [ ] The CHANGELOG has an entry for the version
- [ ] `homepage` + `support` are in composer.json
- [ ] `.gitattributes` carries `export-ignore`
- [ ] There are no `App\*` imports: `rg '^use App\\' src tests`

If any check fails, **stop and fix it**.

### SemVer

- **Major** (X.0.0): breaking API changes
- **Minor** (0.Y.0): new features, backwards-compatible
- **Patch** (0.0.Z): bug fixes, backwards-compatible

### Steps

**Push the tag and enable `master` protection ONLY after the first green CI run** —
otherwise a red first run (say, a PHP version the local `composer:2` 8.5 image
never exercises) on an already-protected master forces a delete-tag plus a
recovery PR.

1. Update `CHANGELOG.md` — set the release date.
2. `git add CHANGELOG.md && git commit -m "Release X.Y.Z"` (NO tag).
3. Create the GitHub repository (via `gh` or by hand) and push `master` (without the tag):
   ```bash
   gh repo create rasuvaeff/<name> --public --source=. --remote=origin --push
   # or
   git remote add origin git@github.com:rasuvaeff/<name>.git
   git push -u origin master
   ```
4. **Wait for green CI** (`gh run watch`). `master` is NOT protected yet — a red
   run is fixed directly on master (edit → commit → push → re-check), without a PR.
5. The tag goes on the green HEAD, once:
   ```bash
   git tag -a vX.Y.Z -m "X.Y.Z"
   git merge-base --is-ancestor vX.Y.Z origin/master && echo OK
   git push origin vX.Y.Z
   ```
6. Apply `master` protection (after green CI and the tag, once):
   ```bash
   gh api -X PUT "repos/rasuvaeff/<name>/branches/master/protection" \
     --input "${MONOREPO_ROOT}/templates/branch-protection.json"
   ```
7. Verify a clean clone: `bin/verify-clean-clone <name>` (from the root; add
   `--https` when the environment has no SSH key). It clones into a temporary
   directory, runs `composer install` + `build` through Docker, and cleans up
   after itself (including the root-owned `vendor/` the container leaves behind).
8. Register on Packagist: https://packagist.org → Submit → the repository URL.
9. Verify installation: `composer require rasuvaeff/<name> --dry-run`.

### Subsequent releases

`master` is protected (required PR + status checks), so a direct push is
rejected. The release commit goes through a PR, and the tag is pushed **onto the
merged commit**, once.

1. Update code + tests + README (feature branch → PR → CI → merge).
2. On the release branch, update `CHANGELOG.md`: `## Unreleased` → `## X.Y.Z — YYYY-MM-DD`.
3. `git commit -m "Release X.Y.Z"`.
4. PR → wait for green CI → merge (squash or rebase, either is fine).
5. `git checkout master && git pull --ff-only`.
6. `git tag -a vX.Y.Z -m "X.Y.Z"` **on the post-merge HEAD** (the commit from `origin/master`).
7. Verify the tag is reachable: `git merge-base --is-ancestor vX.Y.Z origin/master && echo OK`.
8. `git push origin vX.Y.Z` — **once, never move it**.
9. Packagist picks the tag up through the webhook (about a minute).

#### ⚠ Re-tagging is forbidden

Never delete or recreate a tag after it has been pushed to VCS. Packagist blocks
re-tagged versions permanently (`Upstream re-tag blocked`), and the only way out
is to release a new patch version. Therefore:

- the tag goes on **after** the merge, not before (squash/rebase create a new SHA);
- verify the tag is reachable from `origin/master` before pushing (step 7);
- a wrong SHA can be recreated locally before the push; after the push it cannot.

---

## Existing packages

The monorepo holds 112 published packages under the `rasuvaeff/*` vendor, four of
them frozen in favour of a successor (count taken from Packagist on 2026-12-26). Each
lives in its own directory whose name matches the package name, with the
namespace `Rasuvaeff\<PascalCase>` (kebab → PascalCase, see "Naming"). A
directory with a `composer.json` but no remote (an intentionally unpublished
archive) is not part of the count.

The current list is at https://github.com/rasuvaeff?tab=repositories and
https://packagist.org/packages/rasuvaeff/
