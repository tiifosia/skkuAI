#!/usr/bin/env python3
"""모의고사 문제은행 생성기

  python3 tools/bank/gen.py            # js/content/bank.js 를 새로 만든다
  python3 tools/bank/gen.py --check    # 만들지 않고 검사·통계만

원본
  tools/bank/src/*.txt     개념 문제 (아래 형식). 파이썬 1~4강 개념은 src/03_py*.txt
  tools/bank/py_items.py   파이썬 코드 문제 (코드를 실제로 실행해서 정답을 구한다)
  tools/bank/calc_items.py 계산 문제 (MAE·MSE, 경사하강, 거리, 이미지 원소 수 … 분수로 정확히 계산)
  플러그인(PLUGINS)은 build() -> (범위 dict, 문제 list) 를 돌려준다.

.txt 형식
  @section key | 범위 이름 | 문제 줄기에 쓸 넓은 이름
  @topic key | 문제 줄기 이름 (예: 클라우드 서비스 모델)
      + 옳은 진술
      - 틀린 진술 (여러 줄 가능, 각각 다른 틀린 버전)
      = 해설 (틀린 진술이 왜 틀렸는지 / 바른 내용) — 여러 줄이면 이어 붙임
      ! 겹침표시 (같은 표시가 있는 진술끼리는 한 문제에 함께 나오지 않음)
      빈 줄 = 다음 진술
  @terms key | 용어 묶음 이름
      * 용어 | 인정할 다른 표기, ... | 설명
  @mc id      Q: 질문 / B: 보기 상자 줄 / ```코드``` / 1) 보기 (정답은 끝에 *) / E: 해설
  @multi id   (정답 * 여러 개)
  @short id   Q: / A: 정답 | 인정 | 인정 / E:   (J: out 이면 출력 비교 채점,
              J: num 이면 값으로 비교 — 정답이 숫자면 J: 없이도 num 으로 채점: "16"이 "1.6"으로 인정되지 않게)
  @essay id   Q: / K: 핵심어/동의어 ; 핵심어/동의어 / A: 모범답안 / E: 해설

객관식 보기는 정답이 앞쪽에 몰리지 않게 id 로 고정된 순서로 섞는다 (해설이 '1번은'처럼 보기 번호를 가리키거나,
보기가 수·ㄱㄴㄷ 조합·'모두' 같은 순서 있는 보기면 그대로 둔다 → keep_order).

문제 번호는 tools/bank/order.txt 순서를 그대로 따른다(이미 있는 문제의 번호는 바뀌지 않는다).
새 문제는 그 뒤에 범위 순서대로 덧붙고, 생성할 때 order.txt 도 함께 갱신된다.
이미 번호가 붙은 @topic·@terms 묶음에 진술·용어를 더하면 기존 문제의 보기가 바뀌므로 오류로 막는다 → 새 묶음으로 쓴다.
저장 기록은 번호가 아니라 id 로 남긴다 (번호가 바뀌어도 푼 기록은 같은 문제에 그대로 붙어 있다).
"""
import hashlib
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'tools', 'bank', 'src')
OUT = os.path.join(ROOT, 'js', 'content', 'bank.js')
# 번호 순서를 고정하는 파일: 이미 있는 문제는 이 순서(=번호)를 그대로 지키고, 새 문제만 뒤에 덧붙인다
ORDER = os.path.join(ROOT, 'tools', 'bank', 'order.txt')

# 코드로 만드는 문제 (정답을 계산·실행해서 구한다): 모듈마다 build() -> (범위 dict, 문제 list)
PLUGINS = ['calc_items', 'py_items']
NUM_RE = re.compile(r'^-?\d+(\.\d+)?$')
SECTION_ORDER = ['ai', 'trend', 'py1', 'py2', 'py3', 'py4', 'cloud', 'agent', 'ml1', 'ml2', 'ml3', 'nlp', 'gen', 'risk']
KOR = 'ㄱㄴㄷㄹㅁ'
CIRC = '①②③④⑤⑥⑦⑧'


def h(*parts):
    return hashlib.sha1('\x1f'.join(parts).encode('utf-8')).hexdigest()[:7]


class Err(Exception):
    pass


# ───────────── 파서 ─────────────
def parse_file(path, db):
    sec = None
    block = None  # 현재 블록 dict
    lines = open(path, encoding='utf-8').read().split('\n')
    i = 0

    def where():
        return '%s:%d' % (os.path.basename(path), i + 1)

    def close():
        nonlocal block
        if block is None:
            return
        kind = block['kind']
        if kind == 'fact':
            if not block['T'] and not block['F']:
                pass
            else:
                db['facts'].append(block)
        elif kind in ('mc', 'multi', 'short', 'essay'):
            db['hand'].append(block)
        block = None

    cur_topic = None
    cur_terms = None
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        s = line.strip()
        if s.startswith('//'):
            i += 1
            continue
        if s.startswith('@'):
            close()
            head, _, rest = s[1:].partition(' ')
            args = [x.strip() for x in rest.split('|')]
            if head == 'section':
                key = args[0]
                if key not in SECTION_ORDER:
                    raise Err(where() + ' 알 수 없는 section ' + key)
                sec = key
                db['sections'][key] = {'key': key, 'name': args[1], 'stem': args[2] if len(args) > 2 else args[1]}
                cur_topic = cur_terms = None
            elif head == 'topic':
                if not sec:
                    raise Err(where() + ' section 먼저')
                tkey = sec + '.' + args[0]
                if tkey in db['topics']:
                    raise Err(where() + ' topic 중복 ' + tkey)
                db['topics'][tkey] = {'key': tkey, 'sec': sec, 'name': args[1]}
                cur_topic = tkey
                cur_terms = None
            elif head == 'terms':
                gkey = sec + '.' + args[0]
                db['groups'][gkey] = {'key': gkey, 'sec': sec, 'name': args[1]}
                cur_terms = gkey
                cur_topic = None
            elif head in ('mc', 'multi', 'short', 'essay'):
                if not args[0]:
                    raise Err(where() + ' id 필요')
                block = {'kind': head, 'sec': sec, 'id': sec + '-' + args[0], 'where': where(), 'Q': [], 'B': [], 'code': None, 'C': [], 'A': None, 'E': [], 'K': None, 'J': None, 'N': None}
                cur_topic = cur_terms = None
            else:
                raise Err(where() + ' 알 수 없는 머리말 @' + head)
            i += 1
            continue
        if block and block['kind'] in ('mc', 'multi', 'short', 'essay'):
            if s.startswith('```'):
                buf = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith('```'):
                    buf.append(lines[i].rstrip())
                    i += 1
                block['code'] = '\n'.join(buf)
                i += 1
                continue
            m = re.match(r'^(\d)\)\s*(.*)$', s)
            if m:
                txt = m.group(2)
                star = txt.endswith(' *') or txt == '*'
                if star:
                    txt = txt[:-1].rstrip()
                block['C'].append((txt, star))
            elif s.startswith('Q:'):
                block['Q'].append(s[2:].strip())
            elif s.startswith('B:'):
                block['B'].append(s[2:].strip())
            elif s.startswith('A:'):
                block['A'] = s[2:].strip()
            elif s.startswith('E:'):
                block['E'].append(s[2:].strip())
            elif s.startswith('K:'):
                block['K'] = s[2:].strip()
            elif s.startswith('J:'):
                block['J'] = s[2:].strip()
            elif s.startswith('N:'):
                block['N'] = int(s[2:].strip())
            elif s == '':
                pass
            else:
                raise Err(where() + ' 문제 블록 안의 알 수 없는 줄: ' + s)
            i += 1
            continue
        if cur_terms:
            if s.startswith('*'):
                parts = [x.strip() for x in s[1:].split('|')]
                if len(parts) != 3:
                    raise Err(where() + ' 용어 줄은 "* 용어 | 인정 | 설명"')
                term, acc, d = parts
                db['terms'].append({'group': cur_terms, 'sec': sec, 'term': term, 'acc': [a.strip() for a in acc.split(',') if a.strip()], 'def': d, 'where': where()})
            elif s:
                raise Err(where() + ' terms 안의 알 수 없는 줄')
            i += 1
            continue
        if cur_topic:
            if s == '':
                close()
            else:
                if block is None:
                    block = {'kind': 'fact', 'topic': cur_topic, 'sec': sec, 'T': None, 'F': [], 'why': [], 'tags': set(), 'where': where()}
                tag, body = s[0], s[1:].strip()
                if tag == '+':
                    if block['T']:
                        raise Err(where() + ' 한 진술에 + 는 하나')
                    block['T'] = body
                elif tag == '-':
                    block['F'].append(body)
                elif tag == '=':
                    block['why'].append(body)
                elif tag == '!':
                    block['tags'] |= set(body.split())
                else:
                    raise Err(where() + ' 진술 줄은 + - = ! 로 시작')
            i += 1
            continue
        if s:
            raise Err(where() + ' 어디에도 속하지 않은 줄: ' + s)
        i += 1
    close()


