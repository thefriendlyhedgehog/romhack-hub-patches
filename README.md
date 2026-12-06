# ROMHack Hub Private Patch Mirror

Private patch-only mirror (`patches/*.bps`, `.ups`, `.ips`, `.xdelta`, `.zip`) for **ROMHack Hub** on Nintendo Switch 2.

> **Legal Notice:** This repository hosts **patch files only** — never copyrighted base ROMs. `.gitignore` blocks `.gba`, `.gbc`, `.gb`, and `.nds` files as a safety guard.

## Adding Patches

1. Check [PATCH_CHECKLIST.md](PATCH_CHECKLIST.md) for the remaining hacks and their upstream pages.
2. Drop the downloaded legal patch file (`.bps`, `.ups`, `.ips`, `.xdelta`, or patch `.zip`) into `patches/` using the suggested filename (e.g. `patches/hack-unbound.ups`).
3. Rebuild `patches.json` and update the checklist:
   ```bash
   python3 build_mirror.py
   git add patches patches.json PATCH_CHECKLIST.md
   git commit -m "Add patches"
   git push
   ```

## Pointing Switch 2 ROMHack Hub at This Private Repo

1. On GitHub, create a **Fine-Grained Personal Access Token** (`Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens`) scoped **only** to `thefriendlyhedgehog/romhack-hub-patches` with **Repository permissions -> Contents: Read-only**.
2. Create `sdmc:/switch/romhack-hub/config.json` on your Switch 2 SD card:
   ```json
   {
     "catalog_url": "https://raw.githubusercontent.com/thefriendlyhedgehog/romhack-hub-patches/main/patches.json",
     "catalog_token": "github_pat_YOUR_READ_ONLY_TOKEN_HERE"
   }
   ```
3. Launch **ROMHack Hub** (or press **Y** to refresh) — every mirrored patch becomes a 1-click in-app download!
