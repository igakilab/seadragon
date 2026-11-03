"""ui.py"""
import os
import math
import random
import pygame

WIDTH, HEIGHT = 1280, 720
FULLSCREEN = False

ZOOM_MAX   = 1.40
ZOOM_SLOW  = 0.06
ZOOM_RUSH  = 0.34

# GAME OVER 演出の調整用
CRASH_AT   = 0.30     # 衝突する瞬間（0.0〜1.0 の進行度）
CRASH_ZOOM = 0.34     # 突進でどこまで寄るか
SHAKE_AMP  = 26       # 衝突時の画面の揺れ幅（px）
BOSS_DOWN_BURST = 1.35 #ボス撃破演出
BOSS_LOSE_DUR = 2.2
LOSE_FADE_AT = 0.55   #被弾演出終了後に暗転開始
CRASH_FADE = 0.92     # 行き止まりが出きるタイミング（CRASH_AT に対する割合）
SINK_PAN   = 0.95     # どれだけ視点が下がるか（0.0〜1.0）
SINK_LEVEL = 0.66     # 最終的な水位（画面高さに対する割合）

# 滝落下の演出。(画像, 開始, 終了, ズーム開始, ズーム終了, 縦位置開始, 縦位置終了, 加速)
# 進行度 0.0〜1.0 のどこで何枚目を出すか。前後を少し重ねてクロスフェードさせる
FALL_FRAMES = [
    ("fall1.png", 0.00, 0.21, 1.00, 1.14, -0.60,  0.25, True),
    ("fall2.png", 0.17, 0.41, 1.20, 1.02, -0.95,  0.95, False),
    ("fall3.png", 0.38, 0.60, 1.02, 1.24, -0.95,  0.95, False),
    ("fall4.png", 0.56, 0.79, 1.04, 1.32, -0.55,  0.85, True),
    ("fall5.png", 0.75, 1.00, 1.34, 1.02,  0.35,  0.00, False),
]
#FALL_FRAMESの左から2, 3項目目で画像の時間調整
FALL_IMPACT = 0.75    # 着水する瞬間
FALL_FADE   = 0.05    # 1枚ごとのクロスフェードの長さ

_BASE = os.path.dirname(os.path.abspath(__file__))
BG_DIR = os.path.join(_BASE, "assets", "bg")
UI_DIR = os.path.join(_BASE, "assets", "ui")

BGM_DIR = os.path.join(_BASE, "assets", "bgm")
SE_DIR  = os.path.join(_BASE, "assets", "se")
_current_bgm = None

def play_bgm(name, loop=-1, volume=0.5):
    global _current_bgm
    if _current_bgm == name:
        return
    _current_bgm = name
    path = os.path.join(BGM_DIR, name)
    if not os.path.exists(path):
        print(f"[ui] BGMファイルが見つかりません: {path}")
        return
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(loop)
    except Exception as e:
        print(f"[ui] BGM再生エラー: {e}")

def play_se(name, volume=0.7):
    path = os.path.join(SE_DIR, name)
    if not os.path.exists(path):
        print(f"[ui] SEファイルが見つかりません: {path}")
        return
    try:
        sound = pygame.mixer.Sound(path)
        sound.set_volume(volume)
        sound.play()
    except Exception as e:
        print(f"[ui] SE再生エラー: {e}")

