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
    dict(min=5.0, hl=[('PICANHA × GRILO?', GOLD), ('A TRETA DO PLANO CLIMA', WHITE)],
         caps=[('O *GOVERNO VAI TROCAR', 0), ('SUA *PICANHA', 0), ('POR *GRILO?', 0), ('FOI O QUE A INTERNET', 0), ('ENTENDEU...', 0), ('E VIROU TRETA', 0), ('DO CARALHO.', 0)]),
    dict(min=5.0, hl=[('PLANO CLIMA', GOLD), ('O QUE ESTÁ NO TEXTO', WHITE)],
         caps=[('O *PLANO *CLIMA', 0), ('TEM UMA AÇÃO PRA APOIAR', 0), ('ATÉ *720 PEQUENOS PRODUTORES', 0), ('DE PROTEÍNA ALTERNATIVA', 0), ('ATÉ *2030.', 0), ('*FEIJÃO, *COGUMELO, *PEIXE...', 0), ('E *INSETO.', 0)]),
    dict(min=5.0, hl=[('2 BILHÕES', GOLD), ('JÁ COMEM INSETO', WHITE)],
         caps=[('DETALHE:', 0), ('SEGUNDO A *ONU,', 0), ('*2 *BILHÕES DE PESSOAS', 0), ('JÁ COMEM INSETO.', 0), ('AQUI TEM', 0), ('FAROFA DE *IÇÁ,', 0), ('A *TANAJURA.', 0), ('PORRA, NEM É NOVIDADE.', 0)]),
    dict(min=5.0, hl=[('NÃO CONFUNDIR', GOLD)],
         caps=[('MAS NÃO CONFUNDE:', 0), ('APOIAR QUEM *PRODUZ', 0), ('NÃO É MANDAR NINGUÉM *COMER.', 0), ('O *GOVERNO NEGA', 0), ('QUALQUER TROCA.', 0), ('*CRÍTICOS CITAM', 0), ('UM TRECHO SOBRE', 0), ('CARNE VERMELHA *DEMAIS...', 0), ('MAS *SEM *META DE CORTE.', 0)]),
    dict(min=4.0, hl=None, end_hold=1.0,
         caps=[('NOX RESUME:', 0), ('TÁ PÚBLICO', 0), ('DESDE *MARÇO...', 0), ('E SÓ AGORA VIROU', 0), ('ESSA MERDA TODA.', 0), ('TEM OUTRA *TRETA', 0), ('PRA ENTENDER?', 0), ('MANDA NOS *COMENTÁRIOS', 0), ('QUE *NOX EXPLICA.', 0)]),
]
WPS = 2.6  # palavras por segundo estimadas (sem voz nesta execução)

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
MEAT = (196, 62, 62); MEAT_D = (150, 40, 44); FAT = (250, 232, 205)
LEAF = (110, 190, 90); LEAF_D = (60, 130, 55)

def sprite(w, h, fn, a, x, y, ang=0, sc=1.0):
    """desenha fn(d, al, L) numa camada w×h, gira/escala e compõe centrado em (x, y)"""
    if a <= 0: return
    L = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); fn(ImageDraw.Draw(L), int(255 * a), L)
    if sc != 1.0: L = L.resize((max(2, int(L.width * sc)), max(2, int(L.height * sc))), Image.LANCZOS)
    if abs(ang) > .05: L = L.rotate(ang, resample=Image.BICUBIC, expand=True)
    return L

def put(img, L, x, y):
    if L is not None: img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

def picanha(img, x, y, s, a, ang=0):
    """bife de picanha estilizado: carne vermelha com capa de gordura em cima"""
    def f(d, al, L):
        w, h = 360, 230
        d.ellipse([20, 40, 340, 220], fill=MEAT + (al,), outline=MEAT_D + (al,), width=8)
        d.chord([20, 20, 340, 150], 180, 360, fill=FAT + (al,))
        d.arc([20, 20, 340, 150], 180, 360, fill=(220, 190, 150, al), width=6)
        for k in range(4):  # marcas de grelha
            x0 = 80 + k * 60
            d.line([(x0, 110), (x0 + 50, 200)], fill=(110, 30, 30, al), width=10)
    put(img, sprite(360, 240, f, a, x, y, ang, s), x, y)

