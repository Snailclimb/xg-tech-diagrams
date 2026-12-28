// Optional offline check of the gallery's actual JS. No clipboard or image service.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const html = readFileSync(new URL('../skills/xg-tech-diagrams/gallery/index.html', import.meta.url), 'utf8');
const catalog = html.match(/<script[^>]*id="catalog"[^>]*>([\s\S]*?)<\/script>/)[1];
const source = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const nodes = new Map(), events = {};
function field(selector) {
  if (!nodes.has(selector)) nodes.set(selector, {
    textContent: selector === '#catalog' ? catalog : '', value: '',
    classList: {toggle() {}}, replaceChildren() { this.innerHTML = ''; },
    setAttribute(key, val) { this[key] = val; }, close() { this.open = false; },
    addEventListener() {}, showModal() { this.open = true; }
  });
  return nodes.get(selector);
}
const prefs = new Map();
const context = {
  localStorage: {getItem: k => prefs.get(k), setItem: (k, v) => prefs.set(k, v),
    removeItem: k => prefs.delete(k)},
  setTimeout() {}, clearTimeout() {},
  document: {querySelector: field, querySelectorAll: () => [],
    addEventListener(name, fn) { events[name] = fn; }},
  location: {hash: ''}, window: {addEventListener() {}, scrollTo() {}},
  matchMedia: () => ({addEventListener() {}}),
};
runInNewContext(source, context);
const model = field('#targetModel'), draft = field('#draft');
function choose(name) {
  model.value = name;
  model.oninput();
}
const toggle = (id, checked) => events.change({target: {id, checked}});
const catalogData = JSON.parse(catalog);
assert.match(html, /id="favoriteNote" hidden>收藏仅保存在当前浏览器中/);
assert.equal(field('#favoriteNote').hidden, true);
runInNewContext("view = 'fav'; render()", context);
assert.equal(field('#favoriteNote').hidden, false);
assert.match(field('#list').innerHTML, /还没有收藏风格/);
runInNewContext("favorites.add('bookshelf-handdrawn'); render()", context);
assert.equal(field('#favoriteNote').hidden, false);
assert.match(field('#list').innerHTML, /书架手绘/);
runInNewContext("favorites.clear(); view = 'all'; render()", context);
assert.equal(field('#favoriteNote').hidden, true);
assert.equal(prefs.size, 0);
console.log('Local favorites notice OK');

