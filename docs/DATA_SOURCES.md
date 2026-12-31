# Data sources and limitations

Six compact Jotun product records were transcribed as concise factual summaries from the official sources in `data/source_manifest.csv` on 2026-12-31. The linked pages and sheet remain with Jotun; no third-party PDFs are redistributed. The older Fenomastic Wonderwall sheet is dated 2023-06-06 and should be reconfirmed before purchase. For Eterna and ColourLast Matt, the consumer pages label coverage as `sq/m` without expressly saying per litre; the CSV retains the displayed figures but the calculator deliberately excludes them. Empty CSV fields mean unavailable or unverified, never zero.

Only Wonderwall has verified Egypt package sizes and an explicit m²/L range in this dataset. Its 7.6–12.7 m²/L theoretical range is from the sheet, so the calculator shows conservative and optimistic quantities. The demonstration price file is entirely synthetic. It does not represent current prices, stock or real inventory. No product color availability, including beige, is guaranteed by these records.

The painting guide, FAQ and store policies were written for this project as general educational guidance. Product-specific application and safety decisions should follow each manufacturer's current sheet.

Arabic product-name aliases in `src/rag.py` are project-authored search terms, not manufacturer claims or verified Arabic trade names. The `features` field is a concise summary of statements on each linked official page or sheet.
