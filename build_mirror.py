#!/usr/bin/env python3
"""Scan patches/ in this private mirror repo, build patches.json, and update PATCH_CHECKLIST.md."""

import argparse
import datetime
import json
import os
import re
import urllib.parse
from pathlib import Path

REPO_OWNER = "thefriendlyhedgehog"
REPO_NAME = "romhack-hub-patches"
REPO_BRANCH = "main"
ALLOWED_EXTS = (".bps", ".ups", ".ips", ".xdelta", ".xdelta3", ".vcdiff", ".zip")


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def match_local_patch(entry: dict, patch_files: list[Path]) -> Path | None:
    eid = entry.get("id", "").lower()
    eid_short = eid[5:] if eid.startswith("hack-") else eid
    hint = (entry.get("patch_hint") or "").lower()
    title_slug = slugify(entry.get("title", ""))

    # 1. Exact ID prefix match (e.g. hack-unbound.ups or unbound.ups)
    for pf in patch_files:
        stem = pf.stem.lower()
        if stem == eid or stem == eid_short:
            return pf

    # 2. Substring match on hint, eid_short, or title slug (skip files explicitly named hack-<other-id>)
    for pf in patch_files:
        stem = pf.stem.lower()
        if stem.startswith("hack-") and stem != eid:
            continue
        s = slugify(pf.stem)
        if hint and len(slugify(hint)) >= 7 and slugify(hint) in s:
            return pf
        if eid_short and slugify(eid_short) in s:
            return pf
        if title_slug and len(title_slug) >= 8 and title_slug in s:
            return pf
    return None


def main() -> int:
    repo_dir = Path(__file__).resolve().parent
    default_base = repo_dir.parent / "romhack-hub" / "catalog" / "patches.json"

    parser = argparse.ArgumentParser(description="Build private mirror patches.json & checklist")
    parser.add_argument("--base-catalog", type=Path, default=default_base)
    parser.add_argument("--owner", default=REPO_OWNER)
    parser.add_argument("--repo", default=REPO_NAME)
    parser.add_argument("--branch", default=REPO_BRANCH)
    args = parser.parse_args()

    with args.base_catalog.open("r", encoding="utf-8") as fh:
        catalog = json.load(fh)

    patches_dir = repo_dir / "patches"
    patches_dir.mkdir(exist_ok=True)
    local_files = sorted(
        p for p in patches_dir.iterdir()
        if p.is_file() and p.suffix.lower() in ALLOWED_EXTS
    )

    mirrored = 0
    needed: list[dict] = []
    ready: list[dict] = []

    for entry in catalog.get("patches", []):
        found = match_local_patch(entry, local_files)
        if found:
            quoted = urllib.parse.quote(found.name)
            entry["download_url"] = (
                f"https://raw.githubusercontent.com/{args.owner}/{args.repo}/{args.branch}/patches/{quoted}"
            )
            entry["size_bytes"] = found.stat().st_size
            ext = found.suffix.lower().lstrip(".")
            entry["patch_type"] = "xdelta" if ext in ("xdelta3", "vcdiff") else ext
            entry["_source"] = f"Mirror (`patches/{found.name}`)"
            mirrored += 1
            ready.append(entry)
        elif entry.get("download_url"):
            entry["_source"] = "Upstream GitHub"
            ready.append(entry)
        else:
            needed.append(entry)

    catalog["generated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_patches = []
    for entry in catalog.get("patches", []):
        clean = {k: v for k, v in entry.items() if not k.startswith("_")}
        out_patches.append(clean)
    out_patches.sort(key=lambda p: (0 if p.get("download_url") else 1, p.get("title", "").lower()))
    catalog["patches"] = out_patches

    out_json = repo_dir / "patches.json"
    with out_json.open("w", encoding="utf-8") as fh:
        json.dump(catalog, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    # Write running checklist
    lines = [
        "# ROMHack Hub Private Mirror — Patch Checklist",
        "",
        f"Updated: `{catalog['generated_at']}`  ",
        f"**Direct 1-Click Downloads:** `{len(ready)}` / `{len(out_patches)}` "
        f"(`{mirrored}` mirrored here + `{len(ready) - mirrored}` upstream GitHub)  ",
        f"**Still Needed in `patches/`:** `{len(needed)}`",
        "",
        "## Needed Patches (Drop into `patches/` then run `python3 build_mirror.py`)",
        "",
        "Save each legal patch file (`.bps`, `.ups`, `.ips`, `.xdelta`, or `.zip` containing the patch) into `patches/` using the suggested filename below (do **not** commit copyrighted ROMs):",
        "",
        "| Done | Hack | System | Suggested Filename | Base ROM (CRC32) | Upstream Page |",
        "| :---: | :--- | :---: | :--- | :--- | :--- |",
    ]
    for e in sorted(needed, key=lambda x: (x.get("system", ""), x.get("title", "").lower())):
        ext = e.get("patch_type", "bps").lower()
        if ext not in ("bps", "ups", "ips", "xdelta", "zip"):
            ext = "bps"
        suggested = f"{e['id']}.{ext}"
        url = e.get("fallback_page_url", "")
        link = f"[Link]({url})" if url else "-"
        base_str = f"{e.get('base_rom_label', e.get('base_rom', ''))} (`{e.get('base_crc32', '')}`)"
        lines.append(
            f"| [ ] | **{e['title']}** | `{e.get('system', '').upper()}` | `{suggested}` | {base_str} | {link} |"
        )

    lines.extend([
        "",
        "## Already 1-Click Ready",
        "",
        "| Done | Hack | System | Source |",
        "| :---: | :--- | :---: | :--- |",
    ])
    for e in sorted(ready, key=lambda x: x.get("title", "").lower()):
        lines.append(
            f"| [x] | {e['title']} | `{e.get('system', '').upper()}` | {e.get('_source', 'Upstream GitHub')} |"
        )

    checklist_path = repo_dir / "PATCH_CHECKLIST.md"
    checklist_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ok] patches.json updated ({len(ready)} direct, {len(needed)} needed) + PATCH_CHECKLIST.md regenerated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
