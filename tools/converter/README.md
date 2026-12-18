# Edition converter (PDF → web page) — legacy

Since Dec 18 2026 editions are written directly as web pages
(`docs/rumble-report/edition-template.html`), so this is only needed to
re-convert one of the old 2026 PDF editions.

Turns a finished Rumble Report or Monday Night Sweat PDF into a native web page
for the News section. It reads the text, styles, cards, chips and logos out of
the PDF and rebuilds them in the site's own design (it's a redesign, not a copy
of the PDF layout).

- `seg.py` — reads text segments and their styles from the PDF
- `conv.py` — builds the layout tree (cards, chips, logo crops)
- `art.py` — renders that tree as site-styled HTML

Needs: `pip install pdfplumber pillow numpy` and `pdftoppm` (poppler-utils).

## Run (from the repo root)

```
mkdir -p /tmp/pdf && cp RumbleReport_wk15.pdf /tmp/pdf/w15.pdf
RR_PDF=/tmp/pdf python3 tools/converter/art.py w15     # writes rr/w15.html
RR_PDF=/tmp/pdf python3 tools/converter/art.py m15     # Monday Night Sweat → rr/m15.html
```

Environment variables (defaults in brackets): `RR_PDF` folder holding
`w<N>.pdf` / `m<N>.pdf` [`pdf`], `RR_OUT` output folder [`rr`], `RR_IMG` the
site's image folder [`img`].

Logo crops are written to `rr/logos/` as working files and matched against the
clean logos in `img/`; they aren't published. Don't commit `rr/logos/`.

After converting: check the page at phone width, run the character check
(every letter and number in the PDF must appear in the page), add the edition
to `ED` or `MNS` in index.html, then commit and push. See
`docs/rumble-report/instructions.md`, step 11.