const encyclopedia = catalogData.styles.find(s => s.code === 'R');
for (const [scene, id] of [['算法推演','R01'], ['方案对比','R02'], ['执行流程','R03'], ['原理讲解','R04'], ['','R01']]) {
  runInNewContext('scene = ' + JSON.stringify(scene), context);
  const match = context.searchMatch(encyclopedia, '');
  assert.equal(encyclopedia.images[match.index].sampleId, id);
}
const bookshelf = catalogData.styles.find(s => s.id === 'bookshelf-handdrawn');
for (const style of catalogData.styles) {
  const hasSheet = ['bookshelf-handdrawn','concept-handdrawn','scene-handdrawn'].includes(style.id);
  for (const pic of style.images) {
    const links = context.references(style, pic);
    if (hasSheet) {
      assert.ok(links.includes('href="../assets/style-references/' + style.id + '.png"'));
      assert.match(links, /默认母版/);
      assert.ok(links.includes('href="' + pic.original + '"'));
    } else assert.doesNotMatch(links, /默认母版/);
  }
}
for (const [scene, id] of [['架构设计','BK20'], ['数据变化','BK21'], ['方案对比','BK18'], ['原理讲解','BK22'], ['执行流程','BK04'], ['','BK04']]) {
  runInNewContext('scene = ' + JSON.stringify(scene), context);
  assert.equal(bookshelf.images[context.searchMatch(bookshelf, '').index].sampleId, id);
}
for (const topic of catalogData.topics) {
  for (const [styleId, index] of topic.items) {
    const style = catalogData.styles.find(s => s.id === styleId);
    assert.equal(context.searchMatch(style, topic.title).index, index, topic.title + ' ' + styleId);
    if (topic.id === 'cache') assert.equal(context.searchMatch(style, '缓存 命中').index, index);
    const expected = {workflow: /审批/, cache: /写回缓存/, tools: /内置工具/};
    assert.match(context.bodyText(style.images[index]).join(''), expected[topic.id]);
  }
}
function searchSamples(q, section='all') {
  context.chooseSection(section);
  field('#query').value = q;
  context.render(true);
  return Array.from(field('#list').innerHTML.matchAll(/class="sample-id">([^<]+)/g), m => m[1]);
}
for (const section of ['all', 'common']) {
  assert.deepEqual(searchSamples('', section).slice(0, 3), ['BK04', 'S01', 'T01']);
}
for (const [query, equivalent, first] of [
  ['MtLs证书','mTLS 证书','BK22'], ['lru缓存','LRU 缓存','R01'], ['MQ','消息队列','E01'],
  ['架构图','系统架构','BK20'], ['流程图','执行流程','G01'], ['时序图','并发时序','D01']
]) {
  const matches = searchSamples(query);
  assert.equal(matches[0], first, query);
  assert.deepEqual(matches, searchSamples(equivalent), query);
}
for (const category of Object.keys(catalogData.recommended)) {
  assert.deepEqual(searchSamples(category), searchSamples('', category), category);
}
assert.equal(searchSamples('书架手绘')[0], 'BK04');
assert.equal(searchSamples('方案对比')[0], 'BK18');
assert.deepEqual(bookshelf.images.map(im => im.sampleId), ['BK04','BK17','BK18','BK19','BK20','BK21','BK22']);
for (const [query, id] of [
  ['开工前','BK17'], ['DESIGN.md','BK18'], ['grilling','BK19'],
  ['测试隔离','BK20'], ['429','BK21'], ['证书指纹','BK22'],
  ['概念手绘', 'S01'], ['S', 'S01'], ['检索器', 'S01'], ['文档切分', 'S02'],
  ['Graph Core', 'S03'], ['信息汇聚', 'S04'], ['程序上下文', 'S05'],
  ['Python 响应过滤', 'S06'], ['S 反向代理', 'S07'],
  ['T', 'T01'], ['场景手绘', 'T01'], ['T 消息确认', 'T01'], ['T 模型 重试', 'T02'],
  ['T 共享抓取', 'T03'], ['风险覆盖', 'T04'], ['参数注入', 'T05'], ['T Token 预算', 'T06']
]) {
  assert.equal(searchSamples(query)[0], id, query);
  assert.deepEqual(searchSamples(id), [id]);
}
for (const [alias, full] of [['微服务 架构图','微服务 架构设计'], ['缓存 流程图','缓存 执行流程']]) {
  assert.ok(searchSamples(alias).length);
  assert.deepEqual(searchSamples(alias), searchSamples(full));
}
assert.equal(searchSamples('并发时序')[0], 'D01');
assert.match(field('#list').innerHTML, /样图匹配[\s\S]*仅看画风/);
assert.deepEqual(searchSamples('分布式锁冲突'), []);
assert.match(field('#list').innerHTML, /data-action="nav" data-value="并发时序"/);
searchSamples('');
console.log('Content filters, multilingual search, topic lookup and workflow previews OK');
let total = 0;
for (const style of catalogData.styles) {
  for (let i = 0; i < Math.max(1, style.images.length); i++) {
    const pic = style.images[i];
    const links = context.references(style, pic);
    if (style.example) {
      assert.ok(links.includes('href="' + style.example + '"') && links.includes('示例提示词'));
    }
    assert.ok(!links.includes('.prompt.'));
    assert.equal(context.searchMatch(style, pic.sampleId.toLowerCase()).index, i);
    const quick = context.invocation(style, i);
    const name = style.name + '风格';
    assert.equal(quick, pic ? `$xg-tech-diagrams 用${name}配图。` : `$xg-tech-diagrams 按${name}，只写配图提示词。`);
    model.value = '';
    context.openDetail(style, i, false);
    assert.equal(draft.value, quick);
    assert.equal(field('#detail').innerHTML.includes('id="master"'), !!pic);
    if (pic) toggle('promptOnly', true);
    choose('Nano Banana');
    const prompt = `$xg-tech-diagrams 按${name}，只写 Nano Banana 配图提示词。`;
    assert.equal(draft.value, prompt);
    const custom = draft.value + '正文不加大标题。';
    draft.oninput({target: {value: custom}});
    choose('自选模型');
    assert.match(draft.value, /只写 自选模型 配图提示词/);
    choose('Nano Banana');
    assert.equal(draft.value, custom);
    choose('GPT Image');
    if (pic) {
      toggle('promptOnly', false);
      const direct = `$xg-tech-diagrams 用 GPT Image 按${name}配图。`;
      assert.equal(draft.value, direct);
      toggle('master', true);
      assert.equal(draft.value, direct.slice(0,-1) + `，参考样图 ${pic.sampleId}。`);
      assert.equal(context.invocation(style, i), quick);
      toggle('master', false);
      assert.equal(draft.value, direct);
    } else {
      assert.match(draft.value, /只写 GPT Image 配图提示词/);
    }
    for (const useMaster of [true, false]) {
      for (const onlyPrompt of [true, false]) {
        for (const model of ['', 'Nano Banana', 'GPT Image', '自选模型']) {
          const text = context.invocation(style, i, {useMaster, onlyPrompt, model});
          assert.doesNotMatch(text, /assets|\.webp|\.png|不上传|CSS|文字规则|母版|本地查看/);
          assert.ok(!text.includes(style.id) && text.includes(name));
          assert.equal(text.includes('只写'), onlyPrompt || !pic);
          assert.equal(text.includes('参考样图'), useMaster && !!pic);
          if (pic && useMaster) assert.ok(text.endsWith(`参考样图 ${pic.sampleId}。`));
        }
      }
    }
    choose('');
    assert.equal(draft.value, quick);
    for (const position of ['左上角', '右上角', '左下角', '右下角']) {
      const mark = {mode: 'custom', text: '技术笔记', position};
      context.applyMark(mark);
      assert.equal(draft.value, quick.slice(0,-1) + `，${position}署名「技术笔记」。`);
      assert.equal(context.invocation(style, i), draft.value);
      assert.equal(context.readMark().position, position);
      const explicit = context.invocation(style,i,{useMaster:true,model:'Nano Banana',onlyPrompt:true});
      assert.ok(explicit.endsWith(`，${position}署名「技术笔记」，参考样图 ${pic.sampleId}。`));
    }
    context.applyMark({...context.readMark(),mode:'off'});
    assert.equal(context.invocation(style, i), quick.slice(0,-1)+'，不署名。');
    assert.equal(draft.value, context.invocation(style,i));
    context.applyMark(context.freshMark(), true);
    assert.equal(draft.value, quick);
    assert.equal(context.readMark().mode, 'inherit');
    const extra='正文横幅，别改文章。';
    draft.oninput({target:{value:quick+extra}});
    context.applyMark({mode:'custom',text:'技术笔记',position:'左下角'});
    assert.equal(draft.value,quick.slice(0,-1)+'，左下角署名「技术笔记」。'+extra);
    draft.oninput({target:{value:draft.value.replace('用','请用')}});
    context.applyMark({...context.readMark(),mode:'off'});
    assert.equal(draft.value,quick.replace('用','请用').slice(0,-1)+'，不署名。'+extra);
    context.applyMark(context.freshMark(),true);
    assert.equal(draft.value,quick.replace('用','请用')+extra);
    total++;
  }
}
console.log('Short invocations and explicit sample selection OK for', total, 'gallery entries');

for (const bad of ['', '    ', 'a\nb', 'a'.repeat(33), '<b>', '「字」']) {
  assert.equal(context.validAuthor(bad), false);
}
assert.equal(prefs.has('xg-tech-diagrams-signature-v1'), false);
console.log('Signature modes, four corners, drafts, preferences and clearing OK');

const favoriteKey = 'xg-tech-diagrams-gallery-v1';
field('#detail').close();
const retiredSamples = Array.from({length:16}, (_,i) => 'BK' + String(i+1).padStart(2,'0')).filter(id => id !== 'BK04');
for (const retired of retiredSamples) {
  assert.deepEqual(searchSamples(retired), []);
  context.location.hash = '#sample-' + retired;
  field('#notice').textContent = '';
  context.route();
  assert.equal(field('#detail').open, false);
  assert.match(field('#notice').textContent, /已下架/);
}
context.location.hash = '';
const designIndex = bookshelf.images.findIndex(im => im.sampleId === 'BK18');
assert.equal(context.toggleFavorite(bookshelf, designIndex), true);
assert.equal(searchSamples('', 'fav')[0], 'BK18');
const stored = JSON.parse(prefs.get(favoriteKey));
assert.equal(stored.samples[bookshelf.id], 'BK18');
assert.equal(context.toggleFavorite(bookshelf, designIndex), false);
assert.deepEqual(JSON.parse(prefs.get(favoriteKey)).samples, {});
for (const [samples, expected] of [
  [undefined, 0], [{[bookshelf.id]:'R01'}, 0], [stored.samples, designIndex],
  ...retiredSamples.map(id => [{[bookshelf.id]:id}, 0]),
  ...bookshelf.images.map((im,i) => [{[bookshelf.id]:im.sampleId}, i])
]) {
  prefs.set(favoriteKey, JSON.stringify({...stored, samples}));
  const restored = {...context};
  runInNewContext(source, restored);
  assert.equal(restored.favoriteIndex(bookshelf), expected);
}
const offline = context.sampleLink('BK18');
assert.ok(offline.endsWith('/#sample-BK18') && !offline.startsWith('file:'));
Object.assign(context.location, {protocol:'https:', origin:new URL(offline).origin, pathname:'/demo/', search:'?private=1'});
assert.equal(context.sampleLink('BK18'), context.location.origin + '/demo/#sample-BK18');
for (const {items} of catalogData.topics) {
  for (const size of [2,3]) for (const pin of [null,0,1,items.length-1]) {
    const seen = new Set();
    for (let offset = 0; offset <= items.length; offset++) {
      const {visible} = context.compareWindow({items, layout:'grid', pin, offset}, size);
      assert.equal(new Set(visible).size, size);
      if (pin !== null) assert.equal(visible[0], pin);
      visible.forEach(index => seen.add(index));
    }
    assert.deepEqual([...seen].sort(), items.map((_,i) => i));
  }
}
console.log('Favorite sample restoration, share links and pinned comparison paging OK');

