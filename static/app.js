const btn=document.querySelector('#contraste');
function contraste(on){document.body.classList.toggle('contraste',on);btn.setAttribute('aria-pressed',String(on));}
try{contraste(localStorage.getItem('contraste')==='1')}catch(e){}
btn.addEventListener('click',()=>{const on=!document.body.classList.contains('contraste');contraste(on);try{localStorage.setItem('contraste',on?'1':'0')}catch(e){}});
const busca=document.querySelector('#busca');if(busca)busca.addEventListener('input',()=>document.querySelectorAll('[data-search]').forEach(el=>el.hidden=!el.textContent.toLocaleLowerCase('pt-BR').includes(busca.value.toLocaleLowerCase('pt-BR'))));
const qs=[...document.querySelectorAll('[data-price]')];function total(){const out=document.querySelector('#total');if(out)out.textContent=(qs.reduce((s,e)=>s+(Number(e.value)||0)*Number(e.dataset.price),0)/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});};qs.forEach(e=>e.addEventListener('input',total));total();
