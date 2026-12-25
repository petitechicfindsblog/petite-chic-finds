"""Attach the same locale router to all original URLs only after generation succeeds."""
import json
from pathlib import Path
paths=json.loads(Path('locale-pages.json').read_text())
for name in paths:
    p=Path(name); source=p.read_text()
    if 'src="/locale.js"' not in source:
        if '</body>' not in source.lower(): raise ValueError(f'No body closing tag: {name}')
        import re
        source=re.sub(r'</body>',r'<script src="/locale.js" defer></script></body>',source,count=1,flags=re.I)
        p.write_text(source)
robots=Path('robots.txt')
if robots.exists():
    value=robots.read_text()
    if 'sitemap-locales.xml' not in value:
        robots.write_text(value.rstrip()+'\nSitemap: https://petitechicfinds.com/sitemap-locales.xml\n')
