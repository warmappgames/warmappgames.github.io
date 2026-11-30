# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

WarmApp Games' public website (https://warmappgames.github.io) — game pages, about, privacy policy / terms for app-store listings, and `app-ads.txt`. It is a content-customized fork of [daattali/beautiful-jekyll](https://github.com/daattali/beautiful-jekyll) (theme v6.0.1), served by GitHub Pages directly from `master`.

## Build, deploy, verify

Use Ruby 3.3 to match CI. Run `bundle install && bundle exec appraisal install`, then `JEKYLL_ENV=production bundle exec appraisal jekyll build --future` to build with the repository's Jekyll 3 and 4 appraisals. macOS system Ruby 2.6 is too old. Ruby 3.4 requires gems such as `bigdecimal` that Ruby 3.3 provides by default.

GitHub Pages builds the site from `master`. **Every push to `master` deploys the live site.**

Verification after a push:

```bash
gh run list --repo warmappgames/warmappgames.github.io --limit 3   # pages-build-deployment must succeed
curl -s -o /dev/null -w "%{http_code}\n" https://warmappgames.github.io/
```

The "github-pages gem can't satisfy your Gemfile" warning in the Pages build log is expected and harmless — Pages ignores the Gemfile and uses its pinned Jekyll. If Docker's daemon is running, a local smoke build is possible with a `ruby:3.3` container (`bundle install && bundle exec jekyll build`), matching the CI workflow's Ruby.

Before pushing, cheap local checks: `ruby -ryaml -e 'YAML.load_file("_config.yml")'` and eyeballing Liquid tag balance in changed layouts.

## Git specifics

- Pushing: the macOS keychain returns the `rus89` GitHub account, which has **no write access** (plain `git push` → 403). `rus89` is also gh's default active account (Milan uses it elsewhere). Switch to `warmappgames` for the push, then switch back:
  ```bash
  gh auth switch --user warmappgames
  git -c credential.helper= -c credential.helper='!gh auth git-credential' push origin master
  gh auth switch --user rus89
  ```
- Milan pushes directly to `master` in this repo (no PR flow) — remember each push is a production deploy.
- If a PR is ever needed: `gh pr create` here defaults to targeting the parent repo (daattali/beautiful-jekyll). Always pass `--repo warmappgames/warmappgames.github.io`.

## Sync Beautiful Jekyll

[Check Beautiful Jekyll upstream](https://github.com/warmappgames/warmappgames.github.io/actions/workflows/beautiful-jekyll-sync.yml) runs Mondays at 07:23 UTC. Use **Run workflow** on the same page to check immediately. It opens at most one review PR from the upstream branch when commits are missing. GitHub may request approval before running checks on that PR.

Review the current upstream changes and CI results before merging. Use **Create a merge commit** so later checks can see the upstream commits in this fork's history. Merging into `master` deploys the site. GitHub can disable the schedule after 60 days without activity. Re-enable it from the workflow page as needed.

For a local sync or to resolve conflicts, start from an up-to-date `master` with a clean working tree:

```bash
git switch master
git pull --ff-only origin master
git fetch upstream master
git switch -c codex/sync-beautiful-jekyll
git merge upstream/master
```

Keep the WarmApp-specific settings in `_config.yml` when resolving conflicts. Run the build checks above before merging the task branch.

## Architecture: theme vs. content

The split that keeps upstream merges nearly conflict-free:

- **Theme internals** (the original layouts, includes, styles, scripts, `feed.xml`, `tags.html`, and root `404.html`) are upstream's code. Keep them pristine. The legacy `_layouts/home.html` has an existing customization to hide the post list.
- **Site content** is everything WarmApp-specific: `_config.yml` values, `index.html`, `aboutme.md`, `content/pages/*.md` (privacy/terms), `app-ads.txt`, `assets/img/` (logos, covers, screenshots).

Key mechanisms that span files:

- **Studio pages**: `index.html` uses `_layouts/studio.html`, which provides the shared navigation and footer. About, privacy, terms, and the active 404 page use `_layouts/studio-page.html`, which extends the studio layout. All use `assets/css/studio.css`. Update the game's store URL and screenshots in `index.html` front matter.
- **Legacy theme content**: The demo `_posts/` and upstream `404.html` are excluded from the published site. `content/pages/not-found.html` supplies the active `/404.html`. Keep the current privacy and terms permalinks and the root `app-ads.txt` route for app-store and ad integrations.
- **Config toggles**: `title-on-all-pages`, `post_search`, and `edit_page_button` are deliberately `false` to keep the site's pre-v6 appearance. `share-links-active` has no email option (never existed in the theme).
- **Root `.md` files are published as pages** by Jekyll. `JOURNAL.md` and `CLAUDE.md` are in `_config.yml`'s `exclude` list; any new non-site file at the root must be added there too.
- Page front-matter parameters (`cover-img`, `readtime`, `thumbnail-img`, …) are documented in the upstream `README.md` under "Supported parameters".

## Journal

`JOURNAL.md` at the root is the project journal (per Milan's global rules): read it at session start, append insights and decisions, commit entries. It is excluded from the published site.
