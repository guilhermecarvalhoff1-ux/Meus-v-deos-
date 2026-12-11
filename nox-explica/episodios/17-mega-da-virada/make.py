import math, random, subprocess, sys, json
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from nox import nox

W, H, FPS = 1080, 1920, 30
import os as _o
FB = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', '..', 'fonts', 'Poppins-Bold.ttf')
GOLD = (255, 196, 40)
WHITE = (255, 255, 255)
_f = {}
def font(sz):
    if sz not in _f: _f[sz] = ImageFont.truetype(FB, sz)
    return _f[sz]

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def eout(t): t = clamp(t); return 1 - (1 - t) ** 3
def lerp(a, b, t): return a + (b - a) * t



# ---------------- roteiro (falas exatas) e tempos ----------------
RED = (235, 80, 80)
GREEN = (90, 210, 130)
SCENES = [
    dict(min=5.0, hl=[('MEGA DA VIRADA: R$ 1 BILHÃO', GOLD), ('CHANCE: 1 EM 50 MILHÕES', WHITE)],
         caps=[('A *MEGA DA *VIRADA', 0), ('PODE PAGAR', 0), ('*1 *BILHÃO DE REAIS.', 0), ('A CHANCE DE GANHAR?', 0), ('UMA EM *50 *MILHÕES,', 0), ('PORRA.', 0)]),
    dict(min=5.0, hl=[('6 NÚMEROS DE 60', GOLD)],
         caps=[('APOSTA MÍNIMA:', 0), ('*6 *REAIS.', 0), ('O SORTEIO É DIA', 0), ('*PRIMEIRO DE *JANEIRO,', 0), ('ÀS *11 DA MANHÃ.', 0)]),
    dict(min=5.0, hl=[('UMA POR DIA = 137 MIL ANOS', GOLD)],
         caps=[('JOGANDO UMA', 0), ('APOSTA *POR *DIA,', 0), ('LEVARIA UNS', 0), ('*137 *MIL *ANOS', 0), ('PRA PASSAR POR TODAS', 0), ('AS *COMBINAÇÕES.', 0)]),
    dict(min=5.0, hl=[('NÃO CONFUNDIR', GOLD)],
         caps=[('*NÃO *CONFUNDIR:', 0), ('A MEGA DA VIRADA', 0), ('*NÃO *ACUMULA.', 0), ('SE NINGUÉM', 0), ('FIZER A *SENA,', 0), ('O PRÊMIO VAI', 0), ('PRA *QUINA.', 0)]),
    dict(min=4.0, hl=None, end_hold=1.0,
         caps=[('E SE NOX COMPRASSE', 0), ('TODAS AS COMBINAÇÕES?', 0), ('UNS *300 *MILHÕES...', 0), ('MAS EM *2025', 0.3), ('SEIS APOSTAS', 0), ('DIVIDIRAM O PRÊMIO:', 0), ('*181 *MILHÕES PRA CADA.', 0), ('PREJUÍZO DO CARALHO.', 0),
               ('ACHOU MAIS ALGUMA', 0), ('MERDA SEM SENTIDO POR AÍ?', 0), ('MANDA NOS *COMENTÁRIOS', 0), ('QUE *NOX EXPLICA.', 0)]),
]
WPS = 2.75  # palavras por segundo estimadas (sem voz nesta execução; eps com voz deram ~2,35 pal/s de fala corrida)

def schedule():
    """monta os tempos das falas e ajusta cada cena à duração da fala"""
    out = []; t0 = 0.0
    for si, sc in enumerate(SCENES):
        t = t0 + 0.3
        for c, pause in sc['caps']:
            t += pause
            n = len(c.split())
            dur = max(0.55, n / WPS)
            out.append((t, t + dur, c, si))
            t += dur + (0.22 if c.rstrip().endswith(('.', ':', '?')) else 0.04)
        t1 = max(t0 + sc['min'], t + (sc.get('end_hold', 0.5)))
        sc['t0'], sc['t1'] = t0, t1
        t0 = t1
    return out, t0
