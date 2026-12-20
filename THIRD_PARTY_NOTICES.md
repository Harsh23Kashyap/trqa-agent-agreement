# Third-party notices

Software and assets that ship with the study site in `website/`. Each keeps its own licence.

## Code

- `website/public/assets/moments/moments.js`, `website/public/assets/moments/lib.js`, `website/public/assets/moments/pinned-chapters/moment.js` and `website/public/assets/moments/pinned-chapters/moment.css`: copied unchanged from tasteskill 2.5.1 (github.com/Leonxlnx/taste-skill, `skills/taste-skill/assets/moments/`), MIT License, Copyright (c) 2026 Leonxlnx. The licence text ships beside them as `website/public/assets/moments/LICENSE.txt`. They run the pinned method section.
- Vite 7.3.8 and TypeScript 5.9.3 (build tools, MIT and Apache 2.0), not shipped in the built site.

## Fonts

- Archivo (Omnibus-Type) through `@fontsource-variable/archivo` 5.3.1, SIL Open Font License 1.1.
- Source Serif 4 (Frank Griesshammer, Adobe) through `@fontsource-variable/source-serif-4` 5.3.2, SIL Open Font License 1.1.
- Both licences were read from the Google Fonts metadata (`ofl/archivo`, `ofl/sourceserif4`) on 9 Dec 2026; the font files are self-hosted in the build, with no runtime font request.

## Icons

- Interface icons (download, play, reset, theme, retry and disclosure chevrons) from Lucide (lucide-static 1.68.0), ISC License, inlined as SVG.

## Design method credits

- The unslop review (`website/UNSLOP_REVIEW.md`) follows unslop by Damir Sokolovsky (@heydamir, https://github.com/heydamir/unslop), CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. Its direction lines, nine passes, signs of slop and tokens were used as a method; no unslop text ships in the site.
- The slop-check rubric used in that review adapts unslop's signs (CC BY 4.0, as above).

## Data

- The site shows counts derived from the TRQA authors' released outputs (Hugging Face `mahtaa/trqa_experiments`, revision a95f566), for TRQA-Wiki1, TRQA-Wiki2 and TRQA-Ecommerce. The dataset card names no licence, so no per-question file is redistributed; only aggregate counts appear.
- `environment/table5-printed.json` holds the 75 numbers printed in TRQA Table 5 (Rafiee et al., arXiv:2603.18516v2, CC BY 4.0), copied from the arXiv source with attribution, so the formatting check can be rerun.
