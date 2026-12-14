/* Local-only filtering; no network requests or personal data collection. */
(() => {
  const field=document.getElementById("archive-comment-filter");
  const status=document.getElementById("archive-comment-status");
  if(!field || !status) return;
  const comments=[...document.querySelectorAll("#Comments .comment")];
  const normalize=s=>s.normalize("NFD").replace(/\p{Diacritic}/gu,"").toLocaleLowerCase();
  const text=comments.map(c=>normalize(c.textContent));
  field.addEventListener("input",()=>{
    const query=normalize(field.value.trim());
    let visible=0;
    comments.forEach((c,i)=>{ c.hidden=!text[i].includes(query); if(!c.hidden)visible++; });
    status.textContent=visible ? String(visible)+"/"+comments.length : status.dataset.empty;
  });
})();
