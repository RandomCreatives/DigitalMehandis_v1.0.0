# Code provenance

This document records the origin and reuse terms of code incorporated into Digital Mehandis. It supplements, and does not replace, `LICENSE` and third-party license notices.

## Digital Mehandis original code

The Digital Mehandis repository declares **GNU GPL version 3 or, at the recipient's option, any later version**. Existing copyright and license notices must be preserved.

## ET Detail / proposed structural components

**Status as of 2026-12-21: no ET Detail code has been imported into this repository or branch.**

A review copy of the Drive file `index.html` was downloaded for inspection:

- Drive file ID: `1pJN6hdEK8H5drttnm7tVE_3iCmiAxisb`
- Drive version: `3`
- Drive modified time: `2026-12-21T17:27:29.515Z`
- Drive-reported size: `3,243,445` bytes
- Drive-reported MD5: `c4cabcd06a17c14d686b438907eb57c4`
- Downloaded review-copy size: `3,246,630` bytes
- Downloaded review-copy MD5: `390e04f18f74d991291b33c146670062`
- Downloaded review-copy SHA-256: `b5e3a31e72452baaa2aebf2f8d5bcfc1315d4b22b9e647e12ec554a8252e4256`

The downloaded representation differs from the Drive metadata and contains preview/rewrite markers. A pristine source file and its hash must be obtained before any import.

### Conflicting reuse notices

The HTML title says **“ET Detail — Reinforcement Detailing Toolkit (Open Source Web)”**, but the embedded **ET Detail · Terms of Use** states:

> © 2026 Biruk A. All rights reserved in the original ET Detail software, artwork and documentation.

It also states that users may not copy, modify, redistribute, sublicense, or sell the software or accompanying materials without prior written permission, except as permitted by applicable law. The title alone is therefore not treated as a license grant.

The user stated in this chat on 2026-12-21: “you can work as needed to import the ET codes, I allow you to do that.” This records the user's stated permission, but does not yet establish that the user is Biruk A., is authorized by the copyright holder, or has granted a particular license.

### Required before any ET-derived import

Record all of the following before copying or adapting ET code:

- written confirmation from Biruk A. or an authorized representative granting reuse;
- the exact license or permission terms, including whether copying, modification, redistribution, and sublicensing are allowed;
- confirmation that those terms are compatible with Digital Mehandis's GPL-3.0-or-later distribution;
- a pristine source file or commit and its cryptographic hash;
- the specific components approved for extraction; and
- an inventory of third-party code, fonts, embedded PDFs, WebAssembly, templates, and other assets, with their own licenses and notices.

Third-party components remain under their own licenses and must not be relicensed as Digital Mehandis original code. If permission cannot be confirmed, any replacement must be implemented independently without copying ET expression, assets, or embedded data.

## Addendum 2026-12-21 — second Drive copy reviewed; clean-room beam POC

A newer Drive copy of `index.html` (file ID `1mm-lQn0VAbOvgkD_SGvJgsoQu3ngQCWu`,
Drive-reported size 3,243,487 bytes, MD5 `e84ceb26e2b5a3b89057c1518110f6e6`)
was downloaded for read-only review: 3,246,672 bytes, SHA-256
`59083431f49e8230f19ca6ddc25a3327bbbcf509280c21c1b4614e3c80db999e`, 26,425
lines, largest inline script 2,503,237 characters, and the largest script
fails `node --check` (`function undefined {`). Full assessment:
`docs/ET_STRUCTURAL_REVIEW.md`.

**Status remains: no ET Detail code has been imported.** To integrate the
Structural beam workflow without ET-derived code, Digital Mehandis now
contains an independent clean-room implementation
(`backend/app/utils/beam_detailing.py`, the BBS `beam-detailing` endpoints,
a `CLOSED_LINK` shape in the existing `BBSCalculator`, typed drawing/DXF
output via the project's existing `ezdxf` dependency, and the Beam Detailing
panel). It was written from the feature requirements and Digital Mehandis's
existing BBS and QS-review suggestion workflow only. It copies no ET expression,
identifiers, assets, embedded data, sample projects, or branding, and it does
not use ET's WebAssembly module or custom export writers. The permission
requirements above still apply in full before any ET-derived extraction.

## Addendum 2026-12-21 — ET ownership stated; componentwise adoption planned later

The user has stated in this project that ET Detail is also their project and
that the detailing system may be adopted into Digital Mehandis **later** —
component by component (member-aware detailing rules, readability/analysis
tables), clean-room style into the Digital Mehandis backend, feeding the
existing BBS → PENDING suggestion → QS review → BOQ pipeline. The standalone
ET HTML application will not be merged wholesale.

**Status remains: no ET Detail code has been imported.** Before any
ET-derived component is adopted, record: the exact license/permission terms
(compatible with Digital Mehandis's GPL-3.0-or-later distribution), a pristine
readable source with hash, and a third-party asset inventory — alongside the
academic/standards documents being collected in the project knowledge base
(`docs/KNOWLEDGE_BASE.md`, originals in Google Drive). Until then, ET-derived
requirements continue to be reimplemented independently (as with the beam
detailing POC and Building 3D v1), and ET's rules are treated as hypotheses to
validate against the knowledge-base sources and QS review.

## Import checklist

Every future imported component should add an entry containing:

| Field | Required record |
|---|---|
| Component | Name and purpose |
| Source | Repository, file, or other origin |
| Source revision | Commit hash, file hash, or version |
| Copyright holder | Person or organization holding the relevant rights |
| License | Exact license and version |
| Permission evidence | License text, contribution agreement, or other record |
| Modifications | Summary of changes made during import |
| Third-party assets | Separate inventory and applicable notices |

No ownership or permission statement should be added on behalf of a contributor without that contributor's confirmation.
