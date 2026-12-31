# Third-party code, fonts and figures

No third-party library code or font file is copied into this repository.

## Build input: world-atlas 2.0.2

`docs/world.js` is generated from world-atlas, a packaging of Natural Earth (public domain).

```
Copyright 2013-2019 Michael Bostock

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

## Installed when the scripts run (not redistributed here)

| Package | Licence (from the package's own metadata or licence file) |
|---|---|
| requests | Apache-2.0 |
| pandas | BSD 3-Clause |
| openpyxl | MIT |
| jsonschema | MIT |
| PyYAML | MIT |
| pytest | MIT |
| d3-geo 3 (map build only) | ISC-style text, Copyright 2010-2026 Mike Bostock; parts Copyright 2008-2012 Charles Karney |
| topojson-client 3 (map build only) | ISC, Copyright 2012-2019 Michael Bostock |

GitHub Actions used by the workflows run on GitHub and are not redistributed.
actions/checkout and actions/setup-python are MIT; the other actions' licences are unread.

## Fonts and figures

The site and figures name system fonts (Helvetica Neue, Helvetica, Arial, Liberation Sans)
and embed none. Figures are drawn by this project's scripts; map figures use the Natural
Earth outlines above.
