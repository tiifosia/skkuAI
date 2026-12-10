#!/usr/bin/env python3
"""계산 문제 — 숫자를 바꿔 가며 만들고, 정답은 분수(Fraction)로 정확히 계산한다.

  12주차: MAE·MSE, 경사하강법 한 걸음, 함수의 최솟값, 거리, 선형 모델 예측·손실, gradient
  13주차: 이미지 데이터의 원소(정수 값) 개수

gen.py 가 불러 쓴다. build() -> (새 범위 dict, 문제 list). 범위(ml3, nlp)는 src/*.txt 에 이미 있다.
"""
import random
from fractions import Fraction as Fr


def num(x):
    """분수를 사람이 쓰는 숫자 글자로. 유한소수가 아니면 오류 (문제를 그렇게 만들지 않는다)."""
    x = Fr(x)
    if x.denominator == 1:
        return str(x.numerator)
    d = x.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    if d != 1:
        raise ValueError('유한소수가 아님: %s' % x)
    s = '%.10f' % float(x)
    return s.rstrip('0').rstrip('.')


def finite(x):
    d = Fr(x).denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def signed(x):
    """수식 안에서 음수는 괄호로 (예: 2 − 0.1 × (−4))"""
    s = num(x)
    return '(' + s.replace('-', '−') + ')' if x < 0 else s


def show(x):
    return num(x).replace('-', '−')


def accepts(x):
    """숫자 답의 다른 표기 (분수, 소수 둘 다)"""
    x = Fr(x)
    out = []
    if x.denominator != 1:
        out.append('%d/%d' % (x.numerator, x.denominator))
    return out


def sa(items, iid, sec, q, ans, ex, box=None):
    it = {'id': iid, 's': sec, 't': 'sa', 'q': q, 'a': num(ans), 'j': 'num', 'ex': ex}
    acc = accepts(ans)
    if acc:
        it['acc'] = acc
    if box:
        it['box'] = box
    items.append(it)


def mc(items, iid, sec, q, right, wrong, ex, rng, box=None):
    """right: 정답 글자, wrong: 오답 후보 글자들 (중복·정답과 같은 것은 버린다)"""
    seen = {right}
    ws = []
    for w in wrong:
        if w not in seen:
            seen.add(w)
            ws.append(w)
    if len(ws) < 4:
        raise ValueError('%s 오답 보기가 4개 미만: %r' % (iid, ws))
    ws = ws[:4]
    choices = ws + [right]
    rng.shuffle(choices)
    it = {'id': iid, 's': sec, 't': 'mc', 'q': q, 'c': choices, 'a': choices.index(right), 'ex': ex}
    if box:
        it['box'] = box
    items.append(it)


# ───────────── 12주차: MAE · MSE ─────────────
def mae_mse(items):
    rng = random.Random('calc-maemse')
    made = set()
    cases = [((3, 4), (2, 1))]  # 강의 예제
    while len(cases) < 34:
        m = rng.choice([2, 2, 3, 4, 4])
        pred = tuple(rng.randint(0, 9) for _ in range(m))
        true = tuple(rng.randint(0, 9) for _ in range(m))
        if all(p == t for p, t in zip(pred, true)):
            continue
        d = [p - t for p, t in zip(pred, true)]
        if not finite(Fr(sum(abs(x) for x in d), m)) or not finite(Fr(sum(x * x for x in d), m)):
            continue
        if (pred, true) in made:
            continue
        made.add((pred, true))
        cases.append((pred, true))
    for i, (pred, true) in enumerate(cases):
        m = len(pred)
        d = [p - t for p, t in zip(pred, true)]
        sab = sum(abs(x) for x in d)
        ssq = sum(x * x for x in d)
        mae, mse = Fr(sab, m), Fr(ssq, m)
        box = ['예측값 H(x): ' + ', '.join(map(str, pred)), '참값 y: ' + ', '.join(map(str, true))]
        abs_terms = ' + '.join('|%d − %d|' % (p, t) for p, t in zip(pred, true))
        sq_terms = ' + '.join('(%d − %d)²' % (p, t) for p, t in zip(pred, true))
        ex_mae = 'MAE = (1/m)Σ|H(xi) − yi| = (%s) / %d = %d / %d = **%s**' % (abs_terms, m, sab, m, show(mae))
        ex_mse = 'MSE = (1/m)Σ(H(xi) − yi)² = (%s) / %d = %d / %d = **%s**' % (sq_terms, m, ssq, m, show(mse))
        kind = i % 3
        if kind == 0 or i == 0:
            sa(items, 'cmae%02d' % i, 'ml3', '다음 예측값과 참값으로 MAE(평균절대오차)를 구하시오.', mae,
               ex_mae + '\n\n차이의 **절댓값**을 더한 뒤 데이터 개수 m = %d로 나눠요.' % m, box)
        if kind == 1 or i == 0:
            sa(items, 'cmse%02d' % i, 'ml3', '다음 예측값과 참값으로 MSE(평균제곱오차)를 구하시오.', mse,
               ex_mse + '\n\n차이를 **제곱**해서 더한 뒤 데이터 개수 m = %d로 나눠요.' % m, box)
        if kind == 2 or i == 0:
            def fmt(a, b):
                return 'MAE %s, MSE %s' % (show(a), show(b)) if finite(a) and finite(b) else None
            wrong = [fmt(Fr(sab), Fr(ssq)),            # 평균을 안 냄
                     fmt(mse, mae),                    # 서로 바뀜
                     fmt(mae, Fr(sum(d), m) ** 2),     # 제곱의 평균 대신 평균의 제곱
                     fmt(Fr(abs(sum(d)), m), mse),     # 절댓값 없이 더함
                     fmt(mae, mae * mae),
                     fmt(mae, mse + 1), fmt(mae + 1, mse), fmt(mae + Fr(1, 2), mse + 2)]
            wrong = [w for w in wrong if w]
            mc(items, 'cmm%02d' % i, 'ml3', '다음 예측값과 참값으로 구한 MAE와 MSE를 바르게 짝지은 것은?', fmt(mae, mse), wrong,
               ex_mae + '\n\n' + ex_mse, random.Random('cmm%d' % i), box)