# ───────────── 진술 문제 만들기 ─────────────
def build_fact_questions(db, items):
    facts = db['facts']
    for f in facts:
        if f['F'] and not f['why']:
            raise Err(f['where'] + ' 틀린 진술에는 = 해설이 필요')
        f['why'] = ' '.join(f['why'])
        f['id'] = f['sec'][:2] + h(f['sec'], f['T'] or f['F'][0])
    ids = [f['id'] for f in facts]
    dup = {x for x in ids if ids.count(x) > 1}
    if dup:
        raise Err('진술 id 중복(같은 문장 두 번?): ' + ', '.join(sorted(dup)))

    by_topic = {}
    for f in facts:
        by_topic.setdefault(f['topic'], []).append(f)
    by_sec = {}
    for f in facts:
        by_sec.setdefault(f['sec'], []).append(f)
    # 세대(gen): order.txt 에서 그 진술의 문제가 처음 붙은 묶음 번호 (아직 번호가 없으면 새 세대).
    # 이미 번호가 붙은 문제의 보기가 바뀌지 않도록, 진술은 자기 세대 이하의 진술하고만 섞는다.
    gen_of = db['gen_of']
    new_gen = db['new_gen']
    for f in facts:
        f['gen'] = min(gen_of.get('n' + f['id'], new_gen), gen_of.get('y' + f['id'], new_gen))
    for tk, tf in by_topic.items():
        if len({x['gen'] for x in tf}) > 1:
            raise Err('%s 이미 번호가 붙은 주제(%s)에 진술을 더하면 기존 문제가 바뀌어요. 새 @topic 으로 써 주세요' % (max(tf, key=lambda x: x['gen'])['where'], tk))
    sec_gen = {}

    def sec_pool(f):
        k = (f['sec'], f['gen'])
        if k not in sec_gen:
            sec_gen[k] = [x for x in by_sec[f['sec']] if x['gen'] <= f['gen']]
        return sec_gen[k]

    def ok_with(group, g):
        return all(g is not x and not (g['tags'] & x['tags']) for x in group)

    def pick(rng, pool, need, base, cond):
        cand = [x for x in pool if cond(x)]
        rng.shuffle(cand)
        chosen = []
        for c in cand:
            if ok_with(base + chosen, c):
                chosen.append(c)
                if len(chosen) == need:
                    return chosen
        return None

    def pool_for(f, need, cond):
        """주제 안에서 먼저 찾고, 모자라면 같은 범위 전체에서 (줄기도 넓은 이름으로)"""
        t = by_topic[f['topic']]
        if len([x for x in t if x is not f and cond(x)]) >= need:
            return t, db['topics'][f['topic']]['name']
        return sec_pool(f), db['sections'][f['sec']]['stem']

    def stmt(f, v):
        return f['T'] if v < 0 else f['F'][v]

    for tkey, tf in by_topic.items():
        for f in tf:
            # 옳지 않은 것은? — 이 진술의 틀린 버전 + 다른 옳은 진술 4개
            for vi, _ in enumerate(f['F']):
                qid = 'n' + f['id'] + ('' if vi == 0 else str(vi))
                rng = random.Random(qid)
                pool, stem = pool_for(f, 4, lambda x: x['T'])
                fill = pick(rng, pool, 4, [f], lambda x: x['T'] is not None)
                if not fill and pool is not sec_pool(f):
                    pool, stem = sec_pool(f), db['sections'][f['sec']]['stem']
                    fill = pick(rng, pool, 4, [f], lambda x: x['T'] is not None)
                if not fill:
                    fill = pick(rng, pool, 3, [f], lambda x: x['T'] is not None)
                if not fill:
                    db['warn'].append(f['where'] + ' 옳지 않은 것 문제를 만들 옳은 진술이 부족')
                    continue
                opts = [(f, vi)] + [(x, -1) for x in fill]
                rng.shuffle(opts)
                items.append({'id': qid, 's': f['sec'], 't': 'n', 'st': stem, 'o': [[x['id'], v] for x, v in opts]})
            # 옳은 것은? — 이 진술 + 다른 틀린 진술 4개
            if f['T']:
                qid = 'y' + f['id']
                rng = random.Random(qid)
                pool, stem = pool_for(f, 4, lambda x: x['F'])
                fill = pick(rng, pool, 4, [f], lambda x: bool(x['F']))
                if not fill and pool is not sec_pool(f):
                    pool, stem = sec_pool(f), db['sections'][f['sec']]['stem']
                    fill = pick(rng, pool, 4, [f], lambda x: bool(x['F']))
                if not fill:
                    fill = pick(rng, pool, 3, [f], lambda x: bool(x['F']))
                if not fill:
                    db['warn'].append(f['where'] + ' 옳은 것 문제를 만들 틀린 진술이 부족')
                    continue
                opts = [(f, -1)] + [(x, rng.randrange(len(x['F']))) for x in fill]
                rng.shuffle(opts)
                items.append({'id': qid, 's': f['sec'], 't': 'y', 'st': stem, 'o': [[x['id'], v] for x, v in opts]})
        # 보기 ㄱㄴㄷ 조합, 모두 고르시오 — 주제마다 진술 수에 비례해서
        n_k = max(1, round(len(tf) / 3))
        n_m = max(1, round(len(tf) / 4))
        for k in range(n_k):
            anchor = tf[(k * 3) % len(tf)]
            qid = 'k' + anchor['id'] + str(k)
            rng = random.Random(qid)
            size = 3 if (len(tf) < 6 or rng.random() < 0.55) else 4
            pool, stem = (tf, db['topics'][tkey]['name']) if len(tf) >= size + 1 else (sec_pool(anchor), db['sections'][anchor['sec']]['stem'])
            fill = pick(rng, pool, size - 1, [anchor], lambda x: True)
            if not fill:
                db['warn'].append(anchor['where'] + ' 보기 조합 문제 재료 부족')
                continue
            group = [anchor] + fill
            rng.shuffle(group)
            neg = rng.random() < 0.3
            box = []
            for g in group:
                if g['T'] and g['F']:
                    v = -1 if rng.random() < 0.5 else rng.randrange(len(g['F']))
                elif g['T']:
                    v = -1
                else:
                    v = rng.randrange(len(g['F']))
                box.append([g['id'], v])
            # 정답이 '없음'이 되지 않게: 고르는 쪽(옳은/옳지 않은)이 최소 하나
            want = (lambda v: v >= 0) if neg else (lambda v: v < 0)
            if not any(want(v) for _, v in box):
                j = rng.randrange(len(box))
                g = next(x for x in group if x['id'] == box[j][0])
                if neg and g['F']:
                    box[j][1] = 0
                elif not neg and g['T']:
                    box[j][1] = -1
                else:
                    for jj, (gid, v) in enumerate(box):
                        gg = next(x for x in group if x['id'] == gid)
                        if neg and gg['F']:
                            box[jj][1] = 0
                            break
                        if not neg and gg['T']:
                            box[jj][1] = -1
                            break
            right = tuple(j for j, (_, v) in enumerate(box) if want(v))
            if not right:
                db['warn'].append(anchor['where'] + ' 보기 조합 문제 정답 없음')
                continue
            combos = []
            n = len(box)
            for mask in range(1, 2 ** n):
                combos.append(tuple(j for j in range(n) if mask >> j & 1))
            others = [c for c in combos if c != right]
            rng.shuffle(others)
            # 정답과 비슷한(한 개 차이) 조합을 먼저 오답 보기로
            others.sort(key=lambda c: len(set(c) ^ set(right)))
            near = others[:6]
            rng.shuffle(near)
            choices = [right] + near[:4]
            choices.sort(key=lambda c: (len(c), c))
            items.append({'id': qid, 's': anchor['sec'], 't': 'k', 'st': stem, 'neg': 1 if neg else 0, 'o': box, 'c': [list(c) for c in choices], 'a': choices.index(right)})
        for k in range(n_m):
            anchor = tf[(k * 4 + 1) % len(tf)]
            qid = 'm' + anchor['id'] + str(k)
            rng = random.Random(qid)
            pool, stem = (tf, db['topics'][tkey]['name']) if len(tf) >= 5 else (sec_pool(anchor), db['sections'][anchor['sec']]['stem'])
            fill = pick(rng, pool, 4, [anchor], lambda x: True)
            if not fill:
                fill = pick(rng, pool, 3, [anchor], lambda x: True)
            if not fill:
                db['warn'].append(anchor['where'] + ' 모두 고르시오 재료 부족')
                continue
            group = [anchor] + fill
            rng.shuffle(group)
            neg = rng.random() < 0.3
            target = rng.randint(1, len(group) - 1)  # 고를 개수
            opts = []
            # 고를 쪽 개수를 target 에 맞춰 본다 (진술에 T/F 가 없으면 가능한 쪽으로)
            order = list(range(len(group)))
            rng.shuffle(order)
            chosen_pick = set(order[:target])
            for j, g in enumerate(group):
                want_pick = j in chosen_pick
                want_true = (not neg) == want_pick
                if want_true and g['T']:
                    v = -1
                elif not want_true and g['F']:
                    v = rng.randrange(len(g['F']))
                else:
                    v = -1 if g['T'] else rng.randrange(len(g['F']))
                opts.append([g['id'], v])
            ans = [j for j, (_, v) in enumerate(opts) if (v < 0) != neg]
            if not ans or len(ans) == len(opts):
                # 고를 것이 하나도 없거나 전부인 경우: 바꿀 수 있는 진술 하나를 반대로 뒤집는다
                for j, g in enumerate(group):
                    cur_true = opts[j][1] < 0
                    if not ans and ((neg and cur_true and g['F']) or (not neg and not cur_true and g['T'])):
                        opts[j][1] = 0 if neg else -1
                        break
                    if ans and len(ans) == len(opts) and ((not neg and cur_true and g['F']) or (neg and not cur_true and g['T'])):
                        opts[j][1] = 0 if not neg else -1
                        break
                ans = [j for j, (_, v) in enumerate(opts) if (v < 0) != neg]
            if not ans:
                db['warn'].append(anchor['where'] + ' 모두 고르시오 정답 없음')
                continue
            items.append({'id': qid, 's': anchor['sec'], 't': 'm', 'st': stem, 'neg': 1 if neg else 0, 'o': opts})


