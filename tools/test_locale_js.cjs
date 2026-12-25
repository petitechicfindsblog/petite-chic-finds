const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm'), path=require('node:path');
const root=path.join(__dirname,'..'), script=fs.readFileSync(path.join(root,'locale.js'),'utf8');
const langs=['es','en','fr','it','ko','zh-CN'];
const queries=['lámparas','lamps','lampes','lampade','조명','台灯'];
function element(){let active=new Set();return {children:[],events:{},attrs:{},value:'',textContent:'',classList:{toggle(k){if(active.has(k)){active.delete(k);return false}active.add(k);return true},add(k){active.add(k)},contains(k){return active.has(k)}},setAttribute(k,v){this.attrs[k]=v},append(...nodes){this.children.push(...nodes)},replaceChildren(){this.children=[]},addEventListener(k,fn){this.events[k]=fn},focus(){this.focused=true}}}
async function flush(){await new Promise(resolve=>setImmediate(resolve))}
async function simulate(lang,query){
 const ids={};for(const n of ['#pcf-search-toggle','#pcf-search','#pcf-search-input','#pcf-search-results','#pcf-search-hint','.menu-btn','.mobile-nav'])ids[n]=element();
 let stored=null,redirect=null;
 const links=langs.map(l=>({href:'https://petitechicfinds.com/'+l+'/index.html'}));
 const sandbox={document:{querySelector:s=>ids[s],querySelectorAll:s=>s==='.pcf-locale a'?links:[],createElement:()=>element()},localStorage:{getItem:()=>stored,setItem:(k,v)=>stored=v},location:{pathname:'/'+lang+'/index.html',hash:'#finds',search:'',replace:x=>redirect=x},URLSearchParams,fetch:async p=>({ok:true,json:async()=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'))})};
 vm.runInNewContext(script,sandbox);await flush();
 assert.equal(stored,lang);assert.ok(links.every(a=>a.href.endsWith('#finds')));
 let toggle=ids['#pcf-search-toggle'],input=ids['#pcf-search-input'],results=ids['#pcf-search-results'];
 toggle.events.click();assert.equal(toggle.attrs['aria-expanded'],'true');assert.equal(input.focused,true);
 input.value=query;input.events.input();assert.ok(results.children.some(a=>a.href?.includes('5-chic-table-lamps-cozy-home')),lang+' local search');
 input.value='Calvin Klein';input.events.input();assert.ok(results.children.some(a=>a.href?.includes('10-chic-amazon-accessories')),lang+' product search');
 input.value='QZXZ-impossible';input.events.input();assert.equal(results.children[0].className,'pcf-search-hint');
 ids['.menu-btn'].events.click();assert.equal(ids['.menu-btn'].attrs['aria-expanded'],'true');
 sandbox.location.pathname='/articles/5-chic-table-lamps-cozy-home.html';sandbox.location.hash='#top';sandbox.location.search='?ref=x';
 vm.runInNewContext(script,sandbox);await flush();
 assert.equal(redirect,'/'+lang+'/articles/5-chic-table-lamps-cozy-home.html?ref=x#top');
 console.log(lang+' passed: local search, product search, empty result, menu, language persistence, original URL');
}
(async()=>{for(let i=0;i<langs.length;i++)await simulate(langs[i],queries[i]);})().catch(e=>{console.error(e);process.exitCode=1});