// Exercise the offline SVG page's own filter against its built search data.
const svgPage = readFileSync(new URL('../skills/xg-svg/gallery/index.html', import.meta.url), 'utf8');
const svgCards = Array.from(svgPage.matchAll(/<article id="([^"]+)" data-group="([^"]+)" data-search="([^"]*)">([\s\S]*?)<\/article>/g),
  ([, id, group, search, markup]) => ({
    id, dataset: {group, search},
    querySelector(selector) {
      if (selector === 'img') return {alt: markup.match(/alt="([^"]*)"/)[1]};
      return {textContent: markup.match(new RegExp('<' + selector + '>(.*?)</' + selector + '>'))[1]};
    }
  }));
assert.equal(svgCards.length, 24);
const stylePicker = svgPage.match(/<details id="svg-styles">[\s\S]*?<\/details>/)[0];
const svgChoices = Array.from(stylePicker.matchAll(/<button data-lib="([^"]+)" data-call="([^"]+)"/g),
  ([, lib, call]) => ({
    dataset: {lib, call},
    closest(selector) { return selector === 'figcaption' || selector === '[data-lib]' ? this : null; },
    querySelector() {}, append(label) { this.label = label; }
  }));
assert.equal(svgChoices.length, 4);
const copied = [], clipboard = {writeText: async text => { copied.push(text); }};
const denied = {writeText: async () => { throw Error('clipboard denied'); }};
const manualField = {focus() {}, select() { this.selected = this.value; }};
const svgSearch = {value: ''}, activeGroup = {textContent: '全部'};
const svgDocument = {
  querySelector: s => s === 'input' ? svgSearch : s === '.filter[aria-pressed=true]' ? activeGroup : {addEventListener() {}},
  querySelectorAll: s => s === 'article' ? svgCards : s === '#svg-styles [data-call]' ? svgChoices : [],
  createElement: tag => tag === 'textarea' ? {...manualField} : {append(input) { this.input = input; }}
};
const svgContext = {document: svgDocument, window: {addEventListener() {}}, navigator:{clipboard}, setTimeout() {}};
runInNewContext(svgPage.match(/<script>([\s\S]*?)<\/script>/)[1], svgContext);
for (const choice of svgChoices) {
  await choice.onclick();
  assert.equal(copied.pop(), choice.dataset.call);
  assert.equal(choice.textContent, '已复制');
}
svgContext.navigator.clipboard = denied;
await svgChoices[0].onclick();
assert.equal(svgChoices[0].label.input.selected, svgChoices[0].dataset.call);
const goExamples = ['array-slice-assignment', 'slice-growth', 'rwmutex-writer'];
svgSearch.value = 'Go 横版';
svgSearch.oninput();
assert.deepEqual(svgCards.filter(c => !c.hidden).map(c => c.id), goExamples);
for (const [q, id] of [['布隆过滤器','bloom-filter-false-positive'], ['消息队列','payment-outbox'],
  ['微信支付','order-lock-callback'], ['pUbLiSh','redis-pub-sub-delivery'],
  ['缓存读取 89元','cache-read']]) {
  svgSearch.value = q;
  svgSearch.oninput();
  assert.deepEqual(svgCards.filter(c => !c.hidden).map(c => c.id), [id], q);
}
activeGroup.textContent = '并发与时序';
svgSearch.oninput();
assert.ok(svgCards.every(c => c.hidden));
console.log('SVG gallery labels, multi-word search and category filters OK');

