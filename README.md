<p align="center">
  <img src="./assets/rubick-banner.jpg" alt="rubick — agent skills CLI for Cursor, Claude Code and Antigravity" width="760" />
</p>

# rubick

Interactive CLI to set up the GitHub CLI (`gh`) and install agent skills for **Cursor**, **Claude Code** and **Antigravity** (desktop + `agy` CLI).

## Quick start

Requires **Node.js `>= 18`**. Clone the repository, install dependencies, and run the CLI:

```sh
git clone https://github.com/justrdk/skills.git
cd skills
npm install
node ./bin/rubick.mjs
```

You can also jump directly to a command:

```sh
node ./bin/rubick.mjs setup-user   # check/install & authenticate gh
node ./bin/rubick.mjs install      # install skills for Cursor, Claude Code, or Antigravity
```

*(Optional: run `npm link` inside the repo if you want to invoke `rubick` globally from your local checkout.)*

## Menu options

- **`setup-user`** — checks that `gh` is installed (offering Homebrew/winget install when missing) and authenticates your GitHub account via `gh auth login`.
- **`install skills`** — choose any of **Cursor** (`~/.cursor/skills`), **Claude** (`~/.claude/skills`) and **Antigravity** (`~/.gemini/config/skills`, shared by the desktop app and the `agy` CLI), select the skills you want, and install or update them.

## Included skills

- **`deliver`** — end-to-end feature delivery from a ticket/issue URL or plain-text task (resolves & waits on dependencies, supports stacked PRs, drafts and independently reviews a plan in both `handson` and `handsoff`, asks for approval only in `handson`, implements, reviews the code with a separate model, fixes findings, opens a PR, and drives CI green).
- **`swarm-deliver`** — Antigravity-native swarm variant of `deliver` with pinned per-role models (Neon, Hydrogen, Carbon) for exploration, plan review, implementation, code review, fixing, and CI green-driving.
- **`github-pr-review`** — deep affected-system review of a GitHub PR with automatic approval on zero findings or optional inline review comments.
- **`make-pr-green`** — unattended PR finisher that resolves valid review comments, diagnoses failing CI checks, handles clean base merges, and pushes fixes until ready.
- **`review`** — read-only blast-radius code review used standalone (`/review`) or by `deliver`.
- **`promo-video`** — animated vertical promo videos (Reels, Stories, ads) for any product: neural voiceover, motion graphics, real footage on a 3D laptop or phone, captions and synthesized music, styled by a `video-brand/` kit kept in each app's repo. Needs Python 3.12 (or `uv`).