# ───────────── 12주차: 경사하강법 한 걸음 ─────────────
def gd(items):
    hs = [Fr(1, 10), Fr(2, 10), Fr(1, 4), Fr(3, 10), Fr(4, 10), Fr(1, 20)]
    xs = [2, 3, 4, 5, 1, -1, -2, -3, 6, 10]
    rng = random.Random('calc-gd')
    rest = [(x, h) for x in xs for h in hs]
    rng.shuffle(rest)
    combos = [(2, Fr(1, 10))] + rest
    used = set()
    n = 0
    for x1, h in combos:
        if (x1, h) in used:
            continue
        used.add((x1, h))
        if n >= 30:
            break
        g1 = 2 * x1
        x2 = x1 - h * g1
        x3 = x2 - h * 2 * x2
        step1 = 'x2 = x1 − h × f′(x1) = %s − %s × %s = **%s**' % (show(x1), num(h), signed(Fr(g1)), show(x2))
        step2 = 'x3 = x2 − h × f′(x2) = %s − %s × %s = **%s**' % (show(x2), num(h), signed(2 * x2), show(x3))
        head = 'f(x) = x² 이므로 f′(x) = 2x예요.\n\n'
        q0 = 'y = x²에 경사하강법 x(n+1) = x(n) − h × f′(x(n))을 적용한다. x1 = %s, 학습률 h = %s일 때 ' % (show(x1), num(h))
        if n % 3 == 0:
            sa(items, 'cgd2_%02d' % n, 'ml3', q0 + 'x2를 구하시오.', x2, head + step1)
        elif n % 3 == 1:
            sa(items, 'cgd3_%02d' % n, 'ml3', q0 + 'x3을 구하시오.', x3, head + step1 + '\n\n' + step2)
        else:
            wrong = [show(x1 + h * g1),              # 더함
                     show(x1 - h * x1),              # 미분을 x로
                     show(x1 - g1),                  # h를 빼먹음
                     show(x1 - h),                   # 기울기를 빼먹음
                     show(x3), show(-x2), show(x2 + 1)]
            mc(items, 'cgdm_%02d' % n, 'ml3', q0 + 'x2로 옳은 것은?', show(x2), wrong,
               head + step1 + '\n\n경사 **하강**이라 기울기에 h를 곱해 **빼요**.', random.Random('cgdm%d' % n))
        n += 1
    # y = x² + 4x + 2 (강의 예제 함수)
    for j, (x1, h) in enumerate([(0, Fr(1, 10)), (1, Fr(1, 10)), (2, Fr(1, 4)), (-4, Fr(1, 10)), (0, Fr(1, 4)), (3, Fr(1, 5))]):
        g = 2 * x1 + 4
        x2 = x1 - h * g
        sa(items, 'cgdq_%d' % j, 'ml3',
           'y = x² + 4x + 2에 경사하강법 x(n+1) = x(n) − h × f′(x(n))을 한 번 적용한다. x1 = %s, 학습률 h = %s일 때 x2를 구하시오.' % (show(x1), num(h)),
           x2, 'f′(x) = 2x + 4 → f′(%s) = %s\n\nx2 = %s − %s × %s = **%s** (최솟값이 있는 x = −2 쪽으로 다가가요)' % (show(x1), show(g), show(x1), num(h), signed(Fr(g)), show(x2)))


