# Contributing

Thanks for improving Album Manager CLI.

## Setup

```bash
git clone https://github.com/Sousa99/album-manager-cli.git
cd album-manager-cli
uv sync
uv run pre-commit install
```

## Development workflow

1. Create a branch from `main`.
2. Make focused changes with tests.
3. Run the local quality checks (pre-commit also runs these):
   ```bash
   uv run ruff check .
   uv run ruff format --check .
   uv run mypy .
   uv run pytest
   ```
4. Open a pull request against `main` and make sure the PR quality checks pass.
5. Squash-merge with a Conventional Commit style PR title.

## Commit conventions

Releases and `CHANGELOG.md` are generated automatically from Conventional Commits.
Use clear commit messages and PR titles:

| Type | Release impact | Example |
| --- | --- | --- |
| `feat` | minor | `feat: add duplicate report` |
| `fix` | patch | `fix: avoid overwriting existing files` |
| `perf` | patch | `perf: hash files in larger chunks` |
| `feat!` or `BREAKING CHANGE:` | major | `feat!: remove legacy interactive mode` |
| `docs`, `style`, `refactor`, `test`, `build`, `ci`, `chore` | no release | `ci: add coverage artifact` |

Use scopes when useful, for example `fix(ledger): ...`.

## Tests and quality expectations

- Add or update tests for behavior changes.
- Keep mypy strict and Ruff checks passing.
- Prefer small, deterministic unit tests using `tmp_path` fixtures.
- Do not commit generated files such as `.coverage`, caches, or `dist/`.
- Keep copy operations non-destructive and never overwrite existing destination files.

## Release process

1. Push or squash-merge to `main`.
2. The quality workflow runs Ruff, mypy and pytest.
3. If quality passes, Python Semantic Release determines the next version from commits
   since the last tag, updates `pyproject.toml` and `CHANGELOG.md`, creates the tag and
   GitHub release, then builds and uploads distribution artifacts.
4. Do not edit `CHANGELOG.md` manually; release notes come from commit messages.

## Dependency updates

Dependabot opens grouped uv and GitHub Actions updates weekly. Non-major Dependabot PRs
auto-merge after required checks pass once auto-merge and branch protection are enabled
on the repository.

## Reporting security issues

Please follow [SECURITY.md](SECURITY.md) instead of opening a public issue for
vulnerabilities.
