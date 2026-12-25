(() => {
  'use strict';
  const langs=['es','en','fr','it','ko','zh-CN'];
  const save=lang=>{try{localStorage.setItem('pcf-language',lang)}catch{}};
  const read=()=>{try{return localStorage.getItem('pcf-language')}catch{return null}};
  const path=location.pathname.replace(/^\//,'')||'index.html';
  const locale=path.split('/')[0];
  if(!langs.includes(locale)){
    // Only forward once all translations have been generated and their manifest is present.
    const page=path.endsWith('/')?path+'index.html':path;
    fetch('/locale-pages.json',{cache:'no-cache'}).then(r=>r.ok?r.json():[]).then(pages=>{
      if(!Array.isArray(pages)||!pages.includes(page)) return;
      const preferred=read();
      const language=langs.includes(preferred)?preferred:'es';
      location.replace('/'+language+'/'+page+location.search+location.hash);
    }).catch(()=>{});
    return;
  }
  save(locale);
  document.querySelectorAll('.pcf-locale a').forEach(a=>{
    if(location.hash) a.href+=location.hash;
  });
  const menu=document.querySelector('.menu-btn'),mobile=document.querySelector('.mobile-nav');
  menu?.addEventListener('click',()=>{if(!mobile)return; const open=mobile.classList.toggle('open');menu.setAttribute('aria-expanded',String(open))});
  const toggle=document.querySelector('#pcf-search-toggle'),panel=document.querySelector('#pcf-search'),input=document.querySelector('#pcf-search-input'),results=document.querySelector('#pcf-search-results'),hint=document.querySelector('#pcf-search-hint');
  if(!toggle||!panel||!input||!results||!hint)return;
  const copy={
    es:['Ej. lámparas, zapatos, perfumes…','Busca productos o artículos.','No encontramos resultados. Prueba otra palabra.'],
    en:['E.g. lamps, shoes, perfumes…','Search for products or articles.','No results. Try another word.'],
    fr:['Ex. lampes, chaussures, parfums…','Recherchez des produits ou des articles.','Aucun résultat. Essayez un autre mot.'],
    it:['Es. lampade, scarpe, profumi…','Cerca prodotti o articoli.','Nessun risultato. Prova un’altra parola.'],
    ko:['예: 조명, 신발, 향수…','상품 또는 글을 검색하세요.','검색 결과가 없습니다. 다른 단어를 입력하세요.'],
    'zh-CN':['例如：台灯、鞋子、香水…','搜索商品或文章。','未找到结果，请尝试其他关键词。']
  }[locale];
  input.placeholder=copy[0];hint.textContent=copy[1];
  const normalize=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
  const seen=new Set();let entries=[];
  document.querySelectorAll('main a[href^="articles/"]').forEach(a=>{
    const href=a.getAttribute('href');if(seen.has(href))return;seen.add(href);
    const section=a.closest('article')||a.closest('.article-inline')||a.closest('section')||a.parentElement;
    const title=section.querySelector('h2,h3')?.textContent.trim()||a.textContent.trim()||a.getAttribute('aria-label')||a.querySelector('img')?.alt||href;
    const desc=section.querySelector('p:not(.eyebrow)')?.textContent.trim()||'';
    entries.push({href,title,desc,search:normalize([title,desc,section.textContent,href].join(' '))});
  });
  function render(){
    const q=normalize(input.value.trim());results.replaceChildren();if(!q)return;
    const matches=entries.filter(e=>q.split(/\s+/).every(term=>e.search.includes(term)));
    if(!matches.length){const p=document.createElement('p');p.className='pcf-search-hint';p.textContent=copy[2];results.append(p);return}
    matches.forEach(e=>{const a=document.createElement('a');a.className='pcf-search-result';a.href=e.href;const strong=document.createElement('strong');strong.textContent=e.title;const span=document.createElement('span');span.textContent=e.desc;a.append(strong,span);results.append(a)});
  }
  toggle.addEventListener('click',()=>{const open=panel.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open));if(open){input.focus();render()}});
  input.addEventListener('input',render);
  // Search the checked-in localized article text and product headings. The visible
  // homepage cards remain an immediate fallback if the index cannot be loaded.
  fetch('/'+locale+'/search-index.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).then(index=>{
    if(!Array.isArray(index))return;
    const valid=index.filter(entry=>entry && typeof entry.href==='string' &&
      /^articles\/[a-z0-9-]+\.html$/.test(entry.href) &&
      typeof entry.title==='string' && typeof entry.description==='string' &&
      typeof entry.keywords==='string');
    if(valid.length!==index.length||!valid.length)return;
    entries=valid.map(entry=>({href:'/'+locale+'/'+entry.href,title:entry.title,
      desc:entry.description,search:normalize([entry.title,entry.description,entry.keywords,entry.href].join(' '))}));
    render();
  }).catch(()=>{});
  if(new URLSearchParams(location.search).has('search')){panel.classList.add('open');toggle.setAttribute('aria-expanded','true');input.value=new URLSearchParams(location.search).get('search');render()}
})();