# ───────────── 12주차: 함수의 최솟값 ─────────────
def minimum(items):
    cases = [(4, 2), (-6, 5), (2, 3), (-4, 1), (8, 10), (-2, -3), (6, 0), (-10, 30), (10, 20), (-8, 7)]
    for i, (b, c) in enumerate(cases):
        xc = Fr(-b, 2)
        ymin = xc * xc + b * xc + c
        f = 'y = x² %s %dx %s %d' % ('+' if b > 0 else '−', abs(b), '+' if c >= 0 else '−', abs(c))
        f = f.replace(' + 0', '').replace(' 1x', ' x')
        ex = '① 미분: y′ = 2x %s %d\n\n② 임계점: 2x %s %d = 0 → x = %s\n\n③ 최솟값: y(%s) = **%s**' % (
            '+' if b > 0 else '−', abs(b), '+' if b > 0 else '−', abs(b), show(xc), show(xc), show(ymin))
        if i % 2 == 0:
            sa(items, 'cmin%d' % i, 'ml3', '%s의 최솟값을 구하시오.' % f, ymin, ex)
        else:
            sa(items, 'ccp%d' % i, 'ml3', '%s의 임계점(y′ = 0이 되는 x)을 구하시오.' % f, xc, ex)


# ───────────── 12주차: 거리 ─────────────
def distance(items):
    trip = [(3, 4, 5), (4, 3, 5), (6, 8, 10), (5, 12, 13), (8, 6, 10), (12, 5, 13), (8, 15, 17), (9, 12, 15)]
    rng = random.Random('calc-dist')
    for i, (dx, dy, d) in enumerate(trip):
        x1, y1 = rng.randint(-3, 6), rng.randint(-3, 6)
        sx, sy = rng.choice([1, -1]), rng.choice([1, -1])
        x2, y2 = x1 + sx * dx, y1 + sy * dy
        p = '(%s, %s)' % (show(x1), show(y1))
        q = '(%s, %s)' % (show(x2), show(y2))
        sa(items, 'cdist%d' % i, 'ml3', '2차원 평면의 두 점 P%s, Q%s 사이의 거리 d(P, Q)를 구하시오.' % (p, q), d,
           '√((%s − %s)² + (%s − %s)²) = √(%d + %d) = √%d = **%d**' % (show(x1), signed(Fr(x2)), show(y1), signed(Fr(y2)), dx * dx, dy * dy, d * d, d))
    for i, (a, b) in enumerate([(2, 5), (-3, 4), (7, -1), (-6, -2)]):
        sa(items, 'cd1_%d' % i, 'ml3', '1차원 수직선 위의 두 점 P = %s, Q = %s 사이의 거리 d(P, Q)를 구하시오.' % (show(a), show(b)), abs(a - b),
           '|%s − %s| = **%d** (거리는 항상 0 이상이에요)' % (show(b), signed(Fr(a)), abs(a - b)))


