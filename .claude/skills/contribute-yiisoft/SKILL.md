---
name: contribute-yiisoft
description: Use when filing an upstream fix/PR to a yiisoft/* package (found while building or using a dependency in a rasuvaeff package). Triggers on "upstream PR", "fix yiisoft", "contribute to yiisoft", "апстрим", "контрибьют в yiisoft", "PR в yiisoft".
---

# Contribute a fix upstream to yiisoft/*

Based on three contributions — revise after each new one:

| PR | Kind | Outcome | Notes |
|---|---|---|---|
| `yiisoft/db-migration#350` | bugfix | merged 2026-08-03, shipped in 2.1.0 | CHANGELOG added only after vjik asked |
| `yiisoft/yii-runner-rapira#7` | bugfix | merged 2026-11-10 by samdark, **no tag yet** | issues disabled in the repo → bug report (root cause + repro from a real app) written into the PR body; tests on **Testo**, not PHPUnit; 4 commits: fix, regression test, CHANGELOG, coverage of the other run mode; codecov 100% |
| `yiisoft/form-model#102` (issue #90) | feature | opened 2026-11-20 | approved issue (vjik named the methods); CI on a fork PR started without maintainer approval; PR body must be unwrapped — GitHub renders hard line breaks |

## 0. Is this the right move?

For a feature: there must be an approved issue (maintainer comment or
`status:ready for adoption` label) — then no issue-first needed. Write the plan
in a local note and check it against the current upstream code
before coding.

For a bug: only file upstream when the bug is genuinely in the yiisoft package, not a
misuse on our side (see `docs/evolved-rules.md` for prior misdiagnoses).
Reproduce it minimally first — a failing test in the *upstream* package's own
test suite, not just symptom in a rasuvaeff consumer.

## 1. Prerequisites

Read before writing code — yiisoft has house conventions that diverge from
`AGENTS.md` in this monorepo (PHPUnit not Testo, different commit style):

- [Yii goal and values](https://github.com/yiisoft/docs/blob/master/001-yii-values.md)
- [Namespaces](https://github.com/yiisoft/docs/blob/master/004-namespaces.md)
- [Git commit messages](https://github.com/yiisoft/docs/blob/master/006-git-commit-messages.md)
- [Exceptions](https://github.com/yiisoft/docs/blob/master/007-exceptions.md)
- [Interfaces](https://github.com/yiisoft/docs/blob/master/008-interfaces.md)
- Each repo's own `.github/CONTRIBUTING.md` — check for package-specific notes.

## 2. Fork and branch

Clones live in a permanent directory (`~/projects/forks/<package>`), not `/tmp`.
Forking is outward-facing: develop on a plain upstream clone first, create the
fork only when the user approves push/PR.

```bash
git clone https://github.com/yiisoft/<package>.git ~/projects/forks/<package>
cd ~/projects/forks/<package>
git checkout -b fix/<short-description>
# ...work, local commit...
# after the user's go-ahead:
gh repo fork --remote   # inside the clone: fork becomes origin, upstream stays as upstream
```

Commit author must match previous upstream PRs
(the global git identity — don't override it with `-c user.name`). No
`Co-Authored-By` trailer: squash-merge carries it into yiisoft history.

Branch naming: `fix/...` / `feat/...`, matching this monorepo's own
convention — yiisoft doesn't enforce one.

## 3. Fix + regression test

- Add a **regression test in the upstream package's own suite**, not just in a
  rasuvaeff consumer. Check the framework in `composer.json`: most packages use
  PHPUnit, newer ones (`yii-runner-rapira`) use Testo.
- If the repo has issues disabled, put the full report in the PR body: the
  defect in code, why it happens, and the observed symptom in a real app.
- Don't assume Linux-only behavior. yiisoft CI runs Windows too — path
  separators are a common trap: helper methods like `normalizePath()` often
  force `/`, but building test expectations from PHP's own `dirname()` /
  `DIRECTORY_SEPARATOR` will differ on Windows. Normalize both sides in
  assertions, not just one.

## 4. Expect the full CI matrix

yiisoft packages run a wide gate — check `.github/workflows/` in the target
repo for the actual list (varies by package: DB packages add per-driver jobs
like `mysql.yml`/`pgsql.yml`/`mssql.yml`/`oracle.yml`/`mariadb.yml`). Typical
common set:

| Workflow | Checks |
|---|---|
| `build.yml` | PHPUnit across a PHP matrix (often 8.1-8.5) × Linux/Windows |
| `static.yml` | Psalm |
| `rector-cs.yml` | Rector + CS |
| `bc.yml` | Backward-compatibility (roave) |
| `composer-require-checker.yml` | Declared vs used dependencies |
| `mutation.yml` | Infection |
| `zizmor.yml` | Workflow security lint |

All must be green before requesting review — don't ping for review on a red
matrix.

Some packages also run `changelog.yml` (fails a PR touching `src/**`/`config/**`
without a `CHANGELOG.md` line) and `composer-dependency-analyser.yml` instead of
require-checker. The changelog check is red between opening the PR and pushing
the entry — expected, push the entry immediately.

### Running the gate locally

The bare `composer:2` image has no `intl` and no coverage driver. Packages that
touch `yiisoft/validator`'s `Url` rule (IDN) show red tests even on `master`
without `intl` — compare with `git stash` before blaming your change. Full local
run (tests + mutation), CI-like asserts:

```bash
docker run --rm --memory=4g -v "$PWD":/app -w /app composer:2 sh -c '
apk add -q --no-cache $PHPIZE_DEPS icu-dev && pecl install -f pcov \
  && docker-php-ext-enable pcov && docker-php-ext-install intl
echo "zend.assertions=-1" > /usr/local/etc/php/conf.d/zz-ci.ini
git config --global --add safe.directory /app
vendor/bin/phpunit && vendor/bin/infection --threads=4 --no-progress
chown -R '"$(id -u):$(id -g)"' /app'
```

Plus `vendor/bin/psalm --no-cache`, `vendor/bin/rector process --dry-run`,
`PHP_CS_FIXER_IGNORE_ENV=1 vendor/bin/php-cs-fixer fix --dry-run --diff`
(yiisoft CS wants `use const X;` imports for global constants). Local image is
PHP 8.5 while the matrix starts at 8.1 — lint changed files in `php:8.1-cli`
(`php -l`).

**Run mutations on the CI's PHP, with deps resolved for it.** The `mutation`
job pins one PHP (form-model: 8.2, `min-covered-msi: 100`), and composer picks
an older Infection there (0.29 vs 0.35 on 8.5). Those versions disagree:
form-model#102 had MSI 100% locally on 8.5 and 99.79% in CI on 8.2 — an
`InstanceOf_` mutant (`$x instanceof Foo && …` → `true && …`) survived. The
8.5 `vendor/` doesn't run on 8.2, so build a scratch copy:
`git ls-files` → copy, then in `php:8.2-cli` install composer + `intl` + `pcov`,
`composer install`, `vendor/bin/infection --min-covered-msi=100`. To kill
`instanceof` guards on PSR-7 trees, use a `createStub(ServerRequestInterface::class)`
— real PSR-7 implementations reject non-file values in `withUploadedFiles()`.

## 5. PR

- Add a `CHANGELOG.md` entry **right after opening the PR**, not as an
  afterthought once a reviewer asks for it (happened on #350 — fixed only
  after vjik prompted). Push it as a follow-up commit on the same branch the
  moment GitHub assigns the PR number: under the top `## X.Y.Z under
  development` section (create it if the last released version heads the
  file), following the existing line format:
  `- <Type> #<PR-number>: <description> (@<your-github-handle>).`
  Type is one of `New`/`Enh`/`Bug` (see existing entries for the package).
- Reference an issue if one exists (`Fixes #N`); if none, describe repro +
  root cause in the PR body directly.
- Fill the package's `.github/PULL_REQUEST_TEMPLATE.md` table (bugfix / new
  feature / BC); PR title and body in English, drafted locally for the
  user's review before posting.
- New feature = `New #N` in CHANGELOG, improvement = `Enh`, fix = `Bug`
  (check existing lines). If the top section is a patch (`1.1.2 under
  development`) and you add public API, mention minor in the PR body; don't
  rename the section yourself.
- User-facing docs usually live in `docs/guide/en/*.md`, not README — grep for
  the neighbouring method before choosing where to document.
- Follow the Git commit messages doc (§1) for the PR title — yiisoft
  maintainers read commit history, not just PR titles, as changelog input.
- If you don't have a specific package in mind next time: check the
  [roadmap](https://github.com/yiisoft/docs/blob/master/003-roadmap.md),
  browse issues on the target repo, or ask `@samdark` per the org's own
  CONTRIBUTING.md.

## 6. After merge — don't assume released

**Merged to `master` ≠ tagged ≠ on Packagist.** Before bumping the
`yiisoft/<package>` constraint in any rasuvaeff package or removing a
workaround/warning tied to the bug:

```bash
gh api repos/yiisoft/<package>/tags --jq '.[0].name'
gh api repos/yiisoft/<package>/commits?sha=master --jq '.[0].sha[0:7]'
```

Confirm the merge commit is reachable from the latest tag, not just from
`master`'s tip.

## Golden rules

1. Regression test lives in the *upstream* repo's suite — a rasuvaeff-side
   test alone doesn't protect the fix from regressing there.
2. Full upstream CI matrix green before requesting review, including any
   OS/driver-specific jobs.
3. Never claim "merged and available" without checking for a tag past the
   merge commit — composer resolves tags, not `master`.
4. Update this skill after the *next* contribution — one data point isn't
   enough to know what's generic vs specific to `db-migration`.
