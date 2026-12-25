#!/usr/bin/env python3
"""Generate static language-specific HTML without changing products, pictures or link destinations.
Use --check to exercise the generator without downloading models; never publish check output.
"""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import argparse, json, posixpath, re, sys
from urllib.parse import urlsplit, urlunsplit
from lxml import html, etree

LANGS = {'es':'Español','en':'English','fr':'Français','it':'Italiano','ko':'한국어','zh-CN':'简体中文'}
LABELS = {'es':'Idioma','en':'Language','fr':'Langue','it':'Lingua','ko':'언어','zh-CN':'语言'}
DOMAIN='https://petitechicfinds.com'
EXCLUDED={'script','style','svg','noscript','template','iframe'}
MODEL_CODES={'zh-CN':'zh'}
SKIP = re.compile(r'^(?:[\s\d\W]+|https?://\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]+|Petite Chic Finds\.?|Pinterest|Amazon|TinaCus|Smallable|#ad|SMALL STYLE\. BIG LIFE\.)$',re.I)
LANG_ATTRS=('alt','title','aria-label','placeholder')
BRANDS = ['Petite Chic Finds','TinaCus','Smallable','Amazon','Pinterest','MailerLite']
def class_set(el): return set((el.get('class') or '').split())
def remove(el):
    if el.getparent() is not None: el.drop_tree()
def tag(el): return el.tag.lower() if isinstance(el.tag,str) else ''
def visible_text(el): return ' '.join(el.text_content().split())
def read(path): return html.parse(str(path), parser=html.HTMLParser(encoding='utf-8')).getroot()

class Translate:
    def __init__(self, cache_file, check=False):
        self.cache_file=cache_file
        self.cache=json.loads(cache_file.read_text()) if cache_file.exists() else {}
        self.check=check
        if not check:
            from langdetect import detect, DetectorFactory
            DetectorFactory.seed=0
            self.detect=detect
            import argostranslate.package as pkg
            import argostranslate.translate as trans
            self.trans=trans
            installed={(p.from_code,p.to_code) for p in pkg.get_installed_packages()}
            required={('es','en'),('en','es'),('en','fr'),('en','it'),('en','ko'),('en','zh')}
            if required-installed:
                pkg.update_package_index()
                packages=pkg.get_available_packages()
                for pair in sorted(required-installed):
                    p=next((p for p in packages if (p.from_code,p.to_code)==pair),None)
                    if not p: raise RuntimeError(f'No translation model for {pair}')
                    pkg.install_from_path(p.download())
    def source(self,text,default):
        if len(text.split())<3:
            # Common short labels that language detection often misclassifies.
            if re.search(r'[áéíóúñ¿¡]|\b(?:ver|volver|leer|comprar|precio|buscar|hallazgos|contacto|privacidad|zapatos|hogar|faldas|vestidos|español|sobre|regalos)\b',text,re.I): return 'es'
            if re.search(r'\b(?:shop|back|read|finds|more|price|home|about|shoes|gift|search|privacy|contact|buy|affiliate)\b',text,re.I): return 'en'
            return default
        if self.check: return default
        try:
            source=self.detect(text)
            if source in ('en','es'): return source
        except Exception: pass
        return default
    def one(self,raw,target,default):
        if not raw or not raw.strip(): return raw
        value=raw.strip()
        if SKIP.fullmatch(value) or not any(c.isalpha() for c in value): return raw
        source=self.source(value,default)
        if source==target: return raw
        key=json.dumps([source,target,value],ensure_ascii=False,separators=(',',':'))
        if key not in self.cache:
            if self.check: result=f'[{target}] {value}'
            else:
                dest=MODEL_CODES.get(target,target)
                # English pivot is explicit and known to be installed.
                result=value
                if source=='es' and dest!='en':
                    result=self.trans.translate(result,'es','en')
                    result=self.trans.translate(result,'en',dest)
                else:
                    result=self.trans.translate(result,source,dest)
                if not result or not result.strip(): raise RuntimeError(f'Empty translation: {target}: {value[:80]}')
            self.cache[key]=result
        return raw[:len(raw)-len(raw.lstrip())]+self.cache[key]+raw[len(raw.rstrip()):]
    def save(self):
        if not self.check:
            self.cache_file.parent.mkdir(parents=True,exist_ok=True)
            p=self.cache_file.with_suffix('.tmp')
            p.write_text(json.dumps(self.cache,ensure_ascii=False),encoding='utf8')
            p.replace(self.cache_file)

