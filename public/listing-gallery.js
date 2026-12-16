(()=>{
 const figure=document.querySelector('.property-photos');
 if(!figure||!window.HTMLDialogElement)return;
 const all=Array.from(figure.querySelectorAll('.photo-grid a'));
 const dialog=document.querySelector('.photo-dialog');
 const image=dialog.querySelector('img'),counter=dialog.querySelector('output');
 const showAll=figure.querySelector('button');
 let current=0,start=null;
 const live=()=>all.filter(a=>!a.dataset.failed);
 function show(a){
   const photos=live();
   if(!photos.length){dialog.close();showAll.hidden=true;return}
   current=Math.max(0,photos.indexOf(a));
   image.alt=photos[current].querySelector('img').alt;
   image.src=photos[current].href;
   counter.textContent=(current+1)+' / '+photos.length;
   if(!dialog.open)dialog.showModal();
 }
 function move(step){const photos=live();show(photos[(current+step+photos.length)%photos.length])}
 function refresh(){
   const photos=live();
   photos.forEach((a,i)=>{a.style.display=i<5?'':'none';a.style.gridColumn=i===0?'1/-1':''});
   if(photos[0])photos[0].dataset.open='View '+photos.length+' photos';
   showAll.hidden=!photos.length;
   showAll.textContent='View all '+photos.length+' photos';
 }
 function failed(a){
   a.dataset.failed='yes';a.style.display='none';
   const grid=a.parentElement;
   if(grid.firstElementChild===a)grid.append(a);
   refresh();
 }
 all.forEach(a=>{
   const img=a.querySelector('img');
   img.onerror=()=>failed(a);
   if(img.complete&&!img.naturalWidth)failed(a);
   a.onclick=e=>{if(!e.metaKey&&!e.ctrlKey){e.preventDefault();show(a)}};
 });
 image.onerror=()=>{const a=live()[current];if(a){failed(a);show(live()[current]||live()[0])}};
 showAll.onclick=()=>show(live()[0]);refresh();
 dialog.querySelector('[data-close]').onclick=()=>dialog.close();
 dialog.querySelector('[data-prev]').onclick=()=>move(-1);
 dialog.querySelector('[data-next]').onclick=()=>move(1);
 dialog.onkeydown=e=>{if(e.key==='ArrowLeft')move(-1);if(e.key==='ArrowRight')move(1)};
 image.ontouchstart=e=>{start=e.touches.length===1?e.touches[0].clientX:null};
 image.ontouchend=e=>{if(start!==null){const dx=e.changedTouches[0].clientX-start;if(Math.abs(dx)>55)move(dx<0?1:-1);start=null}};
})();