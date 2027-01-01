# Releasing gridcape

Steps only you can do, in order. Each one says how to check that it worked. Steps 1 to 5 are
done once. For later releases only steps 6 and 7 are needed.

## 0. Put everything on `main` and push it

Local `main` has commits that GitHub doesn't have yet ("Add the web page", and the release
preparation branch).

```sh
git switch main
git merge --ff-only sleepytoken/2026-12-31-get-gridcape-ready-to-release-as-v0-1-0
uv run ruff check && uv run pytest
git push origin main
```

Check: the Tests workflow passes on GitHub (Actions tab).

## 1. Make the repository public

GitHub Pages and deployment environments on a free account need a public repository.

1. First look through what will become public: `git log --stat` on `main`. There should be no
   keys, passwords or private files in any commit, because making the repo public shows the
   whole history.
2. On GitHub: Settings > General > Danger Zone > Change visibility > Make public.

Check: open <https://github.com/CRB112/gridcape> in a private browser window.

## 2. Turn on GitHub Pages and publish the web page

1. Settings > Pages > Build and deployment > Source: **GitHub Actions**.
2. Actions > Pages > Run workflow, on `main`. It installs the browser compiler, builds `web/`,
   runs the tests, and deploys only if they pass. It takes several minutes the first time.

Check: <https://crb112.github.io/gridcape/> shows the map, and the line under it says "Your
browser calculated 24,341 points". The README's screenshot link also works now.

## 3. Create a PyPI account

1. Register at <https://pypi.org/account/register/> and confirm your email.
2. Turn on two-factor authentication (PyPI requires it to publish). Save the recovery codes.
3. Check that the name is free: <https://pypi.org/project/gridcape/> should say "Not Found".
   If it is taken, stop here: the name in `pyproject.toml` has to change first.

## 4. Add gridcape as a trusted publisher on PyPI

This lets the Release workflow upload to PyPI without a password or token stored anywhere.

At <https://pypi.org/manage/account/publishing/>, under "Add a new pending publisher", pick
GitHub and fill in exactly:

| Field | Value |
|---|---|
| PyPI Project Name | `gridcape` |
| Owner | `CRB112` |
| Repository name | `gridcape` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

Check: it is listed under "Pending publishers".

## 5. Create the `pypi` environment on GitHub

Settings > Environments > New environment, name `pypi`. Recommended: tick "Required reviewers"
and add yourself, so every upload waits for your click.

## 6. Test the release build without publishing

Actions > Release > Run workflow, on `main`. This builds the wheels (Linux, macOS, Windows)
and the source package, but the publish job is skipped.

Check: the run is green and its Artifacts list `wheels-ubuntu-latest`, `wheels-macos-latest`,
`wheels-windows-latest` and `source`. The macOS and Windows wheels have never been built
before, so this is the first time they are tested.

## 7. Tag v0.1.0 and publish

The tag must match `version` in `pyproject.toml` (now `0.1.0`). The workflow stops before
uploading if they disagree, because a version on PyPI can never be replaced.

```sh
git switch main && git pull
grep '^version' pyproject.toml          # must say 0.1.0
git tag -a v0.1.0 -m "gridcape 0.1.0"
git push origin v0.1.0
gh release create v0.1.0 --title "gridcape 0.1.0" --notes "First release."
```

Publishing the GitHub release starts the Release workflow. If you added a required reviewer,
open the run and approve the `pypi` job.

Check, once it is green:

```sh
uv run --no-project --with gridcape==0.1.0 python -c "import gridcape; print(gridcape.cape_cin([100000, 50000], [300, 260], [290, 240]))"
```

and <https://pypi.org/project/gridcape/> shows the README.

## After the release

Change `version` in `pyproject.toml` to `0.2.0.dev0`, run `uv lock`, and commit, so later
builds are not mistaken for 0.1.0.
