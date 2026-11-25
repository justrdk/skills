<p align="center">
  <img src="./assets/rubick-banner.jpg" alt="rubick — agent skills CLI for Cursor, Claude Code and Antigravity" width="760" />
</p>

# rubick

Interactive CLI to set up the GitHub CLI (`gh`) and install agent skills for **Cursor**, **Claude Code** and **Antigravity** (desktop + `agy` CLI).

## Quick start

```sh
npm install -g rubick-ai
rubick
```

*(Or run directly without installing globally: `npx rubick-ai`)*

## Menu options

- **`setup-user`** — checks that `gh` is installed (offering Homebrew/winget install when missing) and authenticates your GitHub account via `gh auth login`.
- **`install skills`** — choose any of **Cursor** (`~/.cursor/skills`), **Claude** (`~/.claude/skills`) and **Antigravity** (`~/.gemini/config/skills`, shared by the desktop app and the `agy` CLI), select the skills you want, and install or update them.

## Included skills

- **`deliver`** — end-to-end feature delivery from a ticket/issue URL or plain-text task (resolves & waits on dependencies, supports stacked PRs, plans in `handson` or runs unattended in `handsoff`, implements, reviews with a separate model, fixes findings, opens a PR, and drives CI green).
- **`github-pr-review`** — deep affected-system review of a GitHub PR with automatic approval on zero findings or optional inline review comments.
- **`make-pr-green`** — unattended PR finisher that resolves valid review comments, diagnoses failing CI checks, handles clean base merges, and pushes fixes until ready.
- **`review`** — read-only blast-radius code review used standalone (`/review`) or by `deliver`.
