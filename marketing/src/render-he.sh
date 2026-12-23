#!/bin/bash
cd "$(dirname "$0")/.." && mkdir -p previews-he
google-chrome --headless=new --no-sandbox --disable-gpu --no-pdf-header-footer --virtual-time-budget=5000 --print-to-pdf=LUNACADE-brochure-he.pdf file://$PWD/src/brochure-he.html 2>/dev/null
rm -f previews-he/*.png; pdftoppm -png -r 100 LUNACADE-brochure-he.pdf previews-he/page
pdfinfo LUNACADE-brochure-he.pdf | grep Pages; pdffonts LUNACADE-brochure-he.pdf | awk 'NR>2{print $1}' | sed 's/^......+//' | sort -u
