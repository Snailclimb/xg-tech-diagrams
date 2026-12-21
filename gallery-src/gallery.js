'use strict';
const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
function readCatalog(){
 const source=$('#catalog'),data=JSON.parse(source.textContent);
 if(!data.embedded)return data;
 // The portable export has no neighboring files. Reuse one blob per local asset.
 const urls=new Map();
 for(const [name,[type,base64]] of Object.entries(data.embedded)){
  const raw=atob(base64),bytes=new Uint8Array(raw.length);
  for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
  urls.set(name,URL.createObjectURL(new Blob([bytes],{type})))
 }
 for(const s of data.styles){
  s.rule=urls.get(s.rule);
  if(s.example)s.example=urls.get(s.example);
  if(s.styleSheet)s.styleSheet=urls.get(s.styleSheet);
  for(const im of s.images)im.original=im.src=urls.get(im.src)
 }
 for(const link of $$('a[href]')){
  const url=urls.get(link.getAttribute('href'));
  if(url)link.href=url
 }
 delete data.embedded;
 source.textContent='';
 return data
}
const {styles,topics,recommended,common,searchPriority,libraries}=readCatalog();
const byID = new Map(styles.map(s=>[s.id,s]));
const styleCodes=new Set(styles.map(s=>s.code.toLowerCase()));
const scenes = ['架构设计','执行流程','方案对比','原理讲解','算法推演','数据变化','并发时序','文章封面'];
const looks = ['全部','简洁专业','手绘插画','卡通趣味','立体空间'];
const themes = ['架构','流程','方案','原理','算法','数据','并发','封面'];
const icons = {
 link:'M10 13a5 5 0 0 0 7.1.1l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7M14 11a5 5 0 0 0-7.1-.1l-3 3A5 5 0 0 0 11 21l1.7-1.7',
 pin:'m15 3 6 6-3 1-5 5-1 4-7-7 4-1 5-5zM3 21l5.5-5.5',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 layers:'M12 3 2 8l10 5 10-5zM2 12l10 5 10-5M2 16l10 5 10-5',
 star:'m12 3 2.83 5.85 6.44.92-4.65 4.55 1.1 6.45L12 17.7l-5.72 3.07 1.1-6.45-4.65-4.55 6.44-.92Z',
 split:'M3 4h7v16H3zM14 4h7v16h-7z',
 架构:'M9 3h6v5H9zM3 16h6v5H3zM15 16h6v5h-6zM12 8v4m-6 4v-4h12v4',
 流程:'M3 4h7v6H3zM14 14h7v6h-7zM10 7h6q2 0 2 2v5M14 17H8q-2 0-2-2v-2',
 方案:'M3 12h18M3 12l4-4m-4 4 4 4m14-4-4-4m4 4-4 4M12 3v5m0 8v5',
 原理:'M9 17v-1q0-1.4-1.7-3a6.6 6.6 0 1 1 9.4 0Q15 14.6 15 16v1zM10 21h4m-3-7v-3l-2-2m4 5v-3l2-2',
 算法:'M19 5h-8l5-2m-5 2c-4 0-3 14-7 14H2m4-8h10m0-3 6 10m0-10-6 10',
 数据:'M4 6a8 3 0 1 0 16 0A8 3 0 1 0 4 6m0 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0',
 并发:'M5 3v18M19 3v18M5 8h10l-3-3m3 3-3 3M19 16H9l3 3m-3-3 3-3',
 封面:'M3 4h18v16H3zM3 17l5-5 3 3 4-5 6 7M7 8h.1',
 pen:'M4 20h4L20 8a2.8 2.8 0 0 0-4-4L4 16zM13 7l4 4M13 20h8',
 copy:'M9 9h12v12H9zM15 6V3H3v12h3',
 plus:'M5 12h14M12 5v14',check:'m4 12 5 5L20 6',
 close:'M6 6l12 12M6 18 18 6',left:'m15 6-6 6 6 6',right:'m9 6 6 6-6 6',
 external:'M14 4h6v6m0-6L10 14m0-9H4v15h15v-6',
 zoom:'M4 10a6 6 0 1 1 12 0 6 6 0 1 1-12 0m11 5 6 6M7 10h6m-3-3v6',
 help:'M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0m6-3a3 3 0 1 1 5 2q-2 1-2 3m0 3h.01',
 search:'M3 10.5a7.5 7.5 0 1 0 15 0 7.5 7.5 0 1 0-15 0M16 16l5 5',
 menu:'M3 6h18M3 12h18M3 18h18',sort:'M4 6h16M7 12h10m-7 6h4',
 three:'M3 4h18v16H3zM9 4v16m6-16v16',four:'M2 4h20v16H2zM7 4v16m5-16v16m5-16v16',
 phone:'M6 2.5h12v19H6zM11 18h2',desktop:'M2 4h20v13H2zM12 17v3m-4 0h8',
 sun:'M8 12a4 4 0 1 1 8 0 4 4 0 1 1-8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4M19 5l-1.4 1.4m0 11.2L19 19M5 19l1.4-1.4',
 moon:'M20.5 14.2A9 9 0 0 1 9.8 3.5 9 9 0 1 0 20.5 14.2Z'
};
const icon = key => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[key]}"/></svg>`;
const esc = str => String(str).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const action = (name,value='') => `data-action="${name}" data-value="${esc(value)}"`;
const pressed = enabled=>`aria-pressed="${enabled}"`;
const blank = 'target="_blank" rel="noopener"';
const control=(act,key,glyph,title,extra='')=>`<button class="iconbtn" ${action(act,key)} aria-label="${title}" title="${title}" ${extra}>${icon(glyph)}</button>`;
$$('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)));

// Local preferences are independent of the bundled catalog.
const personalKey = 'xg-tech-diagrams-gallery-v1';
let saved;
try {saved=JSON.parse(localStorage.getItem(personalKey))} catch {}
const favorites = new Set((Array.isArray(saved?.favorites)?saved.favorites:[]).filter(id=>byID.has(id)));
// A stable sample ID survives reordering. Older favorites only have a style ID.
const favoriteSamples=new Map();
for(const id of favorites){
 const sample=saved?.samples?.[id];
 if(byID.get(id).images.some(im=>im.sampleId===sample))favoriteSamples.set(id,sample)
}
function favoriteIndex(s){
 return Math.max(0,s.images.findIndex(im=>im.sampleId===favoriteSamples.get(s.id)))
}
function toggleFavorite(s,i){
 const selected=!favorites.has(s.id);
 if(selected){
  favorites.add(s.id);
  if(s.images[i])favoriteSamples.set(s.id,s.images[i].sampleId)
 }else{
  favorites.delete(s.id);favoriteSamples.delete(s.id)
 }
 save();
 return selected
}
let columns=saved?.columns===4?4:3;
function save(){
 try{localStorage.setItem(personalKey,JSON.stringify({favorites:[...favorites],samples:Object.fromEntries(favoriteSamples),columns}))}
 catch{toast('无法写入浏览器存储，设置仅本次有效')}
}
let timer;
function toast(text){
 const box=$('#notice');
 box.textContent=text;
 if(box.showPopover&&!box.matches(':popover-open'))box.showPopover();
 clearTimeout(timer);
 timer=setTimeout(()=>{box.hidePopover?.();box.textContent=''},2100)
}
let view='all',look='全部',scene='',topic=topics[0];
const picks=new Map(), positions=new Map();
const active = s=>positions.get(s.id)??0;
const current = s=>s.images[active(s)];
const sceneAliases=new Map([
 ['架构图','架构设计'],['系统架构','架构设计'],['系统架构图','架构设计'],
 ['流程图','执行流程'],['时序图','并发时序'],['对比图','方案对比'],['封面图','文章封面']
]);
// Keep sample IDs and field names together when Chinese and Latin words touch.
function splitSearchTerms(q){
 return q.replace(/([a-z0-9])(\p{Script=Han})/gu,'$1 $2').replace(/(\p{Script=Han})([a-z0-9])/gu,'$1 $2')
   .replace(/\bmq\b/g,'消息队列').replace(/\ber\b(?:\s*图)?/g,'er图')
   .split(/\s+/).filter(Boolean)
}
function searchQuery(text){
 const q=normalize(text),compact=q.replace(/\s+/g,'');
 if(scenes.includes(compact))return compact;
 if(sceneAliases.has(compact))return sceneAliases.get(compact);
 if(['mq','消息队列','messagequeue'].includes(compact))return '消息队列';
 return splitSearchTerms(q).map(word=>sceneAliases.get(word)||word).join(' ')
}
function searchScene(q){return q.split(' ').find(term=>scenes.includes(term))||scene}
const views={all:'全部风格',common:'常用风格',fav:'我的收藏',topics:'同题对比'};
function menuRow(key,label,glyph,n,selected){
 return `<button class="navitem" ${action('nav',key)} ${pressed(selected)}>${icon(glyph)}${label}<span class="count" aria-hidden="true">${n}</span></button>`
}
function sidebar(){
 $('#views').innerHTML=Object.entries(views).map(([key,title],i)=>menuRow(key,title,['grid','layers','star','split'][i],
 [styles.length,common.length,favorites.size,topics.length][i],view===key&&!scene)).join('');
 $('#scenes').innerHTML=scenes.map((name,i)=>menuRow(name,name,themes[i],styles.filter(s=>s.tags.includes(name)).length,scene===name)).join('');
}
function filters(){
 $('#looks').innerHTML=looks.map(key=>`<button ${action('look',key)} ${pressed(look===key)}>${key}</button>`).join('');
 $('#list').classList.toggle('dense',columns===4);
 $$('#columns button').forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.value==columns));
}
function normalize(s){return s.normalize('NFKC').toLowerCase().trim()}
// Keep a topic tied to an individual image, including secondary examples.
const topicBySample=new Map(topics.flatMap(t=>t.items.map(([id,i])=>[byID.get(id).images[i].sampleId,t])));
const topicOf=(id,i)=>topicBySample.get(byID.get(id).images[i]?.sampleId);
const searchIndex=new Map(styles.map(s=>[s.id,s.images.map((im,i)=>{
 const t=topicOf(s.id,i);
 return normalize([im.sampleId,im.title,im.brief,im.alt,im.keywords,t?.title,t?.keywords].join(' '));
})]));
function searchMatch(s,q){
 q=searchQuery(q);
 const category=searchScene(q);
 if(category&&!s.tags.includes(category))return null;
 const place=category?s.images.findIndex(im=>im.scenes.includes(category)):-1;
 const fallback=place>=0?place:view==='fav'&&!scene&&!q?favoriteIndex(s):0;
 if(category&&(!q||q===category))return {index:fallback,rank:place>=0?2:1};
 if(!q)return {index:fallback,rank:0};
 if(/^(?:[a-z]|bk)\d{2}$/.test(q)){
   const index=s.images.findIndex(im=>im.sampleId.toLowerCase()===q);
   return index<0?null:{index,rank:4}
 }
 const code=q.split(' ',1)[0];
 if(styleCodes.has(code)){
   if(code!==s.code.toLowerCase())return null;
   if(q===code)return {index:fallback,rank:3}
 }
 const identity=normalize([s.name,s.id,...s.tags,...s.looks].join(' '));
 const terms=q.split(/\s+/).filter(word=>!identity.includes(word)&&word!==s.code.toLowerCase());
 if(!terms.length)return {index:fallback,rank:3};
 // Score the whole query on one picture. A style name must not outweigh the subject.
 const labels=searchIndex.get(s.id);
 const scores=labels.map(label=>terms.filter(term=>label.includes(term)).length);
 const best=Math.max(0,...scores);
 const titleHit=s.images.findIndex((im,i)=>scores[i]===best&&terms.some(term=>normalize(im.title).includes(term)));
 const index=best?(titleHit>=0?titleHit:scores.indexOf(best)):fallback;
 if(best===terms.length){
   const relevant=category?labels.findIndex((_,i)=>scores[i]===best&&s.images[i].scenes.includes(category)):-1;
   return {index:relevant>=0?relevant:index,rank:category&&relevant<0?1:2}
 }
 const suggested=normalize(s.keywords+' '+s.brief);
 if(terms.every(term=>suggested.includes(term)||labels[index]?.includes(term)))return {index,rank:1};
 return null
}
function matching(resetSlides){
 if(view==='topics'){
   return topic.items.map(([id,i])=>{positions.set(id,i);return byID.get(id)})
 }
 let group=styles.slice();
 if(view==='fav')group=group.filter(s=>favorites.has(s.id));
 if(view==='common')group=group.filter(s=>common.includes(s.id));
 const q=searchQuery($('#query').value);
 const category=searchScene(q);
 const rank=new Map();
 group=group.filter(s=>{
   if((scene&&!s.tags.includes(scene))||(look!=='全部'&&!s.looks.includes(look)))return false;
   const match=searchMatch(s,q);
   if(!match)return false;
   const inTitle=q&&q!==category&&normalize(s.images[match.index]?.title||'').replace(/\s+/g,'').includes(q.replace(/\s+/g,''));
   rank.set(s.id,match.rank+(inTitle?0.5:0));
   if(resetSlides)positions.set(s.id,match.index);
   return true
 });
 const sort=$('#sort').value;
 const highlights=recommended[category]||(q?searchPriority:common);
 const order=s=>highlights.includes(s.id)?highlights.indexOf(s.id):s.images.length?20:30;
 group.sort((a,b)=>{
   if(sort==='code')return styles.indexOf(a)-styles.indexOf(b);
   const priority=sort==='fav'?Number(favorites.has(b.id))-Number(favorites.has(a.id)):0;
   return priority||rank.get(b.id)-rank.get(a.id)||order(a)-order(b)
 });
 return group;
}
function sampleLabel(s,i){
 if(view==='topics'||!s.images.length)return '';
 const q=searchQuery($('#query').value);
 const category=searchScene(q);
 if(category&&(!q||q===category))return s.images[i].scenes.includes(category)?'样图匹配':'仅看画风';
 const match=searchMatch(s,q);
 if(match?.rank===2&&match.index===i)return '样图匹配';
 if(match?.rank===1||match?.rank===2)return '仅看画风';
 return ''
}
function shortcuts(visible){
 const bar=$('#shortcuts');
 const available=topics.filter(t=>t.items.filter(([id,i])=>{
   const s=byID.get(id);
   return visible.includes(s)&&(!(scene||$('#query').value.trim())||sampleLabel(s,i)==='样图匹配')
 }).length>=2);
 bar.hidden=view==='topics'||!available.length;
 if(bar.hidden){bar.replaceChildren();return}
 bar.innerHTML=`<strong>${icon('split')}同题速览</strong>${available.map(t=>`<button ${action('topicCompare',t.id)}>${t.title}<span>${t.items.length} 张</span>${icon('right')}</button>`).join('')}`;
}
function emptyResults(emptyFav,q){
 const reset=`<button class="primary" ${action('reset')}>浏览全部风格</button>`;
 if(emptyFav)return `<div class="empty">${icon('star')}<h3>还没有收藏风格</h3><p>点卡片上的星标，把常用画风留在这里。</p>${reset}</div>`;
 const choices=/并发|锁|线程|超时|异步/.test(q)?['并发时序','执行流程']:
   /缓存|索引|算法|队列|数据/.test(q)?['原理讲解','数据变化']:
   /架构|服务|部署|集群/.test(q)?['架构设计','方案对比']:['原理讲解','执行流程'];
 return `<div class="empty">${icon('search')}<h3>没有找到匹配的风格</h3><p>换个关键词，或直接按文章内容挑选。</p>
   <div class="tabs">${choices.map(name=>`<button class="soft" ${action('nav',name)}>${name}</button>`).join('')}</div>${reset}</div>`
}
function favoriteButton(s,i=active(s),withLabel=false){
 const selected=favorites.has(s.id);
 return `<button class="${withLabel?'frame':'iconbtn'} fav" ${action('favorite',s.id)} data-index="${i}" ${pressed(selected)} aria-label="收藏${s.name}" title="${selected?'取消收藏':'收藏'}">${icon('star')}${withLabel?'<span>'+(selected?'已收藏':'收藏')+'</span>':''}</button>`
}
function pickButton(s,i){
 const picked=picks.has(s.id),same=picks.get(s.id)===i;
 const label=same?'已加入对比':picked?'更新对比':'加入对比';
 return `<button class="frame pick" ${action('pick',s.id)} data-index="${i}" ${pressed(same)} aria-label="${s.name}，${same?'移出对比':label}">${icon(same?'check':'plus')}${label}</button>`
}
function copyButton(s,i){
 return `<button class="soft" ${action('copy',s.id)} data-index="${i}" aria-label="复制${s.name}调用语句" title="复制调用语句">${icon('copy')}复制调用</button>`
}
function palette(s){return `<div class="palette" aria-label="参考色板">${s.colors.map(c=>`<span title="${c}" style="background:${c}"></span>`).join('')}</div>`}
function switcher(s,i){
 const nav=(step,label)=>`<button ${action('step',s.id)} data-step="${step}" aria-label="${s.name}${label}">${icon(step===1?'right':'left')}</button>`;
 return `<div class="switch" title="第 ${i+1} 张，共 ${s.images.length} 张">${nav(-1,'上一张')}<span class="counter">${i+1} / ${s.images.length}</span><span class="switchId">${s.images[i].sampleId}</span>${nav(1,'下一张')}</div>`
}
function card(s){
 const im=current(s), i=active(s), lead=im?.title;
 const open=`${action('open',s.id)} data-index="${i}"`;
 const label=sampleLabel(s,i);
 const picture=im?`<a href="${im.original}" ${blank} ${open} class="view" aria-label="预览${s.name} · ${lead}">
    <img src="${im.thumb||im.src}" loading="lazy" alt="${esc(im.alt)}" width="${im.width}" height="${im.height}" decoding="async">
    <span class="zoom">${icon('zoom')}</span>
   </a>`:
   `<button class="view noart" ${open}><small>仅文字规则 · 暂无样图</small><strong>${s.brief}</strong>${palette(s)}</button>`;
 return `<article class="card${picks.has(s.id)?' chosen':''}" data-id="${s.id}" id="${s.id}">
   <div class="art" style="--paper:${s.paper||'#f3f4f1'}">${picture}</div>
   <div class="info"><div class="cardhead">
   <h3><button class="name" title="${s.code} · ${s.id}" ${open}>${s.name}</button>${im?'<span class="sample-id">'+im.sampleId+'</span>':''}</h3>${s.images.length>1&&view!=='topics'?switcher(s,i):''}${favoriteButton(s)}</div>
   <p>${label?`<span class="match">${label}</span>`:''}${view==='topics'?im.focus:im?.brief||s.brief}</p><div class="act">${pickButton(s,i)}${copyButton(s,i)}</div></div>
  </article>`
}
function render(resetSlides=false){
 if(library?.renderFiles())return;
 sidebar();filters();
 const isTopic=view==='topics',q=$('#query').value.trim();
 $('.controlbar').hidden=isTopic;
 $('.search').hidden=isTopic;
 $('#heading').textContent=scene||views[view];
 $('#favoriteNote').hidden=view!=='fav';
 $('#topicTools').hidden=!isTopic;
 if(!isTopic)$('#topicTools').replaceChildren();
 if(isTopic)$('#topicTools').innerHTML=`<div class="between"><div class="tabs">${topics.map(t=>`<button id="topic-${t.id}" ${action('topic',t.id)} ${pressed(t===topic)}>${t.title} · ${t.items.length}</button>`).join('')}</div>
    <button class="primary" ${action('topicCompare',topic.id)} >${icon('split')}对比 ${topic.items.length} 张</button></div><p>${topic.note}</p>`;
 const visible=matching(resetSlides);
 shortcuts(visible);
 $('#total').textContent=visible.length+' 种';
 $('#applied').hidden=!q&&look==='全部';
 $('#applied').innerHTML=`${q?'搜索「'+esc(q)+'」 ':''}${look==='全部'?'':look} <button ${action('resetFilters')}>清除筛选 ${icon('close')}</button>`;
 const emptyFav=view==='fav'&&!favorites.size;
 $('#list').innerHTML=visible.map(card).join('')||emptyResults(emptyFav,q);
 library?.updateTabs(visible.length);
}
function tray(){
 const target=$('#tray');
 target.hidden=!picks.size;
 target.innerHTML=`<strong>已选 ${picks.size} / 4</strong><div class="group">${[...picks].map(([id,i])=>{
 const s=byID.get(id);return `<button class="item" title="${s.images[i]?.title||s.name}" ${action('remove',id)} aria-label="移除${s.name}"><span>${s.name}</span>${icon('close')}</button>`}).join('')}</div>
 <button class="clear" ${action('clear')}>清空</button><button class="go" ${action('compare')} ${picks.size<2?'disabled':''}>${picks.size<2?'再选一种':'开始对比'}</button>`;
 $$('.pick').forEach(el=>el.outerHTML=pickButton(byID.get(el.dataset.value),Number(el.dataset.index)));
 $$('.card').forEach(el=>el.classList.toggle('chosen',picks.has(el.dataset.id)))
}