# ───────────── 용어 문제 ─────────────
def build_term_questions(db, items):
    terms = db['terms']
    squash = lambda x: re.sub(r'[\s·\-()]', '', x).lower()
    for t in terms:
        t['id'] = t['sec'][:2] + h('term', t['sec'], t['term'])
        for name in [t['term']] + t['acc']:
            if len(squash(name)) >= 2 and squash(name) in squash(t['def']):
                raise Err('%s 용어 설명에 답(%s)이 그대로 들어 있음' % (t['where'], name))
    by_group = {}
    for t in terms:
        by_group.setdefault(t['group'], []).append(t)
        t['gen'] = db['gen_of'].get('s' + t['id'], db['new_gen'])
    for gkey, ts in by_group.items():
        if len(ts) < 4:
            pass  # 4개 미만이면 단답형만 만든다
        if len({x['gen'] for x in ts}) > 1:
            raise Err('%s 이미 번호가 붙은 용어 묶음(%s)에 용어를 더하면 기존 문제가 바뀌어요. 새 @terms 로 써 주세요' % (max(ts, key=lambda x: x['gen'])['where'], gkey))
        for t in ts:
            others = [x for x in ts if x is not t]
            if len(others) >= 3:
                for kind in ('d', 'r'):
                    qid = kind + t['id']
                    rng = random.Random(qid)
                    fill = rng.sample(others, min(4, len(others)))
                    opts = [t] + fill
                    rng.shuffle(opts)
                    items.append({'id': qid, 's': t['sec'], 't': kind, 'a': t['id'], 'o': [x['id'] for x in opts]})
            items.append({'id': 's' + t['id'], 's': t['sec'], 't': 'w', 'a': t['id']})


