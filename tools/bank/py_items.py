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
import os
import random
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
    'KeyError': '사전에 없는 키(KeyError)',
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
            it['ex'] = '**%s**가 발생해요.\n\n%s' % (ERR_KO.get(err, err), ex)
        else:
            it['a'] = a
            it['j'] = 'out'
            it['ex'] = ex
            if 'sep=' in code or 'end=' in code:
                it['ss'] = 1  # 공백 자체가 문제의 핵심: 띄어쓰기를 봐주지 않는다
        self._add(it)

    def pick(self, sec, iid, code, ex, mutants=(), wrong=(), q=Q_PICK, inp=None, rng=None):
        """오답 보기: 착각을 반영한 코드(mutants)를 실제로 실행한 결과 + 직접 준 오답(wrong).
        보기가 4개 안 되면 out 문제로 바꾼다."""
        a, err = result(code, inp)
        cand = []
        for m in mutants:
            try:
                r, _ = result(m, inp)
            except ValueError:
                continue
            cand.append(r)
        cand += list(wrong)
        if a != ERR:
            cand.append(ERR)
        seen = {a}
        ws = []
        for c in cand:
            if c not in seen:
                seen.add(c)
                ws.append(c)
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
            ex = '**%s**가 발생해요.\n\n%s' % (ERR_KO.get(err, err), ex)
        self._add({'id': iid, 's': sec, 't': 'mc', 'q': q, 'code': code, 'c': choices, 'a': choices.index(a), 'co': 1, 'ex': ex})

    def blank(self, sec, iid, code, answer, acc, ex, q, expect=None, inp=None):
        """code 안의 ____ 에 answer 를 넣어 실행해 본다. expect 가 있으면 그 출력이 나와야 한다."""
        if '____' not in code:
            raise ValueError('빈칸 없음 ' + iid)
        filled = code.replace('____', answer)
        out, err = result(filled, inp)
        if err:
            raise ValueError('빈칸 정답을 넣었는데 오류: %s %s' % (iid, err))
        if expect is not None and out != expect:
            raise ValueError('빈칸 정답의 결과가 다름 %s: %r != %r' % (iid, out, expect))
        it = {'id': iid, 's': sec, 't': 'sa', 'q': q, 'code': code, 'a': answer, 'ex': ex}
        if acc:
            it['acc'] = acc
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
                   'ex': '나머지는 모두 `%s`를 출력하고, 이 코드만 `%s`를 출력해요.\n\n%s' % (same.replace('\n', ' ⏎ '), uniq[0].replace('\n', ' ⏎ '), ex)})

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


