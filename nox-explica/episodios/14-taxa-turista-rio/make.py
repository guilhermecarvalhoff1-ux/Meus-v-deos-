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
    dict(min=5.0, hl=[('R$ 15 POR NOITE?', GOLD), ('A TAXA DO TURISTA NO RIO', WHITE)],
         caps=[('O *RIO QUER COBRAR', 0), ('*15 *REAIS POR NOITE', 0), ('DE QUEM DORME NA CIDADE.', 0), ('QUE PORRA É ESSA?', 0)]),
    dict(min=5.0, hl=[('O PROJETO', GOLD), ('O QUE DIZ O TEXTO', WHITE)],
         caps=[('É PROJETO NA *CÂMARA:', 0), ('*HOTEL E *APP DE ALUGUEL', 0), ('COBRARIAM DE QUEM', 0), ('NÃO MORA LÁ.', 0),
               ('FAMÍLIA DE *4,', 0), ('UMA *SEMANA:', 0), ('*420 *REAIS A MAIS,', 0), ('CARALHO.', 0)]),
    dict(min=5.0, hl=[('NÃO É SÓ NO RIO', GOLD)],
         caps=[('NEM É', 0), ('INVENÇÃO CARIOCA.', 0), ('*VENEZA COBRA', 0), ('ATÉ *10 *EUROS', 0), ('SÓ PRA PASSAR O DIA.', 0), ('*NORONHA:', 0), ('MAIS DE *100 POR DIA.', 0)]),
    dict(min=5.0, hl=[('NÃO CONFUNDIR', GOLD)],
         caps=[('*TAXA NÃO É *IMPOSTO:', 0), ('TEM QUE PAGAR', 0), ('SERVIÇO *ESPECÍFICO.', 0), ('*CONTRA:', 0), ('O *STF JÁ BARROU', 0), ('TAXA PRA LIMPAR RUA.', 0),
               ('A *FAVOR:', 0), ('QUEM *VISITA PAGA,', 0), ('NÃO O *MORADOR.', 0)]),
    dict(min=4.0, hl=None, end_hold=1.0,
         caps=[('PARECE TAXA', 0), ('DE *GRINGO...', 0), ('MAS *8 EM CADA *10', 0), ('TURISTAS DO RIO', 0), ('SÃO *BRASILEIROS.', 0), ('E ESSA MERDA', 0), ('NEM FOI *VOTADA.', 0),
               ('TEM OUTRA *TRETA', 0), ('PRA ENTENDER?', 0), ('MANDA NOS *COMENTÁRIOS', 0), ('QUE *NOX EXPLICA.', 0)]),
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



# ---------------- desenhos do tema (ícones genéricos, sem fotos nem logos) ----------------
BLUE = (110, 170, 255)
GREY = (150, 145, 170)

def sprite(w, h, fn, a, x, y, ang=0, sc=1.0):
    """desenha fn(d, al, L) numa camada w×h, gira/escala e devolve"""
    if a <= 0: return
    L = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); fn(ImageDraw.Draw(L), int(255 * a), L)
    if sc != 1.0: L = L.resize((max(2, int(L.width * sc)), max(2, int(L.height * sc))), Image.LANCZOS)
    if abs(ang) > .05: L = L.rotate(ang, resample=Image.BICUBIC, expand=True)
    return L

def put(img, L, x, y):
    if L is not None: img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

def etiqueta(img, x, y, s, a, txt, ang=0):
    """etiqueta de preço dourada com furinho"""
    def f(d, al, L):
        d.polygon([(70, 20), (330, 20), (330, 200), (70, 200), (10, 110)], fill=GOLD + (al,))
        d.ellipse([45, 95, 75, 125], fill=(30, 24, 54, al))
        ff = font(64); tw = ff.getlength(txt)
        d.text((195 - tw / 2, 66), txt, font=ff, fill=(30, 20, 40, al))
    put(img, sprite(340, 220, f, a, x, y, ang, s), x, y)

def cama(img, x, y, s, a, t):
    """cama de hotel com lua em cima (= uma noite)"""
    def f(d, al, L):
        d.rectangle([20, 150, 340, 230], fill=(200, 200, 230, al))
        d.rectangle([20, 90, 45, 260], fill=(120, 90, 60, al)); d.rectangle([315, 130, 340, 260], fill=(120, 90, 60, al))
        d.rounded_rectangle([55, 115, 150, 155], radius=14, fill=WHITE + (al,))
        d.rectangle([150, 135, 315, 175], fill=(90, 110, 190, al))
    put(img, sprite(360, 280, f, a, x, y, 0, s), x, y)
    def m(d, al, L):
        d.ellipse([10, 10, 110, 110], fill=(255, 230, 150, al)); d.ellipse([40, 0, 140, 95], fill=(0, 0, 0, 0))
    L = sprite(150, 120, m, a, 0, 0)
    if L is not None:
        # recorta a lua crescente
        M = Image.new('L', L.size, 0); dm = ImageDraw.Draw(M); dm.ellipse([10, 10, 110, 110], fill=255); dm.ellipse([45, 0, 145, 95], fill=0)
        L.putalpha(Image.fromarray((np.array(M) * (a)).astype('uint8')))
        put(img, L, x + 110 * s, y - 150 * s + 6 * math.sin(t * 2))

