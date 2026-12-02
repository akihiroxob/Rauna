(() => {
  const nav = document.querySelector(".sidebar");
  const navButton = document.querySelector("#navToggle");
  const mask = document.querySelector("#navMask");
  const closeNav = () => {
    nav.classList.remove("open");
    mask.hidden = true;
    navButton.setAttribute("aria-expanded","false");
  };
  navButton.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    mask.hidden = !open;
    navButton.setAttribute("aria-expanded",String(open));
  });
  mask.addEventListener("click", closeNav);
  nav.addEventListener("click", e => {if (e.target.closest("a")) closeNav();});
  window.addEventListener("resize",()=>{if (innerWidth > 780) closeNav();});
  document.querySelector("#printBtn").addEventListener("click",()=>window.print());
  const search = document.querySelector("#search");
  const results = document.querySelector("#searchResults");
  const chapters = Array.from(document.querySelectorAll(".chapter[data-title]"));
  const renderSearch = () => {
    const q = search.value.trim().toLocaleLowerCase();
    results.replaceChildren();
    results.hidden = !q;
    if (!q) return;
    const hits = chapters.filter(ch => ch.textContent.toLocaleLowerCase().includes(q));
    const head = document.createElement("small");
    head.textContent = hits.length + "章が一致";
    results.appendChild(head);
    if(!hits.length){
      const p=document.createElement("p");p.className="empty";p.textContent="一致する章はありません。";results.appendChild(p);
    }
    hits.forEach(ch => {
      const a=document.createElement("a");a.href="#"+ch.id;a.textContent=ch.dataset.title;
      const t=(ch.textContent || "").replace(/\s+/g," ").trim(), i=t.toLocaleLowerCase().indexOf(q);
      const p=document.createElement("p");p.textContent=(i>25?"…":"")+t.slice(Math.max(0,i-25),i+70)+(i+70<t.length?"…":"");
      results.append(a,p);
    });
  };
  search.addEventListener("input",renderSearch);
  search.addEventListener("keydown", e=>{
    if(e.key==="Escape"){search.value="";renderSearch();}
    if(e.key==="Enter"){const a=results.querySelector("a");if(a){location.hash=a.hash;closeNav();}}
  });
  const navLinks = Array.from(nav.querySelectorAll(".toc a"));
  if("IntersectionObserver" in window){
    const io=new IntersectionObserver(entries=>{
      const hit=entries.filter(e=>e.isIntersecting).sort((a,b)=>b.intersectionRatio-a.intersectionRatio)[0];
      if(hit) navLinks.forEach(a=>a.classList.toggle("active",a.hash==="#"+hit.target.id));
    },{rootMargin:"-70px 0px -55% 0px",threshold:0});
    chapters.forEach(ch=>io.observe(ch));
  }
  const dlg = document.querySelector("#mapDialog");
  const area = document.querySelector(".dialog-img-area");
  const zoom = document.querySelector("#zoomMap");
  function openMap(){
    area.classList.remove("zoomed");zoom.textContent="拡大";
    if(typeof dlg.showModal==="function") dlg.showModal(); else dlg.setAttribute("open","");
  }
  document.querySelectorAll("[data-open-map]").forEach(b=>b.addEventListener("click",openMap));
  document.querySelector("#closeMap").addEventListener("click",()=>dlg.close());
  zoom.addEventListener("click",()=>{const state=area.classList.toggle("zoomed");zoom.textContent=state?"全体表示":"拡大";});
  dlg.addEventListener("click",e=>{if(e.target===dlg)dlg.close();});
})();
