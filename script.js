const menu=document.querySelector('.menu-btn');const mobile=document.querySelector('.mobile-nav');menu?.addEventListener('click',()=>{if(!mobile)return;const open=mobile.classList.toggle('open');menu.setAttribute('aria-expanded',open)});
(function(){
const langs=['es','en','fr','it','ko','zh-CN'];
function apply(lang){
 if(!langs.includes(lang))return;
 document.documentElement.lang=lang;
 try{localStorage.setItem('pcf-language',lang)}catch(e){}
 document.querySelectorAll('[data-es][data-en]').forEach(el=>{const value=el.getAttribute('data-'+lang)||el.getAttribute('data-en');if(value!==null)el.textContent=value;});
 document.querySelectorAll('.lang').forEach(b=>b.classList.toggle('active',b.dataset.lang===lang));
 const select=document.getElementById('pcf-more-languages');if(select)select.value=['es','en'].includes(lang)?'':lang;
}
document.querySelectorAll('.lang').forEach(btn=>btn.addEventListener('click',()=>apply(btn.dataset.lang)));
document.getElementById('pcf-more-languages')?.addEventListener('change',e=>apply(e.target.value||'es'));
let saved;try{saved=localStorage.getItem('pcf-language')}catch(e){}
if(langs.includes(saved))apply(saved);
})();