SIGN_RECT = pygame.Rect( 290,  38,  700, 116)   # 画面中央に左右対称（右端990でカメラを避ける）
CARD_L    = pygame.Rect(  85, 225,  360, 330)
CARD_R    = pygame.Rect( 835, 225,  360, 330)
TIMER_C   = (WIDTH // 2, 275)
CAM_RECT  = pygame.Rect(1004,  30,  248, 140)
DEST_L    = pygame.Rect(  85, 566,  360,  46)
DEST_R    = pygame.Rect( 835, 566,  360,  46)
CHOSEN    = pygame.Rect( 410, 190,  460, 340)   # suspense で中央に出すカード
VOTE_Y    = 400

CHECK_CAM = pygame.Rect( 360, 230,  560, 315)
CHECK_GAUGE = pygame.Rect( 440, 580,  400, 18)

# ボス戦だけレイアウトを変える。選択肢を下に寄せて中央をボスに明け渡す
BOSS_CARD_L  = pygame.Rect( 120, 552,  420,  92)
BOSS_CARD_R  = pygame.Rect( 740, 552,  420,  92)
BOSS_C       = (WIDTH // 2, 382)                  # ボス画像の中心
BOSS_H       = 420                                # ボス画像の高さの目安（px）
BOSS_HP_C    = (182, 192)
MY_HP_C      = (182, 686)
BOSS_TIMER_C = (1105, 300)                        # ボス戦だけタイマーを右に逃がす

FONTS = "meiryo,yugothic,msgothic,notosanscjkjp,notosansjp,ipagothic,takaogothic"

_screen = None
_font_cache   = {}
_img_cache    = {}
_bgsrc_cache  = {}
_last_bg      = None
_bg_t0        = 0


def init(surface=None):
    global _screen
    pygame.init()
    try:
        pygame.mixer.init()  # ミキサーの初期化
    except Exception as e:
        print(f"[ui] mixer init error: {e}")
    if surface is not None:
        _screen = surface
        return
    flags = pygame.FULLSCREEN if FULLSCREEN else 0
    _screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
    pygame.display.set_caption("quiz game")


def _font(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.SysFont(FONTS, size, bold=bold)
    return _font_cache[key]


def _img(directory, name):
    if not name:
        return None
    key = os.path.join(directory, name)
    if key not in _img_cache:
        try:
            _img_cache[key] = pygame.image.load(key).convert_alpha()
        except Exception:
            _img_cache[key] = None
    return _img_cache[key]


def _placeholder_bg(name):
    """素材が無くても落ちないようにするための代用画像"""
    surf = pygame.Surface((WIDTH, HEIGHT))
    seed = sum(ord(c) for c in (name or "none"))
    top = ((seed * 37) % 90 + 20, (seed * 53) % 90 + 30, (seed * 71) % 90 + 60)
    for y in range(HEIGHT):
        r = y / HEIGHT
        pygame.draw.line(surf, (int(top[0] * (1 - r * .7)),
                                int(top[1] * (1 - r * .7)),
                                int(top[2] * (1 - r * .5))), (0, y), (WIDTH, y))
    f = _font(26)
    t = f.render(f"[背景未設定] {name or '-'}", True, (255, 255, 255))
    surf.blit(t, t.get_rect(center=(WIDTH // 2, HEIGHT - 40)))
    return surf


def _bg_source(name):
    if name not in _bgsrc_cache:
        img = _img(BG_DIR, name) or _placeholder_bg(name)
        tw, th = int(WIDTH * ZOOM_MAX), int(HEIGHT * ZOOM_MAX)
        iw, ih = img.get_size()
        scale = max(tw / iw, th / ih)
        # int() の切り捨てで 1px 足りなくなることがあるので、必ず tw,th 以上を確保する
        big = pygame.transform.smoothscale(
            img, (max(tw, math.ceil(iw * scale)), max(th, math.ceil(ih * scale))))
        rect = pygame.Rect(0, 0, tw, th)
        rect.center = big.get_rect().center
        _bgsrc_cache[name] = big.subsurface(rect).copy().convert()
    return _bgsrc_cache[name]


def _draw_bg(name, zoom=1.0, alpha=255, oy=0.0, ox=0.0):
    """oy/ox: -1.0〜1.0 で切り出し位置をずらす（oy が + で下＝視点が沈む）"""
    src = _bg_source(name)
    zoom = max(1.0, min(zoom, ZOOM_MAX))
    sw, sh = src.get_size()
    rw, rh = int(sw / zoom), int(sh / zoom)
    rect = pygame.Rect(0, 0, rw, rh)
    cx, cy = src.get_rect().center
    rect.center = (cx + int((sw - rw) / 2 * max(-1.0, min(1.0, ox))),
                   cy + int((sh - rh) / 2 * max(-1.0, min(1.0, oy))))
    view = pygame.transform.smoothscale(src.subsurface(rect), (WIDTH, HEIGHT))
    if alpha < 255:
        view.set_alpha(alpha)
    _screen.blit(view, (0, 0))


def _seg(p, a, b):
    """進行度 p を、区間 [a, b] の中の 0.0〜1.0 に変換する"""
    if p <= a:
        return 0.0
    if p >= b:
        return 1.0
    return (p - a) / (b - a)


def _ease_out(t):
    return 1 - (1 - t) ** 3


def _ease_in(t):
    return t * t * t


def _ease_out_back(t, s=1.9):
    """1.0 を少し行き過ぎてから戻る＝バウンス"""
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def _wrap(text, font, max_w):
    lines, cur = [], ""
    for ch in str(text):
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if cur and font.size(cur + ch)[0] > max_w:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def _text(s, size, color, center, bold=False, outline=(0, 0, 0), ow=2):
    f = _font(size, bold)
    img = f.render(str(s), True, color)
    r = img.get_rect(center=center)
    if ow:
        o = f.render(str(s), True, outline)
        for dx, dy in ((-ow, 0), (ow, 0), (0, -ow), (0, ow),
                       (-ow, -ow), (ow, -ow), (-ow, ow), (ow, ow)):
            _screen.blit(o, r.move(dx, dy))
    _screen.blit(img, r)


def _text_surf(s, size, color, bold=False, outline=(0, 0, 0), ow=3):
    """縁取り付きテキストを Surface で返す（拡大・透過させたいとき用）"""
    f = _font(size, bold)
    img = f.render(str(s), True, color)
    if not ow:
        return img
    w, h = img.get_size()
    surf = pygame.Surface((w + ow * 2, h + ow * 2), pygame.SRCALPHA)
    o = f.render(str(s), True, outline)
    for dx, dy in ((-ow, 0), (ow, 0), (0, -ow), (0, ow),
                   (-ow, -ow), (ow, -ow), (-ow, ow), (ow, ow)):
        surf.blit(o, (ow + dx, ow + dy))
    surf.blit(img, (ow, ow))
    return surf


def _blit(surf, center, scale=1.0, alpha=255):
    if scale != 1.0:
        w, h = surf.get_size()
        surf = pygame.transform.smoothscale(
            surf, (max(1, int(w * scale)), max(1, int(h * scale))))
    if alpha < 255:
        surf = surf.copy()
        surf.set_alpha(int(alpha))
    _screen.blit(surf, surf.get_rect(center=center))


def _text_block(s, rect, size, color, bold=False, outline=None, line_gap=6):
    """rect に収まるまでフォントを縮めて複数行で描く"""
    while size > 14:
        f = _font(size, bold)
        lines = _wrap(s, f, rect.w - 24)
        h = len(lines) * (f.get_height() + line_gap) - line_gap
        if h <= rect.h - 12:
            break
        size -= 2
    f = _font(size, bold)
    lines = _wrap(s, f, rect.w - 24)
    h = len(lines) * (f.get_height() + line_gap) - line_gap
    y = rect.centery - h // 2 + f.get_height() // 2
    for ln in lines:
        _text(ln, size, color, (rect.centerx, y), bold,
              outline=outline, ow=(2 if outline else 0))
        y += f.get_height() + line_gap


def _panel(rect, name, fallback_fill, fallback_edge, radius=18):
    """UI画像があれば貼る。無ければ角丸矩形で代用する"""
    img = _img(UI_DIR, name)
    if img:
        _screen.blit(pygame.transform.smoothscale(img, rect.size), rect.topleft)
    else:
        pygame.draw.rect(_screen, fallback_fill, rect, border_radius=radius)
        pygame.draw.rect(_screen, fallback_edge, rect, width=5, border_radius=radius)


def _sign(text):
    _panel(SIGN_RECT, "sign.png", (150, 96, 46), (96, 58, 24), radius=6)
    _text_block(text, SIGN_RECT.inflate(-40, -20), 42, (255, 255, 255),
                bold=True, outline=(60, 30, 10))


def _card(rect, text, highlight=None):
    _panel(rect, "card.png", (250, 250, 250), (110, 110, 120))
    _text_block(text, rect.inflate(-30, -30), 64, (25, 25, 30), bold=True)
    if highlight:
        pygame.draw.rect(_screen, highlight, rect.inflate(14, 14),
                         width=8, border_radius=24)


def _dest(rect, label):
    """カードの下に「この選択肢を選ぶとどこへ行くか」を出す"""
    if not label:
        return
    plate = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(plate, (0, 0, 0, 145), plate.get_rect(), border_radius=rect.h // 2)
    _screen.blit(plate, rect.topleft)
    _text(f"→ {label}", 26, (180, 225, 255), rect.center, bold=True, ow=2)


def _timer(t, center=None):
    """背景の色に負けないよう、半透明の下地を敷いてから描く"""
    center = center or TIMER_C
    f = _font(82, True)
    txt = f"{t:.2f}"
    w, h = f.size(txt)
    plate = pygame.Rect(0, 0, w + 56, h + 12)
    plate.center = center
    s = pygame.Surface(plate.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (0, 0, 0, 130), s.get_rect(), border_radius=plate.h // 2)
    _screen.blit(s, plate.topleft)
    _text(txt, 82, (255, 220, 0), center, bold=True, ow=3)


def _hud(state):
    band = pygame.Surface((WIDTH, 76), pygame.SRCALPHA)
    pygame.draw.rect(band, (0, 0, 0, 110), band.get_rect())
    _screen.blit(band, (0, HEIGHT - 76))
    d, md = state.get("depth"), state.get("max_depth")
    if d and md:
        _text(f"{d} / {md} 問目", 30, (255, 255, 255), (110, 180), bold=True)
    if state.get("scene") == "question":
        _text(f"L {state.get('left', 0)}   /   R {state.get('right', 0)}",
              48, (255, 255, 255), (WIDTH // 2, VOTE_Y), bold=True)


def _draw_camera(frame, rect):
    if frame is None:
        return
    import cv2
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB).transpose(1, 0, 2)
    surf = pygame.transform.smoothscale(pygame.surfarray.make_surface(rgb), rect.size)
    _screen.blit(surf, rect.topleft)
    pygame.draw.rect(_screen, (230, 230, 230), rect, width=3, border_radius=4)


def _draw_path(path, y, p, t0, t1):
    """通った経路を1つずつ順に出す"""
    if not path:
        return
    size = 32 if len(path) <= 7 else 24     # 長くなったら小さくして横幅に収める
    f = _font(size, True)
    parts = []
    for i, label in enumerate(path):
        if i:
            parts.append(" → ")
        parts.append(label)
    widths = [f.size(t)[0] for t in parts]
    x = WIDTH // 2 - sum(widths) // 2
    step = (t1 - t0) / len(path)
    for i, t in enumerate(parts):
        a = _seg(p, t0 + (i // 2) * step, t0 + (i // 2 + 1) * step)
        if a > 0:
            _blit(_text_surf(t, size, (255, 255, 255) if i % 2 == 0 else (150, 200, 240), True),
                  (x + widths[i] // 2, y), alpha=255 * a)
        x += widths[i]


def _flood(p):
    """画面下から水が波打ちながらせり上がる。背景が何であっても成立する"""
    lvl = _ease_out(_seg(p, CRASH_AT + 0.02, 0.88))
    if lvl <= 0:
        return
    top = HEIGHT - int(HEIGHT * SINK_LEVEL * lvl)
    pts = []
    for x in range(0, WIDTH + 17, 16):
        x = min(x, WIDTH)
        y = top + int(10 * math.sin(x / 115.0 + p * 6.5)) + int(5 * math.sin(x / 43.0 - p * 11))
        pts.append((x, y))
    layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.polygon(layer, (10, 34, 74, 210), pts + [(WIDTH, HEIGHT), (0, HEIGHT)])
    pygame.draw.lines(layer, (205, 235, 255, 235), False, pts, 4)
    for i in range(14):                                   # 水面から立ちのぼる泡
        bx = int((i * 97 + 40) % WIDTH)
        ph = (p * 1.6 + i * 0.13) % 1.0
        pygame.draw.circle(layer, (210, 240, 255, int(200 * (1 - ph))),
                           (bx, top - int(150 * ph)), 3 + (i % 4), 2)
    _screen.blit(layer, (0, 0))


def _result_clear(state, p):
    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((0, 0, 0, int(85 * _seg(p, 0.0, 0.25))))
    _screen.blit(ov, (0, 0))

    # 2.4倍の大きさから弾んで着地
    _blit(_text_surf("CLEAR!", 92, (255, 225, 90), True, ow=4), (WIDTH // 2, 195),
          2.4 + (1.0 - 2.4) * _ease_out_back(_seg(p, 0.0, 0.40)))

    a = _seg(p, 0.38, 0.72)
    if p >= 0.98:
        _blit(_text_surf("Enter でタイトルへ", 34, (205, 205, 205)), (WIDTH // 2, 360))
    
    c_alpha = _seg(p, 0.70, 1.00)
    if c_alpha > 0:
        credit_text = "BGM,SE : BGM工房404 / OtoLogic / ポケットサウンド – https://pocket-se.info/ 音楽：ユーフルカ https://youfulca.com/"
        surf = _text_surf(credit_text, 18, (200, 200, 200), ow=1)
        # 右端から 30px 空けた位置（WIDTH - 30）に右揃えで配置
        _screen.blit(surf, surf.get_rect(right=WIDTH - 30, bottom=HEIGHT - 20))


def _result_gameover(state, p):
    boss = state.get("boss_lose")
    if not boss:
        _flood(p)

    f = 1.0 - _seg(p, CRASH_AT, CRASH_AT + 0.10)          # 衝突の白フラッシュ
    if p >= CRASH_AT and f > 0 and not boss:
        fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        fl.fill((255, 255, 255, int(190 * f)))
        _screen.blit(fl, (0, 0))

    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((4, 10, 34, int(150 * _seg(p, CRASH_AT, CRASH_AT + 0.30))))
    _screen.blit(ov, (0, 0))

    a = _seg(p, CRASH_AT + 0.06, 0.66)
    if a > 0:
        _blit(_text_surf("GAME OVER", 92, (235, 235, 235), True, ow=4),
              (WIDTH // 2, 168 + int(35 * _ease_out(a))), alpha=255 * a)

    c = _seg(p, 0.58, 0.76)                               # 答え合わせは衝突後に
    ct = state.get("correct_text")
    if c > 0 and ct:
        _blit(_text_surf(f"正解は「{ct}」", 46, (255, 226, 120), True, ow=3),
              (WIDTH // 2, 300), alpha=255 * c)

    if p >= 0.98:
        _blit(_text_surf("Enter でタイトルへ", 34, (195, 195, 195)), (WIDTH // 2, 410))
    
    c_alpha = _seg(p, 0.70, 1.00)
    if c_alpha > 0:
        credit_text = "BGM,SE : BGM工房404 / OtoLogic / ポケットサウンド – https://pocket-se.info/ 音楽：ユーフルカ https://youfulca.com/"
        surf = _text_surf(credit_text, 18, (200, 200, 200), ow=1)
        # 右端から 30px 空けた位置（WIDTH - 30）に右揃えで配置
        _screen.blit(surf, surf.get_rect(right=WIDTH - 30, bottom=HEIGHT - 20))


def _falling(state, p):
    """5枚の絵をパンとズームで繋いで落下に見せる。縦に動かすのが肝"""
    _draw_bg(state.get("bg"), 1.0 + ZOOM_SLOW)            # 1枚目が乗るまでの下地

    shake = 0.0
    if 0.23 < p < FALL_IMPACT:
        shake = math.sin(p * 90.0) * 0.05
    elif FALL_IMPACT <= p < FALL_IMPACT + 0.11:           # 着水の衝撃
        k = (p - FALL_IMPACT) / 0.11
        shake = math.sin(k * 30.0) * 0.18 * (1.0 - k)

    for name, t0, t1, z0, z1, o0, o1, accel in FALL_FRAMES:
        if not (t0 <= p <= t1 + 0.001):
            continue
        q = (p - t0) / (t1 - t0)
        e = _ease_in(q) if accel else q
        a = int(255 * min(1.0, (p - t0) / FALL_FADE))
        _draw_bg(name, z0 + (z1 - z0) * e, a, o0 + (o1 - o0) * e, shake)

    if FALL_IMPACT <= p < FALL_IMPACT + 0.07:
        f = 1.0 - (p - FALL_IMPACT) / 0.07
        fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        fl.fill((255, 255, 255, int(200 * f)))
        _screen.blit(fl, (0, 0))

    nxt = state.get("next_bg")                            # しぶきが晴れて到着
    if nxt:
        a = _seg(p, 0.86, 1.0)
        if a > 0:
            _draw_bg(nxt, 1.0, int(255 * a))


def _heart(cx, cy, size, color, edge=(20, 20, 20)):
    pts = []
    for i in range(0, 360, 6):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t)
              - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 16.0, cy + y * size / 16.0))
    pygame.draw.polygon(_screen, color, pts)
    pygame.draw.polygon(_screen, edge, pts, 2)


def _hp_row(center, label, total, left, size, color):
    """減ったぶんは消さずに灰色で残す。残り何回かが一目で分かる"""
    f  = _font(22, True)
    lw = f.size(label)[0]
    gap = int(size * 1.45)
    r = pygame.Rect(0, 0, lw + gap * total + 46, size + 22)
    r.center = center
    plate = pygame.Surface(r.size, pygame.SRCALPHA)
    pygame.draw.rect(plate, (0, 0, 0, 150), plate.get_rect(), border_radius=r.h // 2)
    _screen.blit(plate, r.topleft)
    _text(label, 22, (255, 255, 255), (r.left + 18 + lw // 2, r.centery),
          bold=True, ow=0)
    x = r.left + 18 + lw + 14 + gap // 2
    for i in range(total):
        _heart(x, r.centery, size, color if i < left else (70, 70, 80))
        x += gap


def _silhouette(surf, color, alpha):
    """絵と同じ形の、べた塗りの影を作る。
    四角いサーフェス全体を塗ると透明な部分まで色がつくので、形だけ取り出す"""
    sil = surf.copy()
    sil.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)   # 形はそのまま真っ白に
    sil.fill(color + (255,), special_flags=pygame.BLEND_RGBA_MULT)      # その白を好きな色にする
    sil.set_alpha(max(0, min(255, alpha)))
    return sil


def _draw_boss(cx, cy, scale, tint, angle=0.0, alpha=255, white=0.0):
    img = _img(UI_DIR, "boss_char.png")
    if img:
        w, h = img.get_size()
        k = BOSS_H * scale / h
        s = pygame.transform.smoothscale(img, (max(1, int(w * k)), max(1, int(h * k))))
    else:                                   # 絵が来るまでの仮置き
        s = pygame.Surface((int(BOSS_H * scale), int(BOSS_H * scale)), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (48, 36, 84), s.get_rect().inflate(-40, -120))
        _r = s.get_rect()
        pygame.draw.ellipse(s, (62, 48, 104),
                            (_r.w * 0.26, _r.h * 0.08, _r.w * 0.48, _r.h * 0.42))
    if tint > 0:
        s = s.copy()
        s.blit(_silhouette(s, (255, 40, 40), int(190 * tint)), (0, 0))

    if white > 0:                          # 撃破のとき白く飛ばす
        s = s.copy()
        s.blit(_silhouette(s, (255, 255, 255), int(240 * white)), (0, 0))
    
    if angle:
        s = pygame.transform.rotate(s, angle)
    
    if alpha < 255:
        s = s.copy()
        s.set_alpha(max(0, int(alpha)))
    _screen.blit(s, s.get_rect(center=(cx, cy)))


    # 撃破のときに飛び散る破片。
_r = random.Random(7)
_SHARDS = [(_r.uniform(-math.pi, math.pi), _r.uniform(260, 760),
            _r.uniform(9, 26), _r.uniform(0.0, 0.10)) for _ in range(46)]


def _shards(cx, cy, t, power=1.0):
    """中心から破片が飛び散る。t は飛び始めてからの秒数"""
    if t <= 0:
        return
    for ang, spd, size, delay in _SHARDS:
        u = t - delay
        if u <= 0:
            continue
        x = cx + math.cos(ang) * spd * u * power
        y = cy + math.sin(ang) * spd * u * power + 520 * u * u 
        a = max(0.0, 1.0 - u / 1.05)
        if a <= 0:
            continue
        p = pygame.Surface((int(size), int(size)), pygame.SRCALPHA)
        pygame.draw.rect(p, (255, 236, 170, int(255 * a)), p.get_rect(), border_radius=2)
        _screen.blit(p, (int(x), int(y)))


def _slash(cx, cy, t):
    """斬撃。白い線が斜めに走って、すぐ消える"""
    a = max(0.0, 1.0 - t / 0.22)
    if a <= 0:
        return
    for i, (dx, dy, wdt) in enumerate(((-1, -1, 10), (-1, -1, 4), (-1, 1, 7))):
        L = int(BOSS_H * (0.75 + 0.1 * i) * min(1.0, t / 0.06 + 0.35))
        ox = 30 * (i - 1)
        pygame.draw.line(_screen, (255, 255, 255),
                         (cx + ox - dx * L // 2, cy - dy * L // 2),
                         (cx + ox + dx * L // 2, cy + dy * L // 2),
                         max(1, int(wdt * a)))


def _boss_fight(state, frame):
    """ボス戦の画面。カードを下に寄せて、空いた中央をボスに使う"""
    scene = state.get("scene")
    fb    = state.get("fb_t", 0.0)
    res   = state.get("judge_result")
    turn  = state.get("boss_hit", True)
    dmg   = scene == "feedback" and res == "correct" and turn 
    hit   = scene == "feedback" and res != "correct" and turn
    lose  = hit and state.get("my_hp", 1) <= 0
    VOTE_Y = 680
    
    down  = dmg and state.get("boss_hp", 1) <= 0      # 最後の一撃

    flash = back = tint = red = 0.0
    shake = 0
    angle = 0.0
    alpha = 255
    white = 0.0

    if down:                                 # 撃破。斬撃 → 硬直 → 傾いて倒れる → 爆散
        flash = max(0.0, 1.0 - fb / 0.18)
        if fb < 0.55:
            white = 0.9 * abs(math.sin(fb * 26))
            shake = int(math.sin(fb * 52) * SHAKE_AMP * 0.8)
        elif fb < BOSS_DOWN_BURST:           # ゆっくり傾いて沈む
            u = (fb - 0.55) / (BOSS_DOWN_BURST - 0.55)
            angle = -42 * _ease_in(u)
            back  = u
            white = 0.25 + 0.55 * u
            alpha = int(255 * (1.0 - 0.35 * u))
        else:                                # 破片になって消える
            alpha = 0
            flash = max(flash, max(0.0, 1.0 - (fb - BOSS_DOWN_BURST) / 0.22))
    elif dmg:                                # 光る → 仰け反る → 赤く点滅
        flash = max(0.0, 1.0 - fb / 0.14)
        back  = max(0.0, 1.0 - max(0.0, fb - 0.05) / 0.45)
        if 0.05 < fb < 0.75:
            tint = 0.75 * abs(math.sin((fb - 0.05) * 18))
    elif hit:                                # 赤く点滅しながら横に揺れる
        red   = max(0.0, 1.0 - fb / 0.6) * abs(math.sin(fb * 22))
        shake = int(math.sin(fb * 40) * SHAKE_AMP * max(0.0, 1.0 - fb / 0.5))

    if alpha > 0:
        _draw_boss(BOSS_C[0] + shake, BOSS_C[1] + int(back * 55),
                   1.0 - 0.05 * back, tint, angle, alpha, white)

    _sign(state.get("text", ""))
    hl_l = hl_r = None
    if scene == "feedback" and state.get("answer_side"):
        ok, ng = (60, 220, 110), (235, 70, 70)
        hl_l = ok if state["answer_side"] == "left"  else ng
        hl_r = ok if state["answer_side"] == "right" else ng
    _card(BOSS_CARD_L, state.get("choice1", ""), hl_l)
    _card(BOSS_CARD_R, state.get("choice2", ""), hl_r)

    bmax = state.get("boss_hp_max", 3); bhp = state.get("boss_hp", bmax)
    mmax = state.get("my_hp_max", 3);   mhp = state.get("my_hp", mmax)
    if dmg and fb < 0.45:                    # ハートが割れるのはアニメの途中
        bhp += 1
    if hit and fb < 0.40:
        mhp += 1
    _hp_row(BOSS_HP_C, "ボス",   bmax, min(bhp, bmax), 30, (255, 80, 90))
    _hp_row(MY_HP_C,   "あなた", mmax, min(mhp, mmax), 28, (90, 230, 255))

    if scene == "question":
        _timer(state.get("time_left", 0), BOSS_TIMER_C)
        _draw_camera(frame, CAM_RECT)
        _text(f"L {state.get('left', 0)}   /   R {state.get('right', 0)}",
              48, (255, 255, 255), (WIDTH // 2, VOTE_Y), bold=True)

    if dmg:                                  # 当たった瞬間の斬撃と、飛び散る破片
        _slash(BOSS_C[0], BOSS_C[1], fb)
        _shards(BOSS_C[0], BOSS_C[1] - 30, fb - 0.04, 0.45)

    if down and fb >= BOSS_DOWN_BURST:
        _shards(BOSS_C[0], BOSS_C[1], fb - BOSS_DOWN_BURST, 1.0)

    if lose:
        u = (fb - LOSE_FADE_AT) / (BOSS_LOSE_DUR - LOSE_FADE_AT)
        if u > 0:
            fade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fade.fill((0, 0, 0, int(255 * min(1.0, u) ** 1.6)))
            _screen.blit(fade, (0, 0))

    if flash > 0:
        fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        fl.fill((255, 255, 255, int(220 * flash)))
        _screen.blit(fl, (0, 0))
    
    if down and fb >= BOSS_DOWN_BURST + 0.12:
        a = min(1.0, (fb - BOSS_DOWN_BURST - 0.12) / 0.18)
        sc = 1.0 + 0.6 * (1.0 - _ease_out_back(a))
        _blit(_text_surf("げきは！", int(92 * sc), (255, 235, 150), bold=True, ow=4),
              (WIDTH // 2, BOSS_C[1] - 20), alpha=255 * a)
    if red > 0:
        fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        fl.fill((255, 30, 30, int(130 * red)))
        _screen.blit(fl, (0, 0))


def _people(state):
    n = max(1, int(state.get("max_people", 6)))

    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 150))
    _screen.blit(ov, (0, 0))

    _text("なんにんで あそびますか？", 58, (255, 255, 255),
          (WIDTH // 2, 170), bold=True, ow=3)
    _text("係の人が数字キーを押してください", 30, (205, 205, 205),
          (WIDTH // 2, 238))

    bw, gap = 150, 24
    total = n * bw + (n - 1) * gap
    x0 = (WIDTH - total) // 2
    for i in range(n):
        r = pygame.Rect(x0 + i * (bw + gap), 330, bw, 150)
        plate = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(plate, (0, 0, 0, 170), plate.get_rect(), border_radius=18)
        pygame.draw.rect(plate, (255, 255, 255, 110), plate.get_rect(),
                         width=3, border_radius=18)
        _screen.blit(plate, r.topleft)
        _text(str(i + 1), 76, (255, 235, 150),
              (r.centerx, r.centery - 14), bold=True, ow=3)
        _text("にん", 28, (225, 225, 225), (r.centerx, r.centery + 44), bold=True)

    _text("※ ここで決めた人数で正解を判定します", 30, (160, 215, 255),
          (WIDTH // 2, 554), bold=True)
    _text("Esc でジャンル選びにもどる", 28, (205, 205, 205),
          (WIDTH // 2, HEIGHT - 56))


def _check(state, frame):
    """開始前に、マーカーが読めているかを左右で試してもらう"""
    step = state.get("check_step", "left")
    hold = state.get("check_hold", 0.0)

    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 130))
    _screen.blit(ov, (0, 0))

    if step in ("left", "right"):
        # 立ってほしい側を光らせる。文字が読めなくても伝わるように
        t = pygame.time.get_ticks() / 1000.0
        half = pygame.Surface((WIDTH // 2, HEIGHT), pygame.SRCALPHA)
        half.fill((90, 200, 255, int(60 + 40 * math.sin(t * 6))))
        _screen.blit(half, (0, 0) if step == "left" else (WIDTH // 2, 0))

    msg = {"left":  "マーカーを持って 左 に立ってください",
           "right": "つぎは 右 に立ってください",
           "ok":    "準備OK！"}[step]
    _text(msg, 52, (255, 255, 255), (WIDTH // 2, 120), bold=True, ow=3)
    _text(f"{state.get('people', 1)} にん", 30, (255, 235, 150),
          (WIDTH - 110, 56), bold=True, ow=2)

    if frame is not None:
        _draw_camera(frame, CHECK_CAM)
    else:
        pygame.draw.rect(_screen, (30, 30, 30), CHECK_CAM, border_radius=6)
        _text("カメラが使えません", 34, (255, 190, 120), CHECK_CAM.center, bold=True)
        pygame.draw.rect(_screen, (235, 235, 235), CHECK_CAM, width=4, border_radius=6)

    if step in ("left", "right"):
        _text("1 / 2" if step == "left" else "2 / 2", 28, (220, 220, 220),
              (WIDTH // 2, 186))
        plate = pygame.Surface(CHECK_GAUGE.size, pygame.SRCALPHA)
        pygame.draw.rect(plate, (0, 0, 0, 150), plate.get_rect(), border_radius=9)
        _screen.blit(plate, CHECK_GAUGE.topleft)
        if hold > 0:
            r = CHECK_GAUGE.copy()
            r.w = max(1, int(CHECK_GAUGE.w * min(hold, 1.0)))
            pygame.draw.rect(_screen, (90, 230, 140), r, border_radius=9)
        pygame.draw.rect(_screen, (255, 255, 255), CHECK_GAUGE, width=2, border_radius=9)
        need = state.get("people", 1)
        seen = min(state.get("check_seen", 0), need)
        ok   = seen >= need
        if not ok:      # ゲージの上。下は操作説明があるので空けておく
            _text("ぜんいん マーカーを カメラに むけてね", 28, (255, 190, 120),
                  (WIDTH // 2, 562), bold=True, ow=2)
        _text(f"{seen} / {need} 人", 34,
              (120, 255, 170) if ok else (255, 210, 120),
              (WIDTH // 2, 622), bold=True, ow=2)
    else:
        n = min(3, int(state.get("countdown", 0.0)) + 1)
        _text(str(n), 140, (255, 225, 90), (WIDTH // 2, 620), bold=True, ow=4)

    _text("Enter でスキップ   /   ESC で戻る", 26, (205, 205, 205),
          (WIDTH // 2, HEIGHT - 26))


def _select(state, is_genre):
    """タイトル背景が明るいので、暗い下地を敷いてから項目を並べる"""
    items = state.get("genres" if is_genre else "difficulties", [])
    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 120))
    _screen.blit(ov, (0, 0))
    _text("ジャンルを選んでください" if is_genre else "難易度を選んでください",
          56, (255, 255, 255), (WIDTH // 2, 145), bold=True, ow=3)

    cols = 2 if len(items) > 5 else 1      # 6個以上は縦に入りきらないので2列にする
    rows = max(1, (len(items) + cols - 1) // cols)
    pw   = 620 if cols == 1 else 430
    top  = 265 if cols == 1 else 255
    for i, it in enumerate(items):
        cx = WIDTH // 2 if cols == 1 else WIDTH // 2 + (-1 if i < rows else 1) * 235
        cy = top + (i % rows) * 84
        r = pygame.Rect(0, 0, pw, 66)
        r.center = (cx, cy)
        plate = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(plate, (0, 0, 0, 155), plate.get_rect(), border_radius=33)
        pygame.draw.rect(plate, (255, 255, 255, 90), plate.get_rect(),
                         width=2, border_radius=33)
        _screen.blit(plate, r.topleft)
        _text(it["label"], 34, (255, 255, 255), r.center, bold=True)
    _text("数字キーで選んでね", 30, (220, 220, 220), (WIDTH // 2, HEIGHT - 56))


def _progress(state, bg):
    global _last_bg, _bg_t0
    if bg != _last_bg:
        _last_bg, _bg_t0 = bg, pygame.time.get_ticks()
    a = state.get("anim")
    if a is not None:
        return max(0.0, min(1.0, float(a)))
    return min(1.0, (pygame.time.get_ticks() - _bg_t0) / 10000.0)   # anim 未指定時の代用


def draw(state, frame, flip=True):
    scene = state.get("scene", "title")
    bg = state.get("bg") or ("title.png" if scene == "title" else "sea.png")
    p = _progress(state, bg)

    # ── 背景 ──
    if scene == "moving":
        _draw_bg(bg, 1.0 + ZOOM_SLOW + ZOOM_RUSH * p)
        nxt = state.get("next_bg")
        if nxt:
            _draw_bg(nxt, 1.0 + ZOOM_SLOW * (1.0 - p), alpha=int(255 * min(1.0, p * 1.4)))

    elif scene == "falling":
        _falling(state, p)

    elif scene == "result" and not state.get("is_clear"):
        # 突進 → 衝突 → 沈没
        dash = _ease_in(_seg(p, 0.0, CRASH_AT))
        sink = _ease_out(_seg(p, CRASH_AT, 1.0))
        zoom = 1.0 + ZOOM_SLOW + CRASH_ZOOM * dash - 0.10 * sink
        sh = _seg(p, CRASH_AT, CRASH_AT + 0.16)
        ox = 0.0
        if 0 < sh < 1.0:                                   # 衝突直後だけ揺らす
            ox = math.sin(sh * 34.0) * (1.0 - sh) * (SHAKE_AMP / WIDTH) * 6.0
        _draw_bg(bg, zoom, oy=SINK_PAN * sink * 0.5, ox=ox)
        cb = state.get("crash_bg")
        if cb:                                             # 行き止まりが正面に迫る
            a = _ease_in(_seg(p, 0.02, CRASH_AT * CRASH_FADE))
            if a > 0:
                _draw_bg(cb, zoom, alpha=int(255 * min(1.0, a * 1.35)),
                         oy=SINK_PAN * sink, ox=ox)
    else:
        _draw_bg(bg, 1.0 + ZOOM_SLOW * p)

    # ── 前景 ──
    if scene == "title":
        _text("大工大冒険", 78, (255, 255, 255), (WIDTH // 2, 250), bold=True)
        _text("Enter でスタート", 36, (235, 235, 235), (WIDTH // 2, 400))

    elif scene == "suspense":
        # 選ばれた選択肢だけを中央に。看板・タイマー・票数は出さない
        _card(CHOSEN, state.get("chosen_text", "？"))

    elif scene in ("question", "feedback"):
        if state.get("boss"):
            _boss_fight(state, frame)
        else:
            side = state.get("answer_side")
            res  = state.get("judge_result")
            hl_l = hl_r = None
            if scene == "feedback" and side:
                ok, ng = (60, 220, 110), (235, 70, 70)
                hl_l = ok if side == "left"  else ng
                hl_r = ok if side == "right" else ng

            _sign(state.get("text", ""))
            _card(CARD_L, state.get("choice1", ""), hl_l)
            _card(CARD_R, state.get("choice2", ""), hl_r)

            if scene == "question":
                _timer(state.get("time_left", 0))
                _draw_camera(frame, CAM_RECT)
            else:
                mark = _img(UI_DIR, "mark_ok.png" if res == "correct" else "mark_ng.png")
                if mark:
                    m = pygame.transform.smoothscale(mark, (220, 220))
                    _screen.blit(m, m.get_rect(center=(WIDTH // 2, 380)))
                else:
                    _text("○ 正解！" if res == "correct" else "× はずれ", 76,
                            (90, 255, 140) if res == "correct" else (255, 110, 110),
                            (WIDTH // 2, 380), bold=True, ow=3)
            _hud(state)

    elif scene == "result":
        if state.get("is_clear"):
            _result_clear(state, p)
        else:
            if state.get("boss_lose"):
                _screen.fill((0, 0, 0))
            _result_gameover(state, p)

    elif scene == "check":
        _check(state, frame)

    elif scene == "count":
        _people(state)

    elif scene == "check":
        _check(state, frame)
    
    elif scene in ("select_genre", "select_difficulty"):
        _select(state, scene == "select_genre")

    if flip:
        pygame.display.flip()


def quit():
    pygame.quit()