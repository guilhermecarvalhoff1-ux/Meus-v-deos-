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
    dict(min=5.0, hl=[('ESTÁTUA × LOJA', GOLD), ('A TRETA DA HAVAN EM SÃO LUÍS', WHITE)],
         caps=[('UMA *ESTÁTUA DA LIBERDADE', 0), ('DE *35 *METROS', 0), ('PODE FECHAR UMA LOJA', 0), ('DA *HAVAN EM *SÃO *LUÍS.', 0), ('QUE PORRA É ESSA?', 0)]),
    dict(min=5.0, hl=[('O QUE O MP QUER', GOLD)],
         caps=[('O *MINISTÉRIO *PÚBLICO', 0), ('DIZ QUE ELA É *PROPAGANDA', 0), ('E PRECISA DE *LICENÇA.', 0), ('QUER *REGULARIZAR', 0), ('OU *TIRAR,', 0),
               ('MAIS *MEIO *MILHÃO', 0), ('DE INDENIZAÇÃO.', 0)]),
    dict(min=5.0, hl=[('A ORIGINAL É FRANCESA', GOLD)],
         caps=[('E A *ORIGINAL', 0), ('NEM É AMERICANA,', 0), ('CARALHO:', 0), ('FOI FEITA NA *FRANÇA', 0), ('E FOI DE *NAVIO,', 0), ('EM MAIS DE *200 *CAIXAS.', 0)]),
    dict(min=5.0, hl=[('NÃO CONFUNDIR', GOLD)],
         caps=[('*NÃO *CONFUNDIR:', 0), ('O *MP NÃO PEDIU', 0), ('PRA *FECHAR LOJA.', 0), ('QUEM AMEAÇA FECHAR', 0), ('É A *HAVAN,', 0),
               ('QUE DIZ TER *ALVARÁ', 0), ('E TERRENO *PRÓPRIO.', 0)]),
    dict(min=4.0, hl=None, end_hold=1.0,
         caps=[('BRIGA DE *LICENÇA', 0), ('VIROU AMEAÇA', 0), ('DE *FECHAR...', 0.3), ('E ESSA MERDA', 0), ('NEM FOI *JULGADA.', 0),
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
VERDE = (96, 176, 150); VERDE_D = (60, 128, 108)

def sprite(w, h, fn, a, x, y, ang=0, sc=1.0):
    """desenha fn(d, al, L) numa camada w×h, gira/escala e devolve"""
    if a <= 0: return
    L = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); fn(ImageDraw.Draw(L), int(255 * a), L)
    if sc != 1.0: L = L.resize((max(2, int(L.width * sc)), max(2, int(L.height * sc))), Image.LANCZOS)
    if abs(ang) > .05: L = L.rotate(ang, resample=Image.BICUBIC, expand=True)
    return L

def put(img, L, x, y):
    if L is not None: img.alpha_composite(L, (int(x - L.width / 2), int(y - L.height / 2)))

def estatua(img, x, y, s, a, t=0, base=True):
    """estátua genérica com tocha (cobre esverdeado), 300×560; (x,y) = centro"""
    def f(d, al, L):
        c, cd = VERDE + (al,), VERDE_D + (al,)
        if base:
            d.polygon([(95, 560), (205, 560), (195, 470), (105, 470)], fill=STONE + (al,))
            d.rectangle([100, 455, 200, 475], fill=STONE_D + (al,))
        d.polygon([(110, 455), (190, 455), (178, 230), (168, 180), (132, 180), (120, 230)], fill=c)       # manto
        d.line([(140, 200), (150, 450)], fill=cd, width=4); d.line([(160, 200), (172, 450)], fill=cd, width=4)
        d.polygon([(168, 190), (186, 180), (205, 60), (190, 55)], fill=c)                                     # braço erguido
        d.polygon([(185, 62), (212, 62), (208, 40), (189, 40)], fill=cd)                                      # tocha
        fl = 4 * math.sin(t * 6)
        d.polygon([(186, 40), (211, 40), (199 + fl, 4)], fill=GOLD + (al,))
        d.polygon([(118, 230), (100, 300), (112, 306), (132, 236)], fill=c)                                   # braço com placa
        d.rectangle([94, 270, 124, 320], fill=cd)
        d.ellipse([132, 140, 168, 180], fill=c)                                                               # cabeça
        for k in range(7):
            an = math.radians(-160 + k * 23)
            d.line([(150, 155), (150 + 34 * math.cos(an), 152 + 30 * math.sin(an))], fill=c, width=5)       # coroa
    put(img, sprite(300, 560, f, a, x, y, 0, s), x, y)

def regua(img, x, ytop, ybot, a, txt, col=GOLD):
    def f(d, al):
        d.line([(x, ytop), (x, ybot)], fill=col + (al,), width=5)
        for yy in (ytop, ybot): d.line([(x - 18, yy), (x + 18, yy)], fill=col + (al,), width=5)
        n = 7
        for k in range(1, n): yy = ytop + (ybot - ytop) * k / n; d.line([(x - 9, yy), (x + 9, yy)], fill=col + (al,), width=3)
    layer(img, f, a)
    draw_text_line(img, x + 62, (ytop + ybot) / 2 - 24, [(txt, col)], 40, a, 4)

def loja(img, x, y, s, a):
    """loja grande genérica (galpão), sem marca"""
    def f(d, al, L):
        d.rectangle([20, 90, 380, 300], fill=(205, 205, 220, al), outline=(130, 125, 160, al), width=5)
        d.rectangle([20, 70, 380, 100], fill=(110, 100, 150, al))
        d.rectangle([110, 110, 290, 160], fill=(60, 52, 96, al))
        ff = font(34); tw = ff.getlength('LOJA'); d.text((200 - tw / 2, 114), 'LOJA', font=ff, fill=WHITE + (al,))
        d.rectangle([150, 200, 250, 300], fill=(70, 120, 170, al)); d.line([(200, 200), (200, 300)], fill=(40, 70, 110, al), width=4)
        for px in (45, 285): d.rectangle([px, 190, px + 70, 250], fill=(120, 170, 210, al))
    put(img, sprite(400, 310, f, a, x, y, 0, s), x, y)

def navio(img, x, y, s, a, t):
    """navio a vapor genérico com caixas no convés"""
    def f(d, al, L):
        d.rectangle([0, 230, 520, 300], fill=(40, 90, 150, al))
        for k in range(6): d.arc([k * 95 - 30 + (t * 25) % 95, 240, k * 95 + 30 + (t * 25) % 95, 262], 200, 340, fill=(140, 200, 240, al), width=3)
        bob = 4 * math.sin(t * 2)
        d.polygon([(40, 190 + bob), (480, 190 + bob), (440, 250 + bob), (75, 250 + bob)], fill=(40, 32, 40, al))
        d.rectangle([150, 90 + bob, 185, 190 + bob], fill=(170, 60, 50, al)); d.rectangle([150, 90 + bob, 185, 105 + bob], fill=(30, 24, 30, al))
        for r in range(2):
            for c in range(5 - r):
                bx, by = 215 + c * 46 + r * 23, 150 - r * 40 + bob
                d.rectangle([bx, by, bx + 42, by + 40], fill=(186, 140, 84, al), outline=(110, 78, 40, al), width=3)
                d.line([(bx, by), (bx + 42, by + 40)], fill=(110, 78, 40, al), width=2)
        for k in range(3):
            q = (t * .5 + k / 3) % 1
            d.ellipse([160 + q * 40, 70 - q * 70 + bob, 190 + q * 60, 95 - q * 60 + bob], fill=(200, 200, 210, int(al * (1 - q) * .6)))
    put(img, sprite(520, 300, f, a, x, y, 0, s), x, y)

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
    sus = t > tt[4] - .2
    ke = ease((t - (tt[0] - .2)) / .4)
    estatua(img, 175, 620 + 8 * math.sin(t * 1.4), .85, ke, t)
    kr = ease((t - (tt[1] - .2)) / .4)
    regua(img, 320, 430, 860, kr, '35 m')
    kl = ease((t - (tt[2] - .2)) / .4)
    loja(img, 870, 640, .75, kl)
    carimbo(img, 870, 690, 'FECHAR?', RED, 40, -8, ease((t - (tt[2] + .3)) / .3))
    draw_text_line(img, 870, 790, [('SÃO LUÍS (MA)', WHITE)], 32, ease((t - (tt[3] - .2)) / .4), 3)
    paste_nox(img, W / 2, 600, 1.2, max(.05, eo * (.65 if sus else 1)), 'none', 6 * ease((t - tt[4]) / .5))
    headline(img, SCENES[0]['hl'], .3, t)

def scene2(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(1)
    km = ease((t - (tt[0] - .1)) / .4)
    card(img, 540, 450, 920, 130, GOLD, km)
    draw_text_line(img, 540, 418, [('MINISTÉRIO PÚBLICO DO MARANHÃO', WHITE)], 38, km, 4)
    kp = ease((t - (tt[1] - .2)) / .4)
    estatua(img, 220, 760, .62, kp, t)
    draw_text_line(img, 220, 960, [('= PUBLICIDADE?', GOLD)], 36, kp, 4)
    kq = ease((t - (tt[2] - .2)) / .4)
    card(img, 690, 720, 560, 200, BLUE, kq)
    draw_text_line(img, 690, 655, [('PRECISA DE', WHITE)], 38, kq, 4)
    draw_text_line(img, 690, 705, [('LICENÇA PRÓPRIA', BLUE)], 46, kq, 4)
    draw_text_line(img, 690, 765, [('(ALÉM DO ALVARÁ DA LOJA)', (200, 190, 230))], 26, kq, 3)
    kr = ease((t - (tt[3] - .2)) / .4)
    card(img, 300, 1100, 400, 120, GREEN, kr)
    draw_text_line(img, 300, 1072, [('REGULARIZAR', GREEN)], 44, kr, 4)
    kt = ease((t - (tt[4] - .2)) / .4)
    draw_text_line(img, 540, 1072, [('OU', WHITE)], 40, kt, 4)
    card(img, 780, 1100, 400, 120, RED, kt)
    draw_text_line(img, 780, 1072, [('RETIRAR', RED)], 44, kt, 4)
    k5 = ease((t - (tt[5] - .2)) / .4)
    card(img, 470, 1300, 560, 190, GOLD, k5)
    draw_text_line(img, 470, 1225, [('R$ 500 MIL', GOLD)], 70, k5, 6)
    draw_text_line(img, 470, 1320, [('DANO MORAL COLETIVO', WHITE)], 30, k5 * ease((t - (tt[6] - .2)) / .4), 3)
    paste_nox(img, 940, 1330, .38, 1.0, 'point', 0)
    fonte(img, 'CNN Brasil · Brazil Journal · Congresso em Foco · NN1', ease(t / .5))
    headline(img, SCENES[1]['hl'], .3, t)

def scene3(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(2)
    ko = ease((t - .1) / .4)
    estatua(img, 200, 680 + 6 * math.sin(t * 1.5), .9, ko, t)
    draw_text_line(img, 200, 950, [('A ORIGINAL', WHITE)], 34, ko, 3)
    kf = ease((t - (tt[3] - .2)) / .4)
    card(img, 700, 600, 560, 260, GOLD, kf)
    draw_text_line(img, 700, 500, [('FEITA NA', WHITE)], 40, kf, 4)
    draw_text_line(img, 700, 555, [('FRANÇA', GOLD)], 72, kf, 6)
    draw_text_line(img, 700, 660, [('ESCULTOR BARTHOLDI · ESTRUTURA EIFFEL', (200, 190, 230))], 22, kf, 2)
    kn = ease((t - (tt[4] - .2)) / .4)
    nx = lerp(380, 640, ease((t - tt[4]) / 3.0))
    navio(img, nx, 1080, 1.0, kn, t)
    draw_text_line(img, 110, 1210, [('FRANÇA', WHITE)], 32, kn, 3)
    draw_text_line(img, 970, 1210, [('EUA', WHITE)], 32, kn, 3)
    layer(img, lambda d, al: (d.line([(200, 1232), (900, 1232)], fill=GOLD + (al,), width=5), arrow_head(d, 915, 1232, 0, 22, GOLD + (al,))), kn)
    kc = ease((t - (tt[5] - .2)) / .4)
    draw_text_line(img, 540, 1270, [('+200 CAIXAS', GOLD), ('· 1885', WHITE)], 46, kc, 4)
    paste_nox(img, 940, 1330, .38, 1.0 if t < tt[3] else .8, 'raise' if t < tt[3] - .2 else 'point', 0)
    fonte(img, 'National Park Service · History.com', ease(t / .5))
    headline(img, SCENES[2]['hl'], .3, t)

def scene4(img, t, u):
    img.alpha_composite(background('plain'))
    tt = ctimes(3)
    ka = ease((t - (tt[1] - .2)) / .4)
    card(img, 540, 470, 900, 190, GREEN, ka)
    draw_text_line(img, 540, 392, [('MP PEDE:', GREEN), ('LICENÇA OU RETIRADA', WHITE)], 38, ka, 4)
    kx = ease((t - (tt[2] - .2)) / .4)
    draw_text_line(img, 540, 446, [('≠', GOLD)], 40, kx, 4)
    draw_text_line(img, 540, 494, [('FECHAR A LOJA', RED)], 40, kx, 4)
    kb = ease((t - (tt[3] - .2)) / .4)
    tilt = 3 * math.sin(t * 1.6)
    dy = balanca(img, 540, 860, 1.0, kb, tilt) if kb > 0 else 0
    kc = ease((t - (tt[3] - .1)) / .4)
    card(img, 285, 780 + dy, 390, 170, RED, kc)
    draw_text_line(img, 285, 720 + dy, [('MP', RED)], 40, kc, 4)
    draw_text_line(img, 285, 778 + dy, [('PROPAGANDA', WHITE)], 26, kc, 3)
    draw_text_line(img, 285, 813 + dy, [('SEM LICENÇA', WHITE)], 26, kc, 3)
    kf = ease((t - (tt[4] - .1)) / .4)
    card(img, 795, 780 - dy, 390, 170, BLUE, kf)
    draw_text_line(img, 795, 720 - dy, [('HAVAN', BLUE)], 40, kf, 4)
    draw_text_line(img, 795, 778 - dy, [('TEM ALVARÁ,', WHITE)], 26, kf * ease((t - (tt[5] - .2)) / .4), 3)
    draw_text_line(img, 795, 813 - dy, [('TERRENO PRÓPRIO', WHITE)], 26, kf * ease((t - (tt[6] - .2)) / .4), 3)
    kp = ease((t - (tt[6] + .2)) / .4)
    card(img, 600, 1130, 640, 110, GREY, kp)
    draw_text_line(img, 600, 1105, [('PREFEITURA:', GREY), ('PEDIU FIM DA AÇÃO', WHITE)], 30, kp, 3)
    paste_nox(img, 150, 1290, .45, 1.0, 'raise' if t < tt[1] else 'point', 0)
    fonte(img, 'CNN Brasil · Congresso em Foco · NN1 · Brazil Journal', ease(t / .5))
    headline(img, SCENES[3]['hl'], .3, t)

def scene5(img, t, u):
    img.alpha_composite(background('ring'))
    rg = ring(470); a = ease(t / .8)
    rr = rg.copy(); rr.putalpha(rr.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(rr, (int(W / 2 - rg.width / 2), int(1000 - rg.height / 2)))
    particles(img, t, 60, 5, cy=1000, rmin=440, rmax=700)
    tt = ctimes(4)
    ap = ease((t - (tt[0] - .2)) / .4) * (1 - ease((t - (tt[3] - .3)) / .4))
    if ap > 0:
        draw_text_line(img, W / 2, 230, [('BRIGA DE', WHITE), ('LICENÇA', BLUE)], 50, ap, 5)
        draw_text_line(img, W / 2, 300, [('VIROU', WHITE), ('AMEAÇA DE FECHAR', RED)], 50, ap * ease((t - (tt[1] - .2)) / .4), 5)
    ks = ease((t - (tt[4] - .2)) / .3) * (1 - ease((t - (tt[5] - .3)) / .3))
    carimbo(img, W / 2, 300, 'AINDA NÃO JULGADO', RED, 60, -4, ks)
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
