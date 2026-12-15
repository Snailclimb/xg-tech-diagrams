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
for (const [scene, id] of [['架构设计','BK01'], ['数据变化','BK02'], ['方案对比','BK03'], ['原理讲解','BK03'], ['执行流程','BK04'], ['','BK01']]) {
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
for (const [query, equivalent, first] of [
  ['ReDiS消息','Redis 消息','BK03'], ['lru缓存','LRU 缓存','R01'], ['MQ','消息队列','BK03'],
  ['架构图','系统架构','BK01'], ['流程图','执行流程','G01'], ['时序图','并发时序','D01']
]) {
  const matches = searchSamples(query);
  assert.equal(matches[0], first, query);
  assert.deepEqual(matches, searchSamples(equivalent), query);
}
for (const category of Object.keys(catalogData.recommended)) {
  assert.deepEqual(searchSamples(category), searchSamples('', category), category);
}
assert.equal(searchSamples('方案对比')[0], 'BK03');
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
assert.equal(context.toggleFavorite(bookshelf, 2), true);
assert.equal(searchSamples('', 'fav')[0], 'BK03');
const stored = JSON.parse(prefs.get(favoriteKey));
assert.equal(stored.samples[bookshelf.id], 'BK03');
assert.equal(context.toggleFavorite(bookshelf, 2), false);
assert.deepEqual(JSON.parse(prefs.get(favoriteKey)).samples, {});
for (const [samples, expected] of [[undefined, 0], [{[bookshelf.id]:'R01'}, 0], [stored.samples, 2]]) {
  prefs.set(favoriteKey, JSON.stringify({...stored, samples}));
  const restored = {...context};
  runInNewContext(source, restored);
  assert.equal(restored.favoriteIndex(bookshelf), expected);
}
const offline = context.sampleLink('BK03');
assert.ok(offline.endsWith('/#sample-BK03') && !offline.startsWith('file:'));
Object.assign(context.location, {protocol:'https:', origin:new URL(offline).origin, pathname:'/demo/', search:'?private=1'});
assert.equal(context.sampleLink('BK03'), context.location.origin + '/demo/#sample-BK03');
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