def schedule_from_file(path):
    """usa os tempos reais da narração: lista [{start,end,text}] na mesma ordem das legendas"""
    real = json.load(open(path)); out = []; k = 0
    for si, sc in enumerate(SCENES):
        first = None
        for c, _ in sc['caps']:
            a, b = real[k]['start'], real[k]['end']; k += 1
            out.append((a, b, c, si)); first = a if first is None else first
        sc['_first'] = first
    for si, sc in enumerate(SCENES):
        sc['t0'] = 0.0 if si == 0 else max(0.0, sc['_first'] - 0.3)
    for si, sc in enumerate(SCENES):
        sc['t1'] = SCENES[si + 1]['t0'] if si + 1 < len(SCENES) else [c for c in out if c[3] == si][-1][1] + sc.get('end_hold', 1.0)
    return out, SCENES[-1]['t1']

import os
CAPS, TOTAL = schedule_from_file('falas_tempos.json') if os.path.exists('falas_tempos.json') else schedule()

# ---------------- elementos visuais ----------------
@lru_cache(None)
def background(kind):
    y, x = np.mgrid[:H, :W]
    cy = H * 0.42
    d = np.sqrt((x - W / 2) ** 2 + (y - cy) ** 2) / H
    inner = np.array([48, 24, 70]) if kind == 'ring' else np.array([30, 22, 54])
    t = np.clip(d / 0.75, 0, 1)[..., None]
    bg = inner * (1 - t) + np.array([6, 5, 12]) * t
    im = Image.fromarray(bg.astype('uint8')).convert('RGBA')
    # estrelas discretas
    dr = ImageDraw.Draw(im); r = random.Random(3 if kind == 'ring' else 7)
    for i in range(140):
        sx, sy, s = r.uniform(0, W), r.uniform(0, H), r.uniform(1, 2.6)
        dr.ellipse([sx - s, sy - s, sx + s, sy + s], fill=(255, 235, 200, int(r.uniform(40, 140))))
    return im

@lru_cache(None)
def ring(radius):
    S = int(radius * 2 + 400)
    L = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    c = S / 2
    d.ellipse([c - radius, c - radius, c + radius, c + radius], outline=GOLD + (230,), width=60)
    G = L.filter(ImageFilter.GaussianBlur(40))
    L2 = Image.new('RGBA', (S, S), (0, 0, 0, 0)); ImageDraw.Draw(L2).ellipse([c - radius, c - radius, c + radius, c + radius], outline=(255, 205, 70, 255), width=12)
    G.alpha_composite(L2.filter(ImageFilter.GaussianBlur(1.2)))
    return G

def particles(img, t, n=60, seed=1, cx=W / 2, cy=H * .42, rmin=380, rmax=620):
    d = ImageDraw.Draw(img); r = random.Random(seed)
    for i in range(n):
        a = r.uniform(0, 6.28) + t * r.uniform(-.05, .05); rr = r.uniform(rmin, rmax) + math.sin(t * .7 + i) * 8
        px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr * .95 - (t * r.uniform(4, 12)) % 40
        s = r.uniform(2, 5); al = int(r.uniform(90, 220) * (.6 + .4 * math.sin(t * 2 + i)))
        d.ellipse([px - s, py - s, px + s, py + s], fill=(255, 205, 100, max(0, al)))

def paste_nox(img, cx, top, scale, eye_open=1.0, arms='none', tilt=0.0, look=0):
    q = round(eye_open * 20) / 20
    spr = nox(q, arms, int(look))
    w, h = int(spr.width * scale), int(spr.height * scale)
    s2 = spr.resize((w, h), Image.LANCZOS)
    if abs(tilt) > 0.05:
        s2 = s2.rotate(tilt, resample=Image.BICUBIC, expand=True, center=(w / 2, h * .38))
    img.alpha_composite(s2, (int(cx - s2.width / 2), int(top - (s2.height - h) / 2)))

def sun(img, x, y, r, alpha=1.0):
    g = Image.new('RGBA', (int(r * 6), int(r * 6)), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    c = r * 3
    d.ellipse([c - r * 1.9, c - r * 1.9, c + r * 1.9, c + r * 1.9], fill=(255, 190, 60, int(120 * alpha)))
    g = g.filter(ImageFilter.GaussianBlur(r * .6))
    d = ImageDraw.Draw(g)
    d.ellipse([c - r, c - r, c + r, c + r], fill=(255, 214, 90, int(255 * alpha)))
    d.ellipse([c - r * .62, c - r * .62, c + r * .62, c + r * .62], fill=(255, 244, 200, int(255 * alpha)))
    img.alpha_composite(g, (int(x - c), int(y - c)))

@lru_cache(None)
def venus_tex(r):
    """textura de nuvens de Vênus (faixas amareladas) numa esfera"""
    y, x = np.mgrid[-r:r, -r:r].astype(float)
    rr = np.sqrt(x ** 2 + y ** 2) / r
    inside = rr <= 1
    z = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    shade = np.clip(0.35 + 0.75 * (-0.45 * x / r - 0.35 * y / r + 0.82 * z), 0, 1)
    band = 0.5 + 0.5 * np.sin(y / r * 9 + np.sin(x / r * 3) * 1.2)
    base = np.stack([228 - 30 * band, 186 - 34 * band, 112 - 40 * band], -1) * shade[..., None]
    a = (inside * 255).astype('uint8')
    im = np.dstack([np.clip(base, 0, 255).astype('uint8'), a])
    return Image.fromarray(im, 'RGBA')

def venus(img, x, y, r, rot=None, marker=True):
    tex = venus_tex(int(r))
    img.alpha_composite(tex, (int(x - r), int(y - r)))
    d = ImageDraw.Draw(img)
    if rot is not None and marker:
        # marca na superfície (faixa vertical), visível só na face da frente
        ph = (-rot) % (2 * math.pi)   # rotação retrógrada: marca anda da direita para a esquerda
        if math.cos(ph) > 0:
            mx = x + r * math.sin(ph) * .92
            wdt = max(6, 26 * math.cos(ph))
            hh = r * .55
            d.rounded_rectangle([mx - wdt / 2, y - hh, mx + wdt / 2, y + hh], radius=wdt / 2, fill=(196, 48, 40, 235))
    # brilho atmosférico
    g = Image.new('RGBA', (int(r * 3), int(r * 3)), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([r * .45, r * .45, r * 2.55, r * 2.55], outline=(255, 220, 160, 120), width=int(max(4, r * .08)))
    g = g.filter(ImageFilter.GaussianBlur(max(3, r * .06)))
    img.alpha_composite(g, (int(x - r * 1.5), int(y - r * 1.5)))

def arrow_head(d, x, y, ang, s, col):
    p = [(x + math.cos(ang) * s, y + math.sin(ang) * s),
         (x + math.cos(ang + 2.5) * s * .8, y + math.sin(ang + 2.5) * s * .8),
         (x + math.cos(ang - 2.5) * s * .8, y + math.sin(ang - 2.5) * s * .8)]
    d.polygon(p, fill=col)

# ---------------- textos ----------------
def draw_text_line(img, cx, y, parts, sz, alpha=1.0, stroke=6):
    """parts: [(texto, cor)] numa linha centralizada"""
    f = font(sz); sp = f.getlength(' ')
    widths = [f.getlength(t) for t, _ in parts]
    total = sum(widths) + sp * (len(parts) - 1)
    L = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    x = cx - total / 2
    for (t, c), w in zip(parts, widths):
        d.text((x + 4, y + 6), t, font=f, fill=(0, 0, 0, int(140 * alpha)))
        d.text((x, y), t, font=f, fill=c + (int(255 * alpha),), stroke_width=stroke, stroke_fill=(12, 8, 18, int(255 * alpha)))
        x += w + sp
    img.alpha_composite(L)

def caption(img, text, alpha, pop, y=1660):
    words = text.split()
    parts = [(w.replace('*', ''), GOLD if w.startswith('*') else WHITE) for w in words]
    sz = int(64 * pop)
    f = font(sz)
    # quebra em no máximo 2 linhas
    lines = [parts]
    if f.getlength(' '.join(p[0] for p in parts)) > W - 160:
        best = None
        for k in range(1, len(parts)):
            a, b = parts[:k], parts[k:]
            m = max(f.getlength(' '.join(p[0] for p in a)), f.getlength(' '.join(p[0] for p in b)))
            if best is None or m < best[0]: best = (m, a, b)
        lines = [best[1], best[2]]
    lh = sz * 1.22
    y0 = y - lh * len(lines) / 2
    for i, ln in enumerate(lines):
        draw_text_line(img, W / 2, y0 + i * lh, ln, sz, alpha)

def headline(img, lines, t_in, t):
    a = clamp((t - t_in) / .35)
    if a <= 0: return
    dy = (1 - eout((t - t_in) / .45)) * 30
    for i, (s, c) in enumerate(lines):
        sz = 76
        while font(sz).getlength(s) > W - 100: sz -= 2
        draw_text_line(img, W / 2, 210 + i * 92 + dy, [(s, c)], sz, a, 7)
# ---------------- cenas ----------------
def caps_of(si): return [c for c in CAPS if c[3] == si]
def ctimes(si): T0 = SCENES[si]['t0']; return [c[0] - T0 for c in caps_of(si)]
STONE = (214, 186, 132); STONE_D = (166, 138, 92); PURP = (52, 42, 84)

def layer(img, fn, a):
    """desenha fn(d, al) numa camada e compõe com transparência a"""
    if a <= 0: return
    L = Image.new('RGBA', img.size, (0, 0, 0, 0)); fn(ImageDraw.Draw(L), int(255 * a)); img.alpha_composite(L)

def nota(img, x, y, s, a):
    def f(d, al):
        d.ellipse([x - 22 * s, y + 10 * s, x + 14 * s, y + 38 * s], fill=GOLD + (al,))
        d.rectangle([x + 8 * s, y - 50 * s, x + 14 * s, y + 24 * s], fill=GOLD + (al,))
        d.polygon([(x + 14 * s, y - 50 * s), (x + 44 * s, y - 30 * s), (x + 14 * s, y - 26 * s)], fill=GOLD + (al,))
    layer(img, f, a)

def microfone(img, x, y, s, a, t):
    def f(d, al):
        d.rounded_rectangle([x - 60 * s, y - 200 * s, x + 60 * s, y], radius=int(60 * s), fill=(60, 60, 70, al))
        for k in range(5): d.line([(x - 50 * s, y - 170 * s + k * 30 * s), (x + 50 * s, y - 170 * s + k * 30 * s)], fill=(100, 100, 115, al), width=max(1, int(4 * s)))
        d.arc([x - 100 * s, y - 120 * s, x + 100 * s, y + 60 * s], 0, 180, fill=(200, 200, 210, al), width=max(2, int(10 * s)))
        d.line([(x, y + 60 * s), (x, y + 160 * s)], fill=(200, 200, 210, al), width=max(2, int(10 * s)))
        d.rectangle([x - 80 * s, y + 160 * s, x + 80 * s, y + 175 * s], fill=(200, 200, 210, al))
    layer(img, f, a)
    for k in range(3):
        q = (t * .6 + k / 3) % 1
        nota(img, x + 150 * s + 40 * math.sin(t * 2 + k), y - 120 * s - q * 260 * s, s, a * (1 - q))

def fonte(img, txt, a=1.0):
    draw_text_line(img, W / 2, 1860, [('Fonte: ' + txt, (170, 160, 200))], 26, a * .9, 3)

def card(img, x, y, w, h, col, a):
    layer(img, lambda d, al: d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=28, fill=(30, 24, 54, int(230 * a)), outline=col + (al,), width=6), a)


def calendario(img, x, y, top, big, col, a):
    card(img, x, y, 360, 230, col, a)
    draw_text_line(img, x, y - 90, [(top, WHITE)], 40, a, 4)
    sz = 50
    while font(sz).getlength(big) > 320: sz -= 2
    draw_text_line(img, x, y - 10, [(big, col)], sz, a, 5)


def carimbo(img, x, y, txt, col, sz, ang, a):
    if a <= 0: return
    f = font(sz); w = int(f.getlength(txt)) + 70; h = int(sz * 1.6)
    L = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([4, 4, w - 4, h - 4], radius=16, outline=col + (int(255 * a),), width=9)
    d.text((35, h * .14), txt, font=f, fill=col + (int(255 * a),))
    sc = 1 + .5 * (1 - eout(a))
    L = L.resize((int(w * sc), int(h * sc)), Image.LANCZOS).rotate(ang, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))




