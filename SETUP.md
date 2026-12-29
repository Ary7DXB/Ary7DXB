# Install the Mission Control profile

This package contains a complete GitHub profile README, its local visual assets, an original arcade animation and an optional daily GitHub Actions refresh. The current launch assets use the real public calendar observed on 29 December 2026. No external image service is needed.

## Option 1: GitHub Desktop or Git

1. Clone your existing public profile repository: https://github.com/Ary7DXB/Ary7DXB
2. Back up your current README (or create a branch).
3. Copy the contents of this package into the root of the clone, including README.md, assets/, data/, scripts/, requirements.txt, .gitignore and .github/workflows/refresh-profile.yml. Merge any existing .gitignore entries instead of deleting them.
4. Commit and push the changes to the repository's default branch.
5. Open https://github.com/Ary7DXB to review the result.

The profile README must reside in the public repository with the same name as your GitHub username. Do not upload the ZIP itself or place the contents inside an extra nested directory.

## Option 2: GitHub web interface

Extract the ZIP, open your profile repository, and use Add file > Upload files for README.md, assets/, data/, scripts/, requirements.txt and SETUP.md. Retain all the folder names. Hidden .github directories may be omitted by Finder or a browser upload; if that happens, use Add file > Create new file, type .github/workflows/refresh-profile.yml as the filename, and paste the exact workflow content. Commit to your default branch.

## Enable the optional live refresh

1. Open the profile repository's Actions tab and enable workflows if prompted.
2. Select **Refresh Mission Control**, then **Run workflow** on the default branch.
3. Verify the job finishes successfully and the generated activity files are updated. The job is also scheduled daily at 04:17 UTC. GitHub may delay or pause schedules for inactive repositories.
4. If the commit step fails because the default branch blocks the Actions bot from pushing, keep your security settings intact. You can use the generated visuals as a static snapshot or adapt the workflow to your protected-branch review process.

The workflow uses the repository-scoped GITHUB_TOKEN, with contents: write so the bot can commit only the generated assets and snapshot. It first attempts the official GraphQL API, then falls back to the public calendar when unavailable. It fails without replacing data if exact calendar counts cannot be recovered. No personal access token, external stats service or credential setup is necessary. It does not publish private repository names or create artificial activity under your identity.

The animation is a GIF, not an interactive game. Your real active days become original signal drones; the visible signal count is a contribution total, not a game score. GitHub's README renderer does not run custom JavaScript or embedded game logic. Initial assets work as soon as you upload the package, even if Actions is disabled.

## Customise later

- Edit README.md to revise the bio, contacts, technology stack or project descriptions.
- Edit scripts/render_profile.py and run the full renderer to change the header and project visuals.
- Use the refresh workflow or manually run the following from the repo root:

```bash
python -m pip install -r requirements.txt
python scripts/fetch_activity.py
python scripts/render_profile.py
```

If a local fetch fails, the validated existing snapshot is left untouched. The renderer requires DejaVu Sans Mono (Linux) or Menlo (macOS).

## Suggested profile bio (GitHub sidebar)

Final-year CS student | AI/ML & intelligent robotics | Building practical software with a human-centred mindset.

## Recommended pinned repositories

- game-data-ml-benchmark
- tmaze-controller-benchmark
- dual-arm-neural-ik
- plytica-chess-analytics
- yahtzee-desktop
- Computer_Science_Universe-Portfolio

All linked repositories were checked on your public profile. Your LinkedIn is linked using the supplied URL; no personal email is exposed.