# ───────────── 직접 쓴 문제 ─────────────
def keep_order(texts, ex):
    """보기 순서를 그대로 둬야 하는 경우: 해설이 '1번', '①'처럼 보기 번호를 가리킬 때,
    보기가 모두 수일 때(작은 수부터), ㄱㄴㄷ 조합일 때, '모두'·'없다' 같은 보기가 있을 때"""
    if re.search(r'\d\s*번[은는이가을를도의과와]|[①②③④⑤]', ex):
        return True
    if all(re.fullmatch(r'[`\s]*[-−]?[\d.,/]+\s*[%개명가-힣]{0,3}[`\s]*', t) for t in texts):
        return True
    if any(re.match(r'^[ㄱㄴㄷㄹㅁ](,|\s|$)', t) for t in texts):
        return True
    if any('모두' in t or t.strip().startswith('없') for t in texts):
        return True
    return False


def build_hand(db, items):
    for b in db['hand']:
        q = '\n'.join(b['Q'])
        if not q:
            raise Err(b['where'] + ' Q: 필요')
        it = {'id': b['id'], 's': b['sec'], 'q': q}
        if b['B']:
            it['box'] = b['B']
        if b['code'] is not None:
            it['code'] = b['code']
        if b['E']:
            it['ex'] = '\n'.join(b['E'])
        elif b['kind'] != 'essay':
            raise Err(b['where'] + ' E: 해설 필요')
        if b['kind'] in ('mc', 'multi'):
            if len(b['C']) < 4:
                raise Err(b['where'] + ' 보기가 4개 미만')
            texts = [c for c, _ in b['C']]
            if len(set(texts)) != len(texts):
                raise Err(b['where'] + ' 보기 중복')
            stars = [j for j, (_, st) in enumerate(b['C']) if st]
            if b['kind'] == 'mc' and len(stars) != 1:
                raise Err(b['where'] + ' 객관식 정답(*)은 하나')
            if b['kind'] == 'multi' and len(stars) < 1:
                raise Err(b['where'] + ' 모두 고르시오 정답(*) 필요')
            it['t'] = 'mc' if b['kind'] == 'mc' else 'mm'
            # 정답이 앞쪽에 몰리지 않게 보기를 섞는다 (해설이 보기 번호를 가리키거나 순서가 의미 있는 보기는 그대로)
            order = list(range(len(texts)))
            if not keep_order(texts, it.get('ex', '')):
                random.Random('hand-' + it['id']).shuffle(order)
            it['c'] = [texts[j] for j in order]
            it['a'] = order.index(stars[0]) if b['kind'] == 'mc' else sorted(order.index(j) for j in stars)
        elif b['kind'] == 'short':
            if not b['A']:
                raise Err(b['where'] + ' A: 정답 필요')
            acc = [x.strip() for x in b['A'].split('|')]
            it['t'] = 'sa'
            it['a'] = acc[0]
            if len(acc) > 1:
                it['acc'] = acc[1:]
            if b['J'] == 'out':
                it['j'] = 'out'
            elif b['J'] == 'num' or (not b['J'] and NUM_RE.match(acc[0])):
                # 숫자 답은 값으로 채점 (글자 비교는 1.6 과 16 을 같게 본다)
                it['j'] = 'num'
        elif b['kind'] == 'essay':
            if not b['K'] or not b['A']:
                raise Err(b['where'] + ' 서술형은 K: 와 A: 필요')
            it['t'] = 'es'
            it['kw'] = [[w.strip() for w in grp.split('/') if w.strip()] for grp in b['K'].split(';') if grp.strip()]
            it['model'] = b['A']
            if b['N']:
                if not 1 <= b['N'] <= len(it['kw']):
                    raise Err(b['where'] + ' N: 은 핵심어 묶음 수 이하')
                it['need'] = b['N']
        items.append(it)


