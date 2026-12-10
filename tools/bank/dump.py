#!/usr/bin/env python3
"""생성된 js/content/bank.js 를 사람이 읽을 수 있는 글로 풀어 쓴다 (검수용)
  python3 tools/bank/dump.py [범위키] [개수|all] [시드]"""
import json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
raw = open(os.path.join(ROOT, 'js', 'content', 'bank.js'), encoding='utf-8').read()
data = json.loads(raw[raw.index('window.PQ.bank = ') + 17:].rstrip().rstrip(';'))
F, T = data['facts'], data['terms']
KOR, CIRC = 'ㄱㄴㄷㄹㅁㅂ', '①②③④⑤⑥⑦⑧'
def st(o):
    f = F[o[0]]
    return f[0] if o[1] < 0 else f[1][o[1]]
def show(no, it):
    t = it['t']; L = ['[%d번 %s %s]' % (no, it['s'], t)]
    if t in ('n', 'y'):
        L.append(it['st'] + '에 대한 설명으로 ' + ('옳지 않은' if t == 'n' else '옳은') + ' 것은?')
        for j, o in enumerate(it['o']):
            ok = o[1] < 0
            mark = '★' if (t == 'n') != ok else '  '
            L.append(' %s%s %s%s' % (mark, CIRC[j], st(o), '' if ok else '   ← ' + F[o[0]][2]))
    elif t == 'k':
        L.append(it['st'] + '에 대한 설명으로 ' + ('옳지 않은' if it['neg'] else '옳은') + ' 것을 <보기>에서 모두 고른 것은?')
        for j, o in enumerate(it['o']):
            L.append('   %s. %s [%s]' % (KOR[j], st(o), 'O' if o[1] < 0 else 'X'))
        for j, c in enumerate(it['c']):
            L.append(' %s%s %s' % ('★' if j == it['a'] else '  ', CIRC[j], ', '.join(KOR[x] for x in c)))
    elif t == 'm':
        L.append(it['st'] + '에 대한 설명으로 ' + ('옳지 않은' if it['neg'] else '옳은') + ' 것을 모두 고르시오.')
        for j, o in enumerate(it['o']):
            pick = (o[1] < 0) != bool(it['neg'])
            L.append(' %s%s %s' % ('★' if pick else '  ', CIRC[j], st(o)))
    elif t in ('d', 'w'):
        L.append('설명: ' + T[it['a']][2])
        if t == 'd':
            for j, x in enumerate(it['o']):
                L.append(' %s%s %s' % ('★' if x == it['a'] else '  ', CIRC[j], T[x][0]))
        else:
            L.append(' 답: %s (인정: %s)' % (T[it['a']][0], ', '.join(T[it['a']][1])))
    elif t == 'r':
        L.append(T[it['a']][0] + '에 대한 설명으로 가장 알맞은 것은?')
        for j, x in enumerate(it['o']):
            L.append(' %s%s %s' % ('★' if x == it['a'] else '  ', CIRC[j], T[x][2]))
    else:
        L.append(it['q'])
        for b in it.get('box', []):
            L.append('   | ' + b)
        if it.get('code'):
            L.append('   ```\n' + '\n'.join('   ' + x for x in it['code'].split('\n')) + '\n   ```')
        if t in ('mc', 'mm'):
            ans = it['a'] if isinstance(it['a'], list) else [it['a']]
            for j, c in enumerate(it['c']):
                L.append(' %s%s %s' % ('★' if j in ans else '  ', CIRC[j], c))
        elif t == 'sa':
            L.append(' 답: %r (인정: %s)%s' % (it['a'], ', '.join(it.get('acc', [])), {'out': ' [출력비교]', 'num': ' [값비교]'}.get(it.get('j'), '') + (' [공백엄격]' if it.get('ss') else '')))
        elif t == 'es':
            L.append(' 핵심어: ' + ' ; '.join('/'.join(k) for k in it['kw']) + (' (최소 %d)' % it['need'] if it.get('need') else ''))
            L.append(' 모범: ' + it['model'])
        if it.get('ex'):
            L.append(' 해설: ' + it['ex'].replace('\n', ' / '))
    return '\n'.join(L)
sec = sys.argv[1] if len(sys.argv) > 1 else None
n = sys.argv[2] if len(sys.argv) > 2 else '20'
seed = sys.argv[3] if len(sys.argv) > 3 else '1'
items = [(i + 1, it) for i, it in enumerate(data['items']) if not sec or sec == 'all' or it['s'] == sec]
if n != 'all':
    random.Random(seed).shuffle(items)
    items = sorted(items[:int(n)])
print('\n\n'.join(show(no, it) for no, it in items))
