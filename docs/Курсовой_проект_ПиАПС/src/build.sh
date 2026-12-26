#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 prepare.py
node note.js
node deck.js
node speech-doc.js
python3 fix.py note.docx
python3 ../../presentation/src/postprocess.py deck.pptx deck-animated.pptx --animations-only
mv deck-animated.pptx deck.pptx
python3 insert_tz.py
"${OFFICE:-soffice}" --headless --convert-to pdf note.docx
python3 paginate.py
"${OFFICE:-soffice}" --headless --convert-to pdf deck.pptx
"${OFFICE:-soffice}" --headless --convert-to pdf speech.docx
python3 verify.py
for ext in docx pdf; do cp "note.$ext" "../Пояснительная_записка_КП.$ext"; done
for ext in pptx pdf; do cp "deck.$ext" "../Презентация_КП.$ext"; done
for ext in docx pdf; do cp "speech.$ext" "../Речь_КП.$ext"; done
python3 package_sources.py