# ---------------- desenhos do tema (diagramas genéricos, sem fotos nem logos) ----------------
BLUE = (110, 170, 255)
LILAC = (200, 190, 230)
MONEY = (70, 160, 100); MONEY_D = (40, 110, 70)
BALL = (245, 240, 230)

def sprite(w, h, fn, a, x, y, ang=0, sc=1.0):
    if a <= 0: return
    L = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); fn(ImageDraw.Draw(L), int(255 * a), L)
    if sc != 1.0: L = L.resize((max(2, int(L.width * sc)), max(2, int(L.height * sc))), Image.LANCZOS)
    if abs(ang) > .05: L = L.rotate(ang, resample=Image.BICUBIC, expand=True)
    return L

def put(img, L, x, y):
    if L is not None: img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

def xis(img, x, y, s, a, col=RED):
    layer(img, lambda d, al: (d.line([(x - s, y - s), (x + s, y + s)], fill=col + (al,), width=14), d.line([(x - s, y + s), (x + s, y - s)], fill=col + (al,), width=14)), a)

def check(img, x, y, s, a, col=GREEN):
    layer(img, lambda d, al: d.line([(x - s, y), (x - s * .3, y + s * .7), (x + s, y - s * .8)], fill=col + (al,), width=14, joint='curve'), a)