def grilo(img, x, y, s, a, t=0.0, ang=0, flip=False):
    """grilo genérico de perfil (silhueta verde)"""
    def f(d, al, L):
        c = LEAF + (al,); cd = LEAF_D + (al,)
        d.ellipse([90, 120, 300, 200], fill=c, outline=cd, width=5)          # corpo
        d.ellipse([280, 110, 350, 175], fill=c, outline=cd, width=5)        # cabeça
        d.ellipse([318, 128, 334, 144], fill=(20, 20, 20, al))              # olho
        wig = math.sin(t * 6) * 10
        d.line([(335, 120), (390, 40 + wig), (400, 20 + wig)], fill=cd, width=5)   # antenas
        d.line([(340, 125), (420, 70 - wig), (440, 55 - wig)], fill=cd, width=5)
        d.polygon([(110, 150), (230, 60), (250, 75), (150, 170)], fill=cd)     # coxa traseira
        d.line([(240, 70), (120, 225), (95, 225)], fill=cd, width=9)           # perna traseira
        for k, px in enumerate((210, 260, 295)):
            d.line([(px, 195), (px - 20 + k * 10, 232), (px - 35 + k * 10, 236)], fill=cd, width=6)
        d.ellipse([100, 115, 270, 165], outline=(170, 230, 140, al), width=3)  # asa
    L = sprite(460, 260, f, a, x, y, ang, s)
    if L is not None and flip: L = L.transpose(Image.FLIP_LEFT_RIGHT)
    put(img, L, x, y)

def feijao(img, x, y, s, a):
    def f(d, al, L):
        for k, (px, py, rot) in enumerate([(70, 80, 0), (140, 60, 1), (110, 130, 2)]):
            d.ellipse([px - 45, py - 28, px + 45, py + 28], fill=(130, 70, 40, al), outline=(80, 40, 20, al), width=4)
            d.arc([px - 20, py - 12, px + 20, py + 12], 200, 340, fill=(200, 150, 110, al), width=4)
    put(img, sprite(220, 190, f, a, x, y, 0, s), x, y)

def cogumelo(img, x, y, s, a):
    def f(d, al, L):
        d.rounded_rectangle([75, 90, 125, 190], radius=18, fill=(240, 225, 200, al))
        d.chord([10, 10, 190, 150], 180, 360, fill=(200, 120, 70, al))
        d.line([(10, 80), (190, 80)], fill=(150, 80, 40, al), width=6)
        for px, py in ((60, 45), (120, 35), (150, 60)): d.ellipse([px - 10, py - 8, px + 10, py + 8], fill=(250, 230, 200, al))
    put(img, sprite(200, 200, f, a, x, y, 0, s), x, y)

def peixe(img, x, y, s, a, t=0.0):
    def f(d, al, L):
        d.ellipse([20, 40, 170, 140], fill=BLUE + (al,), outline=(60, 110, 200, al), width=5)
        tw = 10 * math.sin(t * 5)
        d.polygon([(160, 90), (225, 40 + tw), (225, 140 + tw)], fill=BLUE + (al,))
        d.ellipse([45, 70, 63, 88], fill=(20, 20, 30, al))
    put(img, sprite(240, 180, f, a, x, y, 0, s), x, y)

def documento(img, x, y, s, a, title, sub=None):
    def f(d, al, L):
        d.polygon([(10, 10), (250, 10), (310, 70), (310, 390), (10, 390)], fill=(236, 230, 214, al))
        d.polygon([(250, 10), (250, 70), (310, 70)], fill=(200, 190, 170, al))
        for k in range(7):
            d.line([(40, 170 + k * 30), (280 - (k % 3) * 40, 170 + k * 30)], fill=(150, 140, 125, al), width=8)
        d.rectangle([40, 300, 200, 328], fill=GOLD + (al,))   # trecho destacado
    put(img, sprite(320, 400, f, a, x, y, 0, s), x, y)
    tsz = int(40 * s)
    while font(tsz).getlength(title) > 260 * s: tsz -= 2
    draw_text_line(img, x, y - 140 * s, [(title, (60, 40, 90))], tsz, a, 0)
    if sub: draw_text_line(img, x, y - 90 * s, [(sub, (110, 90, 130))], int(28 * s), a, 0)

def globo(img, x, y, r, a, t):
    def f(d, al, L):
        c = r + 10
        d.ellipse([c - r, c - r, c + r, c + r], fill=(40, 90, 170, al), outline=(150, 200, 255, al), width=6)
        # "continentes" simples que andam devagar (rotação)
        rr = random.Random(5)
        for k in range(7):
            ang = rr.uniform(0, 6.28) + t * .35
            px = math.sin(ang) * r * .7; py = rr.uniform(-.6, .6) * r
            if math.cos(ang) > 0:
                sx = rr.uniform(.18, .32) * r * math.cos(ang); sy = rr.uniform(.12, .25) * r
                d.ellipse([c + px - sx, c + py - sy, c + px + sx, c + py + sy], fill=(90, 170, 100, al))
            else: rr.uniform(0, 1); rr.uniform(0, 1)
        for k in (-.5, 0, .5):
            d.arc([c - r, c - r * abs(1 - abs(k)) - 1 + 0, c + r, c + r * abs(1 - abs(k)) + 1], 0, 360, fill=(150, 200, 255, int(al * .35)), width=2)
    put(img, sprite(2 * r + 20, 2 * r + 20, f, a, x, y), x, y)