// Feed the same viewer a narrow viewport and the website's optional width presets.
const viewPart = key => field('[data-view-' + key + ']');
const preset = ['320','480'].map(viewWidth => ({...field(viewWidth), dataset: {viewWidth}}));
viewPart('tools').querySelectorAll = () => preset;
const stage = Object.assign(viewPart('stage'), {
  clientWidth: 390, clientHeight: 680, scrollTo() {},
  getBoundingClientRect: () => ({left: 0, top: 0}),
  replaceChildren(img) { this.img = img; },
  addEventListener(name, handler) { this[name] = handler; }
});
svgContext.Image = class {
  constructor() { this.naturalWidth = 520; this.naturalHeight = 396; this.style = {}; }
  get width() { return parseInt(this.style.width) || this.naturalWidth; }
  get height() { return this.width * this.naturalHeight / this.naturalWidth; }
  getBoundingClientRect() { return {left: 0, top: 0, width: this.width, height: this.height}; }
};
const viewer = svgContext.setupImageViewer({...field('viewer'), querySelector: field});
const thumb = {src: 'example.svg', dataset: {}, getBoundingClientRect: () => ({width: 336})};
viewer(thumb, '缓存读取');
const first = stage.img;
first.onload();
assert.equal(first.width, 390);
viewPart('original').onclick();
assert.equal(first.width, 520);
for (const button of preset) {
  button.onclick();
  assert.equal(first.width, Number(button.dataset.viewWidth));
}
const touches = x => [{clientX: 190-x, clientY: 300}, {clientX: 190+x, clientY: 300}];
stage.touchstart({touches: touches(40)});
stage.touchmove({touches: touches(80), preventDefault() {}});
assert.equal(first.width, 960);
viewer({...thumb, dataset:{viewSrc:'original.png'}}, '订单状态');
stage.img.onload();
first.onerror();
assert.equal(stage.img.src, 'original.png');
assert.equal(stage.img.width, 390);
console.log('Shared gallery viewer fit, original, widths, pinch and image replacement OK');