def lines(*ls):
    return '\n'.join(ls)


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
               mutants=['print(%s, %s, %s)' % tuple(va), 'print(%s, %s, %s, end="%s")' % (va[0], va[1], va[2], sep),
                        'print(str(%s) + "%s" + str(%s) + str(%s))' % (va[0], sep, va[1], va[2])],
               wrong=['%s%s%s%s%s%s' % (a, sep, b, sep, c, sep)])
    for i, (x, y, e) in enumerate([('Hello', 'World', ' '), ('A', 'B', ''), ('1', '2', '***'), ('파이썬', '공부', '~')]):
        code = lines('print("%s", end="%s")' % (x, e), 'print("%s")' % y)
        M.out(S, 'p1end%d' % i, code,
              '`end`는 출력 **끝**에 붙일 글자예요. 기본값은 줄바꿈(`\\n`)이라 보통은 줄이 바뀌지만, `end="%s"`이면 줄이 바뀌지 않고 다음 출력이 이어 붙어요.' % e)
    M.out(S, 'p1nl', 'print("Hello\\nPython")', '확장열 `\\n`은 줄바꿈이에요. 그래서 두 줄로 출력돼요.')
    M.out(S, 'p1q', 'print("He said \'Hi\'")', '큰따옴표로 감싼 문자열 안에는 작은따옴표를 그대로 넣을 수 있어요. 바깥 따옴표는 출력되지 않아요.')
    M.out(S, 'p1case', 'Print("Hello")', '파이썬은 **대소문자를 구분**해요. `Print`는 `print`와 다른 이름이라 정의되지 않았어요.')
    M.out(S, 'p1case2', lines('score = 90', 'print(Score)'), '변수 이름도 대소문자를 구분해요. `score`와 `Score`는 다른 변수예요.')

    # 산술 연산자
    ops = [(17, 5), (20, 3), (9, 4), (25, 7), (8, 3), (14, 4)]
    for i, (a, b) in enumerate(ops):
        code = 'print(%d / %d, %d // %d, %d %% %d)' % (a, b, a, b, a, b)
        M.pick(S, 'p1div%d' % i, code,
               '`/`는 실수 나눗셈(결과는 항상 float), `//`는 몫(소수점 아래 버림), `%%`는 나머지예요. %d ÷ %d → 몫 %d, 나머지 %d.' % (a, b, a // b, a % b),
               mutants=['print(%d // %d, %d / %d, %d %% %d)' % (a, b, a, b, a, b), 'print(%d // %d, %d // %d, %d %% %d)' % (a, b, a, b, a, b),
                        'print(%d / %d, %d %% %d, %d // %d)' % (a, b, a, b, a, b), 'print(round(%d / %d), %d // %d, %d %% %d)' % (a, b, a, b, a, b)])
    for i, (a, b) in enumerate([(2, 10), (3, 4), (5, 3), (10, 3)]):
        M.out(S, 'p1pow%d' % i, 'print(%d ** %d)' % (a, b), '`**`는 거듭제곱이에요. `%d ** %d`는 %d을(를) %d번 곱한 값 = %s = **%d**.' % (a, b, a, b, ' × '.join([str(a)] * b), a ** b))
    exprs = ['2 + 3 * 4', '(2 + 3) * 4', '10 - 4 / 2', '2 ** 3 * 2', '7 // 2 * 2 + 7 % 2', '-7 // 2', '10 % 3 ** 2', '3 + 9 // 2 ** 2']
    for i, e in enumerate(exprs):
        M.pick(S, 'p1pre%d' % i, 'print(%s)' % e,
               '연산자 우선순위: `**` → `*`, `/`, `//`, `%%` → `+`, `-` 순서예요(괄호가 가장 먼저). `%s` = `%s`.' % (e, eval(e)) +
               (' `//`는 **내림**이라 음수는 더 작은 쪽 정수로 가요(-3.5 → -4).' if e.startswith('-') else ''),
               mutants=['print(%s)' % e.replace('//', '/'), 'print((%s))' % e.replace(' * ', ') * (', 1) if ' * ' in e else 'print(%s + 1)' % e,
                        'print(int(%s) + 1)' % e, 'print(int(%s) - 1)' % e, 'print(float(%s))' % e])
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
        M.pick(S, 'p1smul%d' % i, 'print("%s" * %d)' % (s, n), '문자열 `* 정수`는 그 횟수만큼 **반복**해요.',
               mutants=['print("%s" * %d)' % (s, n - 1), 'print("%s" * %d)' % (s, n + 1), 'print("%s", %d)' % (s, n), 'print("%s" + str(%d))' % (s, n)])
    M.out(S, 'p1sadd0', 'print("3" + "4")', '따옴표 안의 3과 4는 **문자열**이라 `+`는 이어 붙이기예요. 숫자 덧셈이 아니에요.')
    M.out(S, 'p1sadd1', 'print("Age: " + 20)', '문자열과 정수는 `+`로 더할 수 없어요. `str(20)`으로 바꾸거나 `print("Age:", 20)`처럼 쉼표로 써야 해요.')
    M.out(S, 'p1sadd2', 'print("Age: " + str(20))', '`str(20)`으로 정수를 문자열로 바꿨으니 이어 붙일 수 있어요.')
    M.out(S, 'p1sadd3', 'print("3" * 3 + "3")', '`"3" * 3`은 `"333"`(반복), 여기에 `"3"`을 이어 붙여 `"3333"`이에요.')
    M.out(S, 'p1sadd4', 'print(int("3") + int("4"))', '`int()`로 문자열을 정수로 바꾼 뒤 더해서 7이에요.')
    # 타입 변환
    conv = [('int(3.99)', '`int()`는 소수점 아래를 **버려요**(반올림 아님).'), ('int("12") + 3', '문자열 "12"를 정수 12로 바꿔 더해요.'),
            ('float("2.5") * 2', '"2.5"를 실수로 바꿔 곱해요. 결과는 실수예요.'), ('round(3.14159, 2)', '`round(값, 자릿수)`는 소수점 아래 그 자릿수까지 반올림해요.'),
            ('int("3.5")', '`int()`에는 정수 모양의 문자열만 줄 수 있어요. "3.5"는 `float()`로 먼저 바꿔야 해요.'),
            ('round(2.675, 1)', '`round(값, 1)`은 소수점 아래 첫째 자리까지 반올림해요.'), ('str(10) * 2', '"10"을 두 번 반복해요.'),
            ('int(-2.7)', '`int()`는 0 쪽으로 소수점을 버려요(-2.7 → -2).'), ('float(7)', '정수 7을 실수 7.0으로 바꿔요.'), ('int("abc")', '숫자가 아닌 글자는 정수로 바꿀 수 없어요.')]
    for i, (e, ex) in enumerate(conv):
        M.out(S, 'p1conv%d' % i, 'print(%s)' % e, ex)
    M.pick(S, 'p1type0', 'print(type(10 / 2))', '`/`의 결과는 나누어떨어져도 항상 실수(float)예요.',
           mutants=['print(type(10 // 2))', 'print(type("10"))', 'print(type(10 > 2))'], wrong=['float', "<class 'double'>"])
    M.pick(S, 'p1type1', lines('a = 3', 'a = "three"', 'print(type(a))'), '파이썬은 **동적 타입**이라 마지막에 넣은 값이 변수의 타입을 정해요.',
           mutants=['print(type(3))', 'print(type(3.0))', 'print(type([3]))'], wrong=['str', "<class 'string'>"])
    # 진법
    for i, e in enumerate(['0x1F', '0b1011', '0o17', 'hex(255)', 'bin(10)', 'oct(8)', '0x10 + 0b10']):
        M.out(S, 'p1base%d' % i, 'print(%s)' % e, '접두어: `0b` 2진수, `0o` 8진수, `0x` 16진수. `bin()`, `oct()`, `hex()`는 정수를 그 진법의 **문자열**로 바꿔요.')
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
            ex = '인덱스는 **0부터** 세고, 음수는 뒤에서부터(-1이 마지막) 세요. 슬라이스 `[begin:end:step]`은 begin부터 **end 바로 앞까지**, step 간격으로 꺼내요.'
            iid = 'p1sl%d_%d' % (wi, pi)
            if (wi + pi) % 2:
                M.out(S, iid, code, ex)
            else:
                mut = []
                if ':' in sl and sl not in ('[::2]', '[::-1]'):
                    parts = sl[1:-1].split(':')
                    if parts[1]:
                        mut.append(lines('s = "%s"' % w, 'print(s[%s:%d])' % (parts[0], int(parts[1]) + 1)))
                    if parts[0]:
                        mut.append(lines('s = "%s"' % w, 'print(s[%d:%s])' % (int(parts[0]) - 1, parts[1])))
                        mut.append(lines('s = "%s"' % w, 'print(s[%d:%s])' % (int(parts[0]) + 1, parts[1])))
                    if parts[1]:
                        mut.append(lines('s = "%s"' % w, 'print(s[%s:%d])' % (parts[0], int(parts[1]) - 1)))
                elif sl.startswith('[') and sl[1:-1].lstrip('-').isdigit():
                    k = int(sl[1:-1])
                    for d in (1, -1, 2):
                        mut.append(lines('s = "%s"' % w, 'print(s[%d])' % (k + d)))
                else:
                    mut += [lines('s = "%s"' % w, 'print(s[1::2])'), lines('s = "%s"' % w, 'print(s[::3])'), lines('s = "%s"' % w, 'print(s[-2::-1])'), lines('s = "%s"' % w, 'print(s)')]
                M.pick(S, iid, code, ex, mutants=mut, wrong=[w])
    M.out(S, 'p1idxerr', lines('s = "AI"', 'print(s[2])'), '"AI"는 인덱스 0, 1만 있어요. 2는 범위를 벗어나요(슬라이스와 달리 인덱싱은 오류가 나요).')
    M.out(S, 'p1slok', lines('s = "AI"', 'print(s[0:10])'), '슬라이스는 끝 위치가 길이를 넘어도 오류 없이 **있는 데까지** 잘라 줘요.')
    M.out(S, 'p1imm', lines('s = "java"', 's[0] = "J"', 'print(s)'), '문자열은 **변경할 수 없어요(immutable)**. 글자 하나를 바꾸려면 새 문자열을 만들어야 해요.')

    # 문자열 함수
    s0 = 'python programming'
    funcs = ['len(s)', 's.count("n")', 's.count("m")', 's.find("o")', 's.rfind("o")', 's.find("z")', 's.index("n", 6)', 's.index("z")',
             '"pro" in s', '"x" not in s', 's.split()', 's.split("pro")', 's.upper()', 's.replace("p", "P")', 's.startswith("py")', 's.title()']
    for i, f in enumerate(funcs):
        code = lines('s = "%s"' % s0, 'print(%s)' % f)
        ex = '`len` 길이, `count` 개수, `find` 처음 위치(없으면 **-1**), `rfind` 뒤에서부터 찾은 위치, `index` 위치(없으면 **오류**), `split` 나누기(기본은 공백), `in` 포함 여부예요. 위치는 0부터 세요.'
        if i % 2:
            M.out(S, 'p1sf%d' % i, code, ex)
        else:
            M.pick(S, 'p1sf%d' % i, code, ex,
                   mutants=[lines('s = "%s"' % s0, 'print(%s)' % g) for g in funcs if g != f][R.randint(0, 3)::4][:5])
    for i, (t, f) in enumerate([('  hi  ', 'strip'), ('  hi  ', 'lstrip'), ('  hi  ', 'rstrip')]):
        M.out(S, 'p1strip%d' % i, 'print("[" + "%s".%s() + "]")' % (t, f), '`strip` 양쪽, `lstrip` 왼쪽, `rstrip` 오른쪽 공백을 지워요. 대괄호로 감싸서 공백이 보이게 했어요.')
    M.out(S, 'p1join', 'print("-".join(["2026", "12", "10"]))', '`"구분자".join(리스트)`는 리스트의 문자열들을 구분자로 이어 붙여요.')
    M.out(S, 'p1len2', 'print(len("Hello World"))', '공백도 한 글자로 세요. H-e-l-l-o(5) + 공백(1) + W-o-r-l-d(5) = 11.')

    # 비교 · 논리
    cmps = ['3 > 2 and 2 > 1', '3 > 2 and 2 > 5', '3 > 5 or 2 > 1', 'not 3 > 2', '"apple" < "banana"', '"Zoo" < "apple"', '"abc" == "ABC"',
            '10 != 10.0', '5 > 3 > 1', 'not (1 == 1 or 2 == 3)', '"10" < "9"', '1 < 2 and not 3 < 4']
    for i, c in enumerate(cmps):
        M.out(S, 'p1cmp%d' % i, 'print(%s)' % c,
              '`and`는 둘 다 참일 때만 True, `or`는 하나라도 참이면 True, `not`은 반대예요. 문자열은 **사전 순서**(문자 코드 순서)로 비교하고, 대문자가 소문자보다 앞(작음)이에요. 숫자 모양 문자열도 글자 순서로 비교해요("10" < "9"는 "1" < "9"라 True).')
    # if / elif / else
    for i, sc in enumerate([95, 85, 75, 60, 90, 80]):
        code = lines('score = %d' % sc, 'if score >= 90:', '    print("A")', 'elif score >= 80:', '    print("B")', 'elif score >= 70:', '    print("C")', 'else:', '    print("F")')
        M.out(S, 'p1if%d' % i, code, '위에서부터 조건을 검사해 **처음으로 참인 블록 하나만** 실행해요. score = %d.' % sc)
    for i, sc in enumerate([95, 85]):
        code = lines('score = %d' % sc, 'if score >= 80:', '    print("B")', 'if score >= 90:', '    print("A")')
        M.out(S, 'p1if2_%d' % i, code, '`elif`가 아니라 `if`를 두 번 썼어요. 두 조건을 **각각** 검사하니 둘 다 참이면 둘 다 출력돼요.')
    for i, v in enumerate(['0', '""', '"0"', '[]', '-1', 'None']):
        code = lines('if %s:' % v, '    print("참")', 'else:', '    print("거짓")')
        M.out(S, 'p1truth%d' % i, code, '조건 자리에 값을 바로 쓰면 **0, 빈 문자열 "", 빈 리스트 [], None**은 거짓, 나머지는 참이에요. "0"은 글자가 하나 있는 문자열이라 참이에요.')
    M.out(S, 'p1indent', lines('x = 5', 'if x > 3:', 'print("big")'), '`if` 다음 줄은 **들여쓰기**해야 해요. 들여쓰기가 없으면 실행 전에 오류가 나요.')
    for i, x in enumerate([7, 12, 15, 30]):
        code = lines('x = %d' % x, 'if x % 3 == 0 and x % 5 == 0:', '    print("FizzBuzz")', 'elif x % 3 == 0:', '    print("Fizz")', 'elif x % 5 == 0:', '    print("Buzz")', 'else:', '    print(x)')
        M.out(S, 'p1fz%d' % i, code, '`%` 나머지가 0이면 나누어떨어져요. 위에서부터 처음 참인 조건 하나만 실행돼요.')
    # input
    for i, (v, code, ex) in enumerate([
        ('7', lines('a = input()', 'print(a * 3)'), '`input()`은 입력을 항상 **문자열**로 돌려줘요. "7" * 3 = "777".'),
        ('7', lines('a = int(input())', 'print(a * 3)'), '`int()`로 정수로 바꿨으니 7 * 3 = 21.'),
        ('3', lines('a = input()', 'print(a + 1)'), '`input()`은 문자열을 돌려주므로 정수 1을 더할 수 없어요.'),
        ('2.5', lines('a = float(input())', 'print(a * 2)'), '`float()`로 실수로 바꿔 2.5 * 2 = 5.0.'),
        ('10', lines('a = input()', 'b = input()', 'print(a + b)'), '두 입력 모두 문자열이라 이어 붙여요.'),
    ]):
        q = '사용자가 %s을(를) 입력했을 때, 다음 코드의 실행 결과를 쓰시오. (오류가 발생하면 "오류발생"이라고 쓰시오.)' % (v if i != 4 else '10과 20을 차례로')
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
        M.pick(S, 'p1wh%d' % i, code, '`while`은 조건이 참인 동안 반복해요. i가 %s일 때 더해서 합은 %d이에요.' % (', '.join(map(str, seq)), sum(seq)),
               mutants=[code.replace('<=', '<'), code.replace('i = 1', 'i = 0'), code.replace('    s += i\n    i += %d' % st, '    i += %d\n    s += i' % st), code.replace('print(s)', 'print(i)')])
    used = set()
    for i in range(3):
        n = R.randint(3, 6)
        R2 = random.Random('p1wh2-re%d' % i)
        while n in used:
            n = R2.randint(3, 9)
        used.add(n)
        code = lines('i = 0', 'while i < %d:' % n, '    i += 1', 'print(i)')
        M.out(S, 'p1wh2_%d' % i, code, '반복이 끝나는 순간은 조건 `i < %d`이 처음으로 거짓이 될 때, 즉 i가 %d일 때예요.' % (n, n))
    # for / range
    rngs = [(5,), (2, 7), (1, 10, 3), (10, 0, -2), (0, 10, 4), (3, 3), (5, 1, -1), (-2, 3)]
    for i, r in enumerate(rngs):
        args = ', '.join(map(str, r))
        code = 'print(list(range(%s)))' % args
        ex = '`range(시작, 끝, 증감)`은 시작부터 **끝 바로 앞**까지예요. 시작을 빼면 0부터, 증감을 빼면 1씩이에요.'
        mut = []
        if len(r) >= 2:
            mut.append('print(list(range(%s)))' % ', '.join(map(str, (r[0], r[1] + (1 if (len(r) < 3 or r[2] > 0) else -1)) + r[2:])))
            mut.append('print(list(range(%s)))' % ', '.join(map(str, (r[0] + 1,) + r[1:])))
        else:
            mut += ['print(list(range(1, %d)))' % (r[0] + 1), 'print(list(range(%d)))' % (r[0] + 1), 'print(list(range(1, %d)))' % r[0]]
        mut.append('print(list(range(%s))[::-1])' % args)
        M.pick(S, 'p1rg%d' % i, code, ex, mutants=mut, wrong=['[]'])
    for i in range(6):
        a, b, c = R.randint(0, 3), R.randint(6, 12), R.choice([1, 2, 3])
        code = lines('s = 0', 'for i in range(%d, %d, %d):' % (a, b, c), '    s += i', 'print(s)')
        vals = list(range(a, b, c))
        M.pick(S, 'p1for%d' % i, code, 'i = %s → 합 %d. 끝 값 %d은 **포함되지 않아요**.' % (', '.join(map(str, vals)), sum(vals), b),
               mutants=[code.replace('range(%d, %d' % (a, b), 'range(%d, %d' % (a, b + 1)), code.replace('range(%d,' % a, 'range(%d,' % (a + 1)), code.replace('    s += i', '    s = i'), code.replace('s += i', 's += 1')])
    for i, (r, cond) in enumerate([((1, 11), 'i % 2 == 0'), ((1, 16), 'i % 3 == 0'), ((1, 21), 'i % 5 == 0'), ((10, 31), 'i % 7 == 0')]):
        code = lines('for i in range(%d, %d):' % r, '    if %s:' % cond, '        print(i, end=" ")')
        M.out(S, 'p1mod%d' % i, code, '`%` 나머지로 배수만 골라 출력해요. `end=" "`라 한 줄에 공백으로 이어져요.')
    for i, w in enumerate(['abc', 'SKKU', 'ok!']):
        code = lines('for ch in "%s":' % w, '    print(ch)')
        M.out(S, 'p1forch%d' % i, code, '`for`는 문자열의 글자를 하나씩 꺼내요. `print`가 매번 줄을 바꿔요.')
    # break / continue
    for i in range(8):
        n, k, m = R.randint(8, 12), R.choice([2, 3, 4]), R.randint(4, 7)
        if i % 2 == 0:
            code = lines('for i in range(1, %d):' % n, '    if i %% %d == 0:' % k, '        continue', '    print(i, end=" ")')
            ex = '`continue`는 **이번 반복만** 건너뛰고 다음 반복으로 가요. %d의 배수만 빠져요.' % k
        else:
            code = lines('for i in range(1, %d):' % n, '    if i > %d:' % m, '        break', '    print(i, end=" ")')
            ex = '`break`는 반복을 **완전히 끝내요**. i가 %d이 되는 순간 멈춰요.' % (m + 1)
        M.pick(S, 'p1brk%d' % i, code, ex,
               mutants=[code.replace('continue', 'break'), code.replace('break', 'continue'), code.replace('> %d' % m, '>= %d' % m), code.replace('range(1,', 'range(0,')])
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
    M.blank(S, 'p1bl0', 'print("A", "B", "C", ____="-")', 'sep', [], '`sep`는 값 사이에 넣을 글자예요.', '출력 결과가 `A-B-C`가 되도록 빈칸에 들어갈 매개변수 이름을 쓰시오.', expect='A-B-C')
    M.blank(S, 'p1bl1', lines('print("Hello", ____="")', 'print("World")'), 'end', [], '`end`는 출력 끝에 붙일 글자예요. 빈 문자열이면 줄이 바뀌지 않아요.', '출력 결과가 `HelloWorld` 한 줄이 되도록 빈칸에 들어갈 매개변수 이름을 쓰시오.', expect='HelloWorld')
    M.blank(S, 'p1bl2', lines('s = "banana"', 'print(s.____("a"))'), 'count', [], '`count`는 글자가 나온 횟수를 세요.', '출력 결과가 `3`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='3')
    M.blank(S, 'p1bl3', lines('for i in range(1, 10):', '    if i == 4:', '        ____', '    print(i, end=" ")'), 'break', [], '`break`는 반복을 완전히 끝내요.',
            '출력 결과가 `1 2 3`이 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='1 2 3')
    M.blank(S, 'p1bl4', lines('for i in range(1, 6):', '    if i == 3:', '        ____', '    print(i, end=" ")'), 'continue', [], '`continue`는 이번 반복만 건너뛰어요.',
            '출력 결과가 `1 2 4 5`가 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='1 2 4 5')
    M.blank(S, 'p1bl5', lines('n = ____(input())', 'print(n + 1)'), 'int', [], '`input()`은 문자열을 주므로 `int()`로 바꿔야 숫자 덧셈이 돼요.',
            '사용자가 9를 입력했을 때 출력 결과가 `10`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='10', inp=['9'])
    M.blank(S, 'p1bl6', 'print(list(range(____)))', '1, 10, 3', ['1,10,3'], 'range(1, 10, 3) → 1, 4, 7 (10은 포함 안 됨).', '출력 결과가 `[1, 4, 7]`이 되도록 빈칸에 들어갈 range의 인수 3개를 쉼표로 구분해 쓰시오.', expect='[1, 4, 7]')
    M.blank(S, 'p1bl7', lines('s = "Python"', 'print(s[____])'), '::-1', ['-1::-1'], 'step이 -1이면 뒤에서부터 거꾸로 꺼내요.', '출력 결과가 `nohtyP`가 되도록 빈칸에 들어갈 슬라이스를 쓰시오.', expect='nohtyP')


# ═════════════════════════ 2강 · 함수와 자료구조 ═════════════════════════
def lec2(M):
    S = 'py2'
    R = random.Random('py2')
    # 함수 기본
    for i in range(6):
        a, b, x = R.randint(2, 5), R.randint(1, 9), R.randint(1, 6)
        code = lines('def f(x):', '    return x * %d + %d' % (a, b), '', 'print(f(%d) + f(%d))' % (x, x + 1))
        M.pick(S, 'p2fn%d' % i, code, 'f(%d) = %d, f(%d) = %d → 합 %d.' % (x, x * a + b, x + 1, (x + 1) * a + b, x * a + b + (x + 1) * a + b),
               mutants=[code.replace('f(%d) + f(%d)' % (x, x + 1), 'f(%d)' % x), code.replace('x * %d + %d' % (a, b), '(x + %d) * %d' % (b, a)),
                        code.replace('f(%d) + f(%d)' % (x, x + 1), 'f(%d + %d)' % (x, x + 1)), code.replace('+ %d\n' % b, '\n')])
    # 기본값 · 키워드 인수 (시험 유형)
    defs = [((4,), (5, 1), 'a, b=2', 'a * b'), ((3,), (2, 6), 'a, b=3', 'a + b * 2'), ((7,), (1, 4), 'a, b=1', 'a - b'), ((2,), (3, 2), 'a, b=5', 'a ** 2 + b'),
            ((6,), (4, 3), 'a, b=2', 'a // b'), ((5,), (2, 10), 'a, b=4', 'a * 10 + b')]
    for i, (one, two, sig, body) in enumerate(defs):
        code = lines('def result(%s):' % sig, '    return %s' % body, '', 'print(result(%d) + result(b=%d, a=%d))' % (one[0], two[0], two[1]))
        M.pick(S, 'p2kw%d' % i, code,
               '`result(%d)`은 b에 **기본값**을 써요. `result(b=%d, a=%d)`은 **키워드 인수**라 순서와 상관없이 이름대로 들어가요(a = %d, b = %d).' % (one[0], two[0], two[1], two[1], two[0]),
               mutants=[code.replace('result(b=%d, a=%d)' % two, 'result(%d, %d)' % two), code.replace('result(%d) +' % one[0], 'result(%d, 0) +' % one[0]),
                        code.replace(sig, sig.split('=')[0] + '=1'), code.replace('result(b=%d, a=%d)' % two, 'result(b=%d, a=%d)' % (two[1], two[0]))])
    M.out(S, 'p2kwerr', lines('def f(a, b=2):', '    return a + b', '', 'print(f(b=3))'), 'a에는 기본값이 없어서 반드시 값을 줘야 해요.')
    M.out(S, 'p2defok', lines('def f(a=1, b=2):', '    return a * b', '', 'print(f(), f(5), f(b=5))'), '인수를 안 주면 기본값을 써요: f() = 1*2, f(5) = 5*2, f(b=5) = 1*5.')
    M.out(S, 'p2deferr', lines('def f(a=1, b):', '    return a + b', '', 'print(f(2, 3))'), '기본값이 있는 매개변수 **뒤에** 기본값이 없는 매개변수를 둘 수 없어요(정의할 때 문법 오류).')
    M.pick(S, 'p2none', lines('def double(x):', '    x * 2', '', 'print(double(5))'), '`return`이 없으면 함수는 **None**을 돌려줘요. 계산만 하고 돌려주지 않았어요.',
           mutants=['print(5 * 2)', 'print(5)', 'print("x * 2")'], wrong=['0'])
    M.out(S, 'p2pr', lines('def hello(name):', '    print("Hi", name)', '', 'r = hello("Kim")', 'print(r)'), '함수 안의 `print`가 먼저 실행되고, return이 없으니 r은 None이에요.')
    for i, args in enumerate(['1, 2, 3', '5', '2, 4, 6, 8', '']):
        code = lines('def total(*nums):', '    s = 0', '    for n in nums:', '        s += n', '    return s, len(nums)', '', 'print(total(%s))' % args)
        M.out(S, 'p2var%d' % i, code, '`*nums`는 **가변 인수**예요. 넘긴 값들이 튜플로 묶여 들어와요. 두 값을 return하면 튜플로 돌려줘요.')
    # 지역/전역
    scopes = [
        (lines('x = 10', 'def f():', '    x = 5', 'f()', 'print(x)'), '함수 안의 `x = 5`는 **지역 변수**예요. 바깥(전역) x는 그대로 10이에요.'),
        (lines('x = 10', 'def f():', '    global x', '    x = 5', 'f()', 'print(x)'), '`global x`라고 하면 함수 안에서 **전역 변수**를 바꿔요.'),
        (lines('x = 10', 'def f():', '    print(x)', 'f()'), '함수 안에 x를 만들지 않았으니 전역 x를 읽어요.'),
        (lines('x = 10', 'def f():', '    x += 1', 'f()', 'print(x)'), '함수 안에서 x에 값을 넣으면(x += 1) x는 지역 변수가 되는데, 값을 넣기 전에 읽으려 해서 오류가 나요.'),
        (lines('def f():', '    y = 3', 'f()', 'print(y)'), 'y는 함수 안에서만 쓰는 **지역 변수**라 함수 밖에서는 없어요.'),
        (lines('n = 1', 'def add(n):', '    n = n + 10', '    return n', 'print(add(n), n)'), '매개변수 n은 지역 변수예요. 함수 안에서 바꿔도 바깥 n은 그대로예요.'),
    ]
    for i, (code, ex) in enumerate(scopes):
        M.out(S, 'p2scope%d' % i, code, ex)
    M.pick(S, 'p2two', lines('def calc(a, b):', '    return a + b, a - b', '', 'x, y = calc(7, 3)', 'print(x, y)'), '값을 두 개 return하면 튜플로 돌려주고, 언패킹으로 x, y에 나눠 담아요.',
           mutants=['print((10, 4))', 'print(10)', 'print(4, 10)'], wrong=['10\n4'])
    M.out(S, 'p2two2', lines('def calc(a, b):', '    return a + b, a - b', '', 'print(calc(7, 3))'), '두 값을 return하면 **튜플**로 묶여 나와요.')
    # 람다 · map · filter · zip
    lam = [('lambda x: x * x', '[1, 2, 3, 4]', 'map'), ('lambda x: x % 2 == 0', '[1, 2, 3, 4, 5, 6]', 'filter'), ('lambda x: x + 10', '[5, 6, 7]', 'map'),
           ('lambda x: x > 3', '[5, 1, 4, 2, 3]', 'filter'), ('lambda s: s.upper()', '["a", "b"]', 'map'), ('lambda x: x % 3 == 0', 'range(1, 13)', 'filter')]
    for i, (fn, data, kind) in enumerate(lam):
        code = 'print(list(%s(%s, %s)))' % (kind, fn, data)
        other = 'filter' if kind == 'map' else 'map'
        M.pick(S, 'p2lam%d' % i, code, '`map(함수, 데이터)`는 모든 요소를 **변환**하고, `filter(함수, 데이터)`는 함수가 True인 요소만 **골라내요**. 결과를 보려면 `list()`로 감싸요.',
               mutants=['print(list(%s(%s, %s)))' % (other, fn, data), 'print(list(%s))' % data, 'print(%s(%s, %s))' % (kind, fn, data)])
    M.out(S, 'p2lam6', lines('add = lambda a, b: a + b', 'print(add(3, 4) * 2)'), '람다는 이름 없는 한 줄 함수예요. add(3, 4) = 7, × 2 = 14.')
    M.out(S, 'p2zip0', lines('names = ["kim", "lee", "park"]', 'scores = [90, 80, 70]', 'for n, s in zip(names, scores):', '    print(n, s)'), '`zip`은 같은 위치의 요소끼리 짝지어요.')
    M.out(S, 'p2zip1', 'print(list(zip([1, 2, 3], "ab")))', '`zip`은 **짧은 쪽 길이**에 맞춰 짝지어요. 3은 짝이 없어서 빠져요.')
    M.out(S, 'p2zip2', 'print(dict(zip(["a", "b"], [1, 2])))', 'zip으로 짝지은 것을 `dict()`로 바꾸면 사전이 돼요.')

    # 리스트
    L0 = [3, 1, 4, 1, 5, 9, 2]
    ops = ['L[2]', 'L[-1]', 'L[1:4]', 'L[::2]', 'len(L)', 'L.index(1)', 'L.count(1)', 'max(L) - min(L)', '5 in L', 'L[-3:]', 'sum(L)', 'sorted(L)']
    for i, o in enumerate(ops):
        code = lines('L = %r' % L0, 'print(%s)' % o)
        ex = '리스트 인덱스도 0부터 세요. `index(값)`은 그 값이 **처음** 나오는 위치, `count(값)`은 개수, `in`은 포함 여부예요.'
        if i % 2:
            M.out(S, 'p2li%d' % i, code, ex)
        else:
            M.pick(S, 'p2li%d' % i, code, ex, mutants=[lines('L = %r' % L0, 'print(%s)' % g) for g in ops if g != o][i % 3::3][:5])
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
        if i % 2 == 0:
            mm = [lines('L = [1, 2, 3, 2]', m, 'print(L)') for m, _ in mods if m != op and not m.startswith('L.remove(10')][i % 4::4][:6]
            M.pick(S, 'p2lm%d' % i, code, ex, mutants=mm)
        else:
            M.out(S, 'p2lm%d' % i, code, ex)
    M.pick(S, 'p2sortnone', lines('L = [3, 1, 2]', 'print(L.sort())'), '`sort()`는 리스트를 **그 자리에서** 정렬하고 None을 돌려줘요. 정렬된 리스트를 받으려면 `sorted(L)`을 써요.',
           mutants=['print(sorted([3, 1, 2]))', 'print([3, 1, 2])', 'print(sorted([3, 1, 2], reverse=True))'])
    M.out(S, 'p2sorted', lines('L = [3, 1, 2]', 'M = sorted(L)', 'print(L, M)'), '`sorted()`는 정렬된 **새 리스트**를 만들고 원래 L은 그대로 둬요.')
    for i, (o, ex) in enumerate([('M[1][2]', '[행][열] — 1번 행 [4, 5, 6]의 2번 요소예요.'), ('len(M)', '바깥 리스트의 요소(행)는 2개예요.'), ('len(M[0])', '0번 행의 요소는 3개예요.'),
                                 ('M[0] + M[1]', '두 행을 이어 붙여요.'), ('M[-1][-1]', '마지막 행의 마지막 요소예요.'), ('M[2][0]', '행은 0, 1번만 있어요.')]):
        M.out(S, 'p2nest%d' % i, lines('M = [[1, 2, 3], [4, 5, 6]]', 'print(%s)' % o), '이중 리스트는 리스트 안에 리스트가 있어요. ' + ex)
    M.out(S, 'p2nest6', lines('M = [[1, 2], [3, 4], [5, 6]]', 's = 0', 'for row in M:', '    s += row[1]', 'print(s)'), '각 행의 1번 요소(2, 4, 6)를 더해요.')
    # 대입은 복사가 아니다
    alias = [
        (lines('a = [1, 2, 3]', 'b = a', 'b.append(4)', 'print(a)'), '`b = a`는 복사가 아니라 **같은 리스트에 이름을 하나 더** 붙인 거예요. b를 바꾸면 a도 바뀌어요.'),
        (lines('a = [1, 2, 3]', 'b = a.copy()', 'b.append(4)', 'print(a)'), '`copy()`로 복사했으니 b를 바꿔도 a는 그대로예요.'),
        (lines('a = [1, 2, 3]', 'b = a[:]', 'b[0] = 9', 'print(a, b)'), '`a[:]`는 전체를 잘라 **새 리스트**를 만들어요(복사).'),
        (lines('a = [1, 2, 3]', 'b = a', 'b[0] = 9', 'print(a, b)'), 'a와 b는 같은 리스트라 둘 다 바뀌어 보여요.'),
        (lines('a = 5', 'b = a', 'b = b + 1', 'print(a, b)'), '정수는 바꿀 수 없는 값이라 `b = b + 1`은 b에 새 값을 붙여요. a는 그대로예요.'),
    ]
    for i, (code, ex) in enumerate(alias):
        M.out(S, 'p2alias%d' % i, code, ex)
    # 튜플
    tup = [
        (lines('t = (1, 2, 3)', 't[0] = 5', 'print(t)'), '튜플은 **바꿀 수 없어요(immutable)**.'),
        (lines('t = (5)', 'print(type(t))'), '괄호 안에 값 하나만 쓰면 그냥 정수예요. 요소 하나짜리 튜플은 `(5,)`처럼 쉼표를 붙여요.'),
        (lines('t = (5,)', 'print(type(t))'), '쉼표가 있어야 튜플이에요.'),
        (lines('t = 1, 2, 3', 'print(t)'), '괄호 없이 쉼표로 나열해도 튜플이에요.'),
        (lines('t = (1, 2) + (3,)', 'print(t)'), '튜플끼리 `+`로 이어 붙인 **새 튜플**을 만들 수 있어요.'),
        (lines('t = (1, 2, 3)', 'print(t[1:], len(t))'), '튜플도 인덱싱·슬라이싱·len이 돼요(읽기는 가능).'),
        (lines('t = (1, 2, 3)', 't.append(4)', 'print(t)'), '튜플에는 append가 없어요(바꾸는 기능이 없어요).'),
        (lines('a, b = 1, 2', 'a, b = b, a', 'print(a, b)'), '튜플 언패킹으로 두 값을 한 줄에 맞바꿔요.'),
        (lines('a, b, c = [1, 2]', 'print(a)'), '언패킹할 때는 변수 개수와 값 개수가 같아야 해요.'),
        (lines('t = (3, 1, 2)', 'print(sorted(t))'), '`sorted()`는 튜플도 정렬해서 **리스트**로 돌려줘요.'),
    ]
    for i, (code, ex) in enumerate(tup):
        M.out(S, 'p2tup%d' % i, code, ex)
    # 사전
    D = '{"apple": 3, "banana": 5}'
    dops = [('d["cherry"] = 7', 'print(d)', '없는 키에 대입하면 **추가**돼요.'), ('d["apple"] = 10', 'print(d)', '있는 키에 대입하면 값이 **수정**돼요.'),
            ('del d["apple"]', 'print(d)', '`del d[키]`로 지워요.'), ('pass', 'print(d["grape"])', '없는 키를 읽으면 오류(KeyError)예요.'),
            ('pass', 'print(d.get("grape"))', '`get(키)`은 없는 키면 오류 대신 None을 돌려줘요.'), ('pass', 'print(list(d.keys()))', '`keys()`는 키들을 돌려줘요.'),
            ('pass', 'print(list(d.values()))', '`values()`는 값들을 돌려줘요.'), ('pass', 'print("apple" in d, 3 in d)', '`in`은 **키**에 있는지 검사해요. 값 3은 키가 아니에요.'),
            ('pass', 'print(len(d))', '키-값 쌍의 개수예요.'), ('pass', 'print(list(d.items()))', '`items()`는 (키, 값) 튜플들이에요.'),
            ('d.clear()', 'print(d)', '`clear()`는 모두 지워요.'), ('pass', 'print(d[0])', '사전은 위치(인덱스)가 아니라 **키**로 읽어요. 0이라는 키가 없어요.')]
    for i, (a, b, ex) in enumerate(dops):
        code = lines('d = %s' % D, a, b) if a != 'pass' else lines('d = %s' % D, b)
        M.out(S, 'p2dict%d' % i, code, ex)
    M.out(S, 'p2dict12', lines('d = {"a": 1, "a": 2}', 'print(d)'), '키는 중복될 수 없어요. 같은 키가 또 나오면 **나중 값**으로 덮어써요.')
    M.out(S, 'p2dict13', lines('d = {"kim": 90, "lee": 80}', 'for k in d:', '    print(k, d[k])'), '사전을 `for`로 돌리면 **키**가 하나씩 나와요.')
    M.out(S, 'p2dict14', lines('d = {}', 'for ch in "banana":', '    if ch in d:', '        d[ch] += 1', '    else:', '        d[ch] = 1', 'print(d)'), '글자마다 개수를 세는 코드예요. 처음 나온 글자는 1, 다시 나오면 +1.')
    M.out(S, 'p2dict15', lines('d = {[1, 2]: "x"}', 'print(d)'), '사전의 키는 바꿀 수 없는 값(정수, 문자열, 튜플)만 돼요. 리스트는 키가 될 수 없어요.')
    # 집합
    sets = [('{1, 2, 2, 3, 3, 3}', 'len(s)', '집합은 **중복을 허용하지 않아요**.'), ('set("banana")', 'sorted(s)', '문자열을 `set()`으로 바꾸면 중복 글자가 사라져요. 순서가 없으니 sorted로 정렬해 봤어요.'),
            ('{1, 2, 3}', 's | {3, 4}', '`|`는 합집합.'), ('{1, 2, 3}', 's & {2, 3, 4}', '`&`는 교집합.'), ('{1, 2, 3}', 's - {2, 5}', '`-`는 차집합(s에만 있는 것).'),
            ('{1, 2, 3}', 's[0]', '집합은 순서가 없어서 인덱스로 읽을 수 없어요.'), ('set()', 'len(s)', '`set()`은 빈 집합이에요. `{}`는 빈 **사전**이에요.'), ('{}', 'type(s)', '`{}`는 빈 사전(dict)이에요.')]
    for i, (a, b, ex) in enumerate(sets):
        M.out(S, 'p2set%d' % i, lines('s = %s' % a, 'print(%s)' % b), ex)
    M.out(S, 'p2set8', lines('s = {1, 2}', 's.add(3)', 's.add(2)', 's.update([4, 5])', 'print(len(s))'), '`add`는 하나, `update`는 여러 개를 넣어요. 이미 있는 2는 다시 들어가지 않아요. {1, 2, 3, 4, 5} → 5개.')

    M.odd(S, 'p2odd0', ['print([1, 2] + [3])', 'L = [1, 2]; L.append(3); print(L)', 'L = [1, 2]; L.insert(2, 3); print(L)', 'L = [1, 2]; L.extend([3]); print(L)', 'L = [1, 2]; L.append([3]); print(L)'],
          '`append([3])`은 리스트 [3]을 통째로 넣어 `[1, 2, [3]]`이 돼요.')
    M.odd(S, 'p2odd1', ['print(len({1, 1, 2}))', 'print(len([1, 2]))', 'print(len((1, 2)))', 'print(len("ab"))', 'print(len([1, 1, 2]))'], '리스트 [1, 1, 2]는 중복을 지우지 않아 길이 3이에요.')
    M.err1(S, 'p2err0', ['t = (1, 2); print(t[0])', 't = (1, 2); print(t + (3,))', 't = (1, 2); t[0] = 3', 'L = [1, 2]; L[0] = 3', 't = (1, 2); print(len(t))'], '튜플은 요소를 바꿀 수 없어요.')
    M.err1(S, 'p2err1', ['d = {"a": 1}; print(d["a"])', 'd = {"a": 1}; print(d.get("b"))', 'd = {"a": 1}; d["b"] = 2', 'd = {"a": 1}; print(d["b"])', 'd = {"a": 1}; print("b" in d)'],
           '없는 키를 대괄호로 읽으면 KeyError예요. get()은 None을 돌려줘요.')
    M.err1(S, 'p2err2', ['L = [1, 2, 3]; L.remove(2)', 'L = [1, 2, 3]; del L[0]', 'L = [1, 2, 3]; L.remove(4)', 'L = [1, 2, 3]; L.insert(9, 4)', 'L = [1, 2, 3]; print(L[1:9])'],
           '없는 값을 remove하면 오류예요. insert는 위치가 길이를 넘으면 맨 뒤에 넣어요.')

    M.blank(S, 'p2bl0', lines('L = [1, 2, 3]', 'L.____(4)', 'print(L)'), 'append', [], '`append`는 맨 뒤에 추가해요.', '출력 결과가 `[1, 2, 3, 4]`가 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[1, 2, 3, 4]')
    M.blank(S, 'p2bl1', lines('d = {"a": 1, "b": 2}', 'print(list(d.____()))'), 'keys', [], '`keys()`는 사전의 키들을 돌려줘요.', "출력 결과가 `['a', 'b']`가 되도록 빈칸에 들어갈 함수 이름을 쓰시오.", expect="['a', 'b']")
    M.blank(S, 'p2bl2', lines('def f(x):', '    ____ x * 3', 'print(f(2))'), 'return', [], '`return`으로 값을 돌려줘야 print에 6이 나와요.', '출력 결과가 `6`이 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='6')
    M.blank(S, 'p2bl3', lines('x = 1', 'def f():', '    ____ x', '    x = 7', 'f()', 'print(x)'), 'global', [], '`global`로 전역 변수를 바꿔요.', '출력 결과가 `7`이 되도록 빈칸에 들어갈 키워드를 쓰시오.', expect='7')
    M.blank(S, 'p2bl4', 'print(list(____(lambda x: x > 2, [1, 2, 3, 4])))', 'filter', [], '조건에 맞는 것만 고르는 것은 `filter`예요.', '출력 결과가 `[3, 4]`가 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[3, 4]')
    M.blank(S, 'p2bl5', 'print(list(____(lambda x: x * 10, [1, 2, 3])))', 'map', [], '모든 요소를 바꾸는 것은 `map`이에요.', '출력 결과가 `[10, 20, 30]`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[10, 20, 30]')
    M.blank(S, 'p2bl6', lines('L = [3, 1, 2]', 'L.____()', 'print(L)'), 'sort', [], '`sort()`는 오름차순 정렬이에요.', '출력 결과가 `[1, 2, 3]`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='[1, 2, 3]')
    M.blank(S, 'p2bl7', lines('def total(____nums):', '    return sum(nums)', 'print(total(1, 2, 3))'), '*', [], '`*`를 붙이면 가변 인수가 돼요.', '출력 결과가 `6`이 되도록 빈칸에 들어갈 기호를 쓰시오.', expect='6')


# ═════════════════════════ 3강 · 모듈·파일·DB·클래스 ═════════════════════════
def lec3(M):
    S = 'py3'
    mth = ['math.sqrt(16)', 'math.ceil(3.2)', 'math.floor(3.8)', 'math.factorial(5)', 'math.pow(2, 3)', 'math.hypot(3, 4)', 'math.fabs(-3)', 'math.trunc(-3.7)',
           'math.floor(-3.2)', 'math.ceil(-3.8)', 'round(math.pi, 2)', 'math.sqrt(2) ** 2 == 2']
    for i, e in enumerate(mth):
        code = lines('import math', 'print(%s)' % e)
        ex = '`sqrt` 제곱근(실수), `ceil` 올림(수직선 오른쪽 정수), `floor` 내림(왼쪽 정수), `factorial` 계승, `pow` 거듭제곱(**실수**로 계산), `hypot` √(x²+y²), `fabs` 절댓값(실수), `trunc` 소수점 버림이에요.'
        if 'sqrt(2)' in e:
            ex = '실수 계산에는 아주 작은 오차가 있어요. √2를 제곱하면 2.0000000000000004가 되어 2와 같지 않아요.'
        if i % 2 == 0:
            M.pick(S, 'p3m%d' % i, code, ex, mutants=[lines('import math', 'print(%s)' % g) for g in mth if g != e][i % 3::3][:5])
        else:
            M.out(S, 'p3m%d' % i, code, ex)
    imp = [
        (lines('from math import sqrt', 'print(sqrt(25))'), '`from 모듈 import 함수`로 가져오면 모듈 이름 없이 바로 써요.'),
        (lines('import math', 'print(sqrt(25))'), '`import math`로 가져오면 `math.sqrt`처럼 모듈 이름을 붙여야 해요.'),
        (lines('from math import sqrt', 'print(math.sqrt(25))'), '`from math import sqrt`는 sqrt만 가져와요. math라는 이름은 없어요.'),
        (lines('import math as m', 'print(m.floor(2.7))'), '`as`로 모듈에 별명을 붙여요.'),
        (lines('from math import *', 'print(ceil(2.1) + floor(2.9))'), '`*`는 모든 함수를 가져와요. 3 + 2 = 5.'),
        (lines('import calendar', 'print(calendar.weekday(2024, 1, 1))'), '`weekday`는 요일을 숫자로: **0 = 월요일**, …, 6 = 일요일. 2024년 1월 1일은 월요일이에요.'),
        (lines('import calendar', 'print(calendar.weekday(2026, 12, 25))'), '0 = 월요일 … 4 = 금요일. 2026년 12월 25일은 금요일이에요.'),
        (lines('import calendar', 'print(calendar.isleap(2024), calendar.isleap(2026))'), '`isleap(연도)`는 윤년이면 True예요.'),
    ]
    for i, (code, ex) in enumerate(imp):
        M.out(S, 'p3imp%d' % i, code, ex)
    # 파일
    files = [
        (lines('f = open("a.txt", "w")', 'f.write("Hello\\nPython")', 'f.close()', 'f = open("a.txt", "r")', 'print(f.read())', 'f.close()'), '"w"로 쓰고 "r"로 읽어요. `read()`는 파일 전체를 읽어요.'),
        (lines('f = open("a.txt", "w")', 'f.write("one\\ntwo\\nthree")', 'f.close()', 'f = open("a.txt")', 'print(f.readline().strip())', 'print(f.readline().strip())', 'f.close()'), '`readline()`은 한 줄씩 읽어요. 두 번 부르면 둘째 줄까지 읽어요. (mode를 빼면 "r")'),
        (lines('f = open("a.txt", "w")', 'f.write("A")', 'f.close()', 'f = open("a.txt", "w")', 'f.write("B")', 'f.close()', 'print(open("a.txt").read())'), '"w" 모드는 파일을 **새로 써요**(기존 내용이 지워져요).'),
        (lines('f = open("a.txt", "w")', 'f.write("A")', 'f.close()', 'f = open("a.txt", "a")', 'f.write("B")', 'f.close()', 'print(open("a.txt").read())'), '"a" 모드는 **뒤에 이어 써요**.'),
        (lines('f = open("없는파일.txt", "r")', 'print(f.read())'), '없는 파일을 "r"로 열면 오류(FileNotFoundError)예요. "w"로 열면 새로 만들어요.'),
        (lines('f = open("a.txt", "w")', 'n = f.write("Python")', 'f.close()', 'print(n)'), '`write()`는 쓴 글자 수를 돌려줘요.'),
        (lines('f = open("a.txt", "w")', 'for i in range(3):', '    f.write(str(i) + "\\n")', 'f.close()', 'f = open("a.txt")', 'print(f.readlines())', 'f.close()'), '`readlines()`는 줄들을 리스트로 돌려줘요. 각 줄 끝의 `\\n`도 들어 있어요.'),
        (lines('with open("a.txt", "w") as f:', '    f.write("hi")', 'with open("a.txt") as f:', '    print(f.read() * 2)'), '`with`를 쓰면 블록이 끝날 때 파일을 자동으로 닫아요.'),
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
        ('cur.execute("SELECT * FROM t")\nprint(cur.fetchone())', '`fetchone()`은 **한 행**만 튜플로 돌려줘요.'),
        ('cur.execute("SELECT * FROM t")\ncur.fetchone()\nprint(cur.fetchone())', '`fetchone()`을 부를 때마다 다음 행으로 넘어가요.'),
        ('cur.execute("UPDATE t SET score = 100 WHERE name = \'lee\'")\ncur.execute("SELECT score FROM t WHERE name = \'lee\'")\nprint(cur.fetchone())', '`UPDATE ... SET`으로 값을 바꿔요.'),
        ('cur.execute("DELETE FROM t WHERE score < 80")\ncur.execute("SELECT * FROM t")\nprint(len(cur.fetchall()))', '`DELETE`로 75점인 lee를 지웠으니 2행이 남아요.'),
        ('cur.execute("SELECT * FROM t ORDER BY score DESC")\nprint(cur.fetchone()[0])', '`ORDER BY score DESC`는 점수 내림차순이에요. 첫 행은 kim(90)이에요.'),
        ('cur.execute("SELECT * FROM t")\nfor row in cur.fetchall():\n    print(row[0], row[1])', '행마다 튜플이라 `row[0]`, `row[1]`로 열 값을 꺼내요.'),
        ('cur.execute("SELECT * FROM nothing")\nprint(cur.fetchall())', '없는 테이블을 조회하면 오류(OperationalError)예요.'),
        ('cur.execute("SELECT * FROM t WHERE score > 100")\nprint(cur.fetchone())', '조건에 맞는 행이 없으면 `fetchone()`은 None이에요.'),
    ]
    for i, (q, ex) in enumerate(sqls):
        M.out(S, 'p3sql%d' % i, base + '\n' + q, ex)
    blanks = [('cur.____("SELECT * FROM t")\nprint(cur.fetchall())', 'execute', 'SQL 문을 실행하는 메서드는 `execute()`예요.', "[('kim', 90), ('lee', 75), ('park', 85)]", '출력 결과가 다음과 같도록 빈칸에 들어갈 메서드 이름을 쓰시오.\n\n`[(\'kim\', 90), (\'lee\', 75), (\'park\', 85)]`'),
              ('cur.execute("SELECT * FROM t")\nprint(cur.____())', 'fetchall', '결과 전체를 리스트로 가져오는 것은 `fetchall()`이에요.', "[('kim', 90), ('lee', 75), ('park', 85)]", '조회 결과 **전체**가 다음과 같이 출력되도록 빈칸에 들어갈 메서드 이름을 쓰시오.\n\n`[(\'kim\', 90), (\'lee\', 75), (\'park\', 85)]`'),
              ('cur.execute("SELECT * FROM t")\nprint(cur.____())', 'fetchone', '한 행만 가져오는 것은 `fetchone()`이에요.', "('kim', 90)", "조회 결과의 **첫 행** `('kim', 90)`이 출력되도록 빈칸에 들어갈 메서드 이름을 쓰시오.")]
    for i, (q, ans, ex, exp, qq) in enumerate(blanks):
        M.blank(S, 'p3sqlbl%d' % i, base + '\n' + q, ans, [ans + '()'], ex, qq, expect=exp)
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
         '`__len__`을 정의하면 `len(객체)`를 쓸 수 있어요.'),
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
    M.blank(S, 'p3bl0', lines('import ____', 'print(math.sqrt(49))'), 'math', [], '`math` 모듈을 가져와야 `math.sqrt`를 써요.', '출력 결과가 `7.0`이 되도록 빈칸에 들어갈 모듈 이름을 쓰시오.', expect='7.0')
    M.blank(S, 'p3bl1', lines('class Car:', '    def ____(self, speed):', '        self.speed = speed', 'print(Car(60).speed)'), '__init__', ['init'], '객체를 만들 때 자동으로 실행되는 생성자는 `__init__`이에요.',
            '출력 결과가 `60`이 되도록 빈칸에 들어갈 메서드 이름을 쓰시오.', expect='60')
    M.blank(S, 'p3bl2', lines('f = open("memo.txt", "w")', 'f.write("abc")', 'f.close()', 'f = open("memo.txt", "____")', 'f.write("def")', 'f.close()', 'print(open("memo.txt").read())'),
            'a', ['"a"', "'a'"], '"a"(append) 모드는 기존 내용 뒤에 이어 써요.', '출력 결과가 `abcdef`가 되도록 빈칸에 들어갈 파일 열기 모드를 쓰시오.', expect='abcdef')


# ═════════════════════════ 4강 · NumPy · pandas · matplotlib ═════════════════════════
def lec4(M):
    S = 'py4'
    NP = 'import numpy as np'
    arrs = [('np.array([1, 2, 3])', '1차원'), ('np.array([[1, 2, 3], [4, 5, 6]])', '2차원'), ('np.array([[1, 2], [3, 4], [5, 6]])', '2차원'),
            ('np.array([[[1, 2], [3, 4]], [[5, 6], [7, 8]]])', '3차원'), ('np.zeros((2, 4))', 'zeros'), ('np.ones((3, 2, 2))', 'ones'), ('np.arange(12).reshape(3, 4)', 'reshape')]
    for i, (a, _) in enumerate(arrs):
        code = lines(NP, 'a = %s' % a, 'print(a.ndim, a.shape, a.size)')
        ex = '`ndim`은 차원 수, `shape`는 각 차원의 크기(튜플), `size`는 전체 원소 개수(shape를 모두 곱한 값)예요.'
        M.pick(S, 'p4arr%d' % i, code, ex, mutants=[lines(NP, 'a = %s' % a, 'print(a.ndim, a.shape[::-1], a.size)'), lines(NP, 'a = %s' % a, 'print(a.size, a.shape, a.ndim)'),
                                                    lines(NP, 'a = %s' % a, 'print(len(a), a.shape, a.size)'), lines(NP, 'a = %s' % a, 'print(a.ndim, a.shape, a.ndim + a.size)')])
    ar = ['np.arange(5)', 'np.arange(1, 10, 3)', 'np.arange(10, 0, -3)', 'np.arange(2, 3)', 'np.array([1, 2, 3]) * 2', 'np.array([1, 2, 3]) + np.array([10, 20, 30])',
          'np.array([1, 2, 3]) ** 2', 'np.array([[1, 2], [3, 4]])[1]', 'np.array([[1, 2], [3, 4]])[1, 0]', 'np.arange(6).reshape(2, 3)[:, 1]', 'np.arange(1, 7).reshape(2, 3).sum()',
          'np.arange(1, 7).reshape(2, 3).sum(axis=0)', 'np.arange(1, 7).reshape(2, 3).sum(axis=1)', 'np.array([3, 1, 2]).max()', 'np.zeros(3) + 1']
    for i, e in enumerate(ar):
        code = lines(NP, 'print(%s)' % e)
        ex = '`np.arange(시작, 끝, 증감)`은 끝을 **포함하지 않아요**. 배열끼리의 연산은 **같은 위치끼리** 계산되고, 배열 × 숫자는 모든 원소에 곱해요. `sum(axis=0)`은 열(세로) 방향, `axis=1`은 행(가로) 방향 합이에요.'
        if i % 3 == 2:
            M.out(S, 'p4np%d' % i, code, ex)
        else:
            M.pick(S, 'p4np%d' % i, code, ex, mutants=[lines(NP, 'print(%s)' % g) for g in ar if g != e][i % 4::4][:5])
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
    pdq = [('df.sum(axis=1)["P2"]', '`sum(axis=1)`은 **행 방향(가로)** 합이에요. P2 = 89 + 74 + 97.'), ('df.sum(axis=0)["타입B"]', '`sum(axis=0)`은 **열 방향(세로)** 합이에요. 타입B = 83 + 74 + 85 + 91.'),
           ('df["타입A"].max()', '열 하나를 골라 최댓값을 구해요.'), ('df["타입C"].mean()', '타입C 평균 = (86 + 97 + 74 + 95) / 4.'), ('df.loc["P3", "타입B"]', '`loc[행 이름, 열 이름]`은 **이름**으로 골라요.'),
           ('df.iloc[1, 2]', '`iloc[행 번호, 열 번호]`는 **0부터 세는 번호**로 골라요. 1행(P2) 2열(타입C).'), ('df.shape', '행 4개, 열 3개.'), ('len(df)', '`len(df)`는 행의 개수예요.'),
           ('list(df.columns)', '`columns`는 열 이름들이에요.'), ('df["타입A"].idxmax()', '`idxmax()`는 최댓값이 있는 **인덱스 이름**이에요.'), ('df["타입B"].argmin()', '`argmin()`은 최솟값의 **정수 위치**(0부터)예요. 74는 1번 위치.'),
           ('df.loc["P1"].sum()', 'P1 행 전체의 합이에요.'), ('df.iloc[-1, 0]', '마지막 행(P4)의 0번 열(타입A).'), ('(df["타입A"] - df["타입B"]).max()', '열끼리 빼면 같은 행끼리 계산돼요: 7, 15, 8, 9.'),
           ('df["타입A"].count()', '`count()`는 빈 값(NaN)이 아닌 값의 개수예요.'), ('df.loc["P5", "타입A"]', '없는 행 이름을 loc으로 읽으면 오류(KeyError)예요.'),
           ('df["타입D"].sum()', '없는 열 이름이에요.'), ('df.iloc[4, 0]', '행 번호는 0~3까지예요. 4는 범위를 벗어나요.')]
    for i, (e, ex) in enumerate(pdq):
        code = lines(DF, 'print(%s)' % e)
        if i % 2 == 0:
            M.pick(S, 'p4pd%d' % i, code, ex, mutants=[lines(DF, 'print(%s)' % g) for g, _ in pdq if g != e][i % 3::3][:6])
        else:
            M.out(S, 'p4pd%d' % i, code, ex)
    pdm = [
        (lines(DF, 'df["A-B"] = df["타입A"] - df["타입B"]', 'print(df["A-B"].tolist())'), '열끼리 빼면 같은 행끼리 계산된 새 열이 생겨요.'),
        (lines(DF, 'df = df.drop("타입B", axis=1)', 'print(list(df.columns))'), '`drop(열 이름, axis=1)`은 열을 지워요.'),
        (lines(DF, 'df = df.drop("P2")', 'print(list(df.index))'), '`drop(행 이름)`은 기본이 axis=0이라 행을 지워요.'),
        (lines(DF, 'df = df.rename(columns={"타입A": "A"})', 'print(list(df.columns))'), '`rename(columns={옛 이름: 새 이름})`으로 열 이름을 바꿔요.'),
        (lines(DF, 'df.loc["P5"] = [70, 80, 90]', 'print(df.shape)'), '`loc[새 행 이름] = 값들`로 행을 추가해요. 5행 3열이 돼요.'),
        (lines(DF, 'df["합"] = df.sum(axis=1)', 'print(df["합"].idxmax())'), '행 합: P1 259, P2 260, P3 252, P4 286 → 최대는 P4.'),
        (lines(DF, 'print(df.iloc[0:2].sum(axis=1).tolist())', ), '`iloc[0:2]`는 0, 1번 행(P1, P2)이에요(끝 미포함).'),
        (lines(DF, 'print(df.loc["P1":"P2", "타입A"].tolist())', ), '`loc`의 이름 범위는 **끝도 포함**해요(iloc과 달라요).'),
        (lines(PD, 's = pd.Series([10, 20, 30], index=["a", "b", "c"])', 'print(s["b"] + s.iloc[2])'), '시리즈는 인덱스 이름(s["b"])이나 위치(`iloc`)로 읽어요. 20 + 30.'),
        (lines(PD, 's = pd.Series({"서울": 950, "부산": 340, "인천": 290})', 'print(s.index.tolist())'), '사전으로 시리즈를 만들면 **키가 인덱스**가 돼요.'),
        (lines(PD, 's = pd.Series([1, 2, 3])', 'print(s.index.tolist(), s.sum())'), '인덱스를 주지 않으면 0부터 번호가 붙어요.'),
        (lines(PD, 's = pd.Series([4, 8, 6])', 'print(s * 2)'), '시리즈 × 2는 모든 값에 곱해요. 출력 끝에 자료형(dtype)이 나와요.'),
        (lines(PD, 's = pd.Series([3, 9, 6], index=["x", "y", "z"])', 'print(s.max(), s.idxmax(), s.argmax())'), '`idxmax`는 인덱스 이름, `argmax`는 정수 위치예요.'),
    ]
    for i, (code, ex) in enumerate(pdm):
        M.out(S, 'p4pdm%d' % i, code, ex)
    M.out(S, 'p4sum1', lines(DF, 'print(df.sum(axis=1))'), '`sum(axis=1)`은 행마다 가로로 더한 값이에요. 끝에 자료형(dtype: int64)도 함께 출력돼요.')
    M.out(S, 'p4sum0', lines(DF, 'print(df.sum(axis=0))'), '`sum(axis=0)`은 열마다 세로로 더한 값이에요. `df.sum()`과 같아요.')

    M.blank(S, 'p4bl0', lines(NP, 'a = np.____(1, 10, 2)', 'print(a)'), 'arange', ['np.arange'], '`np.arange(시작, 끝, 증감)`은 범위의 수로 배열을 만들어요(끝 미포함).',
            '출력 결과가 `[1 3 5 7 9]`가 되도록 빈칸에 들어갈 NumPy 함수 이름을 쓰시오.', expect='[1 3 5 7 9]')
    M.blank(S, 'p4bl1', lines(NP, 'a = np.arange(6).____(2, 3)', 'print(a.shape)'), 'reshape', [], '`reshape`는 원소는 그대로 두고 형태만 바꿔요.', '출력 결과가 `(2, 3)`이 되도록 빈칸에 들어갈 함수 이름을 쓰시오.', expect='(2, 3)')
    M.blank(S, 'p4bl2', lines(NP, 'a = np.array([[1, 2, 3], [4, 5, 6]])', 'print(a.____)'), 'ndim', [], '`ndim`은 차원 수예요.', '출력 결과가 `2`가 되도록 빈칸에 들어갈 속성 이름을 쓰시오. (shape나 size가 아닌 것)', expect='2')
    M.blank(S, 'p4bl3', lines(DF, 'print(df.sum(axis=____)["P1"])'), '1', [], '행 방향(가로) 합은 `axis=1`이에요.', '각 행의 합을 구해 P1 행의 합 `259`가 출력되도록 빈칸에 들어갈 숫자를 쓰시오.', expect='259')
    M.blank(S, 'p4bl4', lines(DF, 'print(df.____["P2", "타입A"])'), 'loc', [], '이름으로 고를 때는 `loc`이에요.', '출력 결과가 `89`가 되도록 빈칸에 들어갈 속성 이름을 쓰시오. (행·열 **이름**으로 선택)', expect='89')
    M.blank(S, 'p4bl5', lines(DF, 'print(df.____[1, 0])'), 'iloc', [], '번호로 고를 때는 `iloc`이에요.', '출력 결과가 `89`가 되도록 빈칸에 들어갈 속성 이름을 쓰시오. (행·열 **번호**로 선택)', expect='89')
    M.blank(S, 'p4bl6', lines(NP, 'a = np.____((2, 2))', 'print(a)'), 'ones', ['np.ones'], '`np.ones(형태)`는 1로 채운 실수 배열이에요.', '출력 결과가 다음과 같도록 빈칸에 들어갈 NumPy 함수 이름을 쓰시오.\n\n```\n[[1. 1.]\n [1. 1.]]\n```', expect='[[1. 1.]\n [1. 1.]]')
    M.odd(S, 'p4odd0', ['import numpy as np; print(np.arange(3).size)', 'import numpy as np; print(np.zeros((1, 3)).size)', 'import numpy as np; print(np.array([[1, 2, 3]]).size)',
                        'import numpy as np; print(np.ones((3, 1)).size)', 'import numpy as np; print(np.ones((3, 1)).ndim)'], '나머지는 원소가 3개(size 3)이고, `ndim`은 차원 수라 2예요.')
    M.err1(S, 'p4err0', ['import numpy as np; print(np.arange(6).reshape(2, 3))', 'import numpy as np; print(np.arange(6).reshape(3, 2))', 'import numpy as np; print(np.arange(6).reshape(6, 1))',
                         'import numpy as np; print(np.arange(6).reshape(4, 2))', 'import numpy as np; print(np.arange(6).reshape(1, 6))'], 'reshape는 원소 수(6)가 같아야 해요. 4×2 = 8이라 안 돼요.')


def build():
    M = Maker()
    lec1(M)
    lec2(M)
    lec3(M)
    lec4(M)
    return {}, M.items


if __name__ == '__main__':
    import collections
    its = build()[1]
    print(len(its), collections.Counter(i['s'] for i in its), collections.Counter(i['t'] for i in its))