def predio(img, x, y, s, a):
    """prédio de hotel genérico (sem marca)"""
    def f(d, al, L):
        d.rectangle([40, 60, 280, 420], fill=(70, 62, 110, al), outline=(130, 120, 180, al), width=5)
        d.rectangle([20, 40, 300, 70], fill=(100, 90, 150, al))
        for r in range(6):
            for c in range(4):
                lit = (r * 4 + c) % 3 != 1
                d.rectangle([65 + c * 55, 95 + r * 50, 100 + c * 55, 125 + r * 50], fill=(GOLD if lit else (40, 34, 70)) + (al,))
        d.rectangle([130, 360, 190, 420], fill=(30, 24, 54, al))
    put(img, sprite(320, 430, f, a, x, y, 0, s), x, y)

def pessoa(img, x, y, s, a, col):
    """silhueta simples de pessoa"""
    def f(d, al, L):
        d.ellipse([30, 0, 70, 40], fill=col + (al,))
        d.rounded_rectangle([18, 46, 82, 130], radius=22, fill=col + (al,))
    put(img, sprite(100, 135, f, a, x, y, 0, s), x, y)

def gondola(img, x, y, s, a, t):
    """canal com barquinho comprido e casinhas (Veneza genérica)"""
    def f(d, al, L):
        for k, (px, h, c) in enumerate([(20, 150, (200, 120, 90)), (110, 190, (220, 170, 110)), (210, 140, (180, 100, 110)), (300, 175, (210, 150, 120))]):
            d.rectangle([px, 220 - h, px + 90, 220], fill=c + (al,))
            for r in range(2): d.rectangle([px + 20, 240 - h + r * 55, px + 40, 270 - h + r * 55], fill=(60, 40, 60, al)); d.rectangle([px + 55, 240 - h + r * 55, px + 75, 270 - h + r * 55], fill=(60, 40, 60, al))
        d.rectangle([0, 220, 400, 300], fill=(50, 110, 160, al))
        for k in range(5): d.arc([k * 90 - 20 + (t * 20) % 90, 245, k * 90 + 40 + (t * 20) % 90, 265], 200, 340, fill=(140, 200, 240, al), width=3)
        bx = 80 + 15 * math.sin(t * .8)
        d.polygon([(bx, 240), (bx + 230, 240), (bx + 260, 215), (bx + 210, 258), (bx + 30, 258), (bx - 20, 222)], fill=(25, 20, 30, al))
        d.line([(bx + 190, 238), (bx + 215, 160)], fill=(200, 170, 120, al), width=5)
    put(img, sprite(400, 300, f, a, x, y, 0, s), x, y)

def ilha(img, x, y, s, a, t):
    """ilha com morro e coqueiro (genérica)"""
    def f(d, al, L):
        d.rectangle([0, 230, 400, 300], fill=(40, 120, 170, al))
        d.polygon([(40, 235), (120, 150), (200, 120), (240, 40), (275, 60), (290, 150), (360, 235)], fill=(70, 140, 80, al))
        d.chord([30, 210, 370, 260], 180, 360, fill=(235, 210, 150, al))
        sw = 6 * math.sin(t * 1.5)
        d.line([(90, 230), (100, 170), (110, 140)], fill=(120, 90, 50, al), width=8)
        for ang in (-150, -110, -60, -20):
            r = math.radians(ang + sw)
            d.line([(110, 140), (110 + 60 * math.cos(r), 140 + 40 * math.sin(r) + 15)], fill=(60, 160, 70, al), width=9)
        for k in range(4): d.arc([k * 100 + (t * 15) % 100, 265, k * 100 + 60 + (t * 15) % 100, 285], 200, 340, fill=(140, 200, 240, al), width=3)
    put(img, sprite(400, 300, f, a, x, y, 0, s), x, y)

def balanca(img, x, y, s, a, tilt):
    """balança com dois pratos (tilt em graus, pequeno)"""
    def f(d, al, L):
        c = GOLD + (al,)
        d.line([(300, 60), (300, 330)], fill=c, width=12)
        d.polygon([(230, 340), (370, 340), (300, 300)], fill=c)
        d.ellipse([285, 45, 315, 75], fill=c)
    put(img, sprite(600, 360, f, a, x, y, 0, s), x, y)
    dy = math.sin(math.radians(tilt)) * 230 * s
    layer(img, lambda d, al: d.line([(x - 230 * s, y - 120 * s + dy), (x + 230 * s, y - 120 * s - dy)], fill=GOLD + (al,), width=10), a)
    return dy