def formiga(img, x, y, s, a, t=0.0, ang=0):
    """formiga tanajura (içá) estilizada: abdômen grande"""
    def f(d, al, L):
        c = (120, 50, 30, al); cd = (70, 25, 15, al)
        leg = 6 * math.sin(t * 8)
        for k, px in enumerate((95, 115, 135)):
            d.line([(px, 75), (px - 25 + k * 15, 25 + leg), ], fill=cd, width=5)
            d.line([(px, 85), (px - 25 + k * 15, 140 - leg)], fill=cd, width=5)
        d.ellipse([10, 45, 95, 115], fill=c, outline=cd, width=4)       # abdômen (bundão da içá)
        d.ellipse([90, 62, 140, 98], fill=c, outline=cd, width=4)       # tórax
        d.ellipse([135, 58, 180, 100], fill=c, outline=cd, width=4)     # cabeça
        d.line([(170, 65), (200, 30)], fill=cd, width=4); d.line([(175, 70), (210, 50)], fill=cd, width=4)
    put(img, sprite(220, 160, f, a, x, y, ang, s), x, y)

def tigela(img, x, y, s, a, t):
    """tigela de farofa com içás"""
    def f(d, al, L):
        d.chord([20, -60, 380, 170], 0, 180, fill=(150, 110, 70, al))
        d.ellipse([20, 40, 380, 90], fill=(235, 200, 120, al))
        rr = random.Random(2)
        for k in range(60):
            px, py = rr.uniform(50, 350), rr.uniform(48, 80)
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(200, 160, 80, al))
    put(img, sprite(400, 180, f, a, x, y, 0, s), x, y)
    for k, (dx, dy, an) in enumerate([(-90, -25, 10), (20, -35, -15), (110, -20, 25)]):
        formiga(img, x + dx * s, y + dy * s - 20 * s, .45 * s, a, t + k, an)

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
    picanha(img, 215, 560 + 10 * math.sin(t * 2), .62, kp, -8)
    kg = ease((t - (tt[2] - .2)) / .4)
    grilo(img, 890, 560 + 14 * abs(math.sin(t * 3)), .55, kg, t, 4, flip=True)
    draw_text_line(img, 215, 670, [('PICANHA', WHITE)], 38, kp, 4)
    draw_text_line(img, 890, 670, [('GRILO', LEAF)], 38, kg, 4)
    paste_nox(img, W / 2, 600, 1.2, max(.05, eo * (.65 if sus else 1)), 'none', 6 * ease((t - tt[3]) / .5))
    headline(img, SCENES[0]['hl'], .3, t)