def main():
    check_only = '--check' in sys.argv
    db = {'sections': {}, 'topics': {}, 'groups': {}, 'facts': [], 'terms': [], 'hand': [], 'warn': []}
    # order.txt: 한 줄에 문제 id 하나. '#gen N' 줄부터는 N번째로 덧붙인 묶음(세대)
    frozen, gen_of, g = [], {}, 1
    if os.path.exists(ORDER):
        with open(ORDER, encoding='utf-8') as fp:
            for ln in fp:
                ln = ln.strip()
                if ln.startswith('#gen'):
                    g = int(ln[4:])
                elif ln and not ln.startswith('#'):
                    frozen.append(ln)
                    gen_of[ln] = g
    db['frozen'] = set(frozen)
    db['gen_of'] = gen_of
    db['new_gen'] = max(gen_of.values(), default=0) + 1
    for fn in sorted(os.listdir(SRC)):
        if fn.endswith('.txt'):
            parse_file(os.path.join(SRC, fn), db)
    items = []
    build_fact_questions(db, items)
    build_term_questions(db, items)
    build_hand(db, items)
    # 파이썬 문제
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import importlib
    for mod in PLUGINS:
        try:
            m = importlib.import_module(mod)
        except ModuleNotFoundError as e:
            if e.name != mod:
                raise
            continue
        p_secs, p_list = m.build()
        for k, v in p_secs.items():
            db['sections'][k] = v
        items.extend(p_list)
    # 검사
    seen = set()
    for it in items:
        if it['id'] in seen:
            raise Err('문제 id 중복: ' + it['id'])
        seen.add(it['id'])
        if it['s'] not in db['sections']:
            raise Err('범위 없음: ' + it['id'] + ' ' + str(it['s']))
    # 번호: order.txt 에 있는 문제는 그 순서 그대로(번호 유지),
    # 새 문제는 그 뒤에 범위 순서대로, 범위 안에서는 유형이 섞이도록 고정된 순서로 섞어서 덧붙인다
    by_id = {x['id']: x for x in items}
    out = [by_id[i] for i in frozen if i in by_id]
    gone = [i for i in frozen if i not in by_id]
    if gone:
        db['warn'].append('order.txt 에 있던 문제 %d개가 사라져 그 뒤 번호가 당겨져요: %s' % (len(gone), ', '.join(gone[:10])))
    for sk in SECTION_ORDER:
        part = sorted([x for x in items if x['s'] == sk and x['id'] not in db['frozen']], key=lambda x: x['id'])
        random.Random('order-' + sk).shuffle(part)
        out.extend(part)
    facts = {f['id']: [f['T'], f['F'], f['why']] if f['F'] else [f['T'], [], f['why']] for f in db['facts']}
    terms = {t['id']: [t['term'], t['acc'], t['def']] for t in db['terms']}
    secs = [db['sections'][k] for k in SECTION_ORDER if k in db['sections']]
    data = {'sections': [{'key': s['key'], 'name': s['name']} for s in secs], 'facts': facts, 'terms': terms, 'items': out}
    # 통계
    from collections import Counter
    c_sec = Counter(x['s'] for x in out)
    c_t = Counter(x['t'] for x in out)
    print('문제 %d개 (새로 덧붙인 문제 %d개)' % (len(out), len(out) - (len(frozen) - len(gone))))
    print('  범위별:', ', '.join('%s %d' % (k, c_sec[k]) for k in SECTION_ORDER if c_sec[k]))
    print('  유형별:', ', '.join('%s %d' % kv for kv in sorted(c_t.items())))
    print('  진술 %d개 · 용어 %d개 · 직접 쓴 문제 %d개' % (len(db['facts']), len(db['terms']), len(db['hand'])))
    for w in db['warn']:
        print('  경고:', w)
    if check_only:
        return
    js = ('/* 모의고사 문제은행 — tools/bank/gen.py 로 생성한 파일이에요. 직접 고치지 말고 tools/bank/src 를 고친 뒤 다시 생성하세요. */\n'
          'window.PQ = window.PQ || {};\nwindow.PQ.bank = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    with open(OUT, 'w', encoding='utf-8') as fp:
        fp.write(js)
    with open(ORDER, 'w', encoding='utf-8') as fp:
        fp.write('# 모의고사 문제 번호 순서 (한 줄 = 한 번호). tools/bank/gen.py 가 새 문제를 뒤에 덧붙여요.\n'
                 '# 줄을 지우거나 순서를 바꾸면 그 뒤 번호가 모두 바뀌니 직접 고치지 마세요.\n'
                 '# #gen N 줄은 N번째 묶음의 시작이에요. 진술은 자기 묶음 이하의 진술하고만 섞여 보기가 바뀌지 않아요.\n')
        last = None
        for x in out:
            gx = gen_of.get(x['id'], db['new_gen'])
            if gx != last:
                fp.write('#gen %d\n' % gx)
                last = gx
            fp.write(x['id'] + '\n')
    print('→', os.path.relpath(OUT, ROOT), '%.0f KB' % (len(js.encode('utf-8')) / 1024))


if __name__ == '__main__':
    try:
        main()
    except Err as e:
        print('오류:', e)
        sys.exit(1)