def bola(img, x, y, r, n, a, col=BALL, txt=(30, 24, 54)):
    """bolinha de sorteio com número"""
    if a <= 0: return
    S = int(r * 2 + 20)
    def f(d, al, L):
        c = S / 2
        d.ellipse([c - r, c - r, c + r, c + r], fill=col + (al,), outline=GOLD + (al,), width=max(2, int(r * .1)))
        d.ellipse([c - r * .55, c - r * .7, c - r * .1, c - r * .35], fill=(255, 255, 255, int(al * .7)))
        s = str(n); ff = font(int(r * .95)); tw = ff.getlength(s)
        d.text((c - tw / 2, c - r * .62), s, font=ff, fill=txt + (al,))
    put(img, sprite(S, S, f, a, x, y), x, y)

def notas(img, x, y, s, a, t, n=5):
    """pilha de cédulas genéricas (sem desenho de cédula real)"""
    if a <= 0: return
    def f(d, al, L):
        for k in range(n):
            yy = 200 - k * 34
            d.rounded_rectangle([20, yy, 300, yy + 120], radius=12, fill=MONEY + (al,), outline=MONEY_D + (al,), width=5)
            d.ellipse([130, yy + 30, 190, yy + 90], outline=(200, 240, 200, al), width=5)
            d.text((40, yy + 10), 'R$', font=font(30), fill=(220, 250, 220, al))
    put(img, sprite(320, 340, f, a, x, y + 4 * math.sin(t * 2), 0, s), x, y)

def bilhete(img, x, y, s, a, ang=0):
    """volante genérico com 6 marcações"""
    def f(d, al, L):
        d.rounded_rectangle([10, 10, 250, 330], radius=14, fill=(250, 246, 236, al), outline=GOLD + (al,), width=5)
        for i in range(60):
            cx, cy = 40 + (i % 6) * 36, 50 + (i // 6) * 28
            mark = i in (4, 15, 22, 37, 41, 58)
            d.rectangle([cx - 12, cy - 9, cx + 12, cy + 9], outline=(120, 110, 150, al), width=2, fill=((40, 30, 70, al) if mark else None))
    put(img, sprite(260, 340, f, a, x, y, ang, s), x, y)

def volante(img, x0, y0, a, marks, cell=74):
    """grade 6x10 com os números 1–60; marks = quantos dos 6 números já foram marcados"""
    if a <= 0: return
    chosen = [5, 16, 23, 38, 42, 59]
    def f(d, al):
        d.rounded_rectangle([x0 - 20, y0 - 20, x0 + cell * 6 + 8, y0 + cell * 10 + 8], radius=22, fill=(30, 24, 54, int(230 * a)), outline=GOLD + (al,), width=5)
        for i in range(60):
            n = i + 1; cx, cy = x0 + (i % 6) * cell + cell / 2 - 6, y0 + (i // 6) * cell + cell / 2 - 6
            on = n in chosen[:marks]
            if on: d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=GOLD + (al,))
            else: d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], outline=(110, 100, 150, al), width=3)
            s = str(n); ff = font(26); tw = ff.getlength(s)
            d.text((cx - tw / 2, cy - 18), s, font=ff, fill=((30, 24, 54, al) if on else (210, 200, 235, al)))
    layer(img, f, a)