def scene2(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(1)
    kd = ease((t - .1) / .4)
    documento(img, 260, 620 + 6 * math.sin(t * 1.5), .9, kd, 'PLANO CLIMA', 'AGRICULTURA')
    k7 = ease((t - (tt[2] - .2)) / .4)
    card(img, 720, 560, 520, 200, GOLD, k7)
    draw_text_line(img, 720, 485, [('ATÉ', WHITE), ('720', GOLD)], 70, k7, 5)
    draw_text_line(img, 720, 572, [('PEQUENOS PRODUTORES', WHITE)], 34, k7, 3)
    k30 = ease((t - (tt[4] - .2)) / .4)
    calendario(img, 720, 830, 'META', 'ATÉ 2030', GOLD, k30)
    # fileira de proteínas alternativas
    ic = [(150, feijao, 'FEIJÃO', tt[5]), (390, cogumelo, 'COGUMELO', tt[5] + .45), (630, None, 'PEIXE', tt[5] + .9), (880, None, 'INSETO', tt[6] - .1)]
    for x, fn, lab, t_in in ic:
        k = ease((t - (t_in - .1)) / .35); yy = 1130 - 20 * (1 - eout((t - t_in) / .4))
        if lab == 'PEIXE': peixe(img, x, yy, .95, k, t)
        elif lab == 'INSETO': grilo(img, x, yy, .5, k, t, 0, flip=True)
        else: fn(img, x, yy, .95 if lab == 'FEIJÃO' else .9, k)
        draw_text_line(img, x, 1225, [(lab, GOLD if lab == 'INSETO' else WHITE)], 34, k, 3)
    paste_nox(img, 940, 1330, .38, 1.0, 'point', 0)
    fonte(img, 'Metrópoles · TV Sim Brasil · ND+ (Plano Clima, ação AGR.E.18)', ease(t / .5))
    headline(img, SCENES[1]['hl'], .3, t)

def scene3(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(2)
    kg = ease((t - (tt[1] - .2)) / .4)
    globo(img, 330, 640, 190, kg, t)
    k2 = ease((t - (tt[2] - .2)) / .4)
    card(img, 790, 600, 420, 230, GOLD, k2)
    draw_text_line(img, 790, 515, [('~2 BILHÕES', GOLD)], 60, k2, 5)
    draw_text_line(img, 790, 600, [('DE PESSOAS', WHITE)], 38, k2, 3)
    draw_text_line(img, 790, 650, [('COMEM INSETO', WHITE)], 38, k2, 3)
    # farofa de içá
    kf = ease((t - (tt[5] - .2)) / .4)
    tigela(img, 640, 1110, 1.0, kf, t)
    draw_text_line(img, 640, 1220, [('FAROFA DE', WHITE), ('IÇÁ', GOLD)], 44, kf, 4)
    draw_text_line(img, 640, 1280, [('(FORMIGA TANAJURA)', (200, 190, 230))], 32, ease((t - (tt[6] - .2)) / .4), 3)
    paste_nox(img, 150, 1300, .45, .7 if t > tt[7] - .2 else 1.0, 'point' if t < tt[7] - .2 else 'cross', 0)
    fonte(img, 'FAO/ONU (2013) · ONU News · Revista Pesquisa FAPESP', ease(t / .5))
    headline(img, SCENES[2]['hl'], .3, t)

def scene4(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(3)
    # apoiar quem produz ≠ mandar comer
    ka = ease((t - (tt[1] - .2)) / .4)
    card(img, 540, 470, 900, 150, GREEN, ka)
    draw_text_line(img, 540, 440, [('APOIAR PRODUTOR', GREEN), ('≠', WHITE), ('MANDAR COMER', RED)], 42, ka, 4)
    # balança: governo × críticos
    kb = ease((t - (tt[3] - .2)) / .4)
    tilt = 3 * math.sin(t * 1.6)
    dy = balanca(img, 540, 840, 1.0, kb, tilt) if kb > 0 else 0
    kgv = ease((t - (tt[3] - .1)) / .4)
    card(img, 285, 760 + dy, 390, 170, BLUE, kgv)
    draw_text_line(img, 285, 700 + dy, [('GOVERNO', BLUE)], 40, kgv, 4)
    draw_text_line(img, 285, 758 + dy, [('"NÃO PREVÊ TROCAR', WHITE)], 28, kgv, 3)
    draw_text_line(img, 285, 793 + dy, [('CARNE POR INSETO"', WHITE)], 28, kgv, 3)
    kcr = ease((t - (tt[5] - .1)) / .4)
    card(img, 795, 760 - dy, 390, 170, RED, kcr)
    draw_text_line(img, 795, 700 - dy, [('CRÍTICOS', RED)], 40, kcr, 4)
    draw_text_line(img, 795, 758 - dy, [('TRECHO SOBRE CARNE', WHITE)], 28, kcr, 3)
    draw_text_line(img, 795, 793 - dy, [('VERMELHA DEMAIS', WHITE)], 28, kcr, 3)
    carimbo(img, 620, 1150, 'SEM META DE CORTE', GOLD, 50, -5, ease((t - (tt[8] - .1)) / .3))
    paste_nox(img, 150, 1290, .45, 1.0, 'raise' if t < tt[1] else 'point', 0)
    fonte(img, 'Metrópoles · nota da Secom · ND+ · HNT', ease(t / .5))
    headline(img, SCENES[3]['hl'], .3, t)

def scene5(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); a = ease(t / .8)
    rr = rg.copy(); rr.putalpha(rr.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(rr, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 60, 5, cy=1000, rmin=440, rmax=700)
    tt = ctimes(4)
    ae = ease((t - (tt[1] - .2)) / .4) * (1 - ease((t - (tt[5] - .3)) / .4))
    if ae > 0:
        calendario(img, 290, 330, 'PÚBLICO', 'MARÇO', GOLD, ae)
        k2 = ae * ease((t - (tt[3] - .2)) / .4)
        layer(img, lambda d, al: (d.line([(500, 330), (565, 330)], fill=GOLD + (al,), width=12), arrow_head(d, 585, 330, 0, 34, GOLD + (al,))), k2)
        calendario(img, 790, 330, 'VIROU MEME', 'DEZEMBRO', RED, k2)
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
