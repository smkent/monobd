---
title: One time setup
icon: lucide/package-plus
---

# One time setup

These steps only need to be completed once after the project is first created.

## GitHub repository

[Settings → General][repo-settings]:

**Releases**

- [x] Enable release immutability

**Pull Requests**

- [x] Allow merge commits
- [x] Allow squash merging
- [ ] Allow rebase merging
- [x] Automatically delete head branches

[Settings → Branches][repo-settings-branches] → Add branch protection rule
for the Default branch (`main`):

- [x] Restrict deletions
- [x] Require a pull request before merging
- [x] Block force pushes

[Issues → Labels][repo-labels] → Add label:

- Name: **breaking**
- Description: **Breaking change**
- Color: **#b60205** (or click the top left red color in the input popup)

!!! tip "Pull requests labeled `breaking` appear first in release notes"

## Renovate

Ensure the [Renovate app][renovate] is installed on your account, then
enable it for `smkent/monobd`.

## GitHub Pages

[Settings → Pages][repo-settings-pages] → Source → GitHub Actions

[renovate]: https://github.com/apps/renovate
[repo-labels]: https://github.com/smkent/monobd/labels
[repo-settings]: https://github.com/smkent/monobd/settings
[repo-settings-branches]: https://github.com/smkent/monobd/settings/branches
[repo-settings-pages]: https://github.com/smkent/monobd/settings/pages
