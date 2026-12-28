function mountAuthorLink(art) {
 $('#github').insertAdjacentHTML('beforebegin', `
  <a id="author-link" href="https://me.javaguide.cn/" target="_blank" rel="noopener noreferrer"
     aria-label="作者小 G，探索我的宇宙（在新标签页打开）">
    <span class="author-label">
      <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round">
        <path d="M3 21h10a8 8 0 0 0 8-8V8a2 2 0 0 0-4 0v5M18 6l-1-3m3 3 2-3"/>
        <circle cx="9.5" cy="12.5" r="7.5"/>
        <path d="M2 12.5a5.6 5.6 0 0 0 11.2 0 3.7 3.7 0 0 0-7.4 0 1.9 1.9 0 0 0 3.8 0"/>
      </svg>
      <span>作者小 G</span><span aria-hidden="true">↗</span>
    </span>
    <span class="author-card" aria-hidden="true" style="--moon:url(${esc(art)})">
      <strong>你好，我是小 G<b>。</b></strong>
      <small>JavaGuide 作者 · 独立开发者</small>
      <span>探索我的宇宙 ↗</span>
    </span>
  </a>`);
 const author = $('#author-link');
 const reset = () => author.classList.remove('dismissed');
 author.addEventListener('mouseenter',reset);
 author.addEventListener('focus',reset);
 document.addEventListener('keydown',event=>{
   if (event.key === 'Escape') author.classList.add('dismissed');
 });
}

