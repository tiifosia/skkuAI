#!/usr/bin/env python3
"""파이썬 문제 (1~4강) — 코드를 실제로 실행해서 정답을 구한다.

문제 모양
  out  : 실행 결과 쓰기 (오류가 나면 '오류발생')            → sa (j='out')
  pick : 실행 결과 고르기 (오답 보기 = 흔한 착각을 코드로 바꿔 실제로 돌린 결과)  → mc (co=1)
  blank: 빈칸 채우기 (정답을 넣어 돌려 보고, 문제에 적힌 결과가 나오는지 확인)     → sa
  diff : 실행 결과가 다른 하나 / 오류가 나는 하나 고르기 (보기 코드를 모두 실행)   → mc

gen.py 가 불러 쓴다. build() -> (범위 dict, 문제 list)
범위 이름·개념 문제는 src/03_py*.txt 에 있다 (여기서는 범위를 새로 만들지 않는다).
"""
import contextlib
import io
import re as _re
import os
import random
import re
import tempfile
import warnings

ERR = '오류발생'
ERR_ACC = ['오류', '에러', 'error', 'Error', '오류 발생', '에러 발생', '에러발생', '오류가 발생한다', '오류가 발생합니다', '오류남', '오류 남']
Q_OUT = '다음 코드의 실행 결과를 쓰시오. (오류가 발생하면 "오류발생"이라고 쓰시오.)'
Q_PICK = '다음 코드의 실행 결과로 옳은 것은?'

ERR_KO = {
    'TypeError': '자료형이 맞지 않는 연산(TypeError)',
    'NameError': '정의되지 않은 이름을 사용(NameError)',
    'IndexError': '범위를 벗어난 인덱스(IndexError)',
    'KeyError': '없는 키·이름을 찾음(KeyError)',
    'ValueError': '알맞지 않은 값(ValueError)',
    'ZeroDivisionError': '0으로 나누기(ZeroDivisionError)',
    'SyntaxError': '문법 오류(SyntaxError)',
    'AttributeError': '없는 속성·메서드 사용(AttributeError)',
    'UnboundLocalError': '값을 넣기 전에 지역 변수를 사용(UnboundLocalError)',
    'FileNotFoundError': '없는 파일 열기(FileNotFoundError)',
    'IndentationError': '들여쓰기 오류(IndentationError)',
    'OperationalError': 'SQL 실행 오류(OperationalError)',
}


def run(code, inp=None):
    """코드를 새 이름공간에서 실행 → (출력, 오류 이름 또는 None). 파일은 임시 폴더에 만든다."""
    buf = io.StringIO()
    ns = {'__name__': '__main__'}
    if inp is not None:
        vals = list(inp)
        ns['input'] = lambda prompt='': vals.pop(0)
    old = os.getcwd()
    err = None
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            with contextlib.redirect_stdout(buf), warnings.catch_warnings():
                warnings.simplefilter('ignore')
                exec(compile(code, '<문제>', 'exec'), ns)
        except Exception as e:  # noqa: BLE001 — 문제 코드의 오류를 그대로 답으로 쓴다
            err = type(e).__name__
        finally:
            os.chdir(old)
            try:
                import matplotlib.pyplot as plt
                plt.close('all')
            except Exception:
                pass
    return buf.getvalue(), err


def result(code, inp=None):
    """정답 글자: 출력(끝 줄바꿈 제거, 각 줄 끝 공백 제거) 또는 '오류발생'"""
    out, err = run(code, inp)
    if err:
        if out.strip():
            raise ValueError('출력 뒤에 오류가 나는 코드는 답이 애매해서 쓰지 않는다:\n' + code)
        return ERR, err
    out = '\n'.join(line.rstrip() for line in out.rstrip('\n').split('\n'))
    if out == '':
        raise ValueError('출력이 없는 코드:\n' + code)
    # <map object at 0x7f...> 같은 메모리 주소는 실행할 때마다 달라지므로 0x...로 고정한다
    out = re.sub(r' at 0x[0-9a-fA-F]+>', ' at 0x...>', out)
    return out, None


class Maker:
    def __init__(self):
        self.items = []
        self.ids = set()

    def _add(self, it):
        if it['id'] in self.ids:
            raise ValueError('id 중복 ' + it['id'])
        self.ids.add(it['id'])
        self.items.append(it)

    def out(self, sec, iid, code, ex, q=Q_OUT, inp=None):
        a, err = result(code, inp)
        it = {'id': iid, 's': sec, 't': 'sa', 'q': q, 'code': code}
        if err:
            it['a'] = ERR
            it['acc'] = ERR_ACC
            it['ex'] = '실행하면 오류가 나요 → **%s**\n\n%s' % (ERR_KO.get(err, err), ex)
        else:
            it['a'] = a
            it['j'] = 'out'
            it['ex'] = ex
            if 'sep=' in code or 'end=' in code:
                it['ss'] = 1  # 공백 자체가 문제의 핵심: 띄어쓰기를 봐주지 않는다
        self._add(it)

    def pick(self, sec, iid, code, ex, mutants=(), wrong=(), q=Q_PICK, inp=None, rng=None):
        """오답 보기: 착각을 반영한 코드(mutants)를 실제로 실행한 결과 + 직접 준 오답(wrong).
        mutants/wrong 의 각 원소는 코드(글자) 또는 (코드, 착각 설명). 설명은 그 보기 아래에 붙는다(cn).
        보기가 4개 안 되면 out 문제로 바꾼다."""
        a, err = result(code, inp)
        if ' at 0x...>' in a:
            raise ValueError('정답에 메모리 주소가 나오는 코드 ' + iid)
        cand = []
        for m in mutants:
            mc, lab = (m if isinstance(m, tuple) else (m, ''))
            try:
                r, _ = result(mc, inp)
            except ValueError:
                continue
            cand.append((r, lab))
        cand += [(w if isinstance(w, tuple) else (w, '')) for w in wrong]
        if a != ERR:
            cand.append((ERR, '이 코드는 오류 없이 실행돼요.'))
        seen = {a}
        ws, labs = [], {}
        for c, lab in cand:
            if c == ERR:
                lab = '이 코드는 오류 없이 실행돼요.'
            if c not in seen:
                seen.add(c)
                ws.append(c)
                labs[c] = lab
            elif c in labs and not labs[c] and lab:
                labs[c] = lab
        if len(ws) < 4:
            return self.out(sec, iid, code, ex, inp=inp)
        rng = rng or random.Random(iid)
        # '오류발생' 보기는 착각 보기가 모자라거나 절반쯤의 문제에만 넣는다 (늘 있으면 오히려 힌트가 된다)
        plain = [w for w in ws if w != ERR]
        if ERR in ws and (len(plain) < 4 or rng.random() < 0.5):
            ws = plain[:3] + [ERR]
        else:
            ws = plain[:4]
        choices = ws + [a]
        rng.shuffle(choices)
        if err:
            ex = '실행하면 오류가 나요 → **%s**\n\n%s' % (ERR_KO.get(err, err), ex)
        it = {'id': iid, 's': sec, 't': 'mc', 'q': q, 'code': code, 'c': choices, 'a': choices.index(a), 'co': 1, 'ex': ex}
        cn = ['' if c == a else labs.get(c, '') for c in choices]
        if any(cn):
            it['cn'] = cn
        self._add(it)

    def blank(self, sec, iid, code, answer, acc, ex, q, expect=None, inp=None, alt=()):
        """code 안의 ____ 에 answer 를 넣어 실행해 본다. expect 가 있으면 그 출력이 나와야 한다.
        alt: 함께 정답으로 인정할 다른 코드. 하나하나 넣어 실행해서 같은 결과가 나오는지 확인한다.
        acc: 실행은 안 되지만 뜻이 같아 인정하는 표기 (예: arange 대신 np.arange).
        채점은 j='code' 로 기호·대소문자를 그대로 비교한다 (띄어쓰기, 바깥 따옴표, 이름 뒤의 () 만 봐준다)."""
        if '____' not in code:
            raise ValueError('빈칸 없음 ' + iid)
        for a in [answer] + list(alt):
            out, err = result(code.replace('____', a), inp)
            if err:
                raise ValueError('빈칸 정답을 넣었는데 오류: %s %r %s' % (iid, a, err))
            if expect is not None and out != expect:
                raise ValueError('빈칸 정답의 결과가 다름 %s %r: %r != %r' % (iid, a, out, expect))
        it = {'id': iid, 's': sec, 't': 'sa', 'q': q, 'code': code, 'a': answer, 'j': 'code', 'ex': ex}
        if list(alt) + list(acc):
            it['acc'] = list(alt) + list(acc)
        self._add(it)

    def odd(self, sec, iid, snippets, ex, q='다음 중 실행 결과가 나머지 넷과 다른 것은?'):
        """보기 코드 5개 중 결과가 다른 하나 (모두 실행해서 확인)"""
        outs = [result(s)[0] for s in snippets]
        uniq = [o for o in outs if outs.count(o) == 1]
        if len(set(outs)) != 2 or len(uniq) != 1:
            raise ValueError('결과가 다른 보기가 정확히 하나가 아님 %s: %r' % (iid, outs))
        k = outs.index(uniq[0])
        same = [o for o in outs if o != uniq[0]][0]
        rng = random.Random(iid)
        order = list(range(5))
        rng.shuffle(order)
        choices = ['`' + snippets[j] + '`' for j in order]
        self._add({'id': iid, 's': sec, 't': 'mc', 'q': q, 'c': choices, 'a': order.index(k),
                   'ex': '나머지 넷의 출력: `%s`\n이 코드의 출력: `%s`\n\n%s' % (same.replace('\n', ' ⏎ '), uniq[0].replace('\n', ' ⏎ '), ex)})

    def err1(self, sec, iid, snippets, ex, q='다음 중 실행하면 오류가 발생하는 코드는?'):
        """보기 코드 5개 중 오류가 나는 것이 정확히 하나"""
        errs = []
        for s in snippets:
            out, e = run(s)
            errs.append(e)
        bad = [j for j, e in enumerate(errs) if e]
        if len(bad) != 1:
            raise ValueError('오류 나는 보기가 정확히 하나가 아님 %s: %r' % (iid, errs))
        rng = random.Random(iid)
        order = list(range(5))
        rng.shuffle(order)
        choices = ['`' + snippets[j] + '`' for j in order]
        self._add({'id': iid, 's': sec, 't': 'mc', 'q': q, 'c': choices, 'a': order.index(bad[0]),
                   'ex': '`%s` → **%s**\n\n%s' % (snippets[bad[0]], ERR_KO.get(errs[bad[0]], errs[bad[0]]), ex)})


def eul(s):
    """s 뒤에 붙일 목적격 조사 (을/를). 끝 글자가 숫자나 한글일 때만 정할 수 있다."""
    c = s.rstrip('`*')[-1:]
    if c.isdigit():
        return '을' if c in '013678' else '를'
    if '가' <= c <= '힣':
        return '을' if (ord(c) - 0xAC00) % 28 else '를'
    return '을(를)'


def lines(*ls):
    return '\n'.join(ls)


def vis(ch):
    return '␣' if ch == ' ' else ch


def pos_row(w, neg=False):
    """`P(0)` `y(1)` … 위치표 (공백은 ␣). 글자마다 따로 감싸야 좁은 화면에서 글자 단위로 깔끔하게 줄이 바뀐다"""
    if neg:
        return ' '.join('`%s(%d)`' % (vis(c), i - len(w)) for i, c in enumerate(w))
    return ' '.join('`%s(%d)`' % (vis(c), i) for i, c in enumerate(w))


def slice_ex(w, sl):
    """s[...] 한 번을 실제 위치로 따라가는 해설"""
    inner = sl[1:-1]
    n = len(w)
    neg = any(x.strip().startswith('-') for x in inner.split(':')[:2])
    head = '`s = "%s"`의 글자 위치:\n%s' % (w, pos_row(w))
    if neg:
        head += '\n뒤에서 센 위치:\n%s' % pos_row(w, True)
    if ':' not in inner:
        k = int(inner)
        if not -n <= k < n:
            return head + '\n\n인덱스는 %d부터 %d까지(뒤에서는 -%d부터 -1까지)만 있어요. `s[%d]`는 범위를 벗어나 **오류(IndexError)**예요.' % (0, n - 1, n, k)
        if k < 0:
            return head + '\n\n음수 인덱스는 뒤에서부터 세요(**-1이 마지막**). `s[%d]`는 뒤에서 %d번째 글자 → `%s`' % (k, -k, w[k])
        return head + '\n\n인덱스는 **0부터** 세요. `s[%d]`는 앞에서 %d번째 글자 → `%s`' % (k, k + 1, w[k])
    parts = (inner.split(':') + ['', ''])[:3]
    b = int(parts[0]) if parts[0] else None
    e = int(parts[1]) if parts[1] else None
    st = int(parts[2]) if parts[2] else None
    idx = list(range(*slice(b, e, st).indices(n)))
    res = ''.join(w[i] for i in idx)
    why = []
    if st is not None and st < 0:
        why.append('step이 %d이면 **뒤에서부터 거꾸로** 가요' % st + ('(시작을 비우면 마지막 글자부터)' if b is None else ''))
    else:
        why.append('시작 %d부터' % b if b is not None else '시작을 비웠으니 0부터')
        why.append('끝 %d **바로 앞**까지' % e if e is not None else '끝을 비웠으니 마지막까지')
        if st and st != 1:
            why.append('%d칸씩' % st)
    tail = ', '.join(why) + ' → 위치 %s → `%s`' % (', '.join(map(str, idx)), res)
    if e is not None and e > n:
        tail += '\n끝 위치(%d)가 길이(%d)보다 커도 슬라이스는 오류 없이 **있는 데까지** 잘라요.' % (e, n)
    return head + '\n\n`s%s`: ' % sl + tail


def sub_lab(g):
    """다른 식의 결과로 만든 오답 보기 설명"""
    return '이 결과는 `%s`일 때 나와요.' % g