def local_link(value, path, pages, target, asset=False):
    if not value or value.startswith(('#','data:','mailto:','tel:','javascript:','//')): return value
    u=urlsplit(value)
    if u.netloc and u.netloc not in ('petitechicfinds.com','www.petitechicfinds.com'): return value
    if u.scheme and u.scheme not in ('https','http'): return value
    raw=u.path
    if not raw: return value
    resolved=posixpath.normpath(raw.lstrip('/') if raw.startswith('/') or u.netloc else posixpath.join(posixpath.dirname(path),raw))
    if resolved=='.' or raw.endswith('/'): resolved=posixpath.join('' if resolved=='.' else resolved,'index.html')
    if resolved in pages and not asset:
        dest=posixpath.relpath(resolved,posixpath.dirname(path) or '.')
    else: dest='/'+resolved
    return urlunsplit(('', '', dest, u.query,u.fragment))

def canonical(path,lang): return f'{DOMAIN}/{lang}/{path}'

# These articles intentionally use separate Spanish and English blocks. Consolidate
# explicit pairs only when they share a parent and a tag, preserving the preferred text.
def consolidate(root):
    for parent in list(root.iter()):
        children=list(parent)
        for i,a in enumerate(children[:-1]):
            b=children[i+1]
            if a.getparent() is not parent or b.getparent() is not parent or tag(a)!=tag(b): continue
            ca,cb=class_set(a),class_set(b)
            if {'es','en'}.issubset(ca|cb) and ('es' in ca)!=('es' in cb) and ('en' in ca)!=('en' in cb):
                if any(x.xpath('.//img|.//a[@href]') for x in (a,b)): continue
                es,en=(a,b) if 'es' in ca else (b,a)
                # Existing vetted translations take precedence; no mixed or duplicate blocks.
                es.set('data-es',visible_text(es))
                es.set('data-en',visible_text(en))
                for x in list(es): es.remove(x)
                es.text=es.get('data-es')
                remove(en)
    for el in root.iter():
        cs=class_set(el)
        if cs & {'es','en'}:
            el.set('data-pcf-source','es' if 'es' in cs else 'en')
            el.set('class',' '.join(c for c in (el.get('class') or '').split() if c not in ('es','en')))
            el.attrib.pop('hidden',None)

def clean(root, path):
    for el in list(root.xpath('//*[@id="pcf-more-languages"]|//*[@data-set-lang]|//*[@data-lang and (self::button or self::select)]|//*[contains(concat(" ",normalize-space(@class)," ")," lang-switch ") or contains(concat(" ",normalize-space(@class)," ")," lang-toggle ")]')):
        if el.getparent() is not None: remove(el)
    for el in list(root.xpath('//script')):
        src=el.get('src') or ''
        txt=el.text or ''
        if re.search(r'(?:^|/)script\.js(?:\?|$)',src) or src == '/locale.js' or 'const note=document.createElement' in txt or 'data-set-lang' in txt or 'function setLanguage(lang)' in txt or "querySelectorAll('[data-lang]')" in txt or "const toggle=document.getElementById('pcf-search-toggle')" in txt:
            remove(el)
    root.xpath('//body')[0].attrib.pop('data-language',None)
    consolidate(root)
    # Drop standalone language siblings that duplicate a paired paragraph. Keep
    # semantically distinct paragraphs, links, headings, and all images.
    for el in root.xpath('//*[@data-pcf-source]'): el.attrib.pop('hidden',None)

def mark_locale(root,path,target,pages):
    root.set('lang',target)
    head=root.xpath('//head')[0]
    for el in list(head.xpath('./link[@rel="canonical" or @rel="alternate" and @hreflang]')): remove(el)
    etree.SubElement(head,'link',rel='canonical',href=canonical(path,target))
    for lang in LANGS: etree.SubElement(head,'link',rel='alternate',hreflang=lang,href=canonical(path,lang))
    etree.SubElement(head,'link',rel='alternate',hreflang='x-default',href=canonical(path,'es'))
    for meta in head.xpath('./meta[@property="og:url"]'): meta.set('content',canonical(path,target))
    for meta in head.xpath('./meta[@property="og:locale"]'): meta.set('content',{'es':'es_ES','en':'en_US','fr':'fr_FR','it':'it_IT','ko':'ko_KR','zh-CN':'zh_CN'}[target])
    head.append(html.Element('link',rel='stylesheet',href='/locale.css'))
    for el in root.iter():
        if not isinstance(el.tag,str): continue
        for attr in ('href','src','poster','action'):
            if attr not in el.attrib: continue
            if tag(el)=='link' and el.get('rel') in ('canonical','alternate'): continue
            el.set(attr,local_link(el.get(attr),path,pages,target,asset=(attr!='href' or tag(el)!='a')))
        if 'srcset' in el.attrib:
            el.set('srcset',', '.join(' '.join([local_link(parts[0],path,pages,target,True),*parts[1:]]) for value in el.get('srcset').split(',') if (parts:=value.strip().split())))
    nav=html.Element('nav',attrib={'class':'pcf-locale','aria-label':LABELS[target]})
    for lang, name in LANGS.items():
        a=etree.SubElement(nav,'a',href=f'/{lang}/{path}',hreflang=lang,lang=lang)
        a.text=name
        if lang==target: a.set('aria-current','page')
    body=root.xpath('//body')[0]
    headers=root.xpath('//header')
    if headers: headers[0].addnext(nav)
    else: body.insert(0,nav)
    script=etree.SubElement(body,'script',src='/locale.js',defer='defer')
    script.text=' '