// Exercise the website's shared search and routes without spinning up a browser.
const gallerySource = name => readFileSync(new URL('../gallery-src/' + name, import.meta.url), 'utf8');
const libraries = {
  pages: {all:{href:'./', title:'技术配图风格库'},svg:{href:'svg.html',title:'SVG 技术图'},drawio:{href:'drawio.html',title:'draw.io 图表'}},
  authorArt:'images/author-moon-demo.webp',
  stylePicker,
  svg: svgCards.map(card => ({id:card.id, groups:[card.dataset.group], title:card.querySelector('h2').textContent,
    alt:card.querySelector('img').alt, caption:card.querySelector('p').textContent, search:card.dataset.search})),
  drawio: JSON.parse(gallerySource('drawio.json')).map(item => ({...item, search:item.caption}))
};
const tabs = ['all','svg','drawio'].map(kind => ({
  dataset:{kind}, setAttribute() {}, removeAttribute() {}, querySelector: () => field('count-'+kind)
}));
let pickerMounted = false;
const webDocument = {
  ...context.document, body:{dataset:{}, append() {}, insertAdjacentHTML() {}},
  createElement: () => ({append() {}, addEventListener() {}, setAttribute() {},
    insertAdjacentHTML(where, markup) { if (markup === stylePicker) pickerMounted = true; }}),
  querySelectorAll: selector => selector === '#collections a' ? tabs : []
};
field('.topbar').after = field('.topbar').insertAdjacentHTML = field('#rail').insertAdjacentHTML = () => {};
const authorLinks = [];
field('#github').insertAdjacentHTML = (where, html) => {
  assert.equal(where, 'beforebegin');
  authorLinks.push(html);
};
field('#list').classList.remove = () => {};
field('#catalog').textContent = JSON.stringify({...catalogData, libraries});
const web = {...context, document:webDocument, location:{pathname:'/svg.html',hash:''}, navigator:{clipboard}, setupImageViewer:() => {}};
const starsKey = 'xg-tech-diagrams-file-favorites-v1';
prefs.set(starsKey, JSON.stringify(['svg-cache-read','svg-system-overview','retired-file']));
field('#query').value = '';
runInNewContext(source + '\n' + gallerySource('library.js'), web);
const cards = () => Array.from(field('#list').innerHTML.matchAll(/id="file-([^"]+)"/g), m => m[1]);
const counts = () => tabs.map(tab => tab.querySelector().textContent);
const searchSite = text => { field('#query').value = text; web.render(true); };
function openTab(name) {
  web.location.hash = '#' + name;
  web.route();
  assert.equal(webDocument.body.dataset.collection, name);
  assert.equal(field('#svg-styles').hidden, name !== 'svg');
}
assert.ok(pickerMounted);
assert.equal(authorLinks.length,1);
assert.ok(authorLinks[0].includes('作者小 G') && authorLinks[0].includes(libraries.authorArt));
assert.ok(authorLinks[0].includes('target="_blank" rel="noopener noreferrer"'));
assert.ok(!html.includes('id="author-link"'));
assert.equal(field('#svg-styles').hidden, false);
for (const target of svgChoices) {
  events.click({target});
  assert.equal(copied.pop(), target.dataset.call);
}
Object.assign(field('#manual textarea'), manualField);
web.navigator.clipboard = denied;
events.click({target:svgChoices[1]});
await new Promise(setImmediate); // The delegated click handler does not return the clipboard promise.
assert.equal(field('#manual').open, true);
assert.equal(field('#manual textarea').selected, svgChoices[1].dataset.call);
field('#manual').close();
console.log('Four SVG style calls and manual clipboard fallback OK in both galleries');
assert.equal(cards().length, svgCards.length);
searchSite('Go 横版');
assert.deepEqual(cards(), goExamples);
searchSite('Redis消息');
assert.deepEqual(cards(), ['redis-pub-sub-delivery']);
searchSite('缓存读取');
assert.deepEqual(cards(), ['cache-read']);
assert.deepEqual(counts(), [6,1,2]);
assert.match(field('#list').innerHTML, /download="cache-read.svg"/);
assert.match(field('#list').innerHTML, /取消收藏缓存读取/);
openTab('drawio');
assert.equal(field('#query').value, '缓存读取');
assert.deepEqual(cards(), ['cache-read','order-diagrams']);
assert.match(field('#list').innerHTML, /download="cache-read.drawio"/);
assert.doesNotMatch(field('#list').innerHTML, /取消收藏缓存读取/);
searchSite('Vue SSE');
assert.deepEqual(cards(), ['system-overview']);
assert.match(field('#list').innerHTML, /取消收藏AgentInvest 系统架构图/);
assert.match(field('#list').innerHTML, /download="system-overview.drawio"/);
searchSite('getQuote');
assert.deepEqual(cards(), ['quote-paths']);
assert.match(field('#list').innerHTML, /download="quote-paths.drawio"/);
for (const query of ['ER 图', 'ER图', 'er']) {
  searchSite(query);
  assert.deepEqual(cards(), ['order-diagrams']);
  assert.deepEqual(counts(), [0,0,1]);
}
openTab('all');
assert.match(field('#list').innerHTML, /href="#drawio"/);
searchSite('BK18');
assert.deepEqual(counts(), [1,0,0]);
openTab('svg');
console.log('Website tabs, shared search, distinct favorites and download names OK');