# ═════════════════════════ 1강 · 파이썬 기초 ═════════════════════════
def lec1(M):
    S = 'py1'
    R = random.Random('py1')

    # print sep / end
    for i, (a, b, c, sep) in enumerate([(1, 2, 3, '-'), ('A', 'B', 'C', ''), (10, 20, 30, ', '), ('kim', 'lee', 'park', '/')]):
        va = [repr(x) for x in (a, b, c)]
        code = 'print(%s, %s, %s, sep="%s")' % (va[0], va[1], va[2], sep)
        M.pick(S, 'p1sep%d' % i, code,
               '`sep`는 값과 값 **사이**에 넣을 글자예요(기본값은 공백 한 칸). 여기서는 `"%s"`를 넣어요.' % sep,
               mutants=[('print(%s, %s, %s)' % tuple(va), '`sep`를 빼면 기본값인 **공백 한 칸**이 들어가요. 이 결과는 sep가 없을 때예요.'),
                        ('print(%s, %s, %s, end="%s")' % (va[0], va[1], va[2], sep), '`end`로 착각한 결과예요. `end`는 값 사이가 아니라 출력 **끝**에만 붙어요.'),
                        ('print(str(%s) + "%s" + str(%s) + str(%s))' % (va[0], sep, va[1], va[2]), '첫 번째 사이에만 넣은 결과예요. `sep`는 **모든** 값 사이에 들어가요.')],
               wrong=[('%s%s%s%s%s%s' % (a, sep, b, sep, c, sep), '`sep`는 맨 끝에는 붙지 않아요. 끝에 붙는 것은 `end`예요.')])
    for i, (x, y, e) in enumerate([('Hello', 'World', ' '), ('A', 'B', ''), ('1', '2', '***'), ('파이썬', '공부', '~')]):
        code = lines('print("%s", end="%s")' % (x, e), 'print("%s")' % y)
        M.out(S, 'p1end%d' % i, code,
              '`end`는 출력 **끝**에 붙일 글자예요. 기본값은 줄바꿈(`\\n`)이라 보통은 줄이 바뀌지만, `end="%s"`이면 줄이 바뀌지 않고 다음 출력이 이어 붙어요.' % e)
    M.out(S, 'p1nl', 'print("Hello\\nPython")', '확장열 `\\n`은 줄바꿈이에요. 그래서 `Hello`를 출력한 뒤 줄이 바뀌어 다음 줄에 `Python`이 나와요.')
    M.out(S, 'p1q', 'print("He said \'Hi\'")', '큰따옴표로 감싼 문자열 안에는 작은따옴표를 그대로 넣을 수 있어요. 바깥 따옴표는 출력되지 않아요.')
    M.out(S, 'p1case', 'Print("Hello")', '파이썬은 **대소문자를 구분**해요. `Print`는 `print`와 다른 이름이라 정의되지 않았어요.')
    M.out(S, 'p1case2', lines('score = 90', 'print(Score)'), '변수 이름도 대소문자를 구분해요. `score`와 `Score`는 다른 변수예요.')

    # 산술 연산자
    ops = [(17, 5), (20, 3), (9, 4), (25, 7), (8, 3), (14, 4)]
    for i, (a, b) in enumerate(ops):
        code = 'print(%d / %d, %d // %d, %d %% %d)' % (a, b, a, b, a, b)
        M.pick(S, 'p1div%d' % i, code,
               '`/`는 실수 나눗셈(결과는 항상 float), `//`는 몫(소수점 아래 버림), `%%`는 나머지예요. %d ÷ %d → 몫 %d, 나머지 %d.' % (a, b, a // b, a % b),
               mutants=[('print(%d // %d, %d / %d, %d %% %d)' % (a, b, a, b, a, b), '`/`와 `//`를 서로 바꿔 계산한 결과예요.'),
                        ('print(%d // %d, %d // %d, %d %% %d)' % (a, b, a, b, a, b), '`/`도 몫이라고 착각한 결과예요. `/`는 **실수 나눗셈**이라 `%d / %d` = %s처럼 소수까지 나와요.' % (a, b, a / b)),
                        ('print(%d / %d, %d %% %d, %d // %d)' % (a, b, a, b, a, b), '`//`(몫)와 `%%`(나머지)를 서로 바꿔 계산한 결과예요.'),
                        ('print(round(%d / %d), %d // %d, %d %% %d)' % (a, b, a, b, a, b), '`/` 결과를 반올림한 값이에요. `/`는 반올림하지 않고 소수점까지 보여 줘요.')])
    for i, (a, b) in enumerate([(2, 10), (3, 4), (5, 3), (10, 3)]):
        M.out(S, 'p1pow%d' % i, 'print(%d ** %d)' % (a, b), '`**`는 거듭제곱이에요. `%d ** %d`: 밑(%d)을 지수만큼(%d번) 곱해요 → %s = **%d**.' % (a, b, a, b, ' × '.join([str(a)] * b), a ** b))
    pre = [
        ('2 + 3 * 4', '`*`가 먼저: `3 * 4` = 12 → `2 + 12` = **14**', [('(2 + 3) * 4', '덧셈을 먼저 계산한 결과예요. `*`가 `+`보다 먼저예요.')]),
        ('(2 + 3) * 4', '괄호가 가장 먼저: `2 + 3` = 5 → `5 * 4` = **20**', [('2 + 3 * 4', '괄호를 무시하고 곱셈을 먼저 한 결과예요. 괄호 안이 가장 먼저예요.')]),
        ('10 - 4 / 2', '`/`가 먼저: `4 / 2` = 2.0 → `10 - 2.0` = **8.0** (`/`가 들어가면 결과는 실수예요)',
         [('(10 - 4) / 2', '뺄셈을 먼저 계산한 결과예요. `/`가 `-`보다 먼저예요.'), ('10 - 4 // 2', '`/`를 `//`처럼 보고 정수라고 한 결과예요. `/`의 결과는 항상 실수(8.0)예요.')]),
        ('2 ** 3 * 2', '`**`가 먼저: `2 ** 3` = 8 → `8 * 2` = **16**', [('2 ** (3 * 2)', '곱셈을 먼저 계산한 결과예요. `**`가 `*`보다 먼저예요.'), ('2 * 3 * 2', '`**`(거듭제곱)를 곱셈으로 착각한 결과예요.')]),
        ('7 // 2 * 2 + 7 % 2', '`//`, `*`, `%`는 같은 순위라 **왼쪽부터**: `7 // 2` = 3 → `3 * 2` = 6, `7 % 2` = 1 → `6 + 1` = **7**',
         [('7 // (2 * 2) + 7 % 2', '같은 순위인 `//`와 `*`를 오른쪽부터 계산한 결과예요. 같은 순위는 왼쪽부터예요.'), ('7 / 2 * 2 + 7 % 2', '`//`(몫)를 `/`로 계산한 결과예요.')]),
        ('-7 // 2', '-7 ÷ 2 = -3.5이고, `//`는 **내림**(수직선에서 더 작은 쪽 정수)이라 **-4**예요. 0 쪽으로 버린 -3이 아니에요.',
         [('-(7 // 2)', '0 쪽으로 버린다고 착각한 결과예요. `//`는 더 작은 쪽(-4)으로 내려요.'), ('-7 / 2', '`//`(몫)를 `/`로 계산한 결과예요.')]),
        ('10 % 3 ** 2', '`**`가 먼저: `3 ** 2` = 9 → `10 % 9` = **1**', [('10 % 3 * 2', '`**`를 곱셈으로 착각한 결과예요.'), ('10 / 3 ** 2', '`%`(나머지)를 나눗셈으로 착각한 결과예요.')]),
        ('3 + 9 // 2 ** 2', '`**`가 먼저: `2 ** 2` = 4 → `9 // 4` = 2 → `3 + 2` = **5**',
         [('(3 + 9) // 2 ** 2', '덧셈을 먼저 계산한 결과예요. `//`가 `+`보다 먼저예요.'), ('3 + (9 // 2) ** 2', '`//`를 `**`보다 먼저 계산한 결과예요.'), ('3 + 9 / 2 ** 2', '`//`(몫)를 `/`로 계산한 결과예요.')]),
    ]
    for i, (e, steps, muts) in enumerate(pre):
        v = eval(e)
        fall = [('print(%r)' % (int(v) + 1), '정답보다 1 큰 값이에요. 계산 순서를 다시 따라가 보세요.'), ('print(%r)' % (int(v) - 1), '정답보다 1 작은 값이에요. 계산 순서를 다시 따라가 보세요.')]
        if isinstance(v, int):
            fall.append(('print(%r)' % float(v), '`.0`이 붙은 실수예요. `/`가 없으면 정수끼리의 계산 결과는 정수예요.'))
        M.pick(S, 'p1pre%d' % i, 'print(%s)' % e,
               '연산자 우선순위: 괄호 → `**` → `*`, `/`, `//`, `%` → `+`, `-` (같은 순위는 왼쪽부터).\n\n' + steps,
               mutants=[('print(%s)' % m, lab) for m, lab in muts] + fall)
    # 복합 대입
    for i in range(6):
        x0, a, b, c = R.randint(2, 9), R.randint(1, 5), R.randint(2, 4), R.randint(1, 6)
        ops3 = R.sample(['+=', '-=', '*=', '//=', '%='], 3)
        vals = [a, b, c]
        code = lines('x = %d' % x0, *['x %s %d' % (o, v) for o, v in zip(ops3, vals)], 'print(x)')
        steps = []
        x = x0
        for o, v in zip(ops3, vals):
            x = {'+=': x + v, '-=': x - v, '*=': x * v, '//=': x // v, '%=': x % v}[o]
            steps.append('`x %s %d` → %d' % (o, v, x))
        M.out(S, 'p1aug%d' % i, code, '복합 대입 연산자는 `x = x 연산 값`을 줄여 쓴 거예요. 처음 x = %d → %s.' % (x0, ' → '.join(steps)))
    # 문자열 연산
    for i, (s, n) in enumerate([('ab', 3), ('*', 5), ('하', 4), ('Hi! ', 2)]):
        M.pick(S, 'p1smul%d' % i, 'print("%s" * %d)' % (s, n), '문자열 `* 정수`는 그 횟수만큼 **반복**해서 이어 붙여요. `"%s"`를 %d번 → `%s`' % (s, n, s * n),
               mutants=[('print("%s" * %d)' % (s, n - 1), '%d번 반복한 결과예요. 하나 적게 셌어요.' % (n - 1)), ('print("%s" * %d)' % (s, n + 1), '%d번 반복한 결과예요. 하나 많게 셌어요.' % (n + 1)),
                        ('print("%s", %d)' % (s, n), '쉼표로 두 값을 출력할 때의 결과예요. `*`는 반복이에요.'), ('print("%s" + str(%d))' % (s, n), '숫자를 글자로 이어 붙인 결과예요. `*`는 반복이에요.')])
    M.out(S, 'p1sadd0', 'print("3" + "4")', '따옴표 안의 3과 4는 **문자열**이라 `+`는 이어 붙이기예요. 숫자 덧셈이 아니에요.')
    M.out(S, 'p1sadd1', 'print("Age: " + 20)', '문자열과 정수는 `+`로 더할 수 없어요. `str(20)`으로 바꾸거나 `print("Age:", 20)`처럼 쉼표로 써야 해요.')
    M.out(S, 'p1sadd2', 'print("Age: " + str(20))', '`str(20)`으로 정수를 문자열로 바꿨으니 이어 붙일 수 있어요.')
    M.out(S, 'p1sadd3', 'print("3" * 3 + "3")', '`"3" * 3`은 `"333"`(반복), 여기에 `"3"`을 이어 붙여 `"3333"`이에요.')
    M.out(S, 'p1sadd4', 'print(int("3") + int("4"))', '`int("3")`과 `int("4")`로 두 문자열을 정수 3과 4로 바꾼 뒤 더하니 `7`이에요. `int()` 없이 `"3" + "4"`였다면 문자열이 이어져 34가 돼요.')
    # 타입 변환
    conv = [('int(3.99)', '`int()`는 실수의 소수점 아래를 **버려요**(반올림 아님). 3.99도 .99를 버려서 `3`이에요. 반올림하려면 `round(3.99)`를 써서 4를 얻어요.'), ('int("12") + 3', '`int("12")`는 문자열 "12"를 정수 12로 바꿔요. 그래서 12 + 3 = `15`예요. `int()` 없이 `"12" + 3`이면 문자열과 정수를 더할 수 없어 TypeError가 나요.'),
            ('float("2.5") * 2', '`float("2.5")`는 문자열을 실수 2.5로 바꿔요. 2.5 * 2 = 5.0이고, 실수가 섞인 계산의 결과는 실수라 `5`가 아니라 `5.0`이에요.'), ('round(3.14159, 2)', '`round(값, 자릿수)`는 소수점 아래 그 자릿수까지 반올림해요.'),
            ('int("3.5")', '`int()`에는 정수 모양의 문자열만 줄 수 있어요. "3.5"는 `float()`로 먼저 바꿔야 해요.'),
            ('round(2.675, 1)', '`round(값, 1)`은 소수점 아래 첫째 자리까지 반올림해요.'), ('str(10) * 2', '`str(10)`은 정수 10을 문자열 "10"으로 바꿔요. 문자열 × 정수는 그 횟수만큼 반복이라 "10"을 두 번 이어 `1010`이에요. 숫자였다면 10 * 2 = 20이에요.'),
            ('int(-2.7)', '`int()`는 0 쪽으로 소수점을 버려요(-2.7 → -2).'), ('float(7)', '`float()`은 값을 **실수**로 바꿔요. 정수 7도 실수가 되면 소수점이 붙어 `7.0`으로 출력돼요.'), ('int("abc")', '숫자가 아닌 글자는 정수로 바꿀 수 없어요.')]
    for i, (e, ex) in enumerate(conv):
        M.out(S, 'p1conv%d' % i, 'print(%s)' % e, ex)
    M.pick(S, 'p1type0', 'print(type(10 / 2))', '`/`의 결과는 나누어떨어져도 항상 실수(float)예요. `10 / 2`는 5.0이에요.',
           mutants=[('print(type(10 // 2))', '`//`(몫)의 결과 타입이에요. `/`와 달라요.'), ('print(type("10"))', '문자열의 타입이에요.'), ('print(type(10 > 2))', '비교 결과(True/False)의 타입이에요.')],
           wrong=[('float', '`type()`을 print하면 `<class \'float\'>` 모양으로 나와요.'), ("<class 'double'>", '파이썬에는 double 타입이 없어요. 실수는 float예요.')])
    M.pick(S, 'p1type1', lines('a = 3', 'a = "three"', 'print(type(a))'), '파이썬은 **동적 타입**이라 마지막에 넣은 값이 변수의 타입을 정해요. a에는 마지막에 문자열 "three"가 들어 있어요.',
           mutants=[('print(type(3))', '처음 넣은 3의 타입이에요. 마지막 값이 기준이에요.'), ('print(type(3.0))', '실수의 타입이에요.'), ('print(type([3]))', '리스트의 타입이에요.')],
           wrong=[('str', '`type()`을 print하면 `<class \'str\'>` 모양으로 나와요.'), ("<class 'string'>", '문자열 타입의 이름은 string이 아니라 str이에요.')])
    # 진법
    base_ex = {
        '0x1F': '`0x`는 16진수예요. 1F = 1×16 + 15(F) = **31**. print는 10진수로 보여 줘요.',
        '0b1011': '`0b`는 2진수예요. 1011 = 8 + 0 + 2 + 1 = **11**.',
        '0o17': '`0o`는 8진수예요. 17 = 1×8 + 7 = **15**.',
        'hex(255)': '255 = 15×16 + 15라 16진수로 FF예요. `hex()`는 `0x`를 붙인 **소문자 문자열** `0xff`를 돌려줘요(print하면 따옴표 없이 보여요).',
        'bin(10)': '10 = 8 + 2라 2진수로 1010이에요. `bin()`은 `0b`를 붙인 문자열 `0b1010`을 돌려줘요.',
        'oct(8)': '8 = 1×8 + 0이라 8진수로 10이에요. `oct()`는 `0o`를 붙인 문자열 `0o10`을 돌려줘요.',
        '0x10 + 0b10': '`0x10` = 16, `0b10` = 2 → 16 + 2 = **18**. 진법만 다를 뿐 모두 정수예요.',
    }
    for i, e in enumerate(['0x1F', '0b1011', '0o17', 'hex(255)', 'bin(10)', 'oct(8)', '0x10 + 0b10']):
        M.out(S, 'p1base%d' % i, 'print(%s)' % e, base_ex[e] + '\n\n접두어: `0b` 2진수, `0o` 8진수, `0x` 16진수.')
    M.out(S, 'p1del', lines('x = 5', 'del x', 'print(x)'), '`del`로 변수를 삭제하면 그 이름은 더 이상 없어요.')
    M.out(S, 'p1name', lines('2nd = 5', 'print(2nd)'), '변수 이름은 **숫자로 시작할 수 없어요**. 실행 전에 문법 오류가 나요.')

    # 인덱싱 · 슬라이스
    words = ['Python', 'programming', 'Hello World', 'SKKU AI', 'abcdefgh']
    for wi, w in enumerate(words):
        n = len(w)
        picks = [(R.randint(0, n - 1),), (-R.randint(1, n),), (R.randint(0, 2), R.randint(3, n)), (None, R.randint(2, n - 1)), (R.randint(1, n - 2), None), ('::2',), ('::-1',), (1, n - 1, 2)]
        for pi, p in enumerate(picks):
            if len(p) == 1 and isinstance(p[0], int):
                sl = '[%d]' % p[0]
            elif p == ('::2',):
                sl = '[::2]'
            elif p == ('::-1',):
                sl = '[::-1]'
            elif len(p) == 3:
                sl = '[%d:%d:%d]' % p
            else:
                sl = '[%s:%s]' % ('' if p[0] is None else p[0], '' if p[1] is None else p[1])
            code = lines('s = "%s"' % w, 'print(s%s)' % sl)
            ex = slice_ex(w, sl)
            iid = 'p1sl%d_%d' % (wi, pi)
            if (wi + pi) % 2:
                M.out(S, iid, code, ex)
            else:
                mut = []
                if ':' in sl and sl not in ('[::2]', '[::-1]'):
                    parts = sl[1:-1].split(':')
                    if parts[1]:
                        mut.append((lines('s = "%s"' % w, 'print(s[%s:%d])' % (parts[0], int(parts[1]) + 1)), '끝 위치 %s의 글자까지 **포함**한 결과예요. 끝 위치는 포함되지 않아요.' % parts[1]))
                    if parts[0]:
                        mut.append((lines('s = "%s"' % w, 'print(s[%d:%s])' % (int(parts[0]) - 1, parts[1])), '시작 위치를 하나 앞(%d)에서 센 결과예요. 인덱스는 0부터 세요.' % (int(parts[0]) - 1)))
                        mut.append((lines('s = "%s"' % w, 'print(s[%d:%s])' % (int(parts[0]) + 1, parts[1])), '시작 위치 %s의 글자를 뺀 결과예요. 시작 위치는 **포함**돼요.' % parts[0]))
                    if parts[1]:
                        mut.append((lines('s = "%s"' % w, 'print(s[%s:%d])' % (parts[0], int(parts[1]) - 1)), '끝 위치보다 한 칸 더 앞에서 멈춘 결과예요.'))
                elif sl.startswith('[') and sl[1:-1].lstrip('-').isdigit():
                    k = int(sl[1:-1])
                    if k >= 0:
                        mut += [(lines('s = "%s"' % w, 'print(s[%d])' % (k - 1)), '인덱스를 **1부터** 센다고 착각한 결과예요. 인덱스는 0부터예요.'),
                                (lines('s = "%s"' % w, 'print(s[%d])' % (k + 1)), '한 칸 뒤의 글자예요.'), (lines('s = "%s"' % w, 'print(s[%d])' % (k + 2)), '두 칸 뒤의 글자예요.')]
                    else:
                        fr = -k if -k < len(w) else -k - 1
                        mut += [(lines('s = "%s"' % w, 'print(s[%d])' % (k - 1)), '마지막 글자를 0(또는 -0)으로 보고 센 결과예요. 뒤에서 셀 때는 **-1이 마지막** 글자예요.'),
                                (lines('s = "%s"' % w, 'print(s[%d])' % (k + 1)), '한 칸 뒤의 글자예요.'),
                                (lines('s = "%s"' % w, 'print(s[%d])' % fr), '앞에서 센 위치 `s[%d]`와 헷갈린 결과예요.' % fr)]
                else:
                    mut += [(lines('s = "%s"' % w, 'print(s[1::2])'), '1번 위치부터 2칸씩 꺼낸 결과예요.'), (lines('s = "%s"' % w, 'print(s[::3])'), '3칸씩 꺼낸 결과예요.'),
                            (lines('s = "%s"' % w, 'print(s[-2::-1])'), '마지막 글자를 빼고 거꾸로 간 결과예요.'), (lines('s = "%s"' % w, 'print(s)'), '원래 문자열 그대로예요.')]
                M.pick(S, iid, code, ex, mutants=mut, wrong=[(w, '원래 문자열 그대로예요.')])
    M.out(S, 'p1idxerr', lines('s = "AI"', 'print(s[2])'), '"AI"의 위치는 `A(0) I(1)` 두 개뿐이에요. 2는 범위를 벗어나요(슬라이스와 달리 인덱싱은 오류가 나요).')
    M.out(S, 'p1slok', lines('s = "AI"', 'print(s[0:10])'), '"AI"는 길이가 2예요. 슬라이스는 끝 위치(10)가 길이를 넘어도 오류 없이 **있는 데까지** 잘라 줘요 → `AI`.')
    M.out(S, 'p1imm', lines('s = "java"', 's[0] = "J"', 'print(s)'), '문자열은 **변경할 수 없어요(immutable)**. 글자 하나를 바꾸려면 새 문자열을 만들어야 해요.')

    # 문자열 함수
    s0 = 'python programming'
    funcs = ['len(s)', 's.count("n")', 's.count("m")', 's.find("o")', 's.rfind("o")', 's.find("z")', 's.index("n", 6)', 's.index("z")',
             '"pro" in s', '"x" not in s', 's.split()', 's.split("pro")', 's.upper()', 's.replace("p", "P")', 's.startswith("py")', 's.title()']
    sf_ex = {
        'len(s)': '공백도 한 글자예요. python(6) + 공백(1) + programming(11) = **18**.',
        's.count("n")': 'n은 5번(python의 n)과 16번(programming의 n)에 있어요 → **2**개.',
        's.count("m")': 'm은 13번, 14번(programming의 mm)에 있어요 → **2**개.',
        's.find("o")': '`find`는 **처음** 나오는 위치를 돌려줘요. 첫 o는 python의 4번 → **4**.',
        's.rfind("o")': '`rfind`는 **뒤에서부터** 찾아요. 돌려주는 번호는 여전히 앞에서부터 센 위치예요. 마지막 o는 programming의 o → **9**.',
        's.find("z")': '`find`는 찾는 글자가 없으면 오류 대신 **-1**을 돌려줘요.',
        's.index("n", 6)': '`index(찾을 것, 시작 위치)`는 시작 위치부터 찾아요. 6번(공백)부터 찾으니 5번의 n은 건너뛰고 programming의 n → **16**.',
        's.index("z")': '`index`는 `find`와 같지만, 없으면 -1이 아니라 **오류(ValueError)**가 나요.',
        '"pro" in s': '`in`은 왼쪽 문자열이 오른쪽 문자열 안에 들어 있는지 검사해요. "python programming"의 programming 안에 "pro"가 있으니 `True`예요.',
        '"x" not in s': '`not in`은 들어 있지 **않으면** True예요. "python programming"에는 x가 없으니 `"x" not in s`는 `True`예요.',
        's.split()': '`split()`은 공백을 기준으로 나눠 **리스트**로 돌려줘요 → 단어 2개짜리 리스트.',
        's.split("pro")': '"pro"를 기준으로 자르고, 기준 글자 "pro"는 사라져요. 앞쪽은 공백까지 포함한 `python␣`, 뒤쪽은 `gramming`.',
        's.upper()': '`upper()`는 모든 영문자를 대문자로 바꿔요(공백은 그대로).',
        's.replace("p", "P")': '`replace(옛, 새)`는 **모든** p를 P로 바꿔요. p는 0번과 7번 두 개 → `Python Programming`.',
        's.startswith("py")': '"py"로 시작하니 **True**. (끝을 검사하는 것은 `endswith`)',
        's.title()': '`title()`은 단어마다 **첫 글자만** 대문자로 바꿔요 → `Python Programming`.',
    }
    for i, f in enumerate(funcs):
        code = lines('s = "%s"' % s0, 'print(%s)' % f)
        ex = sf_ex[f]
        if any(k in f for k in ('find', 'index', 'count', 'split("pro")', 'replace')):
            ex = '`s`의 글자 위치:\n%s\n\n' % pos_row(s0) + ex
        if i % 2:
            M.out(S, 'p1sf%d' % i, code, ex)
        else:
            M.pick(S, 'p1sf%d' % i, code, ex,
                   mutants=[(lines('s = "%s"' % s0, 'print(%s)' % g), sub_lab(g)) for g in funcs if g != f][R.randint(0, 3)::4][:5])
    for i, (t, f) in enumerate([('  hi  ', 'strip'), ('  hi  ', 'lstrip'), ('  hi  ', 'rstrip')]):
        M.out(S, 'p1strip%d' % i, 'print("[" + "%s".%s() + "]")' % (t, f), '`strip` 양쪽, `lstrip` 왼쪽(**l**eft), `rstrip` 오른쪽(**r**ight) 공백을 지워요. 대괄호로 감싸서 남은 공백이 보이게 했어요 → `[%s]`' % getattr(t, f)())
    M.out(S, 'p1join', 'print("-".join(["2026", "12", "10"]))', '`"구분자".join(리스트)`는 리스트의 문자열들을 구분자로 이어 붙여요.')
    M.out(S, 'p1len2', 'print(len("Hello World"))', '공백도 한 글자로 세요. H-e-l-l-o(5) + 공백(1) + W-o-r-l-d(5) = 11.')

    # 비교 · 논리
    cmps = ['3 > 2 and 2 > 1', '3 > 2 and 2 > 5', '3 > 5 or 2 > 1', 'not 3 > 2', '"apple" < "banana"', '"Zoo" < "apple"', '"abc" == "ABC"',
            '10 != 10.0', '5 > 3 > 1', 'not (1 == 1 or 2 == 3)', '"10" < "9"', '1 < 2 and not 3 < 4']
    cmp_ex = {
        '3 > 2 and 2 > 1': '`3 > 2`는 True, `2 > 1`도 True → `and`는 둘 다 참이라 **True**.',
        '3 > 2 and 2 > 5': '`3 > 2`는 True지만 `2 > 5`는 False → `and`는 하나라도 거짓이면 **False**.',
        '3 > 5 or 2 > 1': '`3 > 5`는 False, `2 > 1`은 True → `or`는 하나라도 참이면 **True**.',
        'not 3 > 2': '비교가 `not`보다 먼저예요. `3 > 2`는 True → `not True`는 **False**.',
        '"apple" < "banana"': '문자열은 첫 글자부터 사전 순서로 비교해요. a가 b보다 앞이라 **True**.',
        '"Zoo" < "apple"': '문자 코드에서는 **대문자가 소문자보다 앞(작음)**이에요. Z(90) < a(97)이라 **True**.',
        '"abc" == "ABC"': '대소문자를 구분하니 서로 다른 문자열이에요 → **False**.',
        '10 != 10.0': '정수 10과 실수 10.0은 **값이 같아요**. 그래서 `!=`(다르다)는 **False**.',
        '5 > 3 > 1': '이어 쓴 비교는 `5 > 3 and 3 > 1`과 같아요. 둘 다 참 → **True**.',
        'not (1 == 1 or 2 == 3)': '괄호 안: `1 == 1`이 True라 `or` 전체가 True → `not True`는 **False**.',
        '"10" < "9"': '따옴표가 있으니 **문자열** 비교예요. 첫 글자 "1"과 "9"를 비교해 "1"이 앞 → **True**. (숫자로 10 < 9였다면 False)',
        '1 < 2 and not 3 < 4': '`1 < 2`는 True, `3 < 4`가 True라 `not 3 < 4`는 False → True and False = **False**.',
    }
    for i, c in enumerate(cmps):
        M.out(S, 'p1cmp%d' % i, 'print(%s)' % c, cmp_ex[c])
    # if / elif / else
    for i, sc in enumerate([95, 85, 75, 60, 90, 80]):
        code = lines('score = %d' % sc, 'if score >= 90:', '    print("A")', 'elif score >= 80:', '    print("B")', 'elif score >= 70:', '    print("C")', 'else:', '    print("F")')
        steps = []
        for th, g in ((90, 'A'), (80, 'B'), (70, 'C')):
            if sc >= th:
                steps.append('`score >= %d` 참 → **%s** 출력, 아래 조건은 보지 않아요' % (th, g))
                break
            steps.append('`score >= %d` 거짓' % th)
        else:
            steps.append('모두 거짓이라 `else` → **F**')
        M.out(S, 'p1if%d' % i, code, '위에서부터 조건을 검사해 **처음으로 참인 블록 하나만** 실행해요.\n\nscore = %d: %s.' % (sc, ' → '.join(steps)))
    for i, sc in enumerate([95, 85]):
        code = lines('score = %d' % sc, 'if score >= 80:', '    print("B")', 'if score >= 90:', '    print("A")')
        M.out(S, 'p1if2_%d' % i, code, '`elif`가 아니라 `if`를 두 번 썼어요. 두 조건을 **각각** 검사하니 둘 다 참이면 둘 다 출력돼요.\n\nscore = %d: `score >= 80` %s, `score >= 90` %s.' %
              (sc, '참 → B 출력' if sc >= 80 else '거짓', '참 → A 출력' if sc >= 90 else '거짓 → 출력 없음'))
    for i, v in enumerate(['0', '""', '"0"', '[]', '-1', 'None']):
        code = lines('if %s:' % v, '    print("참")', 'else:', '    print("거짓")')
        tv = {'0': '숫자 0은 **거짓**이라 `else` 쪽이 실행돼요.', '""': '빈 문자열은 **거짓**이라 `else` 쪽이 실행돼요.',
              '"0"': '`"0"`은 글자 0이 하나 들어 있는 문자열이에요. 비어 있지 않으니 **참**이에요.',
              '[]': '빈 리스트는 **거짓**이라 `else` 쪽이 실행돼요.', '-1': '0이 아닌 숫자는 음수여도 **참**이에요.', 'None': '`None`은 **거짓**이라 `else` 쪽이 실행돼요.'}[v]
        M.out(S, 'p1truth%d' % i, code, '%s\n\n조건 자리에 값을 바로 쓰면 **0, 빈 문자열 "", 빈 리스트 [], None**은 거짓, 나머지는 모두 참이에요.' % tv)
    M.out(S, 'p1indent', lines('x = 5', 'if x > 3:', 'print("big")'), '`if` 다음 줄은 **들여쓰기**해야 해요. 들여쓰기가 없으면 실행 전에 오류가 나요.')
    for i, x in enumerate([7, 12, 15, 30]):
        code = lines('x = %d' % x, 'if x % 3 == 0 and x % 5 == 0:', '    print("FizzBuzz")', 'elif x % 3 == 0:', '    print("Fizz")', 'elif x % 5 == 0:', '    print("Buzz")', 'else:', '    print(x)')
        f3, f5 = x % 3 == 0, x % 5 == 0
        how = ('3으로도 5로도 나누어떨어져서 첫 조건이 참 → **FizzBuzz**' if f3 and f5 else '3으로 나누어떨어져서 두 번째 조건이 참 → **Fizz**' if f3 else
               '5로 나누어떨어져서 세 번째 조건이 참 → **Buzz**' if f5 else '3으로도 5로도 나누어떨어지지 않아 `else` → 숫자 **%d** 그대로' % x)
        M.out(S, 'p1fz%d' % i, code, '`%%` 나머지가 0이면 나누어떨어져요. x = %d: `x %% 3` = %d, `x %% 5` = %d → %s.' % (x, x % 3, x % 5, how))
    # input
    for i, (v, code, ex) in enumerate([
        ('7', lines('a = input()', 'print(a * 3)'), '`input()`은 입력을 항상 **문자열**로 돌려줘요. "7" * 3 = "777".'),
        ('7', lines('a = int(input())', 'print(a * 3)'), '사용자가 7을 입력하면 `input()`은 문자열 "7"을 주지만, `int()`로 감싸서 정수 7이 돼요. 그래서 7 * 3 = `21`이에요. `int()`가 없었다면 "7"을 세 번 이어 777이 나와요.'),
        ('3', lines('a = input()', 'print(a + 1)'), '`input()`은 문자열을 돌려주므로 정수 1을 더할 수 없어요.'),
        ('2.5', lines('a = float(input())', 'print(a * 2)'), '`float(input())`은 입력한 "2.5"를 실수 2.5로 바꿔요. 2.5 * 2 = `5.0`이고, 실수 계산이라 정수 5가 아니라 소수점이 붙은 `5.0`으로 나와요.'),
        ('10', lines('a = input()', 'b = input()', 'print(a + b)'), '`input()`은 입력을 항상 **문자열**로 돌려줘요. a = "10", b = "20"이라 `a + b`는 숫자 덧셈이 아니라 문자열 이어 붙이기가 되어 `1020`이에요. 30을 원하면 `int(input())`으로 바꿔야 해요.'),
    ]):
        q = '사용자가 %s 입력했을 때, 다음 코드의 실행 결과를 쓰시오. (오류가 발생하면 "오류발생"이라고 쓰시오.)' % ('`%s`%s' % (v, eul(v)) if i != 4 else '`10`과 `20`을 차례로')
        M.out(S, 'p1in%d' % i, code, ex, q=q, inp=[v] if i != 4 else ['10', '20'])

    # while
    used = set()
    for i in range(6):
        n, st = R.randint(4, 10), R.choice([1, 1, 2, 3])
        R2 = random.Random('p1wh-re%d' % i)
        while (n, st) in used:  # 같은 문제가 두 번 나오지 않게 (다시 뽑을 때는 따로 된 난수를 써서 뒤 문제는 그대로)
            n, st = R2.randint(4, 12), R2.choice([1, 2, 3])
        used.add((n, st))
        code = lines('i = 1', 's = 0', 'while i <= %d:' % n, '    s += i', '    i += %d' % st, 'print(s)')
        seq = list(range(1, n + 1, st))
        M.pick(S, 'p1wh%d' % i, code, '`while`은 조건이 참인 동안 반복해요. i가 %s일 때 더해요 → 합 s = **%d**.' % (', '.join(map(str, seq)), sum(seq)),
               mutants=[(code.replace('<=', '<'), '`<=`를 `<`로 본 결과예요. i가 %d일 때도 조건이 참이라 더해야 해요.' % n if n in seq else '`<=`를 `<`로 본 결과예요.'),
                        (code.replace('i = 1', 'i = 0'), 'i가 0부터 시작한다고 본 결과예요.'),
                        (code.replace('    s += i\n    i += %d' % st, '    i += %d\n    s += i' % st), 'i를 먼저 늘린 뒤 더한 결과예요. 이 코드는 **더한 다음** 늘려요.'),
                        (code.replace('print(s)', 'print(i)'), '합 s가 아니라 반복이 끝난 뒤의 i를 출력한 결과예요.')])
    used = set()
    for i in range(3):
        n = R.randint(3, 6)
        R2 = random.Random('p1wh2-re%d' % i)
        while n in used:
            n = R2.randint(3, 9)
        used.add(n)
        code = lines('i = 0', 'while i < %d:' % n, '    i += 1', 'print(i)')
        M.out(S, 'p1wh2_%d' % i, code, 'i가 0, 1, …, %d일 때는 조건이 참이라 1씩 늘어나요. i가 %d일 때 `i < %d`의 결과가 처음으로 False가 되어 반복이 끝나고, 그 i를 출력해요.' % (n - 1, n, n))
    # for / range
    rngs = [(5,), (2, 7), (1, 10, 3), (10, 0, -2), (0, 10, 4), (3, 3), (5, 1, -1), (-2, 3)]
    for i, r in enumerate(rngs):
        args = ', '.join(map(str, r))
        code = 'print(list(range(%s)))' % args
        full = (0,) + r + (1,) if len(r) == 1 else r + (1,) if len(r) == 2 else r
        vals = list(range(*r))
        ex = '`range(시작, 끝, 증감)`은 시작부터 **끝 바로 앞**까지예요. 시작을 빼면 0부터, 증감을 빼면 1씩이에요.\n\n`range(%s)`: 시작 %d, 끝 %d(포함 안 됨), 증감 %d → %s' % (
            args, full[0], full[1], full[2], ('%s' % ', '.join(map(str, vals))) if vals else '한 번도 못 가서 **빈 리스트**')
        if full[2] < 0:
            ex += '\n증감이 음수면 큰 수에서 작은 수 쪽으로 가요.'
        mut = []
        if len(r) >= 2:
            mut.append(('print(list(range(%s)))' % ', '.join(map(str, (r[0], r[1] + (1 if (len(r) < 3 or r[2] > 0) else -1)) + r[2:])), '끝 값 %d까지 **포함**한 결과예요. 끝 값은 포함되지 않아요.' % r[1]))
            mut.append(('print(list(range(%s)))' % ', '.join(map(str, (r[0] + 1,) + r[1:])), '시작 값(%d)을 뺀 결과예요. 시작 값은 **포함**돼요.' % r[0] if full[2] > 0 else '시작 값을 잘못 잡은 결과예요(%d부터 시작).' % (r[0] + 1)))
        else:
            mut += [('print(list(range(1, %d)))' % (r[0] + 1), '1부터 %d까지라고 착각한 결과예요. `range(%d)`는 0부터 %d까지예요.' % (r[0], r[0], r[0] - 1)),
                    ('print(list(range(%d)))' % (r[0] + 1), '끝 값 %d까지 **포함**한 결과예요.' % r[0]), ('print(list(range(1, %d)))' % r[0], '1부터 시작한다고 착각한 결과예요. 시작을 빼면 0부터예요.')]
        mut.append(('print(list(range(%s))[::-1])' % args, '순서를 거꾸로 뒤집은 결과예요.'))
        M.pick(S, 'p1rg%d' % i, code, ex, mutants=mut, wrong=[('[]', '빈 리스트는 시작에서 끝 쪽으로 한 번도 갈 수 없을 때만 나와요.')])
    for i in range(6):
        a, b, c = R.randint(0, 3), R.randint(6, 12), R.choice([1, 2, 3])
        code = lines('s = 0', 'for i in range(%d, %d, %d):' % (a, b, c), '    s += i', 'print(s)')
        vals = list(range(a, b, c))
        M.pick(S, 'p1for%d' % i, code, 'i = %s → 합 **%d**. 끝 값(%d)은 **포함되지 않아요**.' % (', '.join(map(str, vals)), sum(vals), b),
               mutants=[(code.replace('range(%d, %d' % (a, b), 'range(%d, %d' % (a, b + 1)), '끝 값 %d까지 포함한 결과예요.' % b), (code.replace('range(%d,' % a, 'range(%d,' % (a + 1)), '시작 값(%d)을 빼고 더한 결과예요. 시작 값은 포함돼요.' % a),
                        (code.replace('    s += i', '    s = i'), '`s += i`가 아니라 `s = i`였을 때(마지막 값만 남음)의 결과예요.'), (code.replace('s += i', 's += 1'), '값을 더하지 않고 반복 횟수만 센 결과예요.')])
    for i, (r, cond) in enumerate([((1, 11), 'i % 2 == 0'), ((1, 16), 'i % 3 == 0'), ((1, 21), 'i % 5 == 0'), ((10, 31), 'i % 7 == 0')]):
        code = lines('for i in range(%d, %d):' % r, '    if %s:' % cond, '        print(i, end=" ")')
        k = int(cond.split('%')[1].split('==')[0])
        hits = [x for x in range(*r) if x % k == 0]
        M.out(S, 'p1mod%d' % i, code, '`range(%d, %d)`는 %d부터 %d까지예요. 그중 `%s`(%d의 배수)인 수만 → %s.\n\n`end=" "`라 줄을 바꾸지 않고 공백으로 이어서 출력해요.' %
              (r[0], r[1], r[0], r[1] - 1, cond, k, ', '.join(map(str, hits))))
    for i, w in enumerate(['abc', 'SKKU', 'ok!']):
        code = lines('for ch in "%s":' % w, '    print(ch)')
        M.out(S, 'p1forch%d' % i, code, '`for`는 문자열의 글자를 하나씩 꺼내요(%s). `print`가 매번 줄을 바꾸니 한 줄에 한 글자씩 %d줄이에요.' % (', '.join(w), len(w)))
    # break / continue
    for i in range(8):
        n, k, m = R.randint(8, 12), R.choice([2, 3, 4]), R.randint(4, 7)
        if i % 2 == 0:
            code = lines('for i in range(1, %d):' % n, '    if i %% %d == 0:' % k, '        continue', '    print(i, end=" ")')
            ex = '`continue`는 **이번 반복만** 건너뛰고 다음 반복으로 가요. %d의 배수만 빠져요.' % k
        else:
            code = lines('for i in range(1, %d):' % n, '    if i > %d:' % m, '        break', '    print(i, end=" ")')
            ex = '`break`는 반복을 **완전히 끝내요**. i가 %d일 때 멈춰요.' % (m + 1)
        ex += ' 출력: `%s`' % result(code)[0]
        M.pick(S, 'p1brk%d' % i, code, ex,
               mutants=[(code.replace('continue', 'break'), '`continue`를 `break`처럼 반복을 끝낸다고 착각한 결과예요.'), (code.replace('break', 'continue'), '`break`를 `continue`처럼 그 차례만 건너뛴다고 착각한 결과예요.'),
                        (code.replace('> %d' % m, '>= %d' % m), '조건 `>`를 `>=`로 본 결과예요.'), (code.replace('range(1,', 'range(0,'), 'range가 0부터 시작한다고 본 결과예요.')])
    # 이중 루프
    for i, (a, b) in enumerate([(2, 4), (1, 4), (3, 5), (2, 3)]):
        code = lines('for i in range(1, %d):' % a, '    for j in range(1, %d):' % b, '        print(i * j, end=" ")', '    print()') if i % 2 == 0 else \
            lines('for i in range(1, %d):' % (a + 1), '    print("*" * i)')
        M.out(S, 'p1nest%d' % i, code, '바깥 반복이 한 번 돌 때마다 안쪽 반복이 처음부터 끝까지 돌아요. `print()`는 줄만 바꿔요.' if i % 2 == 0 else
              '`"*" * i`는 별을 i개 반복해요. i가 1부터 %d까지 커져요.' % a)
    M.out(S, 'p1cnt', lines('count = 0', 'for i in range(3):', '    for j in range(4):', '        count += 1', 'print(count)'), '안쪽이 4번씩, 바깥이 3번 → 3 × 4 = 12번 실행돼요.')

    # 결과가 다른 하나 / 오류 나는 하나
    M.odd(S, 'p1odd0', ['print("Python"[1:4])', 'print("Python"[-5:-2])', 'print("Python"[1:-2])', 'print("Python"[0:3])', 'print("Python"[1:4:1])'],
          '"Python"의 1~3번 글자는 "yth"예요. [0:3]은 0~2번이라 "Pyt"예요.')
    M.odd(S, 'p1odd1', ['print(7 // 2)', 'print(int(7 / 2))', 'print(7 % 4)', 'print(round(7 / 2))', 'print(10 // 3)'],
          '7 // 2 = 3, int(3.5) = 3, 7 % 4 = 3, 10 // 3 = 3. `round(3.5)`는 4(짝수 쪽 반올림)예요.')
    M.odd(S, 'p1odd2', ['print(2 ** 3)', 'print(2 * 2 * 2)', 'print(16 // 2)', 'print(int("8"))', 'print(2 * 3)'], '8이 아닌 것은 2 * 3 = 6이에요.')
    M.odd(S, 'p1odd3', ['print("a" * 3)', 'print("aa" + "a")', 'print("a" + "a" + "a")', 'print("aaa"[0:3])', 'print("a", "a", "a")'],
          '`print("a", "a", "a")`는 쉼표 사이에 공백이 들어가 `a a a`예요.')
    M.err1(S, 'p1err0', ['print("3" + "4")', 'print("3" * 4)', 'print("3" + 4)', 'print(3 + 4)', 'print(str(3) + "4")'], '문자열과 정수는 `+`로 더할 수 없어요.')
    M.err1(S, 'p1err1', ['s = "hello"; print(s[4])', 's = "hello"; print(s[-5])', 's = "hello"; print(s[1:9])', 's = "hello"; print(s[5])', 's = "hello"; print(s[:])'],
           '"hello"의 인덱스는 0~4(-5~-1)예요. 슬라이스는 범위를 넘어도 괜찮지만 인덱싱은 오류예요.')
    M.err1(S, 'p1err2', ['my_var = 1; print(my_var)', '_count = 2; print(_count)', 'var2 = 3; print(var2)', 'my-var = 4; print(4)', '변수 = 5; print(변수)'],
           '변수 이름에는 영문자, 숫자, 밑줄(_)을 쓸 수 있고(한글도 가능), **하이픈(-)은 쓸 수 없어요**. 숫자로 시작할 수도 없어요.')
    M.err1(S, 'p1err3', ['print(int("12"))', 'print(float("1.5"))', 'print(int(2.9))', 'print(int("2.9"))', 'print(str(2.9))'],
           '`int("2.9")`처럼 실수 모양 문자열은 바로 정수로 바꿀 수 없어요.')

    # 빈칸
    M.blank(S, 'p1bl0', 'print("A", "B", "C", ____="-")', 'sep', [], '`sep`은 print가 여러 값 **사이**에 넣을 글자예요. 기본값은 공백 한 칸이라 원래는 `A B C`지만, `sep="-"`로 바꾸면 `A-B-C`가 돼요. 끝에 붙일 글자는 `end`예요.', '출력 결과가 `A-B-C`가 되도록 빈칸에 들어갈 매개변수 이름을 쓰시오.', expect='A-B-C')
    M.blank(S, 'p1bl1', lines('print("Hello", ____="")', 'print("World")'), 'end', [], '`end`는 출력 끝에 붙일 글자예요. 빈 문자열이면 줄이 바뀌지 않아요.', '출력 결과가 `HelloWorld` 한 줄이 되도록 빈칸에 들어갈 매개변수 이름을 쓰시오.', expect='HelloWorld')
    M.blank(S, 'p1bl2', lines('s = "banana"', 'print(s.____("a"))'), 'count', [], '`count("a")`는 문자열에서 "a"가 나온 **횟수**를 세요. banana에는 a가 3번 있어서 `3`이 나와요.', '출력 결과가 `3`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='3')
    M.blank(S, 'p1bl3', lines('for i in range(1, 10):', '    if i == 4:', '        ____', '    print(i, end=" ")'), 'break', [], '`break`는 반복을 **완전히** 끝내요. i가 4가 되는 순간 빠져나가서 그 전의 `1 2 3`만 출력돼요. `continue`였다면 4만 건너뛰고 9까지 계속 출력돼요.',
            '출력 결과가 `1 2 3`이 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='1 2 3')
    M.blank(S, 'p1bl4', lines('for i in range(1, 6):', '    if i == 3:', '        ____', '    print(i, end=" ")'), 'continue', [], '`continue`는 이번 반복의 나머지(print)를 건너뛰고 다음 반복으로 가요. i가 3일 때만 출력을 건너뛰어 `1 2 4 5`가 나와요. `break`였다면 3에서 반복이 끝나 `1 2`만 나와요.',
            '출력 결과가 `1 2 4 5`가 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='1 2 4 5')
    M.blank(S, 'p1bl5', lines('n = ____(input())', 'print(n + 1)'), 'int', [], '`input()`은 입력한 9를 문자열 "9"로 줘요. `int()`로 감싸 정수 9로 바꿔야 9 + 1 = `10`이 돼요. 그대로 `"9" + 1`을 하면 문자열과 정수를 더할 수 없어 TypeError가 나요.',
            '사용자가 `9`를 입력했을 때, 출력 결과가 `10`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='10', inp=['9'])
    M.blank(S, 'p1bl6', 'print(list(range(____)))', '1, 10, 3', [], 'range(1, 10, 3) → 1, 4, 7 (10은 포함 안 됨). 끝 값은 7보다 크고 10 이하면 같은 결과라 `1, 8, 3`, `1, 9, 3`도 정답이에요.', '출력 결과가 `[1, 4, 7]`이 되도록 빈칸에 들어갈 range의 인수 3개를 쉼표로 구분해 쓰시오.', expect='[1, 4, 7]', alt=['1, 8, 3', '1, 9, 3'])
    M.blank(S, 'p1bl7', lines('s = "Python"', 'print(s[____])'), '::-1', [], '`[::-1]`처럼 시작과 끝을 비우고 step을 -1로 두면 맨 뒤 글자부터 거꾸로 꺼내요. 시작을 마지막 위치로 적은 `5::-1`, `-1::-1`도 같은 결과예요.', '출력 결과가 `nohtyP`가 되도록 빈칸에 들어갈 슬라이스를 쓰시오.', expect='nohtyP', alt=['-1::-1', '5::-1', 'len(s)::-1', '-1:-7:-1', '5:-7:-1'])


# ═════════════════════════ 2강 · 함수와 자료구조 ═════════════════════════
def lec2(M):
    S = 'py2'
    R = random.Random('py2')
    # 함수 기본
    for i in range(6):
        a, b, x = R.randint(2, 5), R.randint(1, 9), R.randint(1, 6)
        code = lines('def f(x):', '    return x * %d + %d' % (a, b), '', 'print(f(%d) + f(%d))' % (x, x + 1))
        M.pick(S, 'p2fn%d' % i, code, 'f(%d) = %d, f(%d) = %d → 합 %d.' % (x, x * a + b, x + 1, (x + 1) * a + b, x * a + b + (x + 1) * a + b),
               mutants=[(code.replace('f(%d) + f(%d)' % (x, x + 1), 'f(%d)' % x), 'f(%d)만 계산한 결과예요. f(%d)도 더해야 해요.' % (x, x + 1)),
                        (code.replace('x * %d + %d' % (a, b), '(x + %d) * %d' % (b, a)), '`x * %d + %d`에서 덧셈을 먼저 한 결과예요. 곱셈이 먼저예요.' % (a, b)),
                        (code.replace('f(%d) + f(%d)' % (x, x + 1), 'f(%d + %d)' % (x, x + 1)), '두 수를 먼저 더해 f(%d)로 한 번만 계산한 결과예요.' % (2 * x + 1)),
                        (code.replace('+ %d\n' % b, '\n'), '`+ %d`%s 빼먹은 결과예요.' % (b, eul(str(b))))])
    # 기본값 · 키워드 인수 (시험 유형)
    defs = [((4,), (5, 1), 'a, b=2', 'a * b'), ((3,), (2, 6), 'a, b=3', 'a + b * 2'), ((7,), (1, 4), 'a, b=1', 'a - b'), ((2,), (3, 2), 'a, b=5', 'a ** 2 + b'),
            ((6,), (4, 3), 'a, b=2', 'a // b'), ((5,), (2, 10), 'a, b=4', 'a * 10 + b')]
    for i, (one, two, sig, body) in enumerate(defs):
        code = lines('def result(%s):' % sig, '    return %s' % body, '', 'print(result(%d) + result(b=%d, a=%d))' % (one[0], two[0], two[1]))
        dflt = int(sig.split('=')[1])
        put = lambda av, bv: _re.sub(r'\bb\b', str(bv), _re.sub(r'\ba\b', str(av), body))
        v1, v2 = eval(put(one[0], dflt)), eval(put(two[1], two[0]))
        M.pick(S, 'p2kw%d' % i, code,
               '`result(%d)`은 b를 주지 않았으니 b에 **기본값**(%d)을 써요: `%s` = %d.\n`result(b=%d, a=%d)`은 **키워드 인수**라 순서와 상관없이 이름대로 들어가요(a = %d, b = %d): `%s` = %d.\n\n합: %d + %d = **%d**' % (
                   one[0], dflt, put(one[0], dflt), v1, two[0], two[1], two[1], two[0], put(two[1], two[0]), v2, v1, v2, v1 + v2),
               mutants=[(code.replace('result(b=%d, a=%d)' % two, 'result(%d, %d)' % two), '키워드 이름을 무시하고 적힌 순서대로 a = %d, b = %d로 넣은 결과예요.' % two),
                        (code.replace('result(%d) +' % one[0], 'result(%d, 0) +' % one[0]), 'b를 0으로 본 결과예요. 값을 주지 않으면 기본값(%d)을 써요.' % dflt),
                        (code.replace(sig, sig.split('=')[0] + '=1'), '기본값을 1로 본 결과예요. 정의에 적힌 기본값은 b=%d예요.' % dflt),
                        (code.replace('result(b=%d, a=%d)' % two, 'result(b=%d, a=%d)' % (two[1], two[0])), 'a와 b에 들어갈 값을 반대로 넣은 결과예요.')])
    M.out(S, 'p2kwerr', lines('def f(a, b=2):', '    return a + b', '', 'print(f(b=3))'), 'a에는 기본값이 없어서 반드시 값을 줘야 해요.')
    M.out(S, 'p2defok', lines('def f(a=1, b=2):', '    return a * b', '', 'print(f(), f(5), f(b=5))'), '인수를 안 주면 기본값을 써요: f() = 1*2, f(5) = 5*2, f(b=5) = 1*5.')
    M.out(S, 'p2deferr', lines('def f(a=1, b):', '    return a + b', '', 'print(f(2, 3))'), '기본값이 있는 매개변수 **뒤에** 기본값이 없는 매개변수를 둘 수 없어요(정의할 때 문법 오류).')
    M.pick(S, 'p2none', lines('def double(x):', '    x * 2', '', 'print(double(5))'), '`return`이 없으면 함수는 **None**을 돌려줘요. 계산만 하고 돌려주지 않았어요.',
           mutants=[('print(5 * 2)', '`return x * 2`라고 썼다면 나올 값이에요. 이 함수에는 return이 없어요.'), ('print(5)', 'x를 그대로 돌려준다고 본 결과예요.'), ('print("x * 2")', '식이 글자로 출력된다고 본 결과예요.')],
           wrong=[('0', 'return이 없으면 0이 아니라 **None**을 돌려줘요.')])
    M.out(S, 'p2pr', lines('def hello(name):', '    print("Hi", name)', '', 'r = hello("Kim")', 'print(r)'), '함수 안의 `print`가 먼저 실행되고, return이 없으니 r은 None이에요.')
    for i, args in enumerate(['1, 2, 3', '5', '2, 4, 6, 8', '']):
        code = lines('def total(*nums):', '    s = 0', '    for n in nums:', '        s += n', '    return s, len(nums)', '', 'print(total(%s))' % args)
        nums = eval('(%s,)' % args) if args else ()
        M.out(S, 'p2var%d' % i, code, '`*nums`는 **가변 인수**예요. 넘긴 값들이 튜플로 묶여 들어와요: nums = `%r`.\n합(%d)과 개수(%d)를 return하면 둘이 튜플로 묶여 출력돼요 → `%r`' % (nums, sum(nums), len(nums), (sum(nums), len(nums))) +
              ('\n아무것도 넘기지 않으면 nums는 빈 튜플이라 for가 한 번도 돌지 않아요.' if not nums else ''))
    # 지역/전역
    scopes = [
        (lines('x = 10', 'def f():', '    x = 5', 'f()', 'print(x)'), '함수 안의 `x = 5`는 **지역 변수**예요. 바깥(전역) x는 그대로 10이에요.'),
        (lines('x = 10', 'def f():', '    global x', '    x = 5', 'f()', 'print(x)'), '`global x`라고 하면 함수 안에서 **전역 변수**를 바꿔요.'),
        (lines('x = 10', 'def f():', '    print(x)', 'f()'), '함수 안에서 x에 대입하지 않고 읽기만 하면, 파이썬은 함수 밖의 **전역 변수** x를 찾아 써요. 그래서 `10`이 출력돼요.'),
        (lines('x = 10', 'def f():', '    x += 1', 'f()', 'print(x)'), '함수 안에서 x에 값을 넣으면(x += 1) x는 지역 변수가 되는데, 값을 넣기 전에 읽으려 해서 오류가 나요.'),
        (lines('def f():', '    y = 3', 'f()', 'print(y)'), 'y는 함수 안에서만 쓰는 **지역 변수**라 함수 밖에서는 없어요.'),
        (lines('n = 1', 'def add(n):', '    n = n + 10', '    return n', 'print(add(n), n)'), '매개변수 n은 지역 변수예요. 함수 안에서 바꿔도 바깥 n은 그대로예요.'),
    ]
    for i, (code, ex) in enumerate(scopes):
        M.out(S, 'p2scope%d' % i, code, ex)
    M.pick(S, 'p2two', lines('def calc(a, b):', '    return a + b, a - b', '', 'x, y = calc(7, 3)', 'print(x, y)'), '값을 두 개 return하면 튜플 `(10, 4)`로 돌려주고, 언패킹으로 x = 10, y = 4에 나눠 담아요.',
           mutants=[('print((10, 4))', '튜플을 통째로 출력한 결과예요. x, y로 나눠 담았으니 `print(x, y)`는 값 두 개를 공백으로 띄워 출력해요.'), ('print(10)', '첫 번째 값만 출력한 결과예요.'),
                    ('print(4, 10)', '순서를 바꾼 결과예요. x에 합(10), y에 차(4)가 들어가요.')],
           wrong=[('10\n4', '`print(x, y)`는 두 값을 **한 줄**에 공백으로 띄워 출력해요.')])
    M.out(S, 'p2two2', lines('def calc(a, b):', '    return a + b, a - b', '', 'print(calc(7, 3))'), '`return a + b, a - b`처럼 값을 쉼표로 여러 개 돌려주면 **튜플**로 묶여요. 7 + 3 = 10, 7 − 3 = 4라 `(10, 4)`가 출력돼요.')
    # 람다 · map · filter · zip
    lam = [('lambda x: x * x', '[1, 2, 3, 4]', 'map'), ('lambda x: x % 2 == 0', '[1, 2, 3, 4, 5, 6]', 'filter'), ('lambda x: x + 10', '[5, 6, 7]', 'map'),
           ('lambda x: x > 3', '[5, 1, 4, 2, 3]', 'filter'), ('lambda s: s.upper()', '["a", "b"]', 'map'), ('lambda x: x % 3 == 0', 'range(1, 13)', 'filter')]
    for i, (fn, data, kind) in enumerate(lam):
        code = 'print(list(%s(%s, %s)))' % (kind, fn, data)
        other = 'filter' if kind == 'map' else 'map'
        f, xs = eval(fn), list(eval(data))
        if kind == 'map':
            how = '`map`은 모든 요소를 함수로 **변환**해요: ' + ', '.join('%r→%r' % (x, f(x)) for x in xs)
            olab = '`filter`는 함수 결과가 참인 요소를 **골라내기만** 하고 값을 바꾸지 않아요. 이 결과는 filter를 썼을 때예요.'
        else:
            how = '`filter`는 함수가 True인 요소만 **골라내요**: ' + ', '.join('%r(%s)' % (x, 'O' if f(x) else 'X') for x in xs) + ' → ' + ', '.join(repr(x) for x in xs if f(x))
            olab = '`map`을 쓰면 요소를 고르지 않고 조건의 결과(True/False)로 **바꾼** 리스트가 나와요.'
        M.pick(S, 'p2lam%d' % i, code, how + '\n\n결과를 리스트로 보려면 `list()`로 감싸요.',
               mutants=[('print(list(%s(%s, %s)))' % (other, fn, data), olab), ('print(list(%s))' % data, '원래 데이터 그대로예요.'),
                        ('print(%s(%s, %s))' % (kind, fn, data), '`list()`로 감싸지 않으면 결과 값이 아니라 `%s` 객체 자체가 출력돼요.' % kind)])
    M.out(S, 'p2lam6', lines('add = lambda a, b: a + b', 'print(add(3, 4) * 2)'), '람다는 이름 없는 한 줄 함수예요. add(3, 4) = 7, × 2 = 14.')
    M.out(S, 'p2zip0', lines('names = ["kim", "lee", "park"]', 'scores = [90, 80, 70]', 'for n, s in zip(names, scores):', '    print(n, s)'), '`zip(names, scores)`는 같은 위치의 요소끼리 ("kim", 90), ("lee", 80), ("park", 70)처럼 짝지어요. 반복마다 n과 s에 한 쌍씩 들어가 세 줄이 출력돼요.')
    M.out(S, 'p2zip1', 'print(list(zip([1, 2, 3], "ab")))', '`zip`은 **짧은 쪽 길이**에 맞춰 짝지어요. 3은 짝이 없어서 빠져요.')
    M.out(S, 'p2zip2', 'print(dict(zip(["a", "b"], [1, 2])))', 'zip으로 짝지은 것을 `dict()`로 바꾸면 사전이 돼요.')

    # 리스트
    L0 = [3, 1, 4, 1, 5, 9, 2]
    ops = ['L[2]', 'L[-1]', 'L[1:4]', 'L[::2]', 'len(L)', 'L.index(1)', 'L.count(1)', 'max(L) - min(L)', '5 in L', 'L[-3:]', 'sum(L)', 'sorted(L)']
    li_ex = {
        'L[2]': '인덱스는 0부터 세요. 2번 요소 → **4**.', 'L[-1]': '-1은 마지막 요소 → **2**.',
        'L[1:4]': '1번부터 4 **바로 앞**(3번)까지 → 1, 4, 1.', 'L[::2]': '처음부터 2칸씩 → 0, 2, 4, 6번 → 3, 4, 5, 2.',
        'len(L)': '요소가 7개예요. 같은 값(1)이 두 번 있어도 각각 세요.', 'L.index(1)': '1은 1번과 3번에 있지만, `index`는 **처음** 나오는 위치 → **1**.',
        'L.count(1)': '1은 두 번 나와요 → **2**.', 'max(L) - min(L)': '가장 큰 값 9 − 가장 작은 값 1 = **8**.',
        '5 in L': '5가 리스트에 있으니 **True**.', 'L[-3:]': '뒤에서 3번째(-3)부터 끝까지 → 5, 9, 2.',
        'sum(L)': '3 + 1 + 4 + 1 + 5 + 9 + 2 = **25**.', 'sorted(L)': '`sorted()`는 오름차순으로 정렬한 **새 리스트**를 돌려줘요(L은 그대로).',
    }
    for i, o in enumerate(ops):
        code = lines('L = %r' % L0, 'print(%s)' % o)
        ex = '`L`의 위치: `' + ' '.join('%d(%d)' % (x, j) for j, x in enumerate(L0)) + '`\n\n' + li_ex[o]
        if i % 2:
            M.out(S, 'p2li%d' % i, code, ex)
        else:
            M.pick(S, 'p2li%d' % i, code, ex, mutants=[(lines('L = %r' % L0, 'print(%s)' % g), sub_lab(g)) for g in ops if g != o][i % 3::3][:5])
    mods = [
        ('L.append(4)', '`append`는 맨 **뒤**에 하나 추가해요.'), ('L.insert(1, 9)', '`insert(위치, 값)`은 그 위치에 끼워 넣고 뒤는 밀려요.'),
        ('L.remove(2)', '`remove(값)`은 그 값을 **처음 하나만** 지워요.'), ('del L[0]', '`del L[위치]`는 그 위치를 지워요.'),
        ('L.append([5, 6])', '`append`에 리스트를 주면 리스트 **통째로** 요소 하나가 돼요.'), ('L.extend([5, 6])', '`extend`는 요소를 하나씩 이어 붙여요.'),
        ('L[1:3] = [7]', '범위에 대입하면 그 범위가 통째로 바뀌어요(개수가 달라도 돼요).'), ('L[1] = [7, 8]', '인덱스 하나에 리스트를 넣으면 그 자리가 리스트가 돼요.'),
        ('L.remove(10)', '없는 값을 `remove`하면 오류가 나요.'), ('L.clear()', '`clear()`는 모든 요소를 지워 빈 리스트로 만들어요.'),
        ('L.sort(reverse=True)', '`sort(reverse=True)`는 내림차순 정렬이에요.'), ('L.reverse()', '`reverse()`는 순서를 거꾸로 뒤집어요(정렬이 아니에요).'),
        ('L = L + [0]', '`+`는 두 리스트를 이어 붙인 새 리스트를 만들어요.'), ('L = L * 2', '리스트 `* 2`는 요소를 두 번 반복해요.'),
        ('L.pop()', '`pop()`은 맨 뒤 요소를 꺼내 지워요.'), ('del L[1:3]', '`del`로 범위를 지울 수도 있어요.'),
    ]
    for i, (op, ex) in enumerate(mods):
        code = lines('L = [1, 2, 3, 2]', op, 'print(L)')
        r0, e0 = result(code)
        if not e0:
            ex += ' `[1, 2, 3, 2]` → `%s`' % r0
        if i % 2 == 0:
            mm = [(lines('L = [1, 2, 3, 2]', m, 'print(L)'), '이 결과는 `%s`를 했을 때예요.' % m) for m, _ in mods if m != op and not m.startswith('L.remove(10')][i % 4::4][:6]
            M.pick(S, 'p2lm%d' % i, code, ex, mutants=mm)
        else:
            M.out(S, 'p2lm%d' % i, code, ex)
    M.pick(S, 'p2sortnone', lines('L = [3, 1, 2]', 'print(L.sort())'), '`sort()`는 리스트를 **그 자리에서** 정렬하고 None을 돌려줘요. 정렬된 리스트를 받으려면 `sorted(L)`을 써요.',
           mutants=[('print(sorted([3, 1, 2]))', '`sorted(L)`의 결과예요. `L.sort()`는 L을 정렬만 하고 **None**을 돌려줘요.'), ('print([3, 1, 2])', '정렬하기 전 원래 리스트예요.'),
                    ('print(sorted([3, 1, 2], reverse=True))', '내림차순으로 정렬한 결과예요.')])
    M.out(S, 'p2sorted', lines('L = [3, 1, 2]', 'M = sorted(L)', 'print(L, M)'), '`sorted()`는 정렬된 **새 리스트**를 만들고 원래 L은 그대로 둬요.')
    for i, (o, ex) in enumerate([('M[1][2]', '[행][열] — 1번 행 [4, 5, 6]의 2번 요소예요.'), ('len(M)', '바깥 리스트의 요소(행)는 2개예요.'), ('len(M[0])', '0번 행의 요소는 3개예요.'),
                                 ('M[0] + M[1]', '두 행을 이어 붙여요.'), ('M[-1][-1]', '마지막 행의 마지막 요소예요.'), ('M[2][0]', '행은 0, 1번만 있어요.')]):
        M.out(S, 'p2nest%d' % i, lines('M = [[1, 2, 3], [4, 5, 6]]', 'print(%s)' % o), '이중 리스트는 리스트 안에 리스트가 있어요. ' + ex)
    M.out(S, 'p2nest6', lines('M = [[1, 2], [3, 4], [5, 6]]', 's = 0', 'for row in M:', '    s += row[1]', 'print(s)'), '`for row in M`은 행을 하나씩 꺼내요: [1, 2] → [3, 4] → [5, 6]. 각 행의 `row[1]`(두 번째 요소) 2, 4, 6을 더해 s = 2 + 4 + 6 = `12`예요.')
    # 대입은 복사가 아니다
    alias = [
        (lines('a = [1, 2, 3]', 'b = a', 'b.append(4)', 'print(a)'), '`b = a`는 복사가 아니라 **같은 리스트에 이름을 하나 더** 붙인 거예요. b를 바꾸면 a도 바뀌어요.'),
        (lines('a = [1, 2, 3]', 'b = a.copy()', 'b.append(4)', 'print(a)'), '`a.copy()`는 내용이 같은 **새 리스트**를 만들어요. b는 a와 다른 리스트라 b에 4를 추가해도 a는 그대로 `[1, 2, 3]`이에요. `b = a`였다면 a도 함께 바뀌어요.'),
        (lines('a = [1, 2, 3]', 'b = a[:]', 'b[0] = 9', 'print(a, b)'), '`a[:]`는 처음부터 끝까지 잘라 **새 리스트**를 만들어요(복사). b는 a와 다른 리스트라 b[0]만 9가 되고 a는 그대로예요 → `[1, 2, 3] [9, 2, 3]`.'),
        (lines('a = [1, 2, 3]', 'b = a', 'b[0] = 9', 'print(a, b)'), '`b = a`는 리스트를 복사하는 게 아니라 **같은 리스트에 이름을 하나 더** 붙여요. 그래서 b[0]을 9로 바꾸면 a에서도 보이고 둘 다 `[9, 2, 3]`이에요.'),
        (lines('a = 5', 'b = a', 'b = b + 1', 'print(a, b)'), '정수는 바꿀 수 없는 값이라 `b = b + 1`은 b에 새 값을 붙여요. a는 그대로예요.'),
    ]
    for i, (code, ex) in enumerate(alias):
        M.out(S, 'p2alias%d' % i, code, ex)
    # 튜플
    tup = [
        (lines('t = (1, 2, 3)', 't[0] = 5', 'print(t)'), '튜플은 **바꿀 수 없어요(immutable)**.'),
        (lines('t = (5)', 'print(type(t))'), '괄호 안에 값 하나만 쓰면 그냥 정수예요. 요소 하나짜리 튜플은 `(5,)`처럼 쉼표를 붙여요.'),
        (lines('t = (5,)', 'print(type(t))'), '`(5,)`처럼 값이 하나여도 **쉼표**가 있으면 튜플이라 `type()`이 `<class \'tuple\'>`을 보여 줘요. 쉼표 없이 `(5)`라고 쓰면 괄호는 계산 괄호일 뿐이라 정수 5(`<class \'int\'>`)가 돼요.'),
        (lines('t = 1, 2, 3', 'print(t)'), '값을 괄호 없이 쉼표로 나열해도 **튜플**이 만들어져요(튜플 패킹). 그래서 t는 `(1, 2, 3)`이고 print는 소괄호를 붙여 보여 줘요.'),
        (lines('t = (1, 2) + (3,)', 'print(t)'), '튜플은 `+`로 이어 붙여 **새 튜플**을 만들 수 있어요. `(3,)`은 원소 하나짜리 튜플이라 (1, 2)와 합쳐 `(1, 2, 3)`이에요. 원래 튜플이 바뀌는 게 아니에요.'),
        (lines('t = (1, 2, 3)', 'print(t[1:], len(t))'), '튜플도 읽기는 리스트처럼 돼요. `t[1:]`은 1번부터 끝까지 잘라 `(2, 3)`, `len(t)`는 원소 수 3이에요. 다만 `t[0] = 5`처럼 바꾸는 것은 안 돼요.'),
        (lines('t = (1, 2, 3)', 't.append(4)', 'print(t)'), '튜플에는 append가 없어요(바꾸는 기능이 없어요).'),
        (lines('a, b = 1, 2', 'a, b = b, a', 'print(a, b)'), '오른쪽 `b, a`가 먼저 튜플 (2, 1)로 만들어진 뒤 왼쪽 a, b에 차례로 들어가요(언패킹). 그래서 임시 변수 없이 두 값이 맞바뀌어 `2 1`이 출력돼요.'),
        (lines('a, b, c = [1, 2]', 'print(a)'), '언패킹할 때는 변수 개수와 값 개수가 같아야 해요.'),
        (lines('t = (3, 1, 2)', 'print(sorted(t))'), '`sorted()`는 원본을 바꾸지 않고 정렬한 **새 리스트**를 돌려줘요. 튜플 (3, 1, 2)를 넣어도 결과는 리스트라 대괄호로 `[1, 2, 3]`이 출력돼요.'),
    ]
    for i, (code, ex) in enumerate(tup):
        M.out(S, 'p2tup%d' % i, code, ex)
    # 사전
    D = '{"apple": 3, "banana": 5}'
    dops = [('d["cherry"] = 7', 'print(d)', '사전에 없는 키 "cherry"에 값을 대입하면 그 키-값 쌍이 **새로 추가**돼요. 기존 쌍은 그대로라 `{\'apple\': 3, \'banana\': 5, \'cherry\': 7}`이에요.'), ('d["apple"] = 10', 'print(d)', '이미 있는 키 "apple"에 대입하면 새로 추가되지 않고 값이 3에서 10으로 **수정**돼요. 그래서 `{\'apple\': 10, \'banana\': 5}`예요.'),
            ('del d["apple"]', 'print(d)', '`del d[키]`는 사전에서 그 키와 값을 함께 지워요. `"apple": 3`이 사라지고 `{\'banana\': 5}`만 남아요.'), ('pass', 'print(d["grape"])', '없는 키를 읽으면 오류(KeyError)예요.'),
            ('pass', 'print(d.get("grape"))', '`get(키)`는 키가 없으면 오류 대신 `None`을 돌려줘요. "grape"는 사전에 없으니 `None`이 출력돼요. `d["grape"]`처럼 대괄호로 읽으면 KeyError가 나요.'), ('pass', 'print(list(d.keys()))', '`keys()`는 사전의 **키**들만 돌려줘요. `list()`로 감싸면 `[\'apple\', \'banana\']`처럼 리스트로 보여요. 값은 `values()`, 둘 다는 `items()`예요.'),
            ('pass', 'print(list(d.values()))', '`values()`는 사전의 **값**들만 돌려줘요. `list()`로 감싸면 `[3, 5]`예요. 키는 `keys()`로 구해요.'), ('pass', 'print("apple" in d, 3 in d)', '사전에 쓰는 `in`은 **키**에 있는지만 검사해요. "apple"은 키라서 `True`, 3은 값일 뿐 키가 아니라서 `False`예요. 값을 검사하려면 `3 in d.values()`라고 써요.'),
            ('pass', 'print(len(d))', '`len(사전)`은 들어 있는 **키-값 쌍의 개수**예요. "apple"과 "banana" 두 쌍이라 `2`예요. 값 3과 5를 더한 수가 아니에요.'), ('pass', 'print(list(d.items()))', '`items()`는 (키, 값)을 **튜플**로 묶어 돌려줘요. `list()`로 감싸면 `[(\'apple\', 3), (\'banana\', 5)]`처럼 튜플의 리스트로 보여요.'),
            ('d.clear()', 'print(d)', '`clear()`는 사전의 키-값 쌍을 **모두** 지워요. 사전 자체는 남아 있어서 빈 사전 `{}`가 출력돼요. `del d`는 사전 자체를 없애요.'), ('pass', 'print(d[0])', '사전은 위치(인덱스)가 아니라 **키**로 읽어요. 0이라는 키가 없어요.')]
    for i, (a, b, ex) in enumerate(dops):
        code = lines('d = %s' % D, a, b) if a != 'pass' else lines('d = %s' % D, b)
        M.out(S, 'p2dict%d' % i, code, ex)
    M.out(S, 'p2dict12', lines('d = {"a": 1, "a": 2}', 'print(d)'), '키는 중복될 수 없어요. 같은 키가 또 나오면 **나중 값**으로 덮어써요.')
    M.out(S, 'p2dict13', lines('d = {"kim": 90, "lee": 80}', 'for k in d:', '    print(k, d[k])'), '사전을 `for`로 돌리면 **키**가 하나씩 k에 들어가요. `d[k]`로 그 키의 값을 꺼내니 `kim 90`, `lee 80` 두 줄이 출력돼요.')
    M.out(S, 'p2dict14', lines('d = {}', 'for ch in "banana":', '    if ch in d:', '        d[ch] += 1', '    else:', '        d[ch] = 1', 'print(d)'), '글자마다 개수를 세는 코드예요. 처음 나온 글자는 1, 다시 나오면 +1.')
    M.out(S, 'p2dict15', lines('d = {[1, 2]: "x"}', 'print(d)'), '사전의 키는 바꿀 수 없는 값(정수, 문자열, 튜플)만 돼요. 리스트는 키가 될 수 없어요.')
    # 집합
    sets = [('{1, 2, 2, 3, 3, 3}', 'len(s)', '집합은 **중복을 허용하지 않아요**. 중복을 빼면 {1, 2, 3}만 남아 3개예요.'), ('set("banana")', 'sorted(s)', '문자열을 `set()`으로 바꾸면 중복 글자가 사라져요. 순서가 없으니 sorted로 정렬해 봤어요.'),
            ('{1, 2, 3}', 's | {3, 4}', '`|`는 **합집합**이에요. 두 집합의 원소를 모두 모으되 겹치는 3은 한 번만 들어가서 `{1, 2, 3, 4}`예요.'), ('{1, 2, 3}', 's & {2, 3, 4}', '`&`는 **교집합**이에요. {1, 2, 3}과 {2, 3, 4}에 모두 들어 있는 2와 3만 남아 `{2, 3}`이에요.'), ('{1, 2, 3}', 's - {2, 5}', '`-`는 **차집합**이에요. s에서 오른쪽 집합에도 있는 2를 빼면 `{1, 3}`이 남아요. 5는 s에 원래 없으니 영향이 없어요.'),
            ('{1, 2, 3}', 's[0]', '집합은 순서가 없어서 인덱스로 읽을 수 없어요.'), ('set()', 'len(s)', '`set()`은 빈 집합이에요. `{}`는 빈 **사전**이에요.'), ('{}', 'type(s)', '중괄호만 쓴 `{}`는 빈 **사전(dict)**이에요. 그래서 `type(s)`는 `<class \'dict\'>`예요. 빈 집합을 만들려면 `set()`을 써야 해요.')]
    for i, (a, b, ex) in enumerate(sets):
        code = lines('s = %s' % a, 'print(%s)' % b)
        r0, e0 = result(code)
        if not e0 and b not in ('type(s)',) and '`%s`' % r0 not in ex:
            ex += ' → `%s`' % r0
        M.out(S, 'p2set%d' % i, code, ex)
    M.out(S, 'p2set8', lines('s = {1, 2}', 's.add(3)', 's.add(2)', 's.update([4, 5])', 'print(len(s))'), '`add`는 하나, `update`는 여러 개를 넣어요. 이미 있는 2는 다시 들어가지 않아요. {1, 2, 3, 4, 5} → 5개.')

    M.odd(S, 'p2odd0', ['print([1, 2] + [3])', 'L = [1, 2]; L.append(3); print(L)', 'L = [1, 2]; L.insert(2, 3); print(L)', 'L = [1, 2]; L.extend([3]); print(L)', 'L = [1, 2]; L.append([3]); print(L)'],
          '`append([3])`은 리스트 [3]을 통째로 넣어 `[1, 2, [3]]`이 돼요.')
    M.odd(S, 'p2odd1', ['print(len({1, 1, 2}))', 'print(len([1, 2]))', 'print(len((1, 2)))', 'print(len("ab"))', 'print(len([1, 1, 2]))'], '리스트 [1, 1, 2]는 중복을 지우지 않아 길이 3이에요.')
    M.err1(S, 'p2err0', ['t = (1, 2); print(t[0])', 't = (1, 2); print(t + (3,))', 't = (1, 2); t[0] = 3', 'L = [1, 2]; L[0] = 3', 't = (1, 2); print(len(t))'], '튜플은 요소를 바꿀 수 없어요.')
    M.err1(S, 'p2err1', ['d = {"a": 1}; print(d["a"])', 'd = {"a": 1}; print(d.get("b"))', 'd = {"a": 1}; d["b"] = 2', 'd = {"a": 1}; print(d["b"])', 'd = {"a": 1}; print("b" in d)'],
           '없는 키를 대괄호로 읽으면 KeyError예요. get()은 None을 돌려줘요.')
    M.err1(S, 'p2err2', ['L = [1, 2, 3]; L.remove(2)', 'L = [1, 2, 3]; del L[0]', 'L = [1, 2, 3]; L.remove(4)', 'L = [1, 2, 3]; L.insert(9, 4)', 'L = [1, 2, 3]; print(L[1:9])'],
           '없는 값을 remove하면 오류예요. insert는 위치가 길이를 넘으면 맨 뒤에 넣어요.')

    M.blank(S, 'p2bl0', lines('L = [1, 2, 3]', 'L.____(4)', 'print(L)'), 'append', [], '`append(값)`은 리스트 **맨 뒤**에 값을 하나 추가해요. [1, 2, 3] 뒤에 4가 붙어 `[1, 2, 3, 4]`예요. 원하는 위치에 넣으려면 `insert(위치, 값)`을 써요.', '출력 결과가 `[1, 2, 3, 4]`가 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[1, 2, 3, 4]')
    M.blank(S, 'p2bl1', lines('d = {"a": 1, "b": 2}', 'print(list(d.____()))'), 'keys', [], '`keys()`는 사전의 **키**들을 돌려줘요. `list()`로 감싸 `[\'a\', \'b\']`가 출력돼요. 값 [1, 2]를 원하면 `values()`예요.', "출력 결과가 `['a', 'b']`가 되도록 빈칸에 들어갈 함수 이름을 쓰시오.", expect="['a', 'b']")
    M.blank(S, 'p2bl2', lines('def f(x):', '    ____ x * 3', 'print(f(2))'), 'return', [], '`return 값`은 함수의 결과를 호출한 곳으로 **돌려줘요**. f(2)가 2 * 3 = 6을 돌려주니 print가 `6`을 출력해요. `return`이 없는 함수는 `None`을 돌려줘요.', '출력 결과가 `6`이 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='6')
    M.blank(S, 'p2bl3', lines('x = 1', 'def f():', '    ____ x', '    x = 7', 'f()', 'print(x)'), 'global', [], '함수 안에서 `x = 7`처럼 대입하면 원래는 함수 안에서만 쓰는 **지역 변수**가 새로 생겨요. `global x`를 먼저 쓰면 바깥의 전역 변수 x를 바꾸겠다는 뜻이라, f()를 부른 뒤 print(x)가 `7`을 출력해요.', '출력 결과가 `7`이 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='7')
    M.blank(S, 'p2bl4', 'print(list(____(lambda x: x > 2, [1, 2, 3, 4])))', 'filter', [], '`filter(조건 함수, 리스트)`는 조건이 참인 요소만 남겨요. 1, 2, 3, 4 중 `x > 2`인 3과 4만 남아 `[3, 4]`예요. 모든 요소를 바꾸는 것은 `map`이에요.', '출력 결과가 `[3, 4]`가 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[3, 4]')
    M.blank(S, 'p2bl5', 'print(list(____(lambda x: x * 10, [1, 2, 3])))', 'map', [], '`map(함수, 리스트)`는 리스트의 **모든 요소**에 함수를 적용해요. 1, 2, 3에 `x * 10`을 해서 `[10, 20, 30]`이에요. 조건에 맞는 것만 고르는 것은 `filter`예요.', '출력 결과가 `[10, 20, 30]`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[10, 20, 30]')
    M.blank(S, 'p2bl6', lines('L = [3, 1, 2]', 'L.____()', 'print(L)'), 'sort', [], '`sort()`는 리스트를 **오름차순**으로 정렬해 원본 자체를 바꿔요. [3, 1, 2]가 `[1, 2, 3]`이 돼요. 내림차순은 `sort(reverse=True)`예요.', '출력 결과가 `[1, 2, 3]`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[1, 2, 3]')
    M.blank(S, 'p2bl7', lines('def total(____nums):', '    return sum(nums)', 'print(total(1, 2, 3))'), '*', [], '매개변수 앞에 `*`를 붙이면 **가변 인수**가 되어, 넘긴 값 1, 2, 3이 튜플 `(1, 2, 3)`으로 nums에 모여요. 그래서 `sum(nums)`는 6이에요. `**`는 키워드 인수를 사전으로 모을 때 써요.', '출력 결과가 `6`이 되도록 빈칸에 들어갈 기호를 쓰시오.', expect='6')


# ═════════════════════════ 3강 · 모듈·파일·DB·클래스 ═════════════════════════
def lec3(M):
    S = 'py3'
    mth = ['math.sqrt(16)', 'math.ceil(3.2)', 'math.floor(3.8)', 'math.factorial(5)', 'math.pow(2, 3)', 'math.hypot(3, 4)', 'math.fabs(-3)', 'math.trunc(-3.7)',
           'math.floor(-3.2)', 'math.ceil(-3.8)', 'round(math.pi, 2)', 'math.sqrt(2) ** 2 == 2']
    m_ex = {
        'math.sqrt(16)': '`sqrt`는 제곱근이에요. √16 = 4이고, 결과는 항상 **실수**라 4.0이에요.',
        'math.ceil(3.2)': '`ceil`은 올림이에요(수직선에서 **오른쪽** 정수). 3.2 → **4**.',
        'math.floor(3.8)': '`floor`는 내림이에요(수직선에서 **왼쪽** 정수). 3.8 → **3**. 반올림이 아니에요.',
        'math.factorial(5)': '`factorial(5)` = 5 × 4 × 3 × 2 × 1 = **120**.',
        'math.pow(2, 3)': '`math.pow`는 거듭제곱을 **실수**로 계산해요. 2³ = 8 → 8.0. (`2 ** 3`은 정수 8)',
        'math.hypot(3, 4)': '`hypot(x, y)` = √(x² + y²) = √(9 + 16) = √25 = 5.0 (실수).',
        'math.fabs(-3)': '`fabs`는 절댓값을 **실수**로 돌려줘요 → 3.0. (`abs(-3)`은 정수 3)',
        'math.trunc(-3.7)': '`trunc`는 소수점 아래를 **버려요**(0 쪽으로) → **-3**. `floor(-3.7)`이었다면 -4예요.',
        'math.floor(-3.2)': '`floor`는 수직선에서 **왼쪽(더 작은)** 정수예요. -3.2보다 작은 정수 → **-4**.',
        'math.ceil(-3.8)': '`ceil`은 수직선에서 **오른쪽(더 큰)** 정수예요. -3.8보다 큰 정수 → **-3**.',
        'round(math.pi, 2)': '`math.pi`(3.14159…)를 소수점 아래 둘째 자리까지 반올림 → 3.14.',
        'math.sqrt(2) ** 2 == 2': '실수 계산에는 아주 작은 오차가 있어요. √2를 제곱하면 2.0000000000000004가 되어 2와 같지 않아요 → **False**.',
    }
    for i, e in enumerate(mth):
        code = lines('import math', 'print(%s)' % e)
        ex = m_ex[e]
        if i % 2 == 0:
            M.pick(S, 'p3m%d' % i, code, ex, mutants=[(lines('import math', 'print(%s)' % g), sub_lab(g)) for g in mth if g != e][i % 3::3][:5])
        else:
            M.out(S, 'p3m%d' % i, code, ex)
    imp = [
        (lines('from math import sqrt', 'print(sqrt(25))'), '`from 모듈 import 함수`로 가져오면 모듈 이름 없이 바로 써요.'),
        (lines('import math', 'print(sqrt(25))'), '`import math`로 가져오면 `math.sqrt`처럼 모듈 이름을 붙여야 해요.'),
        (lines('from math import sqrt', 'print(math.sqrt(25))'), '`from math import sqrt`는 sqrt만 가져와요. math라는 이름은 없어요.'),
        (lines('import math as m', 'print(m.floor(2.7))'), '`import math as m`은 math 모듈에 **m이라는 별명**을 붙여요. 그래서 `m.floor`는 `math.floor`와 같고, 2.7을 내림해 `2`가 나와요.'),
        (lines('from math import *', 'print(ceil(2.1) + floor(2.9))'), '`from math import *`는 math의 모든 함수를 가져와서 `math.` 없이 `ceil`, `floor`처럼 쓸 수 있어요. ceil(2.1)은 올림 3, floor(2.9)는 내림 2라 3 + 2 = `5`예요.'),
        (lines('import calendar', 'print(calendar.weekday(2024, 1, 1))'), '`weekday`는 요일을 숫자로: **0 = 월요일**, …, 6 = 일요일. 2024년 1월 1일은 월요일이에요.'),
        (lines('import calendar', 'print(calendar.weekday(2026, 12, 25))'), '0 = 월요일 … 4 = 금요일. 2026년 12월 25일은 금요일이에요.'),
        (lines('import calendar', 'print(calendar.isleap(2024), calendar.isleap(2026))'), '`calendar.isleap(연도)`는 윤년이면 True예요. 2024년은 4로 나누어떨어지는 윤년이라 `True`, 2026년은 4로 나누어떨어지지 않아 `False`예요.'),
    ]
    for i, (code, ex) in enumerate(imp):
        M.out(S, 'p3imp%d' % i, code, ex)
    # 파일
    files = [
        (lines('f = open("a.txt", "w")', 'f.write("Hello\\nPython")', 'f.close()', 'f = open("a.txt", "r")', 'print(f.read())', 'f.close()'), '"w"로 쓰고 "r"로 읽어요. `read()`는 파일 전체를 읽어요.'),
        (lines('f = open("a.txt", "w")', 'f.write("one\\ntwo\\nthree")', 'f.close()', 'f = open("a.txt")', 'print(f.readline().strip())', 'print(f.readline().strip())', 'f.close()'), '`readline()`은 한 줄씩 읽어요. 두 번 부르면 둘째 줄까지 읽어요. (mode를 빼면 "r")'),
        (lines('f = open("a.txt", "w")', 'f.write("A")', 'f.close()', 'f = open("a.txt", "w")', 'f.write("B")', 'f.close()', 'print(open("a.txt").read())'), '"w" 모드는 파일을 열 때 **기존 내용을 지우고** 새로 써요. 처음 쓴 A는 두 번째 "w" 열기에서 지워지고 B만 남아요. 이어 쓰려면 "a" 모드를 써요.'),
        (lines('f = open("a.txt", "w")', 'f.write("A")', 'f.close()', 'f = open("a.txt", "a")', 'f.write("B")', 'f.close()', 'print(open("a.txt").read())'), '"a"(append) 모드는 기존 내용을 지우지 않고 **뒤에 이어 써요**. "w"로 쓴 A 뒤에 B가 붙어 `AB`가 출력돼요.'),
        (lines('f = open("없는파일.txt", "r")', 'print(f.read())'), '없는 파일을 "r"로 열면 오류(FileNotFoundError)예요. "w"로 열면 새로 만들어요.'),
        (lines('f = open("a.txt", "w")', 'n = f.write("Python")', 'f.close()', 'print(n)'), '`write()`는 파일에 쓴 **글자 수**를 돌려줘요. "Python"은 6글자라 n은 `6`이에요.'),
        (lines('f = open("a.txt", "w")', 'for i in range(3):', '    f.write(str(i) + "\\n")', 'f.close()', 'f = open("a.txt")', 'print(f.readlines())', 'f.close()'), '`readlines()`는 줄들을 리스트로 돌려줘요. 각 줄 끝의 `\\n`도 들어 있어요.'),
        (lines('with open("a.txt", "w") as f:', '    f.write("hi")', 'with open("a.txt") as f:', '    print(f.read() * 2)'), '`with open(...) as f:` 블록이 끝나면 파일이 **자동으로 닫혀요**. 첫 블록에서 "hi"를 쓰고 닫힌 뒤, 두 번째 블록에서 읽은 "hi"를 두 번 반복해 `hihi`가 출력돼요.'),
        (lines('f = open("a.txt", "w")', 'f.write(100)', 'f.close()'), '`write()`에는 **문자열**만 줄 수 있어요. `str(100)`으로 바꿔야 해요.'),
    ]
    for i, (code, ex) in enumerate(files):
        M.out(S, 'p3file%d' % i, code, ex)
    # SQLite
    base = lines('import sqlite3', 'con = sqlite3.connect("test.db")', 'cur = con.cursor()', 'cur.execute("CREATE TABLE t (name TEXT, score INTEGER)")',
                 'cur.execute("INSERT INTO t VALUES (\'kim\', 90)")', 'cur.execute("INSERT INTO t VALUES (\'lee\', 75)")', 'cur.execute("INSERT INTO t VALUES (\'park\', 85)")', 'con.commit()')
    sqls = [
        ('cur.execute("SELECT * FROM t")\nprint(cur.fetchall())', '`fetchall()`은 결과 **전체**를 (행) 튜플들의 리스트로 돌려줘요.'),
        ('cur.execute("SELECT name FROM t WHERE score >= 80")\nprint(cur.fetchall())', '`WHERE`로 조건에 맞는 행만 골라요. 열이 하나여도 각 행은 튜플이에요.'),
        ('cur.execute("SELECT * FROM t")\nprint(cur.fetchone())', '`SELECT * FROM t`로 전체를 조회한 뒤 `fetchone()`은 결과의 **첫 행 하나**만 튜플로 돌려줘요. 첫 행은 `(\'kim\', 90)`이에요. 전체를 리스트로 받으려면 `fetchall()`이에요.'),
        ('cur.execute("SELECT * FROM t")\ncur.fetchone()\nprint(cur.fetchone())', '`fetchone()`은 부를 때마다 결과에서 **다음 한 행**을 가져와요. 첫 번째 호출이 (\'kim\', 90)을 가져갔으니(출력하지 않음), 두 번째 호출은 다음 행인 `(\'lee\', 75)`예요.'),
        ('cur.execute("UPDATE t SET score = 100 WHERE name = \'lee\'")\ncur.execute("SELECT score FROM t WHERE name = \'lee\'")\nprint(cur.fetchone())', '`UPDATE t SET score = 100 WHERE name = \'lee\'`는 lee의 점수를 100으로 바꿔요. 그다음 lee의 score만 조회해서 `fetchone()`은 값 하나짜리 튜플 `(100,)`을 돌려줘요.'),
        ('cur.execute("DELETE FROM t WHERE score < 80")\ncur.execute("SELECT * FROM t")\nprint(len(cur.fetchall()))', '`DELETE FROM t WHERE score < 80`은 점수가 80 미만인 행을 지워요. 75점인 lee만 지워지고 kim(90)과 park(85)이 남아 `len(cur.fetchall())`은 `2`예요.'),
        ('cur.execute("SELECT * FROM t ORDER BY score DESC")\nprint(cur.fetchone()[0])', '`ORDER BY score DESC`는 점수 내림차순이에요. 첫 행은 kim(90)이에요.'),
        ('cur.execute("SELECT * FROM t")\nfor row in cur.fetchall():\n    print(row[0], row[1])', '행마다 튜플이라 `row[0]`, `row[1]`로 열 값을 꺼내요.'),
        ('cur.execute("SELECT * FROM nothing")\nprint(cur.fetchall())', '없는 테이블을 조회하면 오류(OperationalError)예요.'),
        ('cur.execute("SELECT * FROM t WHERE score > 100")\nprint(cur.fetchone())', '조건에 맞는 행이 없으면 `fetchone()`은 None이에요.'),
    ]
    for i, (q, ex) in enumerate(sqls):
        M.out(S, 'p3sql%d' % i, base + '\n' + q, ex)
    blanks = [('cur.____("SELECT * FROM t")\nprint(cur.fetchall())', 'execute', 'SQL 문을 실행하는 커서 메서드는 `execute()`예요. `cur.execute("SELECT * FROM t")`로 조회한 뒤 `fetchall()`로 결과를 가져와요.', "[('kim', 90), ('lee', 75), ('park', 85)]", '출력 결과가 다음과 같도록 빈칸에 들어갈 메서드 이름을 쓰시오.\n\n`[(\'kim\', 90), (\'lee\', 75), (\'park\', 85)]`'),
              ('cur.execute("SELECT * FROM t")\nprint(cur.____())', 'fetchall', '결과 전체를 리스트로 가져오는 것은 `fetchall()`이에요.', "[('kim', 90), ('lee', 75), ('park', 85)]", '조회 결과 **전체**가 다음과 같이 출력되도록 빈칸에 들어갈 메서드 이름을 쓰시오.\n\n`[(\'kim\', 90), (\'lee\', 75), (\'park\', 85)]`'),
              ('cur.execute("SELECT * FROM t")\nprint(cur.____())', 'fetchone', '조회 결과에서 **한 행만** 가져오는 메서드는 `fetchone()`이에요. 첫 행 `(\'kim\', 90)`이 튜플로 나와요. 전체를 리스트로 가져오면 `fetchall()`이에요.', "('kim', 90)", "조회 결과의 **첫 행** `('kim', 90)`이 출력되도록 빈칸에 들어갈 메서드 이름을 쓰시오.")]
    for i, (q, ans, ex, exp, qq) in enumerate(blanks):
        M.blank(S, 'p3sqlbl%d' % i, base + '\n' + q, ans, [], ex, qq, expect=exp)
    # 클래스
    cls = [
        (lines('class Car:', '    def __init__(self, speed):', '        self.speed = speed', '    def up(self, n):', '        self.speed += n', '', 'c = Car(10)', 'c.up(5)', 'c.up(3)', 'print(c.speed)'), '`__init__`은 객체를 만들 때 자동으로 실행되는 **생성자**예요. 10 → +5 → +3.'),
        (lines('class Car:', '    def __init__(self, speed):', '        self.speed = speed', '', 'a = Car(10)', 'b = Car(20)', 'a.speed = 30', 'print(a.speed, b.speed)'), '객체마다 자기 `self.speed`를 따로 가져요. a를 바꿔도 b는 그대로예요.'),
        (lines('class Dog:', '    def bark(self):', '        print("멍멍")', '', 'd = Dog()', 'd.bark()', 'Dog().bark()'), '메서드는 `객체.메서드()`로 불러요. self에는 객체가 자동으로 들어가요.'),
        (lines('class Dog:', '    def bark():', '        print("멍멍")', '', 'd = Dog()', 'd.bark()'), '메서드의 첫 매개변수로 `self`가 필요해요. 객체가 자동으로 넘어가는데 받을 자리가 없어요.'),
        (lines('class Car:', '    def __init__(self, speed):', '        self.speed = speed', '', 'c = Car()', 'print(c.speed)'), '생성자에 speed를 받도록 했는데 값을 주지 않았어요.'),
        (lines('class Animal:', '    def sound(self):', '        return "..."', 'class Cat(Animal):', '    def sound(self):', '        return "야옹"', 'class Cow(Animal):', '    pass', '', 'print(Cat().sound(), Cow().sound())'),
         '`class 자식(부모)`로 **상속**해요. Cat은 sound를 다시 정의(오버라이딩)했고, Cow는 부모의 것을 그대로 써요.'),
        (lines('class Human:', '    def __init__(self, name):', '        self.name = name', 'class Student(Human):', '    def __init__(self, name, sid):', '        super().__init__(name)', '        self.sid = sid', '', 's = Student("Kim", 7)', 'print(s.name, s.sid)'),
         '`super().__init__(name)`으로 부모의 생성자를 불러 name을 넣어요.'),
        (lines('class Human:', '    def intro(self):', '        print("사람")', 'class Student(Human):', '    def intro(self):', '        super().intro()', '        print("학생")', '', 'Student().intro()'),
         '`super().intro()`로 부모의 메서드를 먼저 부르고, 이어서 자기 내용을 출력해요.'),
        (lines('class Money:', '    def __init__(self, v):', '        self.v = v', '    def __add__(self, other):', '        return Money(self.v + other.v)', '', 'm = Money(100) + Money(250)', 'print(m.v)'),
         '`__add__`를 정의하면 `+` 연산자로 객체를 더할 수 있어요(연산자 오버로딩).'),
        (lines('class Book:', '    def __init__(self, title):', '        self.title = title', '    def __str__(self):', '        return "책: " + self.title', '', 'print(Book("파이썬"))'),
         '`__str__`은 객체를 print할 때 보여 줄 문자열을 정해요.'),
        (lines('class Box:', '    def __init__(self, items):', '        self.items = items', '    def __len__(self):', '        return len(self.items)', '', 'print(len(Box([1, 2, 3])))'),
         '`len(객체)`를 부르면 파이썬이 그 객체의 `__len__` 메서드를 대신 불러요. Box의 `__len__`은 `len(self.items)`를 돌려주니 [1, 2, 3]의 길이 `3`이에요.'),
        (lines('class Counter:', '    count = 0', '    def __init__(self):', '        Counter.count += 1', '', 'a = Counter()', 'b = Counter()', 'c = Counter()', 'print(Counter.count)'),
         '클래스에 직접 만든 변수(클래스 변수)는 모든 객체가 함께 써요. 객체를 3개 만들 때마다 1씩 늘어요.'),
        (lines('class Money:', '    def __init__(self, v):', '        self.v = v', '', 'print(Money(1) + Money(2))'), '`__add__`를 정의하지 않은 객체는 `+`로 더할 수 없어요.'),
        (lines('class Car:', '    def __init__(self):', '        self.speed = 0', '    def up(self):', '        self.speed += 10', '        return self', '', 'print(Car().up().up().speed)'), '`up()`이 self를 돌려주니 이어서 부를 수 있어요. 0 → 10 → 20.'),
    ]
    for i, (code, ex) in enumerate(cls):
        M.out(S, 'p3cls%d' % i, code, ex)
    frac = [('Fraction(1, 3) + Fraction(1, 6)', '1/3 + 1/6 = 2/6 + 1/6 = 3/6 = **1/2** (약분돼요).'), ('Fraction(3, 4) * 2', '3/4 × 2 = 6/4 = **3/2**.'),
            ('Fraction(2, 4)', '분수를 만들 때 자동으로 약분해요.'), ('Fraction(1, 2) + Fraction(1, 2)', '합이 1이면 정수처럼 1로 보여요.'), ('Fraction(5, 10) == 0.5', '1/2은 0.5와 같아요.')]
    for i, (e, ex) in enumerate(frac):
        M.out(S, 'p3frac%d' % i, lines('from fractions import Fraction', 'print(%s)' % e), '`Fraction(분자, 분모)`는 분수를 정확하게 계산해요. ' + ex)

    M.err1(S, 'p3err0', ['import math; print(math.sqrt(9))', 'from math import sqrt; print(sqrt(9))', 'import math as m; print(m.sqrt(9))', 'from math import sqrt; print(math.sqrt(9))', 'from math import *; print(sqrt(9))'],
           '`from math import sqrt`는 sqrt만 가져와요. `math`라는 이름은 없어요.')
    M.odd(S, 'p3odd0', ['import math; print(math.ceil(2.1))', 'import math; print(math.floor(3.9))', 'import math; print(round(2.6))', 'import math; print(math.trunc(3.7))', 'import math; print(math.floor(2.9))'],
          'ceil(2.1) = 3, floor(3.9) = 3, round(2.6) = 3, trunc(3.7) = 3. floor(2.9)만 2예요.')
    M.blank(S, 'p3bl0', lines('import ____', 'print(math.sqrt(49))'), 'math', [], '`math.sqrt`를 쓰려면 먼저 `import math`로 math 모듈을 가져와야 해요. 49의 제곱근 7이 실수로 나와 `7.0`이 출력돼요.', '출력 결과가 `7.0`이 되도록 빈칸에 들어갈 모듈 이름을 쓰시오.', expect='7.0')
    M.blank(S, 'p3bl1', lines('class Car:', '    def ____(self, speed):', '        self.speed = speed', 'print(Car(60).speed)'), '__init__', [], '객체를 만들 때 자동으로 실행되는 생성자는 `__init__`이에요. 이름 앞뒤에 밑줄이 **두 개씩** 붙어요. `init`으로 쓰면 그냥 보통 메서드가 되어 `Car(60)`에서 오류가 나요.',
            '출력 결과가 `60`이 되도록 빈칸에 들어갈 메서드 이름을 쓰시오.', expect='60')
    M.blank(S, 'p3bl2', lines('f = open("memo.txt", "w")', 'f.write("abc")', 'f.close()', 'f = open("memo.txt", "____")', 'f.write("def")', 'f.close()', 'print(open("memo.txt").read())'),
            'a', [], '"a"(append) 모드는 기존 내용 뒤에 이어 써요. "w"였다면 abc가 지워지고 def만 남아요.', '출력 결과가 `abcdef`가 되도록 빈칸에 들어갈 파일 열기 모드를 쓰시오.', expect='abcdef')


# ═════════════════════════ 4강 · NumPy · pandas · matplotlib ═════════════════════════
def lec4(M):
    S = 'py4'
    NP = 'import numpy as np'
    arrs = [('np.array([1, 2, 3])', '1차원'), ('np.array([[1, 2, 3], [4, 5, 6]])', '2차원'), ('np.array([[1, 2], [3, 4], [5, 6]])', '2차원'),
            ('np.array([[[1, 2], [3, 4]], [[5, 6], [7, 8]]])', '3차원'), ('np.zeros((2, 4))', 'zeros'), ('np.ones((3, 2, 2))', 'ones'), ('np.arange(12).reshape(3, 4)', 'reshape')]
    import numpy as _np
    for i, (a, _) in enumerate(arrs):
        code = lines(NP, 'a = %s' % a, 'print(a.ndim, a.shape, a.size)')
        arr = eval(a, {'np': _np})
        ex = '`ndim`은 차원 수, `shape`는 각 차원의 크기(튜플), `size`는 전체 원소 개수(shape를 모두 곱한 값)예요.\n\n이 배열: ndim = **%d**, shape = `%s`, size = %s**%d**.' % (
            arr.ndim, arr.shape, (' × '.join(map(str, arr.shape)) + ' = ') if arr.ndim > 1 else '', arr.size)
        M.pick(S, 'p4arr%d' % i, code, ex, mutants=[(lines(NP, 'a = %s' % a, 'print(a.ndim, a.shape[::-1], a.size)'), 'shape를 거꾸로 읽은 결과예요. 바깥 차원부터 (행, 열) 순서예요.'),
                                                    (lines(NP, 'a = %s' % a, 'print(a.size, a.shape, a.ndim)'), 'ndim과 size의 자리를 바꾼 결과예요.'),
                                                    (lines(NP, 'a = %s' % a, 'print(len(a), a.shape, a.size)'), '`len(a)`(첫 번째 차원의 크기 %d)를 차원 수로 착각한 결과예요.' % len(arr)),
                                                    (lines(NP, 'a = %s' % a, 'print(a.ndim, a.shape, a.ndim + a.size)'), 'size를 잘못 센 결과예요. size는 shape를 모두 곱한 값이에요.')])
    ar = ['np.arange(5)', 'np.arange(1, 10, 3)', 'np.arange(10, 0, -3)', 'np.arange(2, 3)', 'np.array([1, 2, 3]) * 2', 'np.array([1, 2, 3]) + np.array([10, 20, 30])',
          'np.array([1, 2, 3]) ** 2', 'np.array([[1, 2], [3, 4]])[1]', 'np.array([[1, 2], [3, 4]])[1, 0]', 'np.arange(6).reshape(2, 3)[:, 1]', 'np.arange(1, 7).reshape(2, 3).sum()',
          'np.arange(1, 7).reshape(2, 3).sum(axis=0)', 'np.arange(1, 7).reshape(2, 3).sum(axis=1)', 'np.array([3, 1, 2]).max()', 'np.zeros(3) + 1']
    np_ex = {
        'np.arange(5)': '`np.arange(5)`는 0부터 5 **바로 앞**까지 → 0, 1, 2, 3, 4. NumPy 배열은 쉼표 없이 출력돼요.',
        'np.arange(1, 10, 3)': '`np.arange(1, 10, 3)`은 1부터 3씩 늘려 10 **바로 앞**까지 만들어요: 1, 4, 7(다음 값 10은 포함 안 됨). NumPy 배열은 쉼표 없이 `[1 4 7]`로 출력돼요.',
        'np.arange(10, 0, -3)': '10부터 3씩 줄여 0 **바로 앞**까지 → 10, 7, 4, 1.',
        'np.arange(2, 3)': '`np.arange(시작, 끝)`은 끝을 포함하지 않아요. 2부터 3 바로 앞까지라 원소는 2 하나뿐이고, 배열이라 `[2]`로 출력돼요.',
        'np.array([1, 2, 3]) * 2': '배열 × 숫자는 **모든 원소**에 곱해요 → 2, 4, 6. (파이썬 리스트 × 2는 반복이에요)',
        'np.array([1, 2, 3]) + np.array([10, 20, 30])': '배열끼리는 **같은 위치끼리** 계산해요 → 1+10, 2+20, 3+30.',
        'np.array([1, 2, 3]) ** 2': 'NumPy 배열에 `** 2`를 하면 **모든 원소를 각각** 제곱해요: 1, 4, 9. 그래서 `[1 4 9]`예요. 리스트였다면 `** 2`는 오류가 나요.',
        'np.array([[1, 2], [3, 4]])[1]': '2차원 배열에서 인덱스 하나 `[1]`은 1번 **행** 전체예요 → 3, 4.',
        'np.array([[1, 2], [3, 4]])[1, 0]': '2차원 배열은 `[행, 열]`로 읽어요. 1번 행은 `[3, 4]`이고, 그중 0번 열은 `3`이에요.',
        'np.arange(6).reshape(2, 3)[:, 1]': '`[[0, 1, 2], [3, 4, 5]]`에서 `[:, 1]`은 **모든 행**의 1번 열 → 1, 4.',
        'np.arange(1, 7).reshape(2, 3).sum()': '`[[1, 2, 3], [4, 5, 6]]` 전체 합 = 1 + 2 + … + 6 = **21**.',
        'np.arange(1, 7).reshape(2, 3).sum(axis=0)': '`[[1, 2, 3], [4, 5, 6]]`에서 `axis=0`은 **세로(열마다)** 더해요 → 1+4, 2+5, 3+6 = 5, 7, 9.',
        'np.arange(1, 7).reshape(2, 3).sum(axis=1)': '`[[1, 2, 3], [4, 5, 6]]`에서 `axis=1`은 **가로(행마다)** 더해요 → 1+2+3, 4+5+6 = 6, 15. (출력할 때 자릿수를 맞추느라 6 앞에 공백이 붙어요)',
        'np.array([3, 1, 2]).max()': '`max()`는 배열에서 **가장 큰 값**을 돌려줘요. 3, 1, 2 중 가장 큰 `3`이 나오고, 값 하나라서 대괄호 없이 출력돼요.',
        'np.zeros(3) + 1': '`np.zeros(3)`은 실수 0이 3개예요. 모두 1을 더하면 1.0이 3개 → 실수라 `1.`처럼 점이 붙어요.',
    }
    for i, e in enumerate(ar):
        code = lines(NP, 'print(%s)' % e)
        ex = np_ex[e]
        if i % 3 == 2:
            M.out(S, 'p4np%d' % i, code, ex)
        else:
            M.pick(S, 'p4np%d' % i, code, ex, mutants=[(lines(NP, 'print(%s)' % g), sub_lab(g)) for g in ar if g != e][i % 4::4][:5])
    M.out(S, 'p4list', 'print([1, 2, 3] * 2)', '파이썬 **리스트** × 2는 요소를 반복해요. NumPy 배열 × 2와 달라요.')
    M.out(S, 'p4resh0', lines(NP, 'a = np.arange(6)', 'print(a.reshape(4, 2))'), '`reshape`는 전체 원소 수가 같아야 해요. 6개를 4×2(8개)로 바꿀 수 없어요.')
    M.out(S, 'p4resh1', lines(NP, 'a = np.arange(6)', 'b = a.reshape(3, 2)', 'print(b)'), '0~5를 3행 2열로 채워요. 앞에서부터 한 행씩 채워요.')
    M.out(S, 'p4resh2', lines(NP, 'a = np.arange(8).reshape(2, 2, 2)', 'print(a.shape, a[1, 0, 1])'), '3차원 배열은 [면, 행, 열]로 읽어요. a[1]은 [[4, 5], [6, 7]], 그 0행 1열은 5예요.')
    M.out(S, 'p4zeros', lines(NP, 'print(np.zeros((2, 3)))'), '`np.zeros((행, 열))`은 0으로 채운 **실수** 배열이에요. 그래서 `0.`처럼 점이 붙어요.')
    M.out(S, 'p4rint', lines(NP, 'a = np.random.randint(0, 10, 5)', 'print(a.size, a.min() >= 0, a.max() < 10)'), '`np.random.randint(0, 10, 5)`는 0 이상 **10 미만** 정수 5개예요. 값은 매번 달라도 개수와 범위는 정해져 있어요.')
    M.out(S, 'p4rand', lines(NP, 'a = np.random.rand(4)', 'print(a.shape, ((a >= 0) & (a < 1)).all())'), '`np.random.rand(4)`는 0 이상 1 미만의 무작위 실수 4개예요.')
    # pandas
    PD = 'import pandas as pd'
    DF = lines(PD, 'a = {"타입A": [90, 89, 93, 100], "타입B": [83, 74, 85, 91], "타입C": [86, 97, 74, 95]}', 'df = pd.DataFrame(a, index=["P1", "P2", "P3", "P4"])')
    pdq = [('df.sum(axis=1)["P2"]', '`sum(axis=1)`은 행마다 **가로로** 더해요. P2 = 89 + 74 + 97 = **260**.'), ('df.sum(axis=0)["타입B"]', '`sum(axis=0)`은 열마다 **세로로** 더해요. 타입B = 83 + 74 + 85 + 91 = **333**.'),
           ('df["타입A"].max()', '타입A 열(90, 89, 93, 100)의 최댓값 → **100**.'), ('df["타입C"].mean()', '타입C 평균 = (86 + 97 + 74 + 95) / 4 = 352 / 4 = **88.0** (평균은 실수예요).'), ('df.loc["P3", "타입B"]', '`loc[행 이름, 열 이름]`은 **이름**으로 골라요. P3 행, 타입B 열 → **85**.'),
           ('df.iloc[1, 2]', '`iloc[행 번호, 열 번호]`는 **0부터 세는 번호**로 골라요. 1번 행(P2), 2번 열(타입C) → **97**.'), ('df.shape', '`shape`는 (행 개수, 열 개수)예요. 행 P1~P4 4개, 열 타입A~C 3개 → (4, 3).'), ('len(df)', '`len(df)`는 데이터프레임의 **행** 개수예요. P1, P2, P3, P4 네 행이라 `4`예요. 열 개수는 `len(df.columns)`로 구해요(3).'),
           ('list(df.columns)', '`columns`는 데이터프레임의 **열 이름**들이에요. 사전의 키였던 타입A, 타입B, 타입C가 열 이름이 되어 `[\'타입A\', \'타입B\', \'타입C\']`예요. P1~P4는 행 이름(index)이에요.'), ('df["타입A"].idxmax()', '`idxmax()`는 최댓값이 있는 **인덱스 이름**이에요. 타입A의 최댓값 100은 P4 행에 있어요 → **P4**.'), ('df["타입B"].argmin()', '`argmin()`은 최솟값의 **정수 위치**(0부터)예요. 타입B(83, 74, 85, 91)의 최솟값 74는 1번 위치 → **1**.'),
           ('df.loc["P1"].sum()', '`df.loc["P1"]`은 P1 행 전체(타입A 90, 타입B 83, 타입C 86)예요. `sum()`으로 더하면 90 + 83 + 86 = `259`예요.'), ('df.iloc[-1, 0]', '`iloc[-1, 0]`에서 행 번호 -1은 **마지막 행** P4, 열 번호 0은 첫 열 타입A예요. P4의 타입A 값은 `100`이에요.'), ('(df["타입A"] - df["타입B"]).max()', '열끼리 빼면 같은 행끼리 계산돼요: 90−83 = 7, 89−74 = 15, 93−85 = 8, 100−91 = 9 → 최댓값 **15**.'),
           ('df["타입A"].count()', '`count()`는 빈 값(NaN)이 아닌 값의 개수예요. 타입A에는 빈 값이 없어 **4**.'), ('df.loc["P5", "타입A"]', '없는 행 이름을 loc으로 읽으면 오류(KeyError)예요.'),
           ('df["타입D"].sum()', '없는 열 이름이에요.'), ('df.iloc[4, 0]', '행 번호는 0~3까지예요. 4는 범위를 벗어나요.')]
    for i, (e, ex) in enumerate(pdq):
        code = lines(DF, 'print(%s)' % e)
        if i % 2 == 0:
            M.pick(S, 'p4pd%d' % i, code, ex, mutants=[(lines(DF, 'print(%s)' % g), sub_lab(g)) for g, _ in pdq if g != e][i % 3::3][:6])
        else:
            M.out(S, 'p4pd%d' % i, code, ex)
    pdm = [
        (lines(DF, 'df["A-B"] = df["타입A"] - df["타입B"]', 'print(df["A-B"].tolist())'), '열끼리 빼면 **같은 행끼리** 계산돼요: 90 − 83 = 7, 89 − 74 = 15, 93 − 85 = 8, 100 − 91 = 9. 그 결과가 새 열 "A-B"가 되고 `tolist()`로 `[7, 15, 8, 9]`예요.'),
        (lines(DF, 'df = df.drop("타입B", axis=1)', 'print(list(df.columns))'), '`drop("타입B", axis=1)`처럼 `axis=1`을 주면 **열**을 지워요. 타입B 열이 빠져 열 이름은 `[\'타입A\', \'타입C\']`만 남아요.'),
        (lines(DF, 'df = df.drop("P2")', 'print(list(df.index))'), '`drop(행 이름)`은 기본이 axis=0이라 행을 지워요.'),
        (lines(DF, 'df = df.rename(columns={"타입A": "A"})', 'print(list(df.columns))'), '`rename(columns={옛 이름: 새 이름})`으로 열 이름을 바꿔요.'),
        (lines(DF, 'df.loc["P5"] = [70, 80, 90]', 'print(df.shape)'), '`loc[새 행 이름] = 값들`로 행을 추가해요. 5행 3열이 돼요.'),
        (lines(DF, 'df["합"] = df.sum(axis=1)', 'print(df["합"].idxmax())'), '행 합: P1 259, P2 260, P3 252, P4 286 → 최대는 P4.'),
        (lines(DF, 'print(df.iloc[0:2].sum(axis=1).tolist())', ), '`iloc[0:2]`는 0, 1번 행(P1, P2)이에요(끝 미포함).'),
        (lines(DF, 'print(df.loc["P1":"P2", "타입A"].tolist())', ), '`loc`으로 이름 범위를 고르면 **끝 이름도 포함**해요. "P1":"P2"는 P1과 P2 두 행이라 타입A 값 `[90, 89]`예요. 번호로 자르는 iloc은 끝을 포함하지 않아요.'),
        (lines(PD, 's = pd.Series([10, 20, 30], index=["a", "b", "c"])', 'print(s["b"] + s.iloc[2])'), '시리즈는 인덱스 **이름**(`s["b"]`)이나 **위치**(`s.iloc[2]`)로 값을 읽어요. 이름 "b"의 값은 20, 위치 2(세 번째)의 값은 30이라 20 + 30 = `50`이에요.'),
        (lines(PD, 's = pd.Series({"서울": 950, "부산": 340, "인천": 290})', 'print(s.index.tolist())'), '사전으로 시리즈를 만들면 사전의 **키가 인덱스**, 값이 데이터가 돼요. 그래서 인덱스는 `[\'서울\', \'부산\', \'인천\']`이에요.'),
        (lines(PD, 's = pd.Series([1, 2, 3])', 'print(s.index.tolist(), s.sum())'), '인덱스를 따로 주지 않으면 0부터 번호가 붙어 `[0, 1, 2]`이고, `sum()`은 값 1 + 2 + 3 = `6`이에요. print에 두 값을 쉼표로 주면 공백으로 이어서 출력돼요.'),
        (lines(PD, 's = pd.Series([4, 8, 6])', 'print(s * 2)'), '시리즈 × 2는 모든 값에 곱해요. 출력 끝에 자료형(dtype)이 나와요.'),
        (lines(PD, 's = pd.Series([3, 9, 6], index=["x", "y", "z"])', 'print(s.max(), s.idxmax(), s.argmax())'), '`idxmax`는 인덱스 이름, `argmax`는 정수 위치예요.'),
    ]
    for i, (code, ex) in enumerate(pdm):
        M.out(S, 'p4pdm%d' % i, code, ex)
    M.out(S, 'p4sum1', lines(DF, 'print(df.sum(axis=1))'), '`sum(axis=1)`은 행마다 가로로 더한 값이에요. 끝에 자료형(dtype: int64)도 함께 출력돼요.')
    M.out(S, 'p4sum0', lines(DF, 'print(df.sum(axis=0))'), '`sum(axis=0)`은 열마다 세로로 더한 값이에요. `df.sum()`과 같아요.')

    M.blank(S, 'p4bl0', lines(NP, 'a = np.____(1, 10, 2)', 'print(a)'), 'arange', ['np.arange'], '`np.arange(시작, 끝, 증감)`은 범위의 수로 배열을 만들어요(끝 미포함).',
            '출력 결과가 `[1 3 5 7 9]`가 되도록 빈칸에 들어갈 NumPy 함수 이름을 쓰시오.', expect='[1 3 5 7 9]')
    M.blank(S, 'p4bl1', lines(NP, 'a = np.arange(6).____(2, 3)', 'print(a.shape)'), 'reshape', [], '`reshape(2, 3)`은 원소 6개는 그대로 두고 모양만 **2행 3열**로 바꿔요. 그래서 shape은 `(2, 3)`이에요.', '출력 결과가 `(2, 3)`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='(2, 3)')
    M.blank(S, 'p4bl2', lines(NP, 'a = np.array([[1, 2, 3], [4, 5, 6]])', 'print(a.____)'), 'ndim', [], '`ndim`은 배열의 **차원 수**예요. 대괄호가 두 겹인 2행 3열 배열이라 `2`예요. 같은 배열의 `shape`은 `(2, 3)`, `size`는 `6`이에요.', '출력 결과가 `2`가 되도록 빈칸에 들어갈 속성 이름을 쓰시오. (shape나 size가 아닌 것)', expect='2')
    M.blank(S, 'p4bl3', lines(DF, 'print(df.sum(axis=____)["P1"])'), '1', [], '`sum(axis=1)`은 각 **행**의 값을 가로로 더해요. P1 행은 90 + 83 + 86 = `259`예요. `axis=0`이면 열마다 세로로 더해요.', '각 행의 합을 구해 P1 행의 합 `259`가 출력되도록 빈칸에 들어갈 숫자를 쓰시오.', expect='259')
    M.blank(S, 'p4bl4', lines(DF, 'print(df.____["P2", "타입A"])'), 'loc', [], '`loc[행 이름, 열 이름]`은 **이름**으로 골라요. P2 행의 타입A 값 `89`가 나와요. 번호로 고를 때는 `iloc`이에요.', '출력 결과가 `89`가 되도록 빈칸에 들어갈 속성 이름을 쓰시오. (행·열 **이름**으로 선택)', expect='89')
    M.blank(S, 'p4bl5', lines(DF, 'print(df.____[1, 0])'), 'iloc', [], '`iloc[행 번호, 열 번호]`는 **위치(번호)**로 골라요. 1번 행은 P2, 0번 열은 타입A라 P2의 타입A 값 `89`가 나와요. 이름으로 고를 때는 `loc`이에요.', '출력 결과가 `89`가 되도록 빈칸에 들어갈 속성 이름을 쓰시오. (행·열 **번호**로 선택)', expect='89')
    M.blank(S, 'p4bl6', lines(NP, 'a = np.____((2, 2))', 'print(a)'), 'ones', ['np.ones'], '`np.ones(형태)`는 모든 원소를 1로 채운 배열을 만들어요. 기본 자료형이 실수라 `1`이 아니라 `1.`로 출력돼요. 0으로 채우려면 `np.zeros`예요.', '출력 결과가 다음과 같도록 빈칸에 들어갈 NumPy 함수 이름을 쓰시오.\n\n```\n[[1. 1.]\n [1. 1.]]\n```', expect='[[1. 1.]\n [1. 1.]]')
    M.odd(S, 'p4odd0', ['import numpy as np; print(np.arange(3).size)', 'import numpy as np; print(np.zeros((1, 3)).size)', 'import numpy as np; print(np.array([[1, 2, 3]]).size)',
                        'import numpy as np; print(np.ones((3, 1)).size)', 'import numpy as np; print(np.ones((3, 1)).ndim)'], '나머지는 원소가 3개(size 3)이고, `ndim`은 차원 수라 2예요.')
    M.err1(S, 'p4err0', ['import numpy as np; print(np.arange(6).reshape(2, 3))', 'import numpy as np; print(np.arange(6).reshape(3, 2))', 'import numpy as np; print(np.arange(6).reshape(6, 1))',
                         'import numpy as np; print(np.arange(6).reshape(4, 2))', 'import numpy as np; print(np.arange(6).reshape(1, 6))'], 'reshape는 원소 수(6)가 같아야 해요. 4×2 = 8이라 안 돼요.')


def cover(M):
    """배우기 카드에 있지만 코드 문제가 없던 내용 보강. 기존 lecN() 안에 넣으면 같은 난수열(R)을 쓰는
    뒤 문제들의 보기가 바뀌므로, 따로 모아 맨 뒤에서 만든다 (각 문제는 자기 id로 난수를 쓴다)."""
    # 1강: 계속문자 \ 와 괄호로 문자열 잇기, 들여쓰기
    M.out('py1', 'p1cv1', lines('total = 60 * 60 \\', '        * 24', 'print(total)'),
          '줄 끝의 계속문자 `\\`는 다음 줄과 **한 줄로** 이어 줘요. 이어지는 줄의 들여쓰기는 상관없어서 실제로는 `total = 60 * 60 * 24`와 같아요. 60 × 60 = 3600, 3600 × 24 = `86400`이에요.')
    M.pick('py1', 'p1cv2', lines('s = ("seoul"', '     "busan"', '     "2024")', 'print(s)'),
           '괄호로 묶어 나란히 쓴 문자열은 **사이에 공백이나 줄바꿈 없이** 하나로 붙어요. 그래서 `seoulbusan2024`가 출력돼요. 줄을 바꾸고 싶으면 문자열 안에 `\\n`을 넣어야 해요.',
           wrong=[('seoul busan 2024', '나란히 쓴 문자열 사이에 공백이 저절로 들어가지 않아요.'),
                  ('seoul\nbusan\n2024', '소스에서 줄을 바꿔 써도 문자열 안에 줄바꿈이 생기지 않아요.'),
                  ('("seoul" "busan" "2024")', '괄호는 문자열을 묶을 뿐 출력되지 않아요.'),
                  ('seoul', '첫 줄만 쓰이는 게 아니라 괄호 안의 문자열이 모두 이어 붙어요.')])
    M.out('py1', 'p1cv3', lines('x = "hi"', ' print(x)'),
          '둘째 줄 `print(x)` 앞에 공백이 하나 있어요. 블록(콜론 `:` 다음 줄)이 아닌데 앞에 공백을 넣으면 들여쓰기 오류(unexpected indent)가 나요. 명령은 첫 칸부터 입력하고, 들여쓰기는 블록 안에서만 [Tab] 또는 공백 4개로 해요.')
    # 3강: math 함수
    M.out('py3', 'p3cv1', lines('import math', 'print(math.gcd(24, 36))'),
          '`math.gcd(a, b)`는 최대공약수를 구해요. 24 = 2³ × 3, 36 = 2² × 3²라 공통으로 가장 많이 나누는 수는 2² × 3 = `12`예요.')
    M.out('py3', 'p3cv2', lines('import math', 'print(math.log10(10000))'),
          '`math.log10(x)`는 상용 로그로 `log(x, 10)`과 같아요. 10을 4번 곱하면 10000이라 `4.0`이에요. math의 로그 함수는 결과가 실수라 `4`가 아니라 `4.0`으로 나와요.')
    M.out('py3', 'p3cv3', lines('import math', 'print(round(math.tau, 2))'),
          '`math.tau`는 원주율의 2배(2 × pi ≈ 6.2831…)인 상수예요. `round(x, 2)`로 소수점 둘째 자리까지 반올림하면 `6.28`이에요.')
    # 3강: os·shutil·os.path
    M.out('py3', 'p3cv4', lines('import os', 'os.mkdir("data")', 'print(os.path.isdir("data"), os.path.isfile("data"))'),
          '`os.mkdir("data")`로 디렉토리를 만들었어요. `os.path.isdir`은 디렉토리인지, `os.path.isfile`은 (일반) 파일인지 조사해요. data는 디렉토리라 `True False`가 출력돼요.')
    M.out('py3', 'p3cv5', lines('import os', 'os.mkdir("box")', 'os.rmdir("box")', 'print(os.path.exists("box"))'),
          '`os.mkdir`로 만든 디렉토리를 `os.rmdir`로 바로 제거했어요. `os.path.exists`는 존재 여부를 조사하므로 `False`예요.')
    M.out('py3', 'p3cv6', lines('import os, shutil', 'os.mkdir("a")', 'os.mkdir("a/sub")', 'shutil.copytree("a", "b")', 'print(os.path.isdir("b/sub"))'),
          '`shutil.copytree(a, b)`는 디렉토리를 **서브 디렉토리까지 전부** 복사해요. 그래서 b 안에도 sub 디렉토리가 생겨 `True`예요. 파일 하나만 복사할 때는 `shutil.copy`예요.')
    # 3강: 연산자 특수 메서드
    M.out('py3', 'p3cv7', lines('class Num:', '    def __init__(self, v):', '        self.v = v', '    def __pow__(self, n):', '        return Num(self.v ** n)',
                                '    def __repr__(self):', '        return "Num(" + str(self.v) + ")"', '', 'print(repr(Num(3) ** 2))'),
          '`Num(3) ** 2`는 `__pow__`를 불러 값이 3² = 9인 새 Num을 만들어요. `repr()`은 `__repr__`을 불러 `"Num(" + "9" + ")"`, 곧 `Num(9)`를 돌려줘요.')
    M.out('py3', 'p3cv8', lines('class Bag:', '    def __init__(self):', '        self.items = []', '    def __lshift__(self, x):', '        self.items.append(x)', '        return self',
                                '', 'b = Bag()', 'b << "pen"', 'b << "book"', 'print(b.items)'),
          '`b << "pen"`은 `b.__lshift__("pen")`을 불러 items에 "pen"을 넣어요. 이어서 "book"도 넣으므로 `[\'pen\', \'book\']`이 출력돼요. `<<`는 원래 왼쪽 비트 이동 연산자지만, 클래스에서 `__lshift__`로 뜻을 새로 정할 수 있어요.')
    # 4강: quantile
    M.out('py4', 'p4cv1', lines('import pandas as pd', 's = pd.Series([10, 20, 30, 40, 50])', 'print(s.quantile(0.25))'),
          '`quantile(q)`는 특정 사분위수에 해당하는 값을 구해요. 0.25는 25% 위치예요. 값 5개를 크기순으로 놓으면 위치는 (5 − 1) × 0.25 = 1번째(0부터)라 `20.0`이에요. 결과는 실수로 나와요. `quantile(0.5)`라면 중간값 30.0이에요.')


def build():
    M = Maker()
    lec1(M)
    lec2(M)
    lec3(M)
    lec4(M)
    cover(M)
    return {}, M.items


if __name__ == '__main__':
    import collections
    its = build()[1]
    print(len(its), collections.Counter(i['s'] for i in its), collections.Counter(i['t'] for i in its))
