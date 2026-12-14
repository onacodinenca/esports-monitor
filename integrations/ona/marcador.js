/* Native Ona component. No global theme, header, footer, iframe or framework. */
(() => {
  'use strict';
  const dateFmt = new Intl.DateTimeFormat('ca-ES', {timeZone:'Europe/Madrid',dateStyle:'short'});
  const timeFmt = new Intl.DateTimeFormat('ca-ES', {timeZone:'Europe/Madrid',hour:'2-digit',minute:'2-digit'});
  const isoFmt = new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit'});
  const day = value => {const p=Object.fromEntries(isoFmt.formatToParts(new Date(value)).map(x=>[x.type,x.value]));return p.year+'-'+p.month+'-'+p.day};
  const shift = (date,n) => {const d=new Date(date+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
  const monday = date => shift(date,-((new Date(date+'T12:00:00Z').getUTCDay()+6)%7));
  const e = (tag,text,cls) => {const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
  const statusLabel={scheduled:'Previst',final:'Final',postponed:'Ajornat',cancelled:'Cancel·lat'};
  const validLink=value=>{try{const u=new URL(value);return u.protocol==='https:'?u.href:null}catch{return null}};
  const score=m=>m.status==='final'?m.home_score+' – '+m.away_score:statusLabel[m.status]||'Pendent';
  const source=m=>{const p=e('small',null,'ocm-source'),url=validLink(m.source_url);p.append('Font: ');if(url){const a=e('a',m.source_name||'Consulta');a.href=url;p.append(a)}else p.append(m.source_name||'No indicada');return p};
  const matchRow=m=>{
    const row=e('li',null,'ocm-match');
    const meta=e('small',m.sport+' · '+m.competition,'ocm-meta');
    const teams=e('div',null,'ocm-teams');
    teams.append(e((m.local_side==='home'||m.team_labels?.home)?'strong':'span',m.home),e('strong',m.status==='final'?score(m):timeFmt.format(new Date(m.start_at)),'ocm-score'),e((m.local_side==='away'||m.team_labels?.away)?'strong':'span',m.away));
    const details=e('small',dateFmt.format(new Date(m.start_at))+' · '+(statusLabel[m.status]||'Pendent')+(m.venue?' · '+m.venue:''),'ocm-meta');
    row.append(meta,teams,details,source(m));return row;
  };
  function fullTables(data,sport,body){
    for(const g of (data.group_standings||[]).filter(g=>!sport||sport===g.sport)){
      const details=e('details'), summary=e('summary',g.group||g.competition), wrap=e('div',null,'ocm-table'), table=e('table'), head=e('thead'), tr=e('tr'), tb=e('tbody');
      details.append(summary);for(const label of ['Pos.','Equip','PJ','PG','PE','PP','GF','GC','DG','Pts.']){const th=e('th',label);th.scope='col';tr.append(th)}head.append(tr);table.append(head,tb);
      for(const row of g.rows){const r=e('tr');if(row.is_local)r.className='ocm-local';for(const val of [row.position,row.team,row.played,row.won,row.drawn,row.lost,row.goals_for,row.goals_against,row.goal_difference,row.points])r.append(e('td',val));tb.append(r)}
      wrap.append(table);details.append(wrap,source(g));body.append(details)
    }
  }
  async function mount(root){
    const compact=root.dataset.mode==='compact', url=root.dataset.api;
    const tools=e('div',null,'ocm-controls'), message=e('p',null,'ocm-status'), body=e('div',null,'ocm-results');
    message.setAttribute('role','status');root.replaceChildren(tools,message,body);
    message.textContent='Carregant el marcador…';
    let data;
    try{
      const response=await fetch(url,{credentials:'same-origin',cache:'no-cache'});
      if(!response.ok)throw Error('HTTP '+response.status);
      data=await response.json();
      if(data.schema_version!==1||!Array.isArray(data.matches)||!Array.isArray(data.standings))throw Error('Format inesperat');
    }catch{message.textContent='El marcador no està disponible temporalment.';return}
    const matches=data.matches.filter(m=>m&&typeof m.home==='string'&&typeof m.away==='string'&&Number.isFinite(Date.parse(m.start_at))&&['scheduled','final','postponed','cancelled'].includes(m.status)&&(m.status!=='final'||[m.home_score,m.away_score].every(x=>Number.isInteger(x)&&x>=0)));
    if(root.dataset.mode==='ticker'){
      const week=monday(day(Date.now()));
      let rows=matches.filter(m=>m.senior&&m.status==='final'&&monday(day(m.start_at))===week);
      if(!rows.length)rows=matches.filter(m=>m.senior&&m.status==='final'&&monday(day(m.start_at))===shift(week,-7));
      rows.sort((a,b)=>a.start_at.localeCompare(b.start_at));
      const label=e('strong','Resultats de la jornada:');
      const list=e('span',null,'ocm-ticker-text');
      list.textContent=rows.length?rows.map(m=>m.sport+': '+m.home+' '+score(m)+' '+m.away).join('  ·  '):'Encara no hi ha resultats disponibles.';
      list.tabIndex=0;
      root.replaceChildren(label,list);
      if(root.dataset.more){const a=e('a','Tots els resultats →');a.href=root.dataset.more;root.append(a)}
      return;
    }
    let week=monday(day(Date.now())),tab='resultats',sport='';
    const sports=[...new Set([...matches,...data.standings].map(x=>x.sport).filter(Boolean))].sort();
    const label=e('label','Esport '),select=e('select');
    select.append(new Option('Tots',''));sports.forEach(s=>select.append(new Option(s,s)));label.append(select);
    const prev=e('button','‹'),next=e('button','›'),weekLabel=e('span',null,'ocm-week');prev.type=next.type='button';prev.setAttribute('aria-label','Setmana anterior');next.setAttribute('aria-label','Setmana següent');
    const modes=['resultats','agenda','classificacions'];const tabs=modes.map(t=>{const b=e('button',t[0].toUpperCase()+t.slice(1));b.type='button';b.onclick=()=>{tab=t;render()};return b});
    if(!compact)tools.append(...tabs,prev,weekLabel,next,label);else tools.hidden=true;
    function render(){
      body.replaceChildren();tabs.forEach((b,i)=>b.setAttribute('aria-pressed',String(tab===modes[i])));
      const last=shift(week,6);weekLabel.textContent=dateFmt.format(new Date(week+'T12:00:00Z'))+' – '+dateFmt.format(new Date(last+'T12:00:00Z'));
      prev.hidden=next.hidden=weekLabel.hidden=tab==='classificacions';
      let rows=matches.filter(m=>monday(day(m.start_at))===week&&(!sport||sport===m.sport));
      if(compact){
        rows=rows.filter(m=>m.senior);
        if(!rows.length)rows=matches.filter(m=>m.senior&&m.status==='final'&&monday(day(m.start_at))===shift(week,-7));
        rows.sort((a,b)=>(a.status==='final'?0:1)-(b.status==='final'?0:1)||a.start_at.localeCompare(b.start_at));rows=rows.slice(0,6);
      }else if(tab==='classificacions'){
        const table=e('table'),caption=e('caption','Classificacions dels equips codinencs'),head=e('thead'),tr=e('tr'),tb=e('tbody');
        for(const t of ['Equip','Competició','Pos.','PJ','Pts.']){const th=e('th',t);th.scope='col';tr.append(th)}head.append(tr);table.append(caption,head,tb);
        for(const m of data.standings.filter(m=>!sport||m.sport===sport).sort((a,b)=>a.competition.localeCompare(b.competition)||a.rank-b.rank)){const r=e('tr');for(const t of [m.team,m.competition,m.rank,m.played??'—',m.points])r.append(e('td',t));tb.append(r)}
        if(tb.children.length){const wrap=e('div',null,'ocm-table');wrap.append(table);body.append(wrap)}
        fullTables(data,sport,body);
      }else{
        rows=rows.filter(m=>tab==='resultats'?m.status==='final':m.status!=='final');rows.sort((a,b)=>a.start_at.localeCompare(b.start_at));
      }
      if(compact||tab!=='classificacions'){const ul=e('ul',null,'ocm-list');for(const m of rows)ul.append(matchRow(m));if(ul.children.length)body.append(ul)}
      if(!body.children.length)body.append(e('p','Encara no hi ha dades disponibles per a aquesta selecció.'));
      if(compact&&root.dataset.more){const a=e('a','Tots els resultats i agenda');a.href=root.dataset.more;const p=e('p');p.append(a);body.append(p)}
      message.textContent=data.generated_at&&Number.isFinite(Date.parse(data.generated_at))?'Darrera actualització del servei: '+dateFmt.format(new Date(data.generated_at))+' '+timeFmt.format(new Date(data.generated_at)):'Servei pendent d’activació.';
    }
    prev.onclick=()=>{week=shift(week,-7);render()};next.onclick=()=>{week=shift(week,7);render()};select.onchange=()=>{sport=select.value;render()};
    if(!compact&&!matches.some(m=>m.status==='final'&&monday(day(m.start_at))===week))tab='agenda';render();
  }
  function start(){document.querySelectorAll('[data-oc-marcador][data-api]').forEach(root=>mount(root))}
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
