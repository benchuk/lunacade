#!/bin/bash
cd "$(dirname "$0")/.."
google-chrome --headless=new --no-sandbox --disable-gpu --no-pdf-header-footer --virtual-time-budget=5000 --print-to-pdf=LUNACADE-brochure.pdf file://$PWD/src/brochure.html 2>/dev/null
rm -f previews/*.png
pdftoppm -png -r 100 LUNACADE-brochure.pdf previews/page
pdfinfo LUNACADE-brochure.pdf | grep -E "Pages|Page size"
pdffonts LUNACADE-brochure.pdf
