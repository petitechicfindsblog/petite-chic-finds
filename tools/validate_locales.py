#!/usr/bin/env python3
"""Validate checked-in, edited localized pages; never generate or overwrite HTML."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from urllib.parse import urlsplit, unquote
import argparse, json, posixpath, re
from lxml import html, etree

LANGS=('es','en','fr','it','ko','zh-CN')
DOMAIN='https://petitechicfinds.com'
INVALID_COPY=re.compile(r'\[(?:es|en|fr|it|ko|zh-CN)\]\s|原始内容存档于|页面存档备份|宠物|애완\s*동물|\bpet fashion\b|\bmode animalière\b|\bmoda animale domestico\b|몸집이 작은 Chic 찾기|Petite Chic 찾기|小奇奇发现|小奇奇·芬奇|FINANZIAMENTO CHICATO PETITE|tetas del tobillo|\\fn黑体|\bpetitecricfinds\.com\b|\bpeitecriticfinds\.com\b',re.I)
def parse(p):return html.parse(str(p),parser=html.HTMLParser(encoding='utf-8')).getroot()
def text(e):return ' '.join(e.text_content().split())
def external(doc):
 return Counter((e.get('href'),e.get('target',''),e.get('rel','')) for e in doc.xpath('//a[@href]') if urlsplit(e.get('href')).netloc and urlsplit(e.get('href')).netloc not in ('petitechicfinds.com','www.petitechicfinds.com'))
def image(doc, page):
 def path(v):
  u=urlsplit(v)
  if u.netloc or u.scheme:return v
  return unquote(posixpath.normpath(u.path.lstrip('/') if u.path.startswith('/') else posixpath.join(posixpath.dirname(page),u.path)))
 return Counter(path(e.get('src')) for e in doc.xpath('//img[@src]'))
def monetization(doc):
 return Counter((e.tag,e.get('src',''),e.get('data-ad-client',''),e.get('data-ad-slot',''),e.get('data-ad-format',''),(e.text or '').strip()) for e in doc.xpath('//script[contains(@src,"adsbygoogle") or contains(text(),"adsbygoogle") or contains(@src,"googletagmanager") or contains(text(),"gtag(")]|//ins[contains(@class,"adsbygoogle")]'))
def indexed(doc,path):
 title=text(doc.xpath('//h1')[0])
 desc=doc.xpath('string(//meta[@name="description"]/@content)')
 tokens=' '.join(doc.xpath('//main//text()[not(ancestor::script or ancestor::style or ancestor::svg)]'))
 return {'href':path,'title':title,'description':desc,'keywords':' '.join(tokens.split())}
def validate(root,available_paths=None,require_review=False,write_search=False):
 errors=[];checks=0
 def check(ok,msg):
  nonlocal checks; checks+=1
  if not ok:errors.append(msg)
 def exists(path):return path in available_paths if available_paths is not None else (root/path).is_file()
 pages=json.loads((root/'locale-pages.json').read_text(encoding='utf8'))
 reviewed=json.loads((root/'locale-review.json').read_text(encoding='utf8'))
 check(set(pages)=={'index.html','contacto.html','politica-de-privacidad.html'}|{str(p.relative_to(root)) for p in (root/'articles').glob('*.html')},'Manifest differs from original page set')
 check(len(pages)==len(set(pages)),'Manifest contains duplicate paths')
 check(set(reviewed['original_sha256'])==set(pages),'Original fingerprints are incomplete')
 docs={}
 for path in pages:
  o=root/path
  check(o.is_file() and sha256(o.read_bytes()).hexdigest()==reviewed['original_sha256'].get(path),f'Original changed; review all translations of {path}')
  original=parse(o)
  for lang in LANGS:
   name=f'{lang}/{path}';p=root/name
   check(p.is_file(),f'Missing: {name}')
   if not p.is_file():continue
   d=parse(p);docs[name]=d
   check(d.get('lang')==lang,f'Incorrect lang: {name}')
   check(len(d.xpath('//h1'))==1,f'Expected one H1: {name}')
   check(len(d.xpath('//title'))==1 and 'Petite Chic Finds' in d.xpath('string(//title)'),f'Missing correct title/brand: {name}')
   check(bool(d.xpath('string(//meta[@name="description"]/@content)').strip()),f'Missing description: {name}')
   check(external(original)==external(d),f'Affiliate/external link or security attributes changed: {name}')
   check(image(original,path)==image(d,name),f'Image changed: {name}')
   check(monetization(original)==monetization(d),f'Advertising/analytics changed: {name}')
   check(d.xpath('//head/link[@rel="canonical"]/@href')==[f'{DOMAIN}/{name}'],f'Canonical mismatch: {name}')
   hreflang=d.xpath('//head/link[@rel="alternate"][@hreflang]')
   want={l:f'{DOMAIN}/{l}/{path}' for l in LANGS};want['x-default']=f'{DOMAIN}/es/{path}'
   check(len(hreflang)==7 and {a.get('hreflang'):a.get('href') for a in hreflang}==want,f'Hreflang mismatch: {name}')
   nav=d.xpath('//nav[contains(concat(" ",normalize-space(@class)," ")," pcf-locale ")]/a')
   check(len(nav)==6 and {a.get('hreflang'):a.get('href') for a in nav}=={l:f'/{l}/{path}' for l in LANGS} and [a.get('hreflang') for a in nav if a.get('aria-current')=='page']==[lang],f'Selector mismatch: {name}')
   check(d.xpath('//script[@src="/locale.js"]'),f'Locale script missing: {name}')
   visible=' '.join(d.xpath('//text()[not(ancestor::script or ancestor::style or ancestor::svg)]'))
   visible+=' '+' '.join(d.xpath('//@alt|//@aria-label|//@placeholder|//meta[@name="description"]/@content'))
   check(not INVALID_COPY.search(visible),f'Known translation/test error: {name}')
   if path=='politica-de-privacidad.html':check('petitechicfinds.com' in visible,f'Domain missing in privacy page: {name}')
 for name,d in docs.items():
  for el in d.xpath('//a[@href]|//img[@src]|//script[@src]|//link[@href]'):
   v=el.get('href') or el.get('src') or '';u=urlsplit(v)
   if u.netloc or u.scheme or not v or v.startswith('//'):continue
   dest=unquote(posixpath.normpath(u.path.lstrip('/') if u.path.startswith('/') else posixpath.join(posixpath.dirname(name),u.path))) if u.path else name
   if u.path.endswith('/'):dest=posixpath.join(dest,'index.html')
   check(exists(dest) or dest in docs,f'Missing local destination: {name} → {v}')
   if u.fragment and dest in docs:check(bool(docs[dest].xpath('//*[@id=$id or @name=$id]',id=unquote(u.fragment))),f'Missing anchor: {name} → {v}')
 for lang in LANGS:
  want=[indexed(docs[f'{lang}/{p}'],p) for p in pages if p.startswith('articles/') and f'{lang}/{p}' in docs]
  p=root/lang/'search-index.json'
  if write_search:p.write_text(json.dumps(want,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
  check(p.is_file() and json.loads(p.read_text(encoding='utf8'))==want,f'Stale/missing search index: {lang}')
 sm=etree.parse(str(root/'sitemap-locales.xml'))
 urls=sm.xpath('//*[local-name()="loc"]/text()')
 check(len(urls)==len(docs) and set(urls)=={f'{DOMAIN}/{n}' for n in docs},'Sitemap mismatch')
 # A content review is separate from technical validity; never pretend prose is approved merely because structure passes.
 pending=reviewed['pending_editorial_review']
 check(all(x in docs for x in pending),'Invalid pending-review entry')
 if require_review:check(not pending,f'Editorial review incomplete: {len(pending)} pages')
 print(f'{len(docs)} localized HTML pages; {checks} checks; {len(errors)} failures; {len(pending)} pages pending editorial review.')
 for e in errors:print('ERROR:',e)
 return errors
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('--root',type=Path,default=Path('.'))
 ap.add_argument('--available-paths',type=Path,help='Optional Git tree path inventory for a local partial checkout')
 ap.add_argument('--require-reviewed',action='store_true')
 ap.add_argument('--write-search-index',action='store_true',help='Explicitly rebuild only the search JSON files')
 args=ap.parse_args()
 paths=set(json.loads(args.available_paths.read_text())) if args.available_paths else None
 raise SystemExit(bool(validate(args.root,paths,args.require_reviewed,args.write_search_index)))
