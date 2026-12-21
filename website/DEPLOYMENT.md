# Release the application and its source downloads

Vite cleans `dist/` on every build. The study links to `source/index.html`, so deploy only after rebuilding the source downloads as well. The source packager is included in this repository. From the repository root, after `npm run build` in `website/` and after committing the release source:

```bash
source_stage="$(mktemp -d)"
source_archives="$(mktemp -d)"
git archive HEAD | tar -x -C "$source_stage"
python3 scripts/package_source_downloads.py \
  --source-dir "$source_stage" \
  --archive-dir "$source_archives" \
  --output-dir website/dist/source \
  --slug trqa-agent-agreement \
  --title "Agreement on TRQA"
```

The complete ZIP contains the tracked source and saved evidence at that commit. The compact ZIP lists omitted screenshots and resampling arrays. The part manifest and assembly script check sizes and hashes. Installed environments, untracked files and private working notes are outside the Git archive. Keep both the application checks and actual source-download checks in release verification. Running Vite again requires packaging again.