def ampulheta(img, x, y, s, a, t):
    def f(d, al, L):
        d.rectangle([20, 10, 180, 30], fill=GOLD + (al,)); d.rectangle([20, 290, 180, 310], fill=GOLD + (al,))
        d.polygon([(40, 30), (160, 30), (104, 160), (96, 160)], outline=(200, 220, 255, al), width=5)
        d.polygon([(96, 160), (104, 160), (160, 290), (40, 290)], outline=(200, 220, 255, al), width=5)
        q = (t * .25) % 1
        d.polygon([(40 + 56 * q, 30 + 130 * q), (160 - 56 * q, 30 + 130 * q), (104, 160), (96, 160)], fill=(255, 214, 120, al))
        d.polygon([(100 - 60 * q, 290 - 70 * q), (100 + 60 * q, 290 - 70 * q), (160, 290), (40, 290)], fill=(255, 214, 120, al))
        d.line([(100, 160), (100, 290 - 70 * q)], fill=(255, 214, 120, al), width=3)
    put(img, sprite(200, 320, f, a, x, y, 3 * math.sin(t * 1.5), s), x, y)

def seta(img, x0, y0, x1, y1, a, col=GOLD):
    if a <= 0: return
    L = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.line([(x0, y0), (x1, y1)], fill=col + (int(255 * a),), width=10)
    arrow_head(d, x1, y1, math.atan2(y1 - y0, x1 - x0), 30, col + (int(255 * a),))
    img.alpha_composite(L)

# ---------------- cenas ----------------
def scene1(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); img.alpha_composite(rg, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 70, 1, cy=1000, rmin=440, rmax=700)
    tt = ctimes(0)
    eo = clamp((t - .3) / .6) * (0.9 + .1 * math.sin(t * 5))
    sus = t > tt[4] - .2
    # esquerda: pilha de dinheiro + R$ 1 BI
    km = ease((t - (tt[1] - .2)) / .4)
    notas(img, 180, 680, .62, km, t)
    card(img, 190, 470, 280, 120, GOLD, ease((t - (tt[2] - .2)) / .4))
    draw_text_line(img, 190, 425, [('R$ 1 BI', GOLD)], 58, ease((t - (tt[2] - .2)) / .4), 5)
    # direita: volante + 1 em 50 milhões
    kb = ease((t - (tt[3] - .2)) / .4)
    bilhete(img, 900, 700, .6, kb, -6 + 2 * math.sin(t))
    kc = ease((t - (tt[4] - .2)) / .4)
    card(img, 880, 470, 290, 140, RED, kc)
    draw_text_line(img, 880, 408, [('1 EM', WHITE)], 34, kc, 3)
    draw_text_line(img, 880, 448, [('50.063.860', RED)], 44, kc, 4)
    paste_nox(img, W / 2, 600, 1.2, max(.05, eo * (1.15 if sus else 1)), 'none', -5 * ease((t - tt[5]) / .5))
    headline(img, SCENES[0]['hl'], .3, t)

