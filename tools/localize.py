#!/usr/bin/env python3
"""The translations are maintained as checked-in HTML.

The former machine-translation pipeline was retired because context-free
translation corrupted fashion terms and the site's name/domain. Do not
regenerate or overwrite reviewed pages automatically.
Use tools/validate_locales.py for validation and, after edits, use
--write-search-index to update only the local search JSON.
"""
import sys
if __name__=='__main__':
    sys.exit('Automatic translation is retired. Edit localized HTML, then run tools/validate_locales.py.')