// Only a deliberate choice in the detail dialog can pin a sample.
function invocation(s,i,{useMaster=false,onlyPrompt=false,model='',mark=signature}={}){
 const pic=s.images[i];
 const style=`${s.name}风格`;
 const task=onlyPrompt||!pic
   ? `按${style}，只写${model?' '+model+' ':''}配图提示词`
   : `${model?'用 '+model+' 按':'用'}${style}配图`;
 const sample=useMaster&&pic?.sampleId?`，参考样图 ${pic.sampleId}`:'';
 return `$xg-tech-diagrams ${task}${markClause(mark)}${sample}。`
}
async function copy(text,message='调用语句已复制'){
 if(!text.trim()){toast('请先填写调用语句');return}
 try{await navigator.clipboard.writeText(text);toast(message)}
 catch{
  const field=$('#manual textarea');field.value=text;
  $('#manual').showModal();field.focus();field.select()
 }
}
const detail=$('#detail'), comparison=$('#comparison');
const publicGallery='https://draw.javaguide.cn/';
const samplesById=new Map(styles.flatMap(s=>s.images.map((im,i)=>[im.sampleId,{s,i}])));
function sampleLink(sampleId){
 // Offline copies must never put a local file path on the clipboard.
 const base=['http:','https:'].includes(location.protocol)?location.origin+location.pathname:publicGallery;
 return base+'#sample-'+sampleId
}
const modes=[['fit','适应窗口'],['320','手机 320','phone'],['512','桌面 512','desktop']];
const bgModes=[['light','纸白','sun'],['night','夜间','moon']];
let reading,compare;
// Preferences affect calls only. Never embed browser settings in the catalog or URL.
const signKey='xg-tech-diagrams-signature-v1';
const places=['左上角','右上角','左下角','右下角'];
function freshMark(){return {mode:'inherit',text:'',position:'右下角'}}
function validAuthor(value){
 return typeof value==='string'&&value.length<=32&&value.trim().length>0&&
  !/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}<>「」『』“”]/u.test(value)
}
function readMark(){
 try{
  const value=JSON.parse(localStorage.getItem(signKey));
  if(['inherit','off','custom'].includes(value?.mode)&&places.includes(value.position)
    &&(validAuthor(value.text)||(value.mode!=='custom'&&value.text===''))){
   return {mode:value.mode,text:value.text.trim(),position:value.position}
  }
 }catch{}
 return freshMark()
}
let signature=readMark();
function markClause(mark){
 if(mark.mode==='off')return '，不署名';
 if(mark.mode==='custom'&&validAuthor(mark.text)&&places.includes(mark.position))
   return '，'+mark.position+'署名「'+mark.text.trim()+'」';
 return ''
}
const markDialog=$('#signature'), signForm=$('#signForm');
let exampleStyle,exampleIndex=0;
function refreshMark(){
 const label={inherit:'跟随 Skill',off:'不署名',custom:'自定义'}[signature.mode];
 $('#markState').textContent=label;
 $('#markButton').setAttribute('data-custom',String(signature.mode==='custom'));
 if(detail.open){
   $('#detailSign').textContent='署名 · '+label;
   updateDraft()
 }
}
function markInput(){
 return {mode:signForm.elements.signMode.value,text:$('#signText').value.trim(),
  position:signForm.elements.signPosition.value}
}
function previewMark(){
 const next=markInput(),custom=next.mode==='custom';
 $('#signFields').hidden=!custom;
 $('#signHelp').textContent={
   inherit:'复制时省略署名要求。安装后默认不署名，已有本机或项目设置时沿用。',
   off:'复制时明确要求不署名，即使本机设置了作者名。',
   custom:'复制时带上署名文字和位置。请只填愿意随调用语句分享的内容。'
 }[next.mode];
 const bad=custom&&!validAuthor(next.text);
 $('#signError').hidden=!bad||!$('#signText').value.length;
 $('#signError').textContent='请输入 1–32 个字符，避免换行、尖括号和引号。';
 $('#signText').setAttribute('aria-invalid',String(!$('#signError').hidden));
 $('#signExample').textContent=bad?'输入署名后，在这里预览完整调用语句。':
   detail.open?draftFor(next).value:invocation(exampleStyle,exampleIndex,{mark:next});
}
function openMark(){
 exampleStyle=detail.open?reading.s:comparison.open?byID.get(compare.items[compare.index||0][0]):
   byID.get($('#list .card')?.dataset?.id)||byID.get('engineering');
 exampleIndex=detail.open?reading.i:active(exampleStyle);
 signForm.elements.signMode.value=signature.mode;
 signForm.elements.signPosition.value=signature.position;
 $('#signText').value=signature.text;
 previewMark();markDialog.showModal()
}
function applyMark(next,forget=false){
 signature=next;
 let stored=true;
 try{
  if(forget)localStorage.removeItem(signKey);
  else localStorage.setItem(signKey,JSON.stringify(signature))
 }catch{stored=false}
 markDialog.close();$('#signText').value='';$('#signExample').textContent='';
 refreshMark();
 toast(stored?(forget?'已清除署名偏好，恢复跟随 Skill':'署名设置已保存'):'浏览器存储不可用，改动仅在当前页面有效')
}
signForm.addEventListener('input',previewMark);
signForm.addEventListener('submit',event=>{
 event.preventDefault();
 const next=markInput();
 if(next.mode==='custom'&&!validAuthor(next.text)){
   $('#signError').hidden=false;$('#signText').setAttribute('aria-invalid','true');$('#signText').focus();return
 }
 if(next.mode!=='custom'){next.text=signature.text;next.position=signature.position}
 applyMark(next)
});


