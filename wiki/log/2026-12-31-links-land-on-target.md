# Links to a section land in the right place

- Changed: pictures no longer load late (`loading="lazy"` removed in `poc_theme.py`)
- Why: the pictures are embedded in the page, so late loading saved nothing. They pushed the content down after the browser had jumped to a section. Links into module 01 landed about 2,000 pixels away from their target
- Tested: four links to sections in modules 01, 02 and 11, in headless Chromium with a window of 1440 by 900
- By: @erkerc, with Claude Code