# ───────────── 12주차: 선형 모델 예측과 손실 ─────────────
def linear(items):
    rng = random.Random('calc-lin')
    for i in range(8):
        W = rng.choice([2, 3, 4, 5, Fr(1, 2), Fr(5, 2), -2, 10])
        b = rng.choice([0, 1, 3, 5, -4, 10, 20])
        x = rng.choice([2, 3, 4, 6, 9, 10])
        y = W * x + b
        sa(items, 'clin%d' % i, 'ml3', '학습된 선형 회귀 모델 H(x) = %sx %s %d에서 x = %d일 때의 예측값을 구하시오.' % (show(W), '+' if b >= 0 else '−', abs(b), x),
           y, 'H(%d) = %s × %d %s %d = **%s**' % (x, show(W), x, '+' if b >= 0 else '−', abs(b), show(y)))
    # 강의 데이터 (3, 40), (5, 50), (7, 70) 에서 L(a, b)
    data = [(3, 40), (5, 50), (7, 70)]
    n = 0
    for a in [5, 10, 6, 8, 7, 4]:
        for b in [10, 15, 20, 25, 5, 0, 30]:
            s = sum((a * x + b - y) ** 2 for x, y in data)
            if s % 3 or n >= 6:
                continue
            L = Fr(s, 3)
            terms = ' + '.join('(%d·%d + %d − %d)²' % (a, x, b, y) for x, y in data)
            vals = ' + '.join('%s' % signed(Fr(a * x + b - y)) + '²' for x, y in data)
            sa(items, 'closs%d' % n, 'ml3',
               '데이터 (3, 40), (5, 50), (7, 70)에 모델 H(x) = ax + b를 쓴다. a = %d, b = %d일 때 손실 L(a, b) = (1/3)Σ(H(xi) − yi)²의 값을 구하시오.' % (a, b),
               L, 'L = (1/3)(%s)\n\n= (1/3)(%s) = %d / 3 = **%s**' % (terms, vals, s, show(L)))
            n += 1


# ───────────── 12주차: gradient ─────────────
def gradient(items):
    pts = [(1, 1), (2, -1), (-1, 3), (0, 2), (3, 0), (-2, -2), (1, -3), (4, 1)]
    for i, (a, b) in enumerate(pts):
        vec = lambda x, y: '(%s, %s)' % (show(x), show(y))
        right = vec(-2 * a, -2 * b)
        wrong = [vec(2 * a, 2 * b), vec(-a, -b), vec(a, b), vec(-2 * b, -2 * a), vec(2 * a, -2 * b), vec(-2 * a, 2 * b), vec(0, 0)]
        mc(items, 'cgrad%d' % i, 'ml3', 'f(x, y) = x² + y²에서 점 (%s, %s)의 경사하강 방향(−∇f)으로 옳은 것은?' % (show(a), show(b)),
           right, wrong, '∇f = (2x, 2y) → (%s, %s)에서 %s. 경사하강은 그 반대 방향 −∇f = **%s**예요.' % (show(a), show(b), vec(2 * a, 2 * b), right),
           random.Random('cgrad%d' % i))


# ───────────── 13주차: 이미지 데이터 ─────────────
def image(items):
    cases = [(8, 8, 3), (28, 28, 1), (32, 32, 3), (4, 4, 1), (2, 2, 1), (10, 10, 3), (16, 16, 1), (64, 64, 3),
             (5, 4, 3), (100, 50, 1), (6, 8, 3), (224, 224, 3), (20, 10, 1), (12, 12, 3), (1280, 800, 3), (1280, 800, 1)]
    for i, (w, h, ch) in enumerate(cases):
        total = w * h * ch
        kind = '컬러(RGB)' if ch == 3 else '흑백(Gray)'
        ex = '%s 이미지는 %d채널이에요. 원소 수 = 가로 × 세로 × 채널 = %d × %d × %d = **%s**' % (kind, ch, w, h, ch, format(total, ','))
        if ch == 3:
            ex += '\n\n(픽셀 수 %s개에 R·G·B 값이 하나씩 있어요. 각 값은 0~255의 정수예요.)' % format(w * h, ',')
        else:
            ex += '\n\n(흑백은 픽셀마다 명도 값 하나, 0~255의 정수예요.)'
        q = '%d×%d 픽셀 %s 이미지를 벡터로 펼치면 원소(정수 값)는 모두 몇 개인지 쓰시오.' % (w, h, kind)
        if i % 2 == 0:
            sa(items, 'cimg%02d' % i, 'nlp', q, total, ex)
        else:
            wrong = [format(w * h, ','), format(w * h * 3 if ch == 1 else w * h, ','), format(w * h * 8, ','),
                     format((w + h) * ch, ','), format(w * h * 255, ','), format(w * h * 4, ','), format(total * 2, ',')]
            mc(items, 'cimgm%02d' % i, 'nlp', '%d×%d 픽셀 %s 이미지 한 장을 벡터로 펼쳤을 때 원소(정수 값)의 개수는?' % (w, h, kind),
               format(total, ','), wrong, ex, random.Random('cimgm%d' % i))


def build():
    items = []
    mae_mse(items)
    gd(items)
    minimum(items)
    distance(items)
    linear(items)
    gradient(items)
    image(items)
    return {}, items


if __name__ == '__main__':
    for it in build()[1]:
        print(it['id'], it['q'][:60], '→', it.get('a') if it['t'] == 'sa' else it['c'][it['a']])
