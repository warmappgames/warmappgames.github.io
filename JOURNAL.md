# Journal

## 2026-08-07 — Sync fork with upstream beautiful-jekyll

- Fork had diverged from daattali/beautiful-jekyll at Dec 2020 (merge base 610af68): 24 ahead / 158 behind.
- Merged upstream/master (theme v6.0.1) into branch `sync-upstream`. Only 2 real conflicts:
  - `_config.yml`: took upstream's reorganized file, re-applied WarmApp Games values (title, author, navbar, Logo.png avatar, socials, rss-description, timezone Europe/Belgrade). Set new features `title-on-all-pages`, `post_search`, `edit_page_button` to false to keep the site visually unchanged — Milan can enable each with one line.
  - `_layouts/home.html`: the old hack hid the posts list by wrapping it in an HTML comment. Upstream's new markup contains nested `<!-- role="list" -->` comments which would break the outer comment (HTML comments don't nest) and make the posts list render. Replaced the wrapper with Liquid `{% comment %}...{% endcomment %}` — same intent (home shows only index.html content), correct mechanics.
- `share-links-active: email: true` (added 2021) was dropped: neither the old nor new theme's social-share.html ever supported an email option — it was always a no-op.
- `readtime: true` on privacy-policy/terms pages still supported in v6 (used by `_includes/header.html`).
- Local build verification impossible: system Ruby 2.6 too old (ffi needs ≥ 3.0), no rbenv/asdf/brew ruby, Docker daemon down. Verification plan: upstream's CI workflow (`.github/workflows/ci.yml`, Ruby 3.3) builds the site on every push.
- Push initially blocked: keychain + gh only had GitHub account `rus89` (no write access, 403). Milan added the warmappgames account to gh and skipped the PR: merged sync-upstream to master locally (fast-forward) and pushed directly. Push needs a one-off credential override because osxkeychain still returns rus89 first: `git -c credential.helper= -c credential.helper='!gh auth git-credential' push origin master` with warmappgames as gh's active account.
- Verified after push: Pages build succeeded, fork shows 0 behind / 26 ahead of upstream, live home page serves the new theme with no posts list, navbar/carousel intact, policy pages 200 (via normal trailing-slash 301).

## 2026-11-30 — WarmApp Games site redesign

- Built the homepage around Tunnel Rush Mania and its Google Play listing. Reused the game's art and encoded the screenshot gallery as WebP.
- Added the shared studio layout, game support link, public studio profile, and branded 404. Excluded theme demo posts from the build.
- Based the work on the latest remote `master` to retain the September 2026 policy text, the current `app-ads.txt`, and Google site verification. The public legal routes keep their original permalinks.

## 2026-11-30 — Beautiful Jekyll upstream checks

- Fetched `daattali/beautiful-jekyll` at `7286eb8`. The only missing commit removes an inactive sponsor from the upstream README.
- Added a weekly and on-demand upstream check. It opens one pull request for review and leaves the production merge to a maintainer. Keep upstream ancestry by merging with a merge commit.

## 2026-11-30 — Production checks after Pages deploys

- GitHub Pages publishes from the root of `master`. Its registered workflow name is `pages-build-deployment`. The production check listens for successful completion of that workflow on `master`.
- The check makes live GET requests for the homepage, both legal pages, `app-ads.txt` and a missing URL. It verifies the branded 404 and compares the served ads file with the deployed commit. GitHub Actions annotates every failure with the requested URL and observed response.

## 2026-11-30 — app-ads.txt validation

- Beautiful Jekyll CI checks `app-ads.txt` when the file or its validation changes. Malformed records and exact duplicates fail the check. Capitalization-only matches get line-numbered review warnings because account identifiers can be case-sensitive.
- The baseline contains 169 seller records, zero exact duplicates, and nine capitalization-only groups. The published seller records were kept as supplied.

## 2026-11-30 — Confirmed app-ads.txt seller spellings

- Kept the seven exact seller IDs listed in the Media.net, The MediaGrid, and Sharethrough registries and removed their lowercase alternatives.
- Kept both spellings of Media.net `8cu675n41` / `8CU675N41` and TripleLift `14705-eb` / `14705-EB` pending partner confirmation. Neither pair matched the corresponding seller registry.

## 2026-12-01 — Check the generated site in CI

- Build the Jekyll 3 and 4 appraisals in separate directories. Check each generated homepage, both legal pages, the studio stylesheet, and local homepage image sources before uploading the Jekyll 4 artifact.

## 2026-12-01 — Production and ads validator review fixes

- Check the triggering Pages deployment's state before probing and again before publishing any failure. An inactive deployment gets a skip message. Current deployments retain the original probe results.
- Reject all-numeric final domain labels in `app-ads.txt`. Numeric labels earlier in a domain and seller account capitalization remain valid.