def scene2(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(1)
    kv = ease((t - .1) / .5)
    marks = int(clamp((t - .3) / 1.8) * 6 + .001)
    volante(img, 80, 430, kv, marks)
    km = ease((t - (tt[1] - .2)) / .4)
    card(img, 810, 560, 400, 210, GOLD, km)
    draw_text_line(img, 810, 470, [('APOSTA MÍNIMA', WHITE)], 32, km, 3)
    draw_text_line(img, 810, 515, [('R$ 6', GOLD)], 70, km, 6)
    draw_text_line(img, 810, 600, [('(6 NÚMEROS)', LILAC)], 26, km, 2)
    kd = ease((t - (tt[3] - .2)) / .4)
    calendario(img, 810, 860, '1º JAN 2027', '11H DA MANHÃ', GREEN, kd)
    draw_text_line(img, 810, 905, [('SORTEIO', WHITE)], 30, kd, 3)
    for i, n in enumerate((5, 16, 23, 38, 42, 59)):
        bola(img, 130 + i * 82, 1290 + 10 * math.sin(t * 3 + i), 34, n, ease((t - (tt[4] - .2) - i * .08) / .3))
    paste_nox(img, 940, 1150, .38, 1.0, 'point', 0)
    fonte(img, 'Caixa via Folha de Pernambuco · SBT News', ease(t / .5))
    headline(img, SCENES[1]['hl'], .3, t)

def scene3(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(2)
    k0 = ease((t - .1) / .4)
    card(img, 540, 520, 820, 170, BLUE, k0)
    draw_text_line(img, 540, 450, [('50.063.860', GOLD), ('COMBINAÇÕES', WHITE)], 50, k0, 5)
    draw_text_line(img, 540, 520, [('(60 NÚMEROS, ESCOLHE 6)', LILAC)], 26, k0, 2)
    k1 = ease((t - (tt[1] - .2)) / .4)
    seta(img, 540, 620, 540, 730, k1)
    draw_text_line(img, 700, 650, [('÷ 365 DIAS', WHITE)], 38, k1, 4)
    ampulheta(img, 230, 1000, .9, ease((t - (tt[2] - .2)) / .4), t)
    k3 = ease((t - (tt[3] - .2)) / .4)
    anos = int(137067 * ease((t - (tt[3] - .2)) / 1.0))
    card(img, 620, 960, 560, 230, GOLD, k3)
    draw_text_line(img, 620, 870, [(f'{anos:,}'.replace(',', '.'), GOLD)], 84, k3, 6)
    draw_text_line(img, 620, 975, [('ANOS', WHITE)], 50, k3, 5)
    k4 = ease((t - (tt[4] - .2)) / .4)
    draw_text_line(img, 540, 1140, [('1 APOSTA POR DIA,', WHITE), ('SEM PULAR NENHUM', GOLD)], 34, k4, 3)
    paste_nox(img, 940, 1250, .34, 1.15 if t < tt[3] + .6 else 1.0, 'raise' if tt[3] - .3 < t < tt[4] + .3 else 'point', 0)
    fonte(img, 'conta: C(60,6) = 50.063.860 (Caixa/Band) ÷ 365,25', ease(t / .5))
    headline(img, SCENES[2]['hl'], .3, t)

def scene4(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(3)
    ka = ease((t - (tt[1] - .2)) / .4)
    card(img, 290, 560, 440, 230, RED, ka)
    draw_text_line(img, 290, 480, [('ACUMULA', WHITE)], 50, ka, 4)
    draw_text_line(img, 290, 545, [('PRO ANO QUE VEM', LILAC)], 28, ka, 3)
    xis(img, 290, 620, 32, ease((t - (tt[2] - .1)) / .3))
    kb = ease((t - (tt[3] - .2)) / .4)
    card(img, 790, 560, 440, 230, GREEN, kb)
    draw_text_line(img, 790, 480, [('DIVIDE NA', WHITE)], 44, kb, 4)
    draw_text_line(img, 790, 540, [('HORA', GREEN)], 46, kb, 4)
    check(img, 790, 625, 30, ease((t - (tt[5] - .1)) / .3))
    # fluxo sena -> quina
    k1 = ease((t - (tt[4] - .2)) / .4)
    for i in range(6): bola(img, 140 + i * 70, 860, 30, i + 1, k1, (190, 180, 210))
    draw_text_line(img, 330, 910, [('SENA (6): NINGUÉM', WHITE)], 30, k1, 3)
    xis(img, 330, 860, 50, k1 * ease((t - (tt[4] + .2)) / .3))
    k2 = ease((t - (tt[6] - .3)) / .4)
    seta(img, 330, 960, 330, 1080, k2)
    for i in range(5): bola(img, 190 + i * 70, 1140, 30, i + 1, k2)
    draw_text_line(img, 330, 1190, [('QUINA (5) LEVA', GOLD)], 34, k2, 4)
    paste_nox(img, 870, 1180, .38, 1.0, 'raise' if t < tt[2] + .4 else 'point', 0)
    fonte(img, 'Caixa via Band · Folha de Pernambuco', ease(t / .5))
    headline(img, SCENES[3]['hl'], .3, t)

def scene5(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); a = ease(t / .8)
    rr = rg.copy(); rr.putalpha(rr.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(rr, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 60, 5, cy=1000, rmin=440, rmax=700)
    tt = ctimes(4)
    out = 1 - ease((t - (tt[8] + .2)) / .4)
    kc = ease((t - (tt[2] - .2)) / .4) * out
    if kc > 0:
        card(img, 190, 470, 320, 260, RED, kc)
        draw_text_line(img, 190, 370, [('JOGAR TUDO', WHITE)], 30, kc, 3)
        draw_text_line(img, 190, 420, [('CUSTA', WHITE)], 30, kc, 3)
        draw_text_line(img, 190, 470, [('R$ 300 MI', RED)], 50, kc, 5)
    kg = ease((t - (tt[4] - .2)) / .4) * out
    if kg > 0:
        card(img, 885, 470, 320, 260, GREEN, kg)
        draw_text_line(img, 885, 370, [('2025: 6 APOSTAS', WHITE)], 26, kg, 3)
        draw_text_line(img, 885, 420, [('CADA UMA', WHITE)], 30, kg, 3)
        draw_text_line(img, 885, 470, [('R$ 181 MI', GREEN)], 50, ease((t - (tt[6] - .2)) / .4) * out, 5)
    kp = ease((t - (tt[7] - .1)) / .3) * out
    carimbo(img, W / 2, 230, 'PREJUÍZO', RED, 90, 6, kp)
    eo = lerp(.65, .45, ease((t - tt[8]) / 1.0))
    paste_nox(img, W / 2, 600, 1.2, eo, 'cross', -3 * ease((t - tt[8]) / 1))
    end = caps_of(4)[-1][0] - SCENES[4]['t0']
    if t > end:
        draw_text_line(img, W / 2, 200, [('NOX', GOLD), ('EXPLICA', WHITE)], 96, clamp((t - end) / .3), 8)
        draw_text_line(img, W / 2, 330, [('MANDA SUA DÚVIDA', WHITE)], 50, clamp((t - end - .4) / .3), 6)
    fonte(img, '2025: Caixa via NSC Total · Band · SBT News', kg)

FUNCS = [scene1, scene2, scene3, scene4, scene5]
def frame(T):
    si = max(i for i, s in enumerate(SCENES) if s['t0'] <= T + 1e-6)
    sc = SCENES[si]; t = T - sc['t0']; u = t / (sc['t1'] - sc['t0'])
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    FUNCS[si](img, t, u)
    # câmera: aproximação lenta e contínua
    z = 1 + 0.06 * ease(u) if si in (0, len(SCENES) - 1) else 1 + 0.035 * u
    if z > 1.001:
        cw, ch = W / z, H / z; x0 = (W - cw) / 2; y0 = (H * .5) - ch * .5
        img = img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    # legenda (fora do zoom)
    for (a, b, c, s) in CAPS:
        if a <= T < (b + 0.15 if (a, b, c, s) == CAPS[-1] else b):
            lt = T - a
            caption(img, c, clamp(lt / .1), 1 + .06 * (1 - eout(lt / .18)))
    # vinheta
    return img.convert('RGB')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        ts = [float(x) for x in sys.argv[2].split(',')]
        ims = [frame(t) for t in ts]
        sheet = Image.new('RGB', (360 * len(ims), 640))
        for i, im in enumerate(ims): sheet.paste(im.resize((360, 640)), (i * 360, 0))
        sheet.save('test.jpg'); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', 'nox_video.mp4'], stdin=subprocess.PIPE)
    n = int(TOTAL * FPS)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    json.dump([dict(start=a, end=b, text=c.replace('*', '')) for a, b, c, s in CAPS], open('caps.json', 'w'), ensure_ascii=False, indent=1)
