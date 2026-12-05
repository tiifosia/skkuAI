// 개념 공부 콘텐츠 구조 검사: node tools/concept_check.js .
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = process.argv[2];
const ctx = { window: {} }; ctx.PQ = undefined; vm.createContext(ctx);
const files = fs.readdirSync(path.join(root, 'js/content')).filter((f) => /^c\d+\.js$/.test(f)).sort();
for (const f of files) vm.runInContext('var window = this.window; var PQ = window.PQ;' + fs.readFileSync(path.join(root, 'js/content', f), 'utf8').replace(/^window\.PQ = window\.PQ \|\| .*$/m, 'window.PQ = window.PQ || { worlds: [], traces: {} }; PQ = window.PQ;'), ctx);
const worlds = ctx.window.PQ.concept;
const errs = []; const ids = new Set(); let nq = 0, nl = 0; const types = {};
const key = (x) => String(x).toLowerCase().replace(/[\s`'".,·\-_/()\[\]{}:;!?~]/g, '');
for (const w of worlds) {
  if (ids.has(w.id)) errs.push('dup world ' + w.id); ids.add(w.id);
  for (const s of w.stages) {
    if (ids.has(s.id)) errs.push('dup stage ' + s.id); ids.add(s.id);
    if (!s.lessons || !s.lessons.length) errs.push(s.id + ' no lessons');
    if (!s.summary || !s.summary.length) errs.push(s.id + ' no summary');
    nl += s.lessons.length;
    s.lessons.forEach((c, i) => { if (!c.title) errs.push(s.id + ' lesson ' + i + ' no title'); if (c.check && !(c.check.answer >= 0 && c.check.answer < c.check.choices.length)) errs.push(s.id + ' check ' + i); if (c.table) { const n = c.table[0].length; c.table.forEach((r, k) => { if (r.length !== n) errs.push(s.id + ' lesson ' + i + ' table row ' + k + ' cols ' + r.length + '/' + n); }); } });
    (s.quiz || []).forEach((q, i) => {
      nq++; types[q.type] = (types[q.type] || 0) + 1;
      const id = s.id + ':' + i;
      if (!q.explain) errs.push(id + ' no explain');
      if (q.type === 'mc') { if (!(q.answer >= 0 && q.answer < q.choices.length)) errs.push(id + ' mc answer'); if (new Set(q.choices).size !== q.choices.length) errs.push(id + ' dup choices'); }
      else if (q.type === 'ox') { if (typeof q.answer !== 'boolean') errs.push(id + ' ox answer'); }
      else if (q.type === 'short') { if (!q.answer) errs.push(id + ' short answer'); if (!q.q) errs.push(id + ' short q'); const ks = [q.answer].concat(q.accept || []).map(key); if (ks.some((k) => !k)) errs.push(id + ' empty key'); }
      else if (q.type === 'blank') { const n = (q.text || q.code).split('___').length - 1; if (n !== q.answer.length) errs.push(id + ' blank count ' + n + '/' + q.answer.length); q.answer.forEach((a) => { if (!q.options.includes(a)) errs.push(id + ' blank opt ' + a); }); const cnt = {}; q.answer.forEach((a) => (cnt[a] = (cnt[a] || 0) + 1)); for (const a in cnt) if (q.options.filter((o) => o === a).length < cnt[a]) errs.push(id + ' blank need dup ' + a); }
      else if (q.type === 'order') { if (new Set(q.lines).size !== q.lines.length) errs.push(id + ' dup lines'); if (!q.text) errs.push(id + ' order without text'); }
      else if (q.type === 'match') { if (new Set(q.pairs.map((p) => p[0])).size !== q.pairs.length) errs.push(id + ' dup left'); }
      else errs.push(id + ' unknown type ' + q.type);
    });
  }
}
console.log('worlds', worlds.length, 'stages', ids.size - worlds.length, 'lessons', nl, 'questions', nq, JSON.stringify(types));
console.log(errs.length ? errs.join('\n') : '구조 이상 없음');
process.exit(errs.length ? 1 : 0);