# ---------------- cenas ----------------
def scene1(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); img.alpha_composite(rg, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 70, 1, cy=1000, rmin=440, rmax=700)
    tt = ctimes(0)
    eo = clamp((t - .3) / .6) * (0.9 + .1 * math.sin(t * 5))
    sus = t > tt[3] - .2
    kp = ease((t - (tt[1] - .2)) / .4)
    etiqueta(img, 205, 560 + 10 * math.sin(t * 2), .8, kp, 'R$ 15', -8 + 4 * math.sin(t * 1.3))
    kc = ease((t - (tt[2] - .2)) / .4)
    cama(img, 880, 590, .6, kc, t)
    draw_text_line(img, 205, 680, [('POR PESSOA', WHITE)], 34, kp, 4)
    draw_text_line(img, 880, 690, [('POR NOITE', GOLD)], 38, kc, 4)
    paste_nox(img, W / 2, 600, 1.2, max(.05, eo * (.65 if sus else 1)), 'none', 6 * ease((t - tt[3]) / .5))
    headline(img, SCENES[0]['hl'], .3, t)

def scene2(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(1)
    kd = ease((t - .1) / .4)
    predio(img, 250, 640 + 5 * math.sin(t * 1.5), .9, kd)
    draw_text_line(img, 250, 860, [('HOTEL · POUSADA · APP', WHITE)], 30, ease((t - (tt[1] - .2)) / .4), 3)
    kp = ease((t - (tt[0] - .1)) / .4)
    card(img, 730, 520, 540, 190, GOLD, kp)
    draw_text_line(img, 730, 455, [('PROJETO DE LEI', WHITE)], 40, kp, 4)
    draw_text_line(img, 730, 520, [('1.711/2025', GOLD)], 52, kp, 4)
    kq = ease((t - (tt[2] - .2)) / .4)
    card(img, 730, 760, 540, 190, BLUE, kq)
    draw_text_line(img, 730, 700, [('QUEM PAGA:', BLUE)], 38, kq, 4)
    draw_text_line(img, 730, 755, [('QUEM NÃO MORA', WHITE)], 36, kq, 3)
    draw_text_line(img, 730, 800, [('NO RIO E SE HOSPEDA', WHITE)], 30, kq, 3)
    # família de 4 × 7 dias
    for k in range(4):
        kk = ease((t - (tt[4] - .2 + k * .12)) / .3)
        pessoa(img, 110 + k * 95, 1110 - 10 * (1 - eout((t - tt[4] - k * .12) / .4)), 1.0 if k < 2 else .75, kk, WHITE)
    k7 = ease((t - (tt[5] - .2)) / .4)
    draw_text_line(img, 255, 1210, [('× 7 DIAS', GOLD)], 46, k7, 4)
    k4 = ease((t - (tt[6] - .2)) / .4)
    card(img, 760, 1120, 470, 220, GOLD, k4)
    draw_text_line(img, 760, 1035, [('+ R$ 420', GOLD)], 76, k4, 6)
    draw_text_line(img, 760, 1140, [('(ATÉ R$ 630 NO TETO)', (200, 190, 230))], 30, k4, 3)
    paste_nox(img, 940, 1330, .38, 1.0, 'point', 0)
    fonte(img, 'Diário do Nordeste · Correio · TV Sim Brasil · NC News', ease(t / .5))
    headline(img, SCENES[1]['hl'], .3, t)

def scene3(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(2)
    kv = ease((t - (tt[2] - .2)) / .4)
    gondola(img, 290, 600, 1.0, kv, t)
    card(img, 790, 600, 440, 260, GOLD, kv)
    draw_text_line(img, 790, 500, [('VENEZA', WHITE)], 44, kv, 4)
    draw_text_line(img, 790, 565, [('ATÉ €10', GOLD)], 66, kv * ease((t - (tt[3] - .2)) / .4), 5)
    draw_text_line(img, 790, 655, [('SÓ PRA PASSAR O DIA', WHITE)], 30, kv * ease((t - (tt[4] - .2)) / .4), 3)
    kn = ease((t - (tt[5] - .2)) / .4)
    ilha(img, 290, 1010, 1.0, kn, t)
    card(img, 790, 1010, 440, 260, GOLD, kn)
    draw_text_line(img, 790, 910, [('NORONHA', WHITE)], 44, kn, 4)
    draw_text_line(img, 790, 975, [('+R$ 100', GOLD)], 66, kn * ease((t - (tt[6] - .2)) / .4), 5)
    draw_text_line(img, 790, 1065, [('POR DIA (TPA)', WHITE)], 30, kn * ease((t - (tt[6] - .2)) / .4), 3)
    paste_nox(img, 150, 1300, .45, 1.0 if t < tt[2] else .8, 'raise' if t < tt[2] - .2 else 'point', 0)
    fonte(img, 'Euronews · Rick Steves (Veneza 2026) · Diário de Pernambuco (TPA)', ease(t / .5))
    headline(img, SCENES[2]['hl'], .3, t)

def scene4(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(3)
    ka = ease((t - (tt[0] - .2)) / .4)
    card(img, 540, 470, 900, 190, GREEN, ka)
    draw_text_line(img, 540, 392, [('TAXA', GREEN), ('=', WHITE), ('SERVIÇO ESPECÍFICO', WHITE)], 40, ka, 4)
    draw_text_line(img, 540, 446, [('≠', GOLD)], 40, ka, 4)
    draw_text_line(img, 540, 494, [('IMPOSTO', BLUE), ('=', WHITE), ('GASTO GERAL', WHITE)], 40, ka, 4)
    kb = ease((t - (tt[3] - .2)) / .4)
    tilt = 3 * math.sin(t * 1.6)
    dy = balanca(img, 540, 860, 1.0, kb, tilt) if kb > 0 else 0
    kc = ease((t - (tt[3] - .1)) / .4)
    card(img, 285, 780 + dy, 390, 170, RED, kc)
    draw_text_line(img, 285, 720 + dy, [('CONTRA', RED)], 40, kc, 4)
    draw_text_line(img, 285, 778 + dy, [('STF: TAXA PRA LIMPAR', WHITE)], 26, kc, 3)
    draw_text_line(img, 285, 813 + dy, [('RUA NÃO VALE', WHITE)], 26, kc, 3)
    kf = ease((t - (tt[6] - .1)) / .4)
    card(img, 795, 780 - dy, 390, 170, BLUE, kf)
    draw_text_line(img, 795, 720 - dy, [('A FAVOR', BLUE)], 40, kf, 4)
    draw_text_line(img, 795, 778 - dy, [('VISITANTE AJUDA,', WHITE)], 26, kf, 3)
    draw_text_line(img, 795, 813 - dy, [('MORADOR NÃO PAGA', WHITE)], 26, kf, 3)
    carimbo(img, 620, 1160, 'É PROJETO, NÃO É LEI', GOLD, 46, -5, ease((t - (tt[8] - .1)) / .3))
    paste_nox(img, 150, 1290, .45, 1.0, 'raise' if t < tt[1] else 'point', 0)
    fonte(img, 'STF Tema 146 · Correio · NC News · TV Sim Brasil', ease(t / .5))
    headline(img, SCENES[3]['hl'], .3, t)

def scene5(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); a = ease(t / .8)
    rr = rg.copy(); rr.putalpha(rr.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(rr, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 60, 5, cy=1000, rmin=440, rmax=700)
    tt = ctimes(4)
    ap = ease((t - (tt[2] - .2)) / .4) * (1 - ease((t - (tt[5] - .3)) / .4))
    if ap > 0:
        for k in range(10):
            kk = ap * ease((t - (tt[2] - .2 + k * .06)) / .3)
            pessoa(img, 135 + k * 90, 270, .8, kk, GOLD if k < 8 else GREY)
        draw_text_line(img, W / 2, 360, [('8 EM 10 TURISTAS DO RIO', WHITE)], 40, ap, 4)
        draw_text_line(img, W / 2, 415, [('SÃO BRASILEIROS', GOLD)], 44, ap * ease((t - (tt[4] - .2)) / .4), 4)
    ks = ease((t - (tt[6] - .2)) / .3) * (1 - ease((t - (tt[7] - .3)) / .3))
    carimbo(img, W / 2, 330, 'AINDA NÃO VOTADO', RED, 60, -4, ks)
    eo = lerp(.65, .45, ease((t - tt[3]) / 1.0))
    paste_nox(img, W / 2, 600, 1.2, eo, 'cross', -3 * ease((t - tt[3]) / 1))
    end = caps_of(4)[-1][0] - SCENES[4]['t0']
    if t > end:
        draw_text_line(img, W / 2, 200, [('NOX', GOLD), ('EXPLICA', WHITE)], 96, clamp((t - end) / .3), 8)
        draw_text_line(img, W / 2, 330, [('MANDA SUA DÚVIDA', WHITE)], 50, clamp((t - end - .4) / .3), 6)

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
        if a <= T < b + (0.15 if s == len(SCENES) - 1 else 0):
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
