#!/bin/sh
# Export du rapport en PDF (pandoc + XeLaTeX). Lancer depuis le dossier report/.
pandoc rapport.md -o rapport.pdf --pdf-engine=xelatex --resource-path=. \
  -V geometry:margin=2cm -V fontsize=11pt -V mainfont="Liberation Serif" \
  -V sansfont="Liberation Sans" -V monofont="DejaVu Sans Mono" -V lang=fr \
  -V colorlinks=true
