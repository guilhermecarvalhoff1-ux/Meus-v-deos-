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
    dict(min=5.0, hl=[('BURACO NO OZÔNIO', GOLD), ('DO TAMANHO DE 3 BRASIS', WHITE)],
         caps=[('O *BURACO NO *OZÔNIO', 0), ('DESSE ANO CHEGOU', 0), ('A *27 *MILHÕES', 0), ('DE *QUILÔMETROS *QUADRADOS.', 0), ('MAIS DE *TRÊS *BRASIS,', 0), ('PORRA.', 0)]),
    dict(min=5.0, hl=[('TODO ANO, EM CIMA DA ANTÁRTIDA', GOLD)],
         caps=[('ABRE *TODO *ANO', 0), ('EM CIMA DA *ANTÁRTIDA,', 0), ('E ESSE FOI UM DOS', 0), ('*MAIORES JÁ MEDIDOS.', 0), ('FECHOU DIA', 0), ('*5 DE *DEZEMBRO.', 0)]),
    dict(min=5.0, hl=[('ESPREMIDA, ELA É FININHA', GOLD)],
         caps=[('ESPREMIDA NO', 0), ('*NÍVEL DO *MAR,', 0), ('A CAMADA DE OZÔNIO INTEIRA', 0), ('TERIA *3 *MILÍMETROS,', 0), ('CARALHO.', 0), ('É ELA QUE FILTRA', 0), ('O *ULTRAVIOLETA.', 0)]),
    dict(min=5.0, hl=[('NÃO CONFUNDIR', GOLD)],
         caps=[('*NÃO *CONFUNDIR:', 0), ('NÃO É BURACO DE VERDADE,', 0), ('É OZÔNIO *FININHO.', 0), ('E *GRANDE *NÃO É PIORA:', 0), ('FOI UM *VÓRTICE *POLAR', 0), ('*GELADO.', 0)]),
    dict(min=4.0, hl=None, end_hold=1.0,
         caps=[('O MUNDO BANIU', 0), ('O *CFC DE SPRAY', 0), ('E GELADEIRA,', 0), ('E O BURACO TÁ *SARANDO...', 0), ('SÓ LÁ PRA *2066.', 0.3),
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
GREY = (150, 145, 170)
OCEAN = (40, 96, 170); OCEAN_D = (22, 56, 110)
ICE = (236, 242, 250)
HOLE = (150, 70, 200)
UV = (196, 120, 255)

def sprite(w, h, fn, a, x, y, ang=0, sc=1.0):
    if a <= 0: return
    L = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); fn(ImageDraw.Draw(L), int(255 * a), L)
    if sc != 1.0: L = L.resize((max(2, int(L.width * sc)), max(2, int(L.height * sc))), Image.LANCZOS)
    if abs(ang) > .05: L = L.rotate(ang, resample=Image.BICUBIC, expand=True)
    return L

def put(img, L, x, y):
    if L is not None: img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

ANT = [(0, -150), (60, -140), (110, -100), (150, -40), (140, 30), (100, 80), (70, 140), (10, 130), (-40, 150),
       (-90, 110), (-150, 60), (-170, 0), (-130, -40), (-160, -90), (-100, -110), (-50, -150)]

def globo_sul(img, x, y, r, a, t, hole=1.0, pulse=True):
    """Terra vista de baixo (polo sul): oceano, Antártida branca e a mancha roxa do 'buraco' (ozônio fino)"""
    S = int(r * 2 + 40)
    def f(d, al, L):
        c = S / 2
        d.ellipse([c - r, c - r, c + r, c + r], fill=OCEAN + (al,))
        d.ellipse([c - r * .97, c - r * .97, c + r * .97, c + r * .97], outline=OCEAN_D + (al,), width=max(3, int(r * .05)))
        k = r / 260
        d.polygon([(c + px * k, c + py * k) for px, py in ANT], fill=ICE + (al,))
    put(img, sprite(S, S, f, a, x, y), x, y)
    if hole > 0:
        hr = r * (.55 + (.03 * math.sin(t * 2.2) if pulse else 0)) * hole
        G = Image.new('RGBA', (S, S), (0, 0, 0, 0)); c = S / 2
        ImageDraw.Draw(G).ellipse([c - hr * 1.15, c - hr, c + hr * 1.05, c + hr * 1.08], fill=HOLE + (int(170 * a),))
        G = G.filter(ImageFilter.GaussianBlur(r * .08))
        img.alpha_composite(G, (int(x - c), int(y - c)))
    # brilho de atmosfera
    g = Image.new('RGBA', (S + 60, S + 60), (0, 0, 0, 0)); c2 = (S + 60) / 2
    ImageDraw.Draw(g).ellipse([c2 - r - 8, c2 - r - 8, c2 + r + 8, c2 + r + 8], outline=(140, 200, 255, int(130 * a)), width=10)
    g = g.filter(ImageFilter.GaussianBlur(8)); img.alpha_composite(g, (int(x - c2), int(y - c2)))

def bloco_br(img, x, y, s, a, txt='BRASIL'):
    """quadrado verde rotulado = área do Brasil (8,5 mi km²), fora de escala de forma"""
    def f(d, al, L):
        d.rounded_rectangle([4, 4, 196, 196], radius=18, fill=(60, 150, 90, al), outline=GOLD + (al,), width=5)
        ff = font(30); tw = ff.getlength(txt); d.text((100 - tw / 2, 82), txt, font=ff, fill=WHITE + (al,))
    put(img, sprite(200, 200, f, a, x, y, 0, s), x, y)

def sol(img, x, y, r, a, t):
    if a <= 0: return
    L = Image.new('RGBA', img.size, (0, 0, 0, 0)); sun(L, x, y, r, a)
    d = ImageDraw.Draw(L)
    for k in range(10):
        an = k * math.pi / 5 + t * .3
        d.line([(x + math.cos(an) * r * 1.3, y + math.sin(an) * r * 1.3), (x + math.cos(an) * r * 1.7, y + math.sin(an) * r * 1.7)], fill=(255, 210, 90, int(220 * a)), width=8)
    img.alpha_composite(L)

def raio_uv(img, x0, y0, x1, y1, a, col=UV):
    """raio ondulado de ultravioleta de (x0,y0) até (x1,y1)"""
    if a <= 0: return
    L = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    n = 40; dx, dy = x1 - x0, y1 - y0; ln = math.hypot(dx, dy); nx, ny = -dy / ln, dx / ln
    pts = [(x0 + dx * i / n + nx * 12 * math.sin(i * 1.3), y0 + dy * i / n + ny * 12 * math.sin(i * 1.3)) for i in range(n + 1)]
    d.line(pts, fill=col + (int(255 * a),), width=7)
    arrow_head(d, x1, y1, math.atan2(dy, dx), 24, col + (int(255 * a),))
    img.alpha_composite(L)

def vortice(img, x, y, r, a, t):
    """espiral do vórtice polar girando"""
    if a <= 0: return
    L = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for arm in range(3):
        pts = []
        for i in range(60):
            q = i / 59; an = arm * 2.094 + q * 4.5 - t * 1.6
            rr = r * (.12 + .88 * q)
            pts.append((x + math.cos(an) * rr, y + math.sin(an) * rr * .9))
        d.line(pts, fill=(170, 220, 255, int(230 * a)), width=9)
    img.alpha_composite(L)

def floco(img, x, y, s, a):
    def f(d, al):
        for k in range(3):
            an = k * math.pi / 3
            d.line([(x - math.cos(an) * 30 * s, y - math.sin(an) * 30 * s), (x + math.cos(an) * 30 * s, y + math.sin(an) * 30 * s)], fill=ICE + (al,), width=max(2, int(6 * s)))
    layer(img, f, a)

def xis(img, x, y, s, a, col=RED):
    layer(img, lambda d, al: (d.line([(x - s, y - s), (x + s, y + s)], fill=col + (al,), width=14), d.line([(x - s, y + s), (x + s, y - s)], fill=col + (al,), width=14)), a)

def check(img, x, y, s, a, col=GREEN):
    layer(img, lambda d, al: d.line([(x - s, y), (x - s * .3, y + s * .7), (x + s, y - s * .8)], fill=col + (al,), width=14, joint='curve'), a)

def spray(img, x, y, s, a):
    def f(d, al, L):
        d.rounded_rectangle([40, 70, 120, 260], radius=18, fill=(200, 200, 215, al))
        d.rectangle([60, 40, 100, 72], fill=(120, 120, 140, al)); d.rectangle([92, 46, 118, 58], fill=(120, 120, 140, al))
        d.rectangle([40, 140, 120, 190], fill=(110, 100, 150, al))
    put(img, sprite(160, 280, f, a, x, y, 0, s), x, y)

def geladeira(img, x, y, s, a):
    def f(d, al, L):
        d.rounded_rectangle([20, 10, 160, 290], radius=16, fill=(215, 220, 232, al), outline=(130, 125, 160, al), width=5)
        d.line([(22, 110), (158, 110)], fill=(130, 125, 160, al), width=5)
        d.rectangle([132, 40, 142, 90], fill=(130, 125, 160, al)); d.rectangle([132, 135, 142, 200], fill=(130, 125, 160, al))
    put(img, sprite(180, 300, f, a, x, y, 0, s), x, y)

# ---------------- cenas ----------------
def scene1(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); img.alpha_composite(rg, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 70, 1, cy=1000, rmin=440, rmax=700)
    tt = ctimes(0)
    eo = clamp((t - .3) / .6) * (0.9 + .1 * math.sin(t * 5))
    sus = t > tt[4] - .2
    kg = ease((t - (tt[0] - .2)) / .4)
    globo_sul(img, 190, 640 + 8 * math.sin(t * 1.3), 140, kg, t, hole=ease((t - tt[1]) / .8))
    draw_text_line(img, 190, 800, [('ANTÁRTIDA', WHITE)], 28, kg, 3)
    kn = ease((t - (tt[2] - .2)) / .4)
    card(img, 870, 610, 330, 340, GOLD, kn)
    draw_text_line(img, 870, 455, [('27', GOLD)], 76, kn, 6)
    draw_text_line(img, 870, 545, [('MILHÕES DE KM²', WHITE)], 28, kn * ease((t - (tt[3] - .2)) / .4), 3)
    for i in range(3):
        bloco_br(img, 800 + i * 70, 640, .32, ease((t - (tt[4] - .3) - i * .15) / .3), 'BR')
    draw_text_line(img, 870, 700, [('= +3 BRASIS', GOLD)], 36, ease((t - (tt[4] + .1)) / .4), 4)
    paste_nox(img, W / 2, 600, 1.2, max(.05, eo * (1.15 if sus else 1)), 'none', -5 * ease((t - tt[5]) / .5))
    headline(img, SCENES[0]['hl'], .3, t)

def scene2(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(1)
    kg = ease((t - .1) / .5)
    hole = .35 + .65 * ease(t / 2.5)
    if t > tt[4] - .2: hole *= 1 - .85 * ease((t - (tt[4] - .2)) / 1.2)   # fecha
    globo_sul(img, 400, 820, 290, kg, t, hole=hole)
    draw_text_line(img, 400, 1130, [('POLO SUL VISTO DE BAIXO', (200, 190, 230))], 28, kg, 3)
    ka = ease((t - (tt[0] - .1)) / .4)
    card(img, 840, 520, 380, 130, BLUE, ka)
    draw_text_line(img, 840, 482, [('ABRE', WHITE), ('TODO ANO', BLUE)], 38, ka, 4)
    draw_text_line(img, 840, 530, [('(AGO A DEZ)', (200, 190, 230))], 26, ka, 3)
    km = ease((t - (tt[2] - .2)) / .4)
    card(img, 840, 760, 380, 200, GOLD, km)
    draw_text_line(img, 840, 680, [('3º MAIOR', GOLD)], 54, km, 5)
    draw_text_line(img, 840, 750, [('DESDE 1979', WHITE)], 32, km, 3)
    draw_text_line(img, 840, 795, [('(COPERNICUS)', (200, 190, 230))], 24, km, 2)
    kf = ease((t - (tt[4] - .2)) / .4)
    card(img, 400, 1290, 560, 150, GREEN, kf)
    draw_text_line(img, 400, 1235, [('FECHOU:', WHITE), ('5 DEZ 2026', GREEN)], 46, kf, 4)
    paste_nox(img, 940, 1150, .38, 1.0, 'point', 0)
    fonte(img, 'Copernicus (CAMS) · NASA/NOAA · CNN Brasil', ease(t / .5))
    headline(img, SCENES[1]['hl'], .3, t)

def scene3(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(2)
    GROUND = 1240
    k0 = ease((t - .1) / .4)
    # chão e céu
    layer(img, lambda d, al: d.rectangle([60, GROUND, 1020, GROUND + 26], fill=(60, 120, 90, al)), k0)
    layer(img, lambda d, al: d.rectangle([60, GROUND + 26, 1020, GROUND + 60], fill=OCEAN + (al,)), k0)
    draw_text_line(img, 540, GROUND + 70, [('NÍVEL DO MAR', WHITE)], 28, k0, 3)
    # camada: começa alta e grossa e é "espremida" até o chão
    sq = ease((t - (tt[1] - .1)) / 1.6)
    top = lerp(470, GROUND - 6, sq); th = lerp(170, 6, sq)
    layer(img, lambda d, al: d.rectangle([60, top, 1020, top + th], fill=(120, 200, 255, int(al * .55))), k0)
    layer(img, lambda d, al: d.rectangle([60, top + th - 6, 1020, top + th], fill=GOLD + (al,)), k0 * sq)
    draw_text_line(img, 540, top + th / 2 - 22 if sq < .5 else top - 70, [('CAMADA DE OZÔNIO', WHITE)], 36, k0, 4)
    # 3 mm
    k3 = ease((t - (tt[3] - .2)) / .4)
    card(img, 540, 1050, 520, 170, GOLD, k3)
    draw_text_line(img, 540, 980, [('≈ 3 MM', GOLD)], 80, k3, 6)
    draw_text_line(img, 540, 1080, [('(2 MOEDAS EMPILHADAS)', (200, 190, 230))], 26, k3, 3)
    # sol e ultravioleta barrado
    ku = ease((t - (tt[5] - .2)) / .4)
    sol(img, 160, 470, 60, ku, t)
    raio_uv(img, 230, 520, 500, 790, ku)
    layer(img, lambda d, al: d.rounded_rectangle([420, 806, 640, 826], radius=10, fill=GOLD + (al,)), ku)
    draw_text_line(img, 530, 836, [('OZÔNIO ABSORVE', GOLD)], 26, ku, 3)
    draw_text_line(img, 220, 700, [('ULTRAVIOLETA', UV)], 38, ku, 4)
    draw_text_line(img, 220, 750, [('(UV-B)', WHITE)], 32, ku, 3)
    paste_nox(img, 950, 1340, .34, 1.15 if t < tt[4] + .6 else 1.0, 'raise' if tt[3] - .3 < t < tt[4] + .6 else 'point', 0)
    fonte(img, 'NASA Ozone Watch · NASA Science', ease(t / .5))
    headline(img, SCENES[2]['hl'], .3, t)

def scene4(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(3)
    ka = ease((t - (tt[1] - .2)) / .4)
    card(img, 290, 560, 440, 230, RED, ka)
    draw_text_line(img, 290, 470, [('BURACO', WHITE)], 46, ka, 4)
    draw_text_line(img, 290, 530, [('DE VERDADE', WHITE)], 40, ka, 4)
    xis(img, 290, 620, 32, ease((t - (tt[1] + .3)) / .3))
    kb = ease((t - (tt[2] - .2)) / .4)
    card(img, 790, 560, 440, 230, GREEN, kb)
    draw_text_line(img, 790, 470, [('OZÔNIO', WHITE)], 46, kb, 4)
    draw_text_line(img, 790, 530, [('FININHO', GREEN)], 46, kb, 4)
    draw_text_line(img, 790, 600, [('(ABAIXO DE 220 DU)', (200, 190, 230))], 24, kb, 2)
    check(img, 790, 650, 30, ease((t - (tt[2] + .3)) / .3))
    kc = ease((t - (tt[3] - .2)) / .4)
    draw_text_line(img, 540, 760, [('GRANDE', WHITE), ('≠', GOLD), ('PIOROU', RED)], 54, kc, 5)
    kv = ease((t - (tt[4] - .2)) / .4)
    vortice(img, 400, 1060, 170, kv, t)
    for i, (fx, fy) in enumerate(((620, 960), (700, 1080), (600, 1170))):
        floco(img, fx, fy + 6 * math.sin(t * 2 + i), 1.0, kv * ease((t - (tt[5] - .2)) / .4))
    draw_text_line(img, 400, 1260, [('VÓRTICE POLAR', GOLD), ('FORTE + FRIO', WHITE)], 36, kv, 4)
    paste_nox(img, 940, 1290, .38, 1.0, 'raise' if t < tt[1] else 'point', 0)
    fonte(img, 'NASA Science · Copernicus (CAMS) · NOAA', ease(t / .5))
    headline(img, SCENES[3]['hl'], .3, t)

def scene5(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); a = ease(t / .8)
    rr = rg.copy(); rr.putalpha(rr.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(rr, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 60, 5, cy=1000, rmin=440, rmax=700)
    tt = ctimes(4)
    out = 1 - ease((t - (tt[5] - .3)) / .4)
    kc = ease((t - (tt[1] - .2)) / .4) * out
    if kc > 0:
        spray(img, 200, 760, .7, kc); geladeira(img, 880, 760, .7, kc)
        xis(img, 200, 760, 50, kc * ease((t - (tt[1] + .2)) / .3)); xis(img, 880, 760, 50, kc * ease((t - (tt[2] + .1)) / .3))
        draw_text_line(img, W / 2, 230, [('CFC:', GOLD), ('BANIDO NO MUNDO TODO', WHITE)], 46, kc, 5)
    kp = ease((t - (tt[3] - .2)) / .4) * out
    if kp > 0:
        pr = .55 * ease((t - tt[3]) / 1.0)
        layer(img, lambda d, al: d.rounded_rectangle([140, 300, 940, 350], radius=25, outline=GOLD + (al,), width=5), kp)
        layer(img, lambda d, al: d.rounded_rectangle([146, 306, 146 + 788 * pr, 344], radius=19, fill=GREEN + (al,)), kp)
        draw_text_line(img, W / 2, 370, [('CURA PREVISTA:', WHITE), ('~2066', GOLD)], 44, kp * ease((t - (tt[4] - .2)) / .4), 4)
    eo = lerp(.65, .45, ease((t - tt[5]) / 1.0))
    paste_nox(img, W / 2, 600, 1.2, eo, 'cross', -3 * ease((t - tt[5]) / 1))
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