function switches(items,value,name,label){
 return `<div class="seg" role="group" aria-label="${label}">${items.map(([id,text,glyph])=>`<button ${action(name,id)} ${pressed(value===id)}>${glyph?icon(glyph):''}${text}</button>`).join('')}</div>`
}
function toolbar(state,individual){
 const opts=individual?[...modes,['raw','原尺寸']]:modes;
 return `<div class="toolbar">${individual?'':switches([['grid','并排','split'],['flip','同位切换','layers']],state.layout,'layout','对比方式')}${state.rulesOnly?'':switches(opts,state.mode,'mode','预览图宽')+switches(bgModes,state.bg,'tone','阅读底色')}</div>`
}
function header(id,text,sub){
 return `<div class="dialoghead"><h2 id="${id}-title">${text}<small>${sub}</small></h2>${control('close','','close','关闭预览')}</div>`
}
function bodyText(pic){
 return pic.preview||topicBySample.get(pic.sampleId).preview
}
function visual(s,i,mode){
 const pic=s.images[i];
 if(!pic)return `<div class="empty">${palette(s)}<h3>暂无样图</h3><p>${s.visual}</p></div>`;
 const w=Number(mode),raw=mode==='raw';
 const [before,after]=bodyText(pic);
 const src=raw?pic.original:pic.src;
 return `<div class="canvas"><div data-width="${mode}" class="sheet ${w?'read':mode}">
   ${w?`<div style="width:${w}px"><h3>${pic.title}</h3><p>${before}</p></div>`:''}
   <button class="enlarge" ${action('mode',raw?'fit':'raw')} aria-label="${raw?'适应窗口':'放大到原尺寸'}"><img src="${src}" alt="${esc(pic.alt)}" width="${w||pic.width}" style="${w?'width:'+w+'px':''}"></button>
   ${w?`<div style="width:${w}px"><p class="context">${after}</p></div>`:''}
  </div></div>
  <p class="caption">${w?'模拟正文 · 图宽 '+w+' CSS px':pic.title+' · '+pic.width+' × '+pic.height+' px'}${s.images.length>1?'　'+(i+1)+' / '+s.images.length:''}</p>
  ${s.images.length>1?`<div class="thumbs">${s.images.map((im,index)=>`<button ${action('image',index)} ${pressed(index===i)} title="${im.title}" aria-label="${im.title}"><img src="${im.thumb||im.src}" loading="lazy" alt=""></button>`).join('')}</div>`:''}`
}
function shareButton(im){
 return im?`<button class="small-link share" ${action('share',im.sampleId)} aria-label="复制样图 ${im.sampleId} 的链接">${icon('link')}复制链接</button>`:''
}
function references(s,im){
 const link=(href,text)=>`<a class="small-link" href="${href}" ${blank}>${text}${icon('external')}</a>`;
 return shareButton(im)+link(s.rule,'风格规则')+(s.styleSheet?link(s.styleSheet,'默认母版'):'')+(im?link(im.original,'查看大图'):'')+(s.example?link(s.example,'示例提示词'):'')
}
function readingNotes(pic){
 if(!pic)return '';
 return `<p><b>看哪里</b>${pic.focus}</p><p><b>画新图时</b>${pic.caution}</p>${pic.referenceOnly?'<p>图解百科插画默认参考 LRU 信架。勾选下方选项后，复制的调用语句才会指定这张图。</p>':''}`
}
function renderDetail(){
 const {s,i,mode,bg,master,only}=reading,pic=s.images[i];

 detail.innerHTML=header('detail',s.name,s.code+' · '+s.id)+(pic?toolbar(reading,true):'')+
 `<div class="layer"><div class="detailgrid">
   <section class="stage ${bg}">${visual(s,i,mode)}</section>
   <section class="config">
    <div class="between"><h3>${s.tags.join(' · ')}</h3>${favoriteButton(s,i)}</div>
    <p class="description">${pic?.brief||s.brief}</p>${palette(s)}
    <div class="reading-notes">${readingNotes(pic)}</div>
    <p class="note">${s.limit}</p>
    <details><summary>风格细节与样图说明</summary>
     ${pic?`<p>${s.visual}</p>`:''}${s.note?`<p>${s.note}</p>`:''}
     <p>建议密度 · ${s.density}　画风 · ${s.looks.join(' / ')}</p>
    </details>
    <div class="links">${references(s,pic)}</div>
    <div class="draft"><div class="between"><h3>给助手的调用语句</h3><button id="detailSign" data-action="mark" class="markEdit">署名 · ${$("#markState").textContent}</button></div>
     <label class="target-model" for="targetModel">绘图模型
      <input id="targetModel" type="text" list="modelChoices" placeholder="不指定，可填 Nano Banana" maxlength="80" autocomplete="off" spellcheck="false">
     </label>
     <datalist id="modelChoices"><option value="Nano Banana"></option><option value="GPT Image"></option></datalist>
     ${pic?`<div class="small-actions"><label><input type="checkbox" id="master" ${master?'checked':''}>指定这张样图 <span id="chosenId">${pic.sampleId}</span></label>
     <label><input type="checkbox" id="promptOnly" ${only?'checked':''}>只写提示词</label></div>`:'<p class="note">暂无已确认样图，默认只写提示词。</p>'}
     <textarea id="draft" rows="3" aria-label="编辑调用语句" spellcheck="false"></textarea>
    </div>
    <div class="act">${pickButton(s,i)}<button class="primary" ${action('copyDraft')}>${icon('copy')}复制调用</button></div>
   </section>
  </div></div>${detailActions(s,i)}`;
 $('#targetModel').oninput=updateDraft;
 updateDraft();
}
function detailActions(s,i){
 return `<div class="mobile-actions">${favoriteButton(s,i,true)}${shareButton(s.images[i])}<button class="primary" ${action('copyDraft')}>${icon('copy')}复制调用</button></div>`
}
// Preserve edits when changing the signature. Track the generated clause separately.
function draftFor(mark){
 const {s,i,master,only}=reading;
 const model=$('#targetModel').value.trim();
 const opts={useMaster:master,onlyPrompt:only,model};
 const key=JSON.stringify([i,master,only,model]);
 const generated=invocation(s,i,{...opts,mark});
 const edited=reading.drafts.get(key);
 if(!edited)return {key,value:generated};
 const {text,original,clause}=edited;
 const next=markClause(mark);
 if(next===clause)return {key,value:text};
 if(text.startsWith(original))return {key,value:generated+text.slice(original.length)};
 if(clause&&text.includes(clause))return {key,value:text.replace(clause,()=>next)};
 if(!next||text.includes(next))return {key,value:text};
 const stop=text.search(/。|，参考样图 [A-Z]+\d{2}/u);
 const value=stop<0?text.trimEnd()+next+'。':text.slice(0,stop)+next+text.slice(stop);
 return {key,value}
}
function updateDraft(){
 const {key,value}=draftFor(signature);
 const {s,i,master,only}=reading;
 const model=$('#targetModel').value.trim();
 const original=invocation(s,i,{useMaster:master,onlyPrompt:only,model});
 const clause=markClause(signature);
 $('#draft').value=value;
 $('#draft').oninput=event=>reading.drafts.set(key,{text:event.target.value,original,clause})
}
function openDetail(s,i,fromCompare){
 reading={s,i,mode:fromCompare?compare.mode:'fit',bg:fromCompare?compare.bg:'light',master:false,only:false,fromCompare,drafts:new Map()};
 renderDetail();detail.showModal();
}
const narrow=()=>matchMedia('(max-width:710px)').matches;
function gridSize(){
 const wide=compare.mode==='512'?1670:compare.mode==='320'?1160:1000;
 return Math.min(compare.items.length,matchMedia('(min-width:'+wide+'px)').matches?3:2)
}
// Keep a pinned sample separate from the range of pictures being paged.
function compareWindow({items,layout,index,pin,offset},size){
 if(layout==='flip')return {visible:[index],start:index,end:index+1,total:items.length};
 const rest=items.map((_,j)=>j).filter(j=>j!==pin);
 const slots=size-(pin===null?0:1);
 const start=Math.max(0,Math.min(offset,rest.length-slots));
 const visible=rest.slice(start,start+slots);
 if(pin!==null)visible.unshift(pin);
 return {visible,start,end:start+slots,total:rest.length}
}
function compareCard(pos){
 const {items,pin,layout,mode}=compare;
 const [id,i]=items[pos],s=byID.get(id),pic=s.images[i],fixed=pos===pin;
 const flip=layout==='flip',w=Number(mode);
 const art=pic?`<a href="${pic.original}" ${blank} ${action('open',id)} data-index="${i}" class="sheet" aria-label="预览${s.name}"><img src="${pic.src}" style="${w?'width:'+w+'px':''}" alt="${esc(pic.alt)}"></a>`:`<div class="sheet"><p>仅文字规则 · 暂无样图</p>${palette(s)}</div>`;
 const pinButton=!flip&&items.length>2?`<button class="pin" ${action('pin',pos)} ${pressed(fixed)} aria-label="${fixed?'取消固定':'固定'}${s.name}">${icon('pin')}${fixed?'已固定':'固定'}</button>`:'';
 return `<section class="column${fixed&&!flip?' pinned':''}" data-pos="${pos}">
   <div class="between">
    <div><h3>${s.name}${pic?'<span class="sample-id">'+pic.sampleId+'</span>':''}</h3>
    <p class="fit-note">${pic?.fit||s.fit}</p></div>
    ${pinButton}${favoriteButton(s,i)}
   </div>
   ${art}
   <div class="act">
    <button class="frame" ${action('open',id)} data-index="${i}">${pic?'正文预览':'查看规则'}</button>
    ${copyButton(s,i)}
   </div>
   <details class="guidance" ${flip&&!narrow()?'open':''}>
    <summary>画法与取舍</summary>
    <dl><dt>${pic?'看哪里':'适用问题'}</dt><dd>${pic?.focus||s.brief}</dd>
     <dt>${pic?'画新图时':'排版'}</dt><dd>${pic?.caution||s.limit}</dd>
     <dt>样图</dt><dd>${pic?.title||'仅文字规则'}${pic?.referenceOnly?' · 仅指定时参考':''}</dd>
     <dt>适合</dt><dd>${s.tags.join(' · ')}</dd>
     <dt>画风</dt><dd>${s.looks.join(' · ')}${pic?' · '+(id==='bookshelf-handdrawn'?'样图透明':id==='chalkboard'||id==='pixel-art'?'深色':'浅色'):''}</dd>
     <dt>建议密度</dt><dd>${s.density}</dd>
     <dt>取舍</dt><dd>${pic?s.limit:s.visual}</dd>
    </dl>
   </details>
  </section>`
}
function renderCompare(focusKey,focusValue){
 const {items,bg,mode,group,layout,index,pin}=compare;
 const flip=layout==='flip',w=Number(mode)||0;
 compareWidth=gridSize();
 const page=compareWindow(compare,compareWidth);
 if(!flip)compare.offset=page.start;
 const count=items.length;
 const ratio=Math.max(...items.map(([id,i])=>{const pic=byID.get(id).images[i];return pic?pic.height/pic.width:0}));
 const dimensions=w?`--art-h:${Math.ceil(w*ratio+2)}px;--min:${w+22}px`:'';
 const note=compare.rulesOnly?'这组只有文字规则，无法检验样图在正文中的可读性。':group?.note||'跨题材对比，重点看画风和排版。';
 const switcher=flip?`<div class="film" role="group" aria-label="切换画风">${items.map(([id],j)=>`<button ${action('flip',j)} ${pressed(index===j)}>${byID.get(id).name}</button>`).join('')}</div>`:'';
 const pager=!flip&&page.total>page.end-page.start?`<div class="compare-nav">
   ${control('pan','-1','left','向左看',page.start===0?'disabled':'')}
   <span aria-live="polite">${pin===null?'':'其余 '}${page.start+1}–${page.end} / ${page.total}</span>
   ${control('pan','1','right','向右看',page.end===page.total?'disabled':'')}
 </div>`:'';
 const [id,i]=items[index],s=byID.get(id);
 comparison.innerHTML=`<div class="compare-head">
  <h2 id="comparison-title">${group?group.title+' · 同题对比':'自由对比'}<small>${count} 种风格</small></h2>
  ${toolbar(compare,false)}${pager}${control('close','','close','关闭预览')}</div>${switcher}
  <div class="layer stage ${bg}"><div data-width="${mode}" class="compare-track ${flip?'flip':'grid'}" style="--n:${page.visible.length};${dimensions}">${page.visible.map(compareCard).join('')}</div></div>
  <div class="hint"><button data-action="mark" class="markEdit">设置署名</button><span>${note}${w?' 图宽 '+w+' CSS px，空间不足可横滑。':''}</span></div>
  ${flip?`<div class="mobile-actions">${favoriteButton(s,i,true)}<button class="frame" ${action('open',id)} data-index="${i}">正文预览</button>${copyButton(s,i)}</div>`:''}`;
 if(comparison.open){
  const selected=comparison.querySelector('[data-action=flip][aria-pressed=true]');
  selected?.scrollIntoView({block:'nearest',inline:'nearest'});
  const target=comparison.querySelector(`[data-action="${focusKey}"][data-value="${focusValue}"]:not(:disabled)`);
  (target||selected||comparison.querySelector('[data-action=pan]:enabled')||comparison.querySelector('[data-action=close]')).focus({preventScroll:true})
 }
}
function moveCompare(direction){
 if(compare.layout==='flip'){
  const n=compare.items.length;
  compare.index=(compare.index+n+direction)%n;
  renderCompare('flip',compare.index)
 }else{
  const page=compareWindow(compare,gridSize());
  if(direction<0?page.start===0:page.end===page.total)return;
  compare.offset+=direction;
  renderCompare('pan',direction)
 }
}
// Leave vertical scrolling, pinch zoom and panning oversize previews to the browser.
function onPictureSwipe(panel,select,directionChange){
 let start;
 panel.addEventListener('touchstart',event=>{
  const image=event.target.closest(select);
  const scroller=image?.closest('.canvas,.layer');
  start=event.touches.length===1&&scroller&&scroller.scrollWidth<=scroller.clientWidth+1?event.touches[0]:null
 },{passive:true});
 panel.addEventListener('touchcancel',()=>{start=null});
 panel.addEventListener('touchend',event=>{
  if(!start)return;
  const end=event.changedTouches[0],dx=end.clientX-start.clientX,dy=end.clientY-start.clientY;
  start=null;
  if(Math.abs(dx)>48&&Math.abs(dx)>Math.abs(dy)*1.5){
   if(event.cancelable)event.preventDefault();
   directionChange(dx<0?1:-1)
  }
 },{passive:false})
}
onPictureSwipe(comparison,'.compare-track .sheet',moveCompare);
onPictureSwipe(detail,'.sheet.fit img',step=>{
 const n=reading.s.images.length;
 if(n>1)detail.querySelector(`[data-action=image][data-value="${(reading.i+step+n)%n}"]`)?.click()
});
function pinColumn(pos){
 const page=compareWindow(compare,gridSize());
 const first=page.visible.find(j=>j!==pos);
 compare.pin=compare.pin===pos?null:pos;
 compare.offset=compare.pin===null?Math.min(pos,first):first-Number(first>pos);
 renderCompare('pin',pos)
}
comparison.addEventListener('keydown',event=>{
 if(detail.open||event.altKey||event.ctrlKey||event.metaKey)return;
 if(event.key==='ArrowLeft'||event.key==='ArrowRight'){
   event.preventDefault();moveCompare(event.key==='ArrowLeft'?-1:1)
 }
});
function openCompare(whole){
 const items=whole?whole.items:[...picks];
 if(items.length<2)return;
 const group=whole||topics.find(t=>items.every(([id,i])=>topicOf(id,i)===t));
 compare={items,rulesOnly:items.every(([id])=>!byID.get(id).images.length),mode:'fit',bg:'light',
   layout:narrow()?'flip':'grid',index:0,offset:0,pin:null,group};
 renderCompare();comparison.showModal()
}
let compareWidth;
function reflowComparison(){
 if(!comparison.open||detail.open)return;
 if(compareWidth!==gridSize())renderCompare()
}
window.addEventListener('resize',reflowComparison);
function resetFilters(){
 look='全部';$('#query').value='';
}
function chooseSection(key){
 resetFilters();
 scene=scenes.includes(key)?key:'';
 view=scene?'all':key;
 if(!Object.hasOwn(views,view))view='all';
 render(true);window.scrollTo(0,0)
}
function changeCard(s,i){
 positions.set(s.id,i);
 const target=document.getElementById(s.id);
 if(target)target.outerHTML=card(s);
 if(view!=='topics')shortcuts(matching(false))
}
function setMenu(open){
 document.body.classList.toggle('nav-open',open);
 $('main').inert=open;
 $('#tray').inert=open;
 $('#phone button').setAttribute('aria-expanded',open);
 if(open)$('#phoneClose').focus();
 else if(matchMedia('(max-width:840px)').matches)$('#phone button').focus({preventScroll:true})
}
function refreshPanel(el){
 const isDetail=el.closest('dialog')===detail;
 const panel=isDetail?detail:comparison;
 const scroll=panel.querySelector('.layer');
 const pos=['mode','layout'].includes(el.dataset.action)?[0,0]:[scroll.scrollLeft,scroll.scrollTop];
 const key=el.dataset.action,value=el.dataset.value;
 const state=isDetail?reading:compare;
 if(key==='tone'){
  state.bg=value;
  panel.querySelector('.stage').classList.toggle('night',value==='night');
  panel.querySelectorAll('[data-action=tone]').forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.value===value));
  return
 }
 if(key==='mode')state.mode=value;
 if(key==='layout'&&state.layout!==value){
   if(value==='flip'){
    const visible=compareWindow(compare,gridSize()).visible;
    if(!visible.includes(state.index))state.index=visible[0]
   }
   else if(state.index!==state.pin)state.offset=state.index-Number(state.pin!==null&&state.pin<state.index);
   state.layout=value;
 }
 if(key==='image'&&reading.i!==Number(value)){
  reading.i=Number(value);
  reading.master=false;
  $('#master').checked=false
 }
 if(isDetail){
  // Swap the image and reading mode without losing the draft or the details scroll position.
  const {s,i,mode}=reading;
  const stage=detail.querySelector('.stage');
  stage.innerHTML=visual(s,i,mode);
  detail.querySelectorAll('.toolbar [data-action=mode]').forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.value===mode));
  const im=s.images[i];
  detail.querySelector('.description').textContent=im.brief||s.brief;

  detail.querySelector('.reading-notes').innerHTML=readingNotes(im);
  detail.querySelector('.links').innerHTML=references(s,im);
  detail.querySelector('.config .fav').outerHTML=favoriteButton(s,i);
  detail.querySelector('.mobile-actions').outerHTML=detailActions(s,i);
  if(reading.shared)replaceHash('#sample-'+im.sampleId);
  $('#chosenId').textContent=im.sampleId;
  detail.querySelector('.pick').outerHTML=pickButton(s,i);
  updateDraft();
 }else{
  renderCompare(key,value);return
 }
 panel.querySelector('.layer').scrollTo(...pos);
 panel.querySelector(`[data-action="${key}"][data-value="${value}"]`)?.focus({preventScroll:true})
}
document.addEventListener('click',event=>{
 const el=event.target.closest('[data-action]');
 if(!el)return;
 if(el.tagName==='A'&&(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey||event.button!==0))return;
 event.preventDefault();
 const {action:key,value:id}=el.dataset;
 const s=byID.get(id),i=Number(el.dataset.index);
 const inCompare=el.closest('dialog')===comparison;
 if(['reset','nav','topic'].includes(key)){
  const next=key==='topic'?'#topic-'+id:key==='nav'&&id==='topics'?'#topic-'+topic.id:'#all';
  if(location.hash!==next)replaceHash(next);
 }
 const navigation=el.closest('#rail')&&document.body.classList.contains('nav-open');
 if(navigation)setMenu(false);
 switch(key){
  case 'menu':setMenu(true);break;
  case 'hideMenu':if(!navigation)setMenu(false);break;
  case 'nav':chooseSection(id);if(!navigation)$('#rail [aria-pressed=true]')?.focus({preventScroll:true});break;
  case 'reset':library?.home();chooseSection('all');break;
  case 'resetFilters':resetFilters();render(true);break;
  case 'topic':topic=topics.find(t=>t.id===id);resetFilters();render(true);break;
  case 'look':look=id;render(true);$('#looks [aria-pressed=true]').focus({preventScroll:true});break;
  case 'cols':columns=Number(id);save();filters();break;
  case 'step': {
   const j=(active(s)+Number(el.dataset.step)+s.images.length)%s.images.length;
   changeCard(s,j);
   document.getElementById(id).querySelector(`[data-step="${el.dataset.step}"]`).focus({preventScroll:true});break
  }
  case 'favorite':{
   const selected=toggleFavorite(s,i);
   render();
   $$('.fav').filter(b=>b.dataset.value===id).forEach(b=>{
     b.setAttribute('aria-pressed',selected);
     b.title=selected?'取消收藏':'收藏';
     const label=b.querySelector('span');
     if(label)label.textContent=selected?'已收藏':'收藏'
   });
   if(!detail.open&&!comparison.open)(document.querySelector(`.fav[data-value="${id}"]`)||$('#results')).focus({preventScroll:true});
   break
  }
  case 'pick':{
   const row=el.closest('.act');
   if(picks.get(id)===i)picks.delete(id);
   else if(picks.has(id)||picks.size<4)picks.set(id,i);
   else{toast('最多对比 4 种风格，请先移除一种');return}
   tray();
   if(!detail.open&&picks.size&&row){
    // Keep the other buttons in this row above the floating comparison bar.
    const overlap=row.getBoundingClientRect().bottom-$('#tray').getBoundingClientRect().top+16;
    if(overlap>0)window.scrollBy(0,Math.ceil(overlap))
   }
   if(detail.open)toast(picks.has(id)?'已加入对比栏':'已从对比栏移除');
   (detail.open?detail:document).querySelector(`.pick[data-value="${id}"]`)?.focus({preventScroll:true});break
  }
  case 'remove':picks.delete(id);tray();break;
  case 'clear':picks.clear();tray();break;
  case 'compare':openCompare(false);break;
  case 'topicCompare':openCompare(topics.find(t=>t.id===id));break;
  case 'flip':compare.index=Number(id);renderCompare(key,id);break;
  case 'pin':pinColumn(Number(id));break;
  case 'open':openDetail(s,i,inCompare);break;
  case 'pan':moveCompare(Number(id));break;
  case 'share':if(samplesById.has(id)){
   const local=['localhost','127.0.0.1','[::1]'].includes(location.hostname);
   copy(sampleLink(id),local?'本地预览链接已复制，仅本机可用':'样图链接已复制')
  }break;
  case 'layout':case 'mode':case 'tone':case 'image':refreshPanel(el);break;
  case 'mark':openMark();break;
  case 'forgetSign':applyMark(freshMark(),true);break;
  case 'help':$('#guide').showModal();break;
  case 'close':el.closest('dialog').close();break;
  case 'copy':copy(invocation(s,i));break;
  case 'copyDraft':copy($('#draft').value);break
 }
});
document.addEventListener('change',event=>{
 const t=event.target;
 if(t.id==='master'||t.id==='promptOnly'){
   reading[t.id==='master'?'master':'only']=t.checked;updateDraft()
 }
});
$('#sort').addEventListener('change',()=>render());
$('#query').addEventListener('input',()=>{render(true);window.scrollTo(0,0)});
document.addEventListener('keydown',event=>{
 if($('dialog[open]'))return;
 if(document.body.classList.contains('nav-open')){
  if(event.key==='Escape')setMenu(false);
  return
 }
 if(view!=='topics'&&event.key==='/'&&event.target!==$('#query')&&!event.ctrlKey&&!event.metaKey){
   event.preventDefault();$('#query').focus();$('#query').select()
 }
});
detail.addEventListener('close',()=>{
 if(detail.open)return;
 reflowComparison();
 if(reading.shared&&location.hash.startsWith('#sample-'))replaceHash('#all');
 if(!reading.fromCompare){
  const s=reading.s;
  if(view!=='topics'&&active(s)!==reading.i)changeCard(s,reading.i);
  const target=document.getElementById(s.id);
  if(target&&!target.contains(document.activeElement))target.querySelector('.view')?.focus({preventScroll:true})
 }
});
function closeOnBackdrop(d){
 d.addEventListener('click',event=>{
   if(event.target!==d)return;
   const b=d.getBoundingClientRect();
   if(event.clientX<b.left||event.clientX>b.right||event.clientY<b.top||event.clientY>b.bottom)d.close()
 })
}
$$('dialog').forEach(closeOnBackdrop);
matchMedia('(max-width:840px)').addEventListener('change',()=>{if(document.body.classList.contains('nav-open'))setMenu(false)});
function replaceHash(hash){
 try{history.replaceState(null,'',hash)}catch{/* File URLs may restrict history changes. */}
}
function route(){
 const key=location.hash.slice(1);
 if(detail.open)detail.close();
 if(comparison.open)comparison.close();
 if(library?.route(key))return;
 if(key.startsWith('sample-')){
  const sample=samplesById.get(key.slice(7).toUpperCase());
  chooseSection('all');
  if(!sample){toast('这张样图不存在或已下架，请重新选择');replaceHash('#all');return}
  changeCard(sample.s,sample.i);
  document.getElementById(sample.s.id).scrollIntoView({block:'center'});
  openDetail(sample.s,sample.i,false);reading.shared=true
 }else if(byID.has(key)){
  chooseSection('all');document.getElementById(key).scrollIntoView({block:'center'})
 }else if(key==='text-styles'){
  chooseSection('all');document.getElementById('highlighter-notes').scrollIntoView({block:'start'})
 }else if(key==='topics'||topics.some(t=>'topic-'+t.id===key)){
   topic=topics.find(t=>'topic-'+t.id===key)||topics[0];chooseSection('topics')
 }
 else if(key==='all')chooseSection('all');
 else render(true)
}
window.addEventListener('storage',event=>{
 if(event.key!==signKey&&event.key!==null)return;
 signature=readMark();
 if(markDialog.open)markDialog.close();
 refreshMark()
});
// Only the web build includes the other collections and their interface.
const library=libraries?setupLibraries(libraries):null;
window.addEventListener('hashchange',route);
refreshMark();
route();