def translate_document(root,target,t,default):
    def walk(el,lang):
        if tag(el) in EXCLUDED or not isinstance(el.tag,str): return
        lang=el.get('data-pcf-source') or (el.get('lang') if el.get('lang') in ('en','es') else lang)
        # Existing Spanish/English/translations authored by the owner are used when present.
        existing=el.get('data-'+target.lower())
        if existing is not None and existing.strip() and not el.xpath('.//img|.//svg|.//a|.//input'):
            for child in list(el): el.remove(child)
            el.text=existing
        elif el.get('data-en') and el.get('data-es') and not el.xpath('.//img|.//svg|.//a|.//input'):
            for child in list(el): el.remove(child)
            el.text=t.one(el.get('data-en'),target,'en')
        else:
            if el.text and el.text.strip(): el.text=t.one(el.text,target,lang)
            for child in el:
                walk(child,lang)
                if child.tail and child.tail.strip(): child.tail=t.one(child.tail,target,lang)
        for attr in LANG_ATTRS:
            if el.get(attr): el.set(attr,t.one(el.get(attr),target,lang))
        if tag(el)=='meta' and (el.get('name','').lower() in ('description','keywords','twitter:title','twitter:description') or el.get('property','').lower() in ('og:title','og:description','og:image:alt')):
            if el.get('content'): el.set('content',t.one(el.get('content'),target,lang))
        el.attrib.pop('data-pcf-source',None)
        # Search utilizes localized visible text, not the old bilingual switcher.
        for code in LANGS: el.attrib.pop('data-'+code.lower(),None)
    walk(root,default)

def links(root):
    return Counter(e.get('href') for e in root.xpath('//a[@href]') if urlsplit(e.get('href')).netloc and urlsplit(e.get('href')).netloc not in ('petitechicfinds.com','www.petitechicfinds.com'))
def images(root, path):
    return Counter(local_link(e.get('src'),path,{},'es',True) for e in root.xpath('//img[@src]'))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=Path('.'))
    p.add_argument('--output',type=Path,default=Path('.'))
    p.add_argument('--cache',type=Path,default=Path('.pcf-cache/translations.json'))
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    paths=['index.html','contacto.html','politica-de-privacidad.html']+sorted(str(x.relative_to(args.source)) for x in (args.source/'articles').glob('*.html'))
    paths=[x for x in paths if (args.source/x).exists()]
    pages=set(paths)
    translator=Translate(args.cache,args.check)
    report=[]
    for path in paths:
        original=read(args.source/path)
        source_lang=original.get('lang','es')
        if source_lang not in ('en','es'): source_lang='es'
        expected_links=links(original)
        expected_images=images(original,path)
        for lang in LANGS:
            root=deepcopy(original)
            clean(root,path)
            translate_document(root,lang,translator,source_lang)
            mark_locale(root,path,lang,pages)
            if links(root)!=expected_links: raise RuntimeError(f'External links changed in {lang}/{path}')
            actual_images=Counter(e.get('src') for e in root.xpath('//img[@src]'))
            if actual_images!=expected_images: raise RuntimeError(f'Images changed in {lang}/{path}')
            outfile=args.output/lang/path
            outfile.parent.mkdir(parents=True,exist_ok=True)
            outfile.write_text('<!doctype html>\n'+html.tostring(root,encoding='unicode',method='html'),encoding='utf-8')
            report.append(f'{lang}/{path}')
        translator.save()
        print(f'Localized {path} into {len(LANGS)} languages',flush=True)
    print(f'Validated {len(report)} HTML files; all external link and image multisets match.',flush=True)
    if not args.check:
        # Publish translations only after the entire generation and validation succeed.
        sitemap=etree.Element('urlset',nsmap={None:'http://www.sitemaps.org/schemas/sitemap/0.9'})
        for path in paths:
            for lang in LANGS:
                e=etree.SubElement(sitemap,'url')
                etree.SubElement(e,'loc').text=canonical(path,lang)
        (args.output/'sitemap-locales.xml').write_bytes(etree.tostring(sitemap,pretty_print=True,xml_declaration=True,encoding='UTF-8'))
        (args.output/'locale-pages.json').write_text(json.dumps(paths,ensure_ascii=False),encoding='utf8')

if __name__=='__main__': main()