function setupLibraries(data) {
 const kinds = {all:'AI 插图', svg:'SVG 技术图', drawio:'draw.io 图表'};
 const files = ['svg','drawio'];
 const keyFor = (kind, item) => `${kind}-${item.id}`;
 // The architecture example moved with its editable source. Keep old links and stars.
 const canonicalKey = key => key === 'svg-system-overview' ? 'drawio-system-overview' : key;
 const index = new Map();
 const groups = {};
 for (const kind of files) {
   groups[kind] = [...new Set(data[kind].flatMap(item => item.groups))];
   for (const item of data[kind]) index.set(keyFor(kind,item), item);
 }
 const storageKey = 'xg-tech-diagrams-file-favorites-v1';
 function readStars() {
   let ids;
   try { ids = JSON.parse(localStorage.getItem(storageKey)) } catch {}
   return new Set(Array.isArray(ids) ? ids.map(canonicalKey).filter(id => index.has(id)) : []);
 }
 let stars = readStars(), kind = 'all', group = '', shown = [], opened = null;
 const query = $('#query'), list = $('#list'), title = $('h1'), bar = $('.topbar');
 const artFooter = $('.rail-foot'), originalLabel = $('.group-label').textContent;
 const entry = files.find(k=>location.pathname?.endsWith('/'+data.pages?.[k].href)) || 'all';
 const section = document.createElement('div');
 section.className = 'collection-row';
 bar.after(section);
 section.append(title, $('.controlbar'));
 section.insertAdjacentHTML('afterend',data.stylePicker);
 Object.assign(icons,{
   vector:'M2 4h4v4H2zM18 4h4v4h-4zM6 6h12M10 16h4v4h-4zM4 8q0 9 6 10M20 8q0 9-6 10',
   download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
   two:'M3 4h18v16H3zM12 4v16',
   minus:'M5 12h14'
 });
 const glyphs = {all:'封面', svg:'vector', drawio:'架构'};
 bar.insertAdjacentHTML('afterbegin', `<nav id="collections" aria-label="选择图集">
   ${Object.keys(kinds).map(k=>`<a href="${data.pages[k].href}" data-kind="${k}">${icon(glyphs[k])}${kinds[k]}<span hidden></span></a>`).join('')}
 </nav>`);
 const tabs = $$('#collections a');
 // Real links for new tabs and crawlers. Keep search, favorites and scroll behavior in this tab.
 $('#collections').addEventListener('click',event=>{
   const tab = event.target.closest('a[data-kind]');
   if (!tab || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
   event.preventDefault();
   location.hash = tab.dataset.kind;
 });
 mountAuthorLink(data.authorArt);
 query.placeholder = '搜索主题、样图编号或图中文字';
 query.setAttribute('aria-label','搜索三个图集');
 $('.skip').textContent = '跳到配图列表';
 $('#rail').setAttribute('aria-label','图集导航');
 $('.skip').addEventListener('click', event=>{
   event.preventDefault();
   $('#results').focus({preventScroll:true});
   $('#results').scrollIntoView();
 });
 section.insertAdjacentHTML('beforeend', `<div id="file-controls" class="filterline" hidden>
   <label class="file-select"><select id="group-filter" aria-label="筛选分类"></select></label>
   <button id="quick-star" class="frame" data-lib="favorites" aria-label="我的收藏">${icon('star')}收藏</button>
   <label class="sort">${icon('sort')}<select id="file-sort" aria-label="图例排序"><option value="default">默认排序</option><option value="fav">收藏优先</option><option value="name">按名称排序</option></select>${icon('right')}</label>
   <div id="file-columns" class="seg" role="group" aria-label="图集布局">
    <button aria-label="两列" title="两列" data-lib="cols" data-id="2">${icon('two')}</button>
    <button aria-label="三列" title="三列" data-lib="cols" data-id="3">${icon('three')}</button>
   </div>
 </div>`);
 $('#rail').insertAdjacentHTML('beforeend',`<div class="rail-foot" id="file-foot" hidden>
  <button class="navitem" data-lib="help">${icon('help')}使用帮助</button>
  <a class="navitem" id="file-terms" ${blank}></a>
 </div>`);
 const fileControls = $('#file-controls'), fileFoot = $('#file-foot'), select = $('#group-filter');
 let cols = 3;
 const categoryLabel = () => kind === 'svg' ? '按技术关系' : '按图表类型';
 const allTitle = () => kind === 'svg' ? '全部图例' : '全部图表';
 const isStarred = item => stars.has(keyFor(kind,item));
 const isFav = () => view === 'fav';
 const tabLabels = {svg:'SVG',drawio:'.drawio'};
 function setMode(next) {
   const art = next === 'all';
   kind = next;
   group = '';
   look = '全部';
   scene = '';
   if (!isFav()) view = 'all';
   document.body.dataset.collection = kind;
   document.title = data.pages[kind].title;
   $('.group-label').textContent = art ? originalLabel : categoryLabel();
   $('#scenes').setAttribute('aria-label',$('.group-label').textContent);
   $('#markButton').hidden = artFooter.hidden = !art;
   fileControls.hidden = fileFoot.hidden = art;
   $('#svg-styles').hidden = kind !== 'svg';
   $('#tray').hidden = !art || !picks.size;
   if (!art) {
     select.innerHTML = '<option value="">全部分类</option>'+groups[kind].map(g=>`<option>${esc(g)}</option>`).join('');
     const terms = $('#file-terms');
     terms.href = kind === 'svg' ? data.svgLicense : 'LICENSE.txt';
     terms.innerHTML = icon('external') + (kind === 'svg' ? '样图说明' : 'MIT 许可证');
   }
   for (const tab of tabs) {
     if (tab.dataset.kind === kind) tab.setAttribute('aria-current','page');
     else tab.removeAttribute('aria-current');
   }
 }
 // Search the source labels as well as the short titles displayed on the cards.
 const compact = text => normalize(text).replace(/\s+/g,'');
 const labels = new Map([...index.values()].map(item => [item,
   [item.id,item.title,...item.groups,item.caption,item.alt,item.search].map(compact)]));
 function matches(which) {
   const words = splitSearchTerms(normalize(query.value));
   return data[which].filter(item =>
     (!isFav() || stars.has(keyFor(which,item))) && words.every(w => labels.get(item).some(term => term.includes(w))));
 }
 function updateTabs(total) {
   const q = query.value.trim(), hasCounts = Boolean(q) || isFav();
   const other = [];
   for (const tab of tabs) {
     const k = tab.dataset.kind, badge = tab.querySelector('span');
     badge.hidden = !hasCounts;
     if (!hasCounts) continue;
     const count = k === kind ? total : k === 'all'
       ? styles.filter(s => (!isFav() || favorites.has(s.id)) && searchMatch(s,q)).length
       : matches(k).length;
     badge.textContent = count;
     if (k !== kind && count) other.push(`<a class="btn soft" href="#${k}">${kinds[k]} · ${count}${icon('right')}</a>`);
   }
   if (!total && other.length) {
     list.innerHTML = `<div class="empty">${icon('search')}<h3>当前分类没有匹配项</h3>
       <p>${isFav()?'可以查看其他图集的收藏':'在其他图集里找到了相关配图'}</p><div class="tabs">${other.join('')}</div>
       <button data-lib="clear" class="small-link">清除筛选</button></div>`;
   }
 }
 function sidebarFiles() {
   const row = (act, id, text, glyph, count, active) =>
     `<button class="navitem" data-lib="${act}" data-id="${esc(id)}" ${pressed(active)}>${icon(glyph)}${esc(text)}<span class="count" aria-hidden="true">${count}</span></button>`;
   $('#views').innerHTML = row('all','',allTitle(),'grid',data[kind].length,!isFav()&&!group) +
     row('favorites','',views.fav,'star',data[kind].filter(isStarred).length,isFav());
   const types = {'流程图':'流程','架构图':'架构','时序图':'并发','状态图':'link','ER 图':'数据','思维导图':'原理',
     '位置与范围':'grid','编号与归属':'link','并发与时序':'并发','分工与数据来源':'layers',
     '重复操作与结果':'流程','金额与统计口径':'数据','同一案例的连续配图':'split'};
   $('#scenes').innerHTML = groups[kind].map(g =>
     row('filter',g,g,types[g]||'layers',data[kind].filter(item=>item.groups.includes(g)).length,group===g)).join('');
   select.value = group;
   $('#quick-star').setAttribute('aria-pressed',isFav());
   for (const b of $$('#file-columns button')) b.setAttribute('aria-pressed', Number(b.dataset.id) === cols);
 }
 function starButton(item) {
   const on = isStarred(item), label = (on ? '取消收藏' : '收藏') + item.title;
   return `<button class="iconbtn fav" data-lib="star" data-id="${item.id}" ${pressed(on)} aria-label="${esc(label)}" title="${on?'取消收藏':'收藏'}">${icon('star')}</button>`;
 }
 function actions(item) {
   return `<a class="btn frame" href="${esc(item.download)}" download="${item.id}.${kind}" aria-label="下载${esc(item.title)} ${tabLabels[kind]}">${icon('download')}下载 ${tabLabels[kind]}</a>
     <button class="soft" data-lib="copy" data-id="${item.id}" aria-label="复制${esc(item.title)}调用语句">${icon('copy')}复制调用</button>`;
 }
 function invocationFor(item) {
   return kind === 'svg'
     ? `$xg-svg 参考「${item.title}」的构图，用这段内容画一张可编辑的 SVG。`
     : `$xg-drawio ${item.prompt}`;
 }
 function fileCard(item) {
   const name = esc(item.title), open = `data-lib="open" data-id="${item.id}"`;
   const category = group || (item.groups.length > 2 ? '多图合集' : item.groups.join(' · '));
   const info = item.pages?.length > 1 ? ` · ${item.pages.length} 页` : '';
   return `<article class="card file-card" id="file-${item.id}" data-id="${item.id}">
    <div class="art"><button class="view" ${open} aria-label="放大预览 · ${name}">
      <img src="${esc(item.src)}" alt="${esc(item.alt)}" width="${item.width}" height="${item.height}" loading="lazy" decoding="async">
      <span class="zoom">${icon('zoom')}</span></button></div>
    <div class="info">
      <div class="file-meta">${esc(category)}${info}</div>
      <div class="cardhead"><h3><button class="name" ${open}>${name}</button></h3>${starButton(item)}</div>
      <p>${esc(item.caption)}</p>
      <div class="act">${actions(item)}</div>
    </div></article>`;
 }
 function renderFiles() {
   if (kind === 'all') return false;
   sidebarFiles();
   $('.search').hidden = false;
   for (const el of $$('.controlbar,#shortcuts,#topicTools')) el.hidden = true;
   $('#favoriteNote').hidden = !isFav();
   $('#heading').textContent = group || (isFav() ? views.fav : allTitle());
   const q = query.value.trim();
   $('#applied').hidden = !q;
   $('#applied').innerHTML = `搜索「${esc(q)}」 <button data-lib="clear">清除筛选 ${icon('close')}</button>`;
   shown = matches(kind).filter(item => !group || item.groups.includes(group));
   const sort = $('#file-sort').value;
   if (sort === 'fav') shown.sort((a,b) => Number(isStarred(b))-Number(isStarred(a)));
   if (sort === 'name') shown.sort((a,b) => a.title.localeCompare(b.title,'zh-CN'));
   $('#total').textContent = shown.length + (kind === 'svg' ? ' 张' : ' 份');
   list.classList.toggle('wide-files',cols === 2);
   list.classList.remove('dense');
   const empty = isFav() && !q ? '还没有收藏，点图例上的星标就能保存' : '没有找到匹配的图例';
   list.innerHTML = shown.map(fileCard).join('') ||
     `<div class="empty">${icon(isFav()?'star':'search')}<h3>${empty}</h3><button class="primary" data-lib="all">查看全部</button></div>`;
   updateTabs(shown.length);
   return true;
 }
 const modal = document.createElement('dialog');
 modal.id = 'file-preview';
 modal.setAttribute('aria-labelledby','file-title');
 modal.innerHTML = `<div class="dialoghead">
   <h2 id="file-title" data-view-title></h2>
   <div class="row">
     <button class="iconbtn" data-lib="prev" aria-label="上一张">${icon('left')}</button>
     <span id="file-position"></span>
     <button class="iconbtn" data-lib="next" aria-label="下一张">${icon('right')}</button>
     <button class="iconbtn" data-view-close autofocus aria-label="关闭预览">${icon('close')}</button>
   </div>
 </div>
 <div class="file-body">
   <div class="file-stage">
     <div tabindex="0" data-view-stage aria-label="放大预览"></div>
     <div data-view-tools class="row">
       <button data-view-fit>适应</button><button data-view-original>原尺寸</button>
       <button data-view-width="320">320</button><button data-view-width="480">480</button>
       <button class="iconbtn" data-view-smaller aria-label="缩小">${icon('minus')}</button>
       <output data-view-output aria-label="图宽"></output>
       <button class="iconbtn" data-view-larger aria-label="放大">${icon('plus')}</button>
     </div>
   </div>
   <section id="file-info" aria-label="图例说明"></section>
 </div>`;
 document.body.append(modal);
 const show = setupImageViewer(modal);
 function preview(item) {
   const source = document.getElementById('file-'+item.id)?.querySelector('img');
   if (!source) return;
   opened = item;
   $('#file-position').textContent = `${shown.indexOf(item)+1} / ${shown.length}`;
   for (const b of $$('#file-preview .dialoghead [data-lib]')) b.disabled = shown.length < 2;
   const pages = item.pages?.length > 1 ? `<details class="file-pages"><summary>源文件共 ${item.pages.length} 页 · 预览第 1 页</summary>
      <ol>${item.pages.map(p=>`<li>${esc(p)}</li>`).join('')}</ol></details>` : '';
   const more = pages ? '目录与调用' : '编辑调用';
   $('#file-info').innerHTML = `<div class="file-summary"><div class="between">
     <strong>${esc(item.groups.length > 2 ? '多图合集' : item.groups.join(' · '))}</strong>
     <button data-lib="expand" class="small-link" data-label="${more}" aria-expanded="false" aria-controls="file-more">${more}</button>
     ${starButton(item)}</div>
     <p>${esc(item.caption)}</p>
     <div id="file-more">${pages}
     <label for="file-call">给助手的调用语句</label>
     <textarea id="file-call" rows="${kind==='svg'?3:5}" spellcheck="false">${esc(invocationFor(item))}</textarea>
     <div class="between"><button class="small-link" data-lib="link">${icon('link')}复制链接</button>
     ${kind==='svg' ? `<a class="small-link" href="${data.svgLicense}" ${blank}>样图说明 ${icon('external')}</a>` :
     `<a class="small-link" href="${item.src}" ${blank}>打开 ${item.src.endsWith('.svg')?'SVG':'PNG'} ${icon('external')}</a>`}</div></div>
   </div><div class="act">${actions(item)}</div>`;
   $('#file-info').scrollTop = 0;
   show(source,item.title);
   replaceHash('#'+keyFor(kind,item));
 }
 function step(delta) {
   if (!opened || shown.length < 2) return;
   preview(shown[(shown.indexOf(opened)+delta+shown.length)%shown.length]);
 }
 modal.addEventListener('keydown',event=>{
   if (event.target.matches('textarea,input') || event.altKey || event.metaKey || event.ctrlKey) return;
   if (event.key==='ArrowLeft' || event.key==='ArrowRight') {
     // Leave the arrow keys for horizontal scrolling when the user zooms in.
     const stage = modal.querySelector('[data-view-stage]');
     if (stage.scrollWidth > stage.clientWidth && event.target === stage) return;
     event.preventDefault();
     step(event.key==='ArrowRight'?1:-1);
   }
 });
 modal.addEventListener('close',()=>{
   if (modal.open) return;
   $('#file-info').replaceChildren();
   if (!opened) return;
   const id = opened.id;
   if (location.hash === '#'+keyFor(kind,opened)) replaceHash('#'+kind);
   opened = null;
   renderFiles();
   const card = document.getElementById('file-'+id);
   (card?.querySelector('.view') || $('#results')).focus({preventScroll:true});
   if (card && (card.getBoundingClientRect().bottom < 0 || card.getBoundingClientRect().top >= innerHeight))
     card.scrollIntoView({block:'center'});
 });
 closeOnBackdrop(modal);
 function help() {
   const dialog = $('#file-help');
   const svg = kind === 'svg';
   dialog.innerHTML = header('file-help',kinds[kind],'')+`<div class="explain">
    <p>${svg?'按位置、时序、归属等技术关系挑选构图，也能直接搜图里的字，比如「布隆过滤器」。':'按图表类型筛选，点开多页文件可以查看目录。预览展示第一页，下载的源文件包含所有页面。'}</p>
    <p>点击图片可以放大，左右方向键切换图例。手机上可双指缩放。星标只保存在当前浏览器，清除网站数据后会丢失。</p>
    <p>${svg?'把复制的调用语句和自己的原文一起发给装有 xg-svg 的助手。示例提供构图，实际数据取自你的原文。':'把复制的调用语句发给装有 xg-drawio 的助手，或直接下载 .drawio 文件，用 draw.io 打开后拖动节点、编辑连线。'} 可在预览里修改调用语句。复制链接不会带上你填写的内容。</p>
    ${svg?`<p><a class="small-link" href="${data.svgLicense}" ${blank}>样图使用范围 ${icon('external')}</a>　<a class="small-link" href="${data.upstreamLicense}" ${blank}>上游许可 ${icon('external')}</a></p>`:''}
   </div>`;
   dialog.showModal();
 }
 document.body.insertAdjacentHTML('beforeend','<dialog id="file-help" aria-labelledby="file-help-title"></dialog>');
 closeOnBackdrop($('#file-help'));
 function toggle(item) {
   const key = keyFor(kind,item);
   if (stars.has(key)) stars.delete(key); else stars.add(key);
   try { localStorage.setItem(storageKey,JSON.stringify([...stars])) }
   catch { toast('收藏仅在当前页面有效，无法写入浏览器存储') }
   if (modal.open) {
     $('#file-info .fav').outerHTML = starButton(item);
     $('#file-info .fav').focus({preventScroll:true});
   } else {
     renderFiles();
     (document.getElementById('file-'+item.id)?.querySelector('.fav') || $('#results')).focus({preventScroll:true});
   }
 }
 window.addEventListener('storage',e=>{
   if (e.key !== storageKey && e.key !== null) return;
   stars = readStars();
   if (opened) $('#file-info .fav').outerHTML = starButton(opened);
   else renderFiles();
 });
 function choose(nextGroup, fav=false) {
   group = nextGroup;
   view = fav ? 'fav' : 'all';
   renderFiles();
   window.scrollTo(0,0);
 }
 select.onchange = () => choose(select.value);
 $('#file-sort').onchange = renderFiles;
 document.addEventListener('click',event=>{
   const el = event.target.closest('[data-lib]');
   if (!el) return;
   const {lib,id} = el.dataset;
   const item = index.get(kind+'-'+id);
   if (el.closest('#rail') && document.body.classList.contains('nav-open')) setMenu(false);
   switch (lib) {
    case 'help': help(); break;
    case 'favorites': choose('', !isFav()); break;
    case 'all': query.value=''; choose(''); break;
    case 'clear':
      if (kind === 'all') chooseSection('all');
      else { query.value=''; choose('') }
      break;
    case 'filter': choose(group === id ? '' : id); break;
    case 'cols': cols = Number(id); renderFiles(); break;
    case 'star': toggle(item); break;
    case 'open': preview(item); break;
    case 'expand': {
      const expand = el.getAttribute('aria-expanded') !== 'true';
      el.setAttribute('aria-expanded',expand);
      el.textContent = expand ? '收起' : el.dataset.label;
      const summary = el.closest('.file-summary');
      summary.classList.toggle('expanded',expand);
      summary.scrollTop = 0;
      break;
    }
    case 'prev': step(-1); break;
    case 'next': step(1); break;
    case 'link': copy(location.origin+location.pathname+'#'+keyFor(kind,opened),
      ['127.0.0.1','localhost','[::1]'].includes(location.hostname)?'本地预览链接已复制，仅本机可用':'图例链接已复制'); break;
    case 'copy': copy(modal.open ? $('#file-call').value : invocationFor(item)); break;
    case 'style-copy': copy(el.dataset.call); break;
   }
 });
 function route(key) {
   key = canonicalKey(key || entry);
   const next = files.find(k=>key===k || key.startsWith(k+'-'));
   const fromFiles = kind !== 'all';
   if ($('#file-help').open) $('#file-help').close();
   if (modal.open) { opened = null; modal.close() }
   if (!next) {
     if (fromFiles) {
       setMode('all');
       if (key === 'all' || !key) { render(true); window.scrollTo(0,0); return true }
     }
     return false;
   }
   setMode(next);
   const deep = key !== next;
   if (deep) { query.value=''; view='all' }
   renderFiles();
   window.scrollTo(0,0);
   if (deep) {
     const item = index.get(key);
     if (item) preview(item);
     else { replaceHash('#'+kind); toast('图例不存在或已下架，请重新选择') }
   }
   return true;
 }
 setMode('all');
 return {renderFiles,updateTabs,route,home:()=>setMode('all')};
}
