"""Tamsui senrin fireworks over the Danjiang Bridge, in glyphs.

Landscape episode for the FORM//FLUX engine (MIT, see LICENSE),
merging two references: Japanese senrin finales (many round,
two-tone peony blooms packed across the sky, multicoloured) and a
bridge-under-fireworks postcard (five huge blooms in a row, the
bridge a thin lit line across the whole frame, reflections and
light columns on the water, a dark city silhouette at the bottom).

Timeline, like the Taipei 101 episode: first the bridge builds
itself -- deck growing end to end, the single asymmetric pylon
rising, stay cables appearing one by one, lamps lighting last --
then the camera pulls back and the senrin barrage opens bloom by
bloom, crowned by a wide silver-white willow over the centre.
Every filament is a code character laid along its ray.
"""
import numpy as np

from engine import renderer, sampling
from engine.episode import Episode
from engine.geometry import Part, lerp, smooth, tube, unit
from engine.lighting import Lights
from engine.timeline import Cue

HORIZON = -0.72          # waterline, ~66% down the landscape frame
DECK_Y = -0.60           # bridge line, ~64% down
TOWER_X = -0.90          # single pylon left of centre, long span right
TOWER_TOP = -0.04        # low bump above the deck, not a hero tower
COLOURS = ("red", "gold", "pink", "green", "cyan", "violet")
PAIRS = [("red", "gold"), ("cyan", "green"), ("pink", "violet"),
         ("green", "gold"), ("violet", "cyan"), ("gold", "red"),
         ("cyan", "pink"), ("pink", "gold"), ("green", "cyan"),
         ("red", "violet")]


class Cloud:
    """Points of one colour: centre, ray offset, tangent, timing."""

    def __init__(self):
        self.rows = {name: [] for name in COLOURS + ("willow",)}

    def add(self, colour, centre, offset, tangent, frac, droop, size,
            start, tone, refl=False, grav=0.0, burst=True,
            rise=0.0):
        n = len(frac)
        self.rows[colour].append((
            np.broadcast_to(np.asarray(centre, float), (n, 3)).copy(),
            np.asarray(offset, float), unit(np.asarray(tangent, float)),
            np.asarray(frac, float), np.full(n, droop),
            np.asarray(size, float), np.full(n, start),
            np.asarray(tone, float), np.full(n, refl),
            np.full(n, grav), np.full(n, burst),
            np.full(n, rise)))

    def build(self):
        out = {}
        keys = ("centre", "offset", "tangent", "frac", "droop", "size",
                "start", "tone", "refl", "grav", "burst", "rise")
        for colour, rows in self.rows.items():
            out[colour] = dict(zip(keys, [
                np.concatenate([r[i] for r in rows]) for i in range(12)]))
        return out


def reflection(cloud, rng, primary, secondary, cx, cy, offset, tangent,
               frac, inner, size, start):
    """Squashed mirror in the water band plus a vertical light column."""
    keep = np.arange(len(frac)) % 4 == 0
    rcy = -0.80 - (cy - HORIZON) * 0.26
    roffset = offset[keep] * [0.92, -0.30, 0.0]
    rtangent = tangent[keep] * [1.0, -0.30, 0.0]
    for colour, mask in ((primary, ~inner[keep]),
                         (secondary, inner[keep])):
        if mask.sum():
            cloud.add(colour, (cx, rcy, -0.34), roffset[mask],
                      rtangent[mask], frac[keep][mask], 0.0,
                      size[keep][mask] * 1.25, start + 0.4,
                      np.full(mask.sum(), 0.06), refl=True)
    n = 34
    sx = cx + rng.normal(0, 0.30, n)
    sy = rng.uniform(-1.68, -0.80, n)
    cloud.add(primary, (0, 0, -0.33),
              np.stack([sx, sy, np.zeros(n)], -1),
              np.tile([0.0, 1.0, 0.0], (n, 1)), np.full(n, 0.5), 0.0,
              rng.uniform(0.026, 0.046, n), start + 0.55,
              np.full(n, 0.05), refl=True, burst=False)


def add_riser(cloud, colour, centre, start, rise=0.9,
              launch_y=-0.66):
    """Rising shell: one small light with a short trail, flying up
    from near the deck/water to the burst centre, arriving exactly
    when the flower bursts.  Trail points lag behind the head.
    Tone encodes rise duration + lag for finish() brightness."""
    n = 12
    lag = np.linspace(0.0, 0.12, n)
    launch = np.tile(np.array([centre[0] - 0.07, launch_y,
                               centre[2]]), (n, 1))
    launch[:, 0] += np.linspace(0, -0.012, n)
    cloud.add(colour, centre, launch,
              np.tile([0.06, 1.0, 0.0], (n, 1)), lag, 0.0,
              np.linspace(0.046, 0.016, n), start,
              3.0 + rise + lag * 0.01, burst=False, rise=rise)


def add_flower(cloud, rng, cx, cy, r, primary, secondary, start, z):
    """One peony: many wavering radial filaments, two-tone core."""
    rays = int(52 + 38 * r)
    steps = 22
    ang = np.linspace(0, 2 * np.pi, rays, endpoint=False) \
        + rng.uniform(-0.03, 0.03, rays)
    ray_len = rng.uniform(0.80, 1.0, rays)       # ragged rim, no rings
    phase = rng.uniform(0, 6.28, rays)
    frac = np.linspace(0.07, 1.0, steps) ** 0.94
    A, F = np.meshgrid(ang, frac, indexing="ij")
    L = np.repeat(ray_len, steps)
    A = A.ravel() + 0.035 * np.sin(F.ravel() * 5
                                   + np.repeat(phase, steps)) * F.ravel()
    F = np.clip(F.ravel() + rng.normal(0, 0.030, rays * steps), 0, 1.02)
    reach = r * L * F
    offset = np.stack([np.cos(A) * reach, np.sin(A) * reach * 0.97,
                       rng.normal(0, 0.012, len(A))], -1)
    tangent = np.stack([np.cos(A), np.sin(A), np.zeros(len(A))], -1)
    size = (0.021 + 0.009 * F) * (0.85 + 0.30 * r)
    tone = np.clip(0.30 + 0.60 * F + rng.normal(0, 0.07, len(F)),
                   0.16, 0.98)
    inner = F < 0.22
    for colour, mask in ((primary, ~inner), (secondary, inner)):
        cloud.add(colour, (cx, cy, z), offset[mask], tangent[mask],
                  F[mask], 0.09 * r, size[mask], start, tone[mask],
                  grav=0.016 + 0.014 * r)
    reflection(cloud, rng, primary, secondary, cx, cy, offset, tangent,
               F, inner, size, start)
    add_riser(cloud, "gold", (cx, cy, z), start, rise=0.9)


def senrin_layout(rng):
    """Five huge blooms in a row, senrin mediums packed around them."""
    blooms = [
        # (cx, cy, r, start, z, primary, secondary) -- the big five
        (-3.05, 1.18, 1.02, 5.2, -0.42, "willow", "red"),
        (-1.52, 1.42, 1.10, 5.7, -0.36, "pink", "willow"),
        (1.52, 1.42, 1.10, 6.2, -0.36, "cyan", "willow"),
        (3.05, 1.18, 1.02, 6.7, -0.42, "gold", "red"),
        # medium senrin filling the top row and the gaps
        (-3.65, 2.02, 0.52, 5.5, -0.55, None, None),
        (-2.30, 2.10, 0.58, 6.0, -0.58, None, None),
        (-0.78, 2.14, 0.55, 6.5, -0.58, None, None),
        (0.78, 2.14, 0.55, 7.0, -0.58, None, None),
        (2.30, 2.10, 0.58, 7.5, -0.58, None, None),
        (3.65, 2.02, 0.52, 8.0, -0.55, None, None),
        (-3.78, 0.42, 0.50, 6.3, -0.48, None, None),
        (3.78, 0.42, 0.50, 6.9, -0.48, None, None),
        (-2.28, 0.30, 0.44, 7.4, -0.50, None, None),
        (2.28, 0.30, 0.44, 7.9, -0.50, None, None),
        (-0.76, 0.18, 0.40, 8.3, -0.52, None, None),
        (0.76, 0.18, 0.40, 8.6, -0.52, None, None),
        # second wave refreshing the finale
        (-2.95, 1.78, 0.42, 11.8, 0.0, None, None),
        (0.0, 2.05, 0.46, 12.3, 0.0, None, None),
        (2.95, 1.78, 0.42, 12.8, 0.0, None, None),
    ]
    return [(cx + rng.uniform(-0.05, 0.05), cy + rng.uniform(-0.04, 0.04),
             r, start, z, p, s) for cx, cy, r, start, z, p, s in blooms]


def add_willow(cloud, rng):
    """Centrepiece: the middle huge bloom, a drooping silver brocade."""
    cx, cy, rx = 0.0, 1.22, 1.62         # ~42% of frame width
    rays, steps = 210, 26
    ang = np.linspace(0, 2 * np.pi, rays, endpoint=False)
    ray_len = rng.uniform(0.84, 1.0, rays)
    phase = rng.uniform(0, 6.28, rays)
    frac = np.linspace(0.05, 1.0, steps) ** 0.95
    A, F = np.meshgrid(ang, frac, indexing="ij")
    A = A.ravel() + 0.03 * np.sin(F.ravel() * 4
                                  + np.repeat(phase, steps)) * F.ravel()
    F = np.clip(F.ravel() + rng.normal(0, 0.007, rays * steps), 0, 1.02)
    L = np.repeat(ray_len, steps)
    ry = np.where(np.sin(A) > 0, 1.02, 0.66)
    offset = np.stack([np.cos(A) * rx * L * F, np.sin(A) * ry * L * F,
                       rng.normal(0, 0.015, len(A))], -1)
    tangent = np.stack([np.cos(A) * rx, np.sin(A) * ry,
                        np.zeros(len(A))], -1)
    size = 0.020 + 0.010 * F
    tone = 0.34 + 0.60 * F
    droop_ray = 0.46 * (0.30 + 0.70 * np.abs(np.cos(ang)))
    for k in range(rays):
        m = slice(k * steps, (k + 1) * steps)
        cloud.add("willow", (cx, cy, -0.10), offset[m], tangent[m],
                  F[m], float(droop_ray[k]), size[m], 9.3, tone[m],
                  grav=0.045)
    inner = F < 0.15                     # warm gold heart
    cloud.add("gold", (cx, cy, -0.08), offset[inner] * 0.9,
              tangent[inner], F[inner], 0.05, size[inner], 9.35,
              tone[inner], grav=0.040)
    reflection(cloud, rng, "willow", "gold", cx, cy, offset, tangent,
               F, inner, size, 9.3)
    add_riser(cloud, "willow", (cx, cy, -0.10), 9.3, rise=1.1)
    n = 520                              # bright column under the willow
    sx = np.clip(cx + rng.normal(0, 0.85, n), -2.2, 2.2)
    sy = -0.78 - rng.random(n) ** 1.3 * 0.92
    cloud.add("willow", (0, 0, -0.31),
              np.stack([sx, sy, np.zeros(n)], -1),
              np.tile([0.0, 1.0, 0.0], (n, 1)), np.full(n, 0.5), 0.0,
              rng.uniform(0.026, 0.052, n), 9.8,
              np.full(n, 0.07), refl=True, burst=False)


def add_water_fan(cloud, rng, cx, colour, start, scale=1.0):
    """Small fan firework sitting on the water, reflection below."""
    rays, steps = 80, 14
    ang = np.linspace(np.radians(24), np.radians(156), rays)
    frac = np.linspace(0.08, 1.0, steps)
    A, F = np.meshgrid(ang, frac, indexing="ij")
    A, F = A.ravel(), F.ravel()
    offset = np.stack([np.cos(A) * 0.40 * scale * F,
                       np.sin(A) * 0.40 * scale * F,
                       np.zeros(len(A))], -1)
    tangent = np.stack([np.cos(A), np.sin(A), np.zeros(len(A))], -1)
    inner = F < 0.40
    for name, mask in ((colour, ~inner), ("gold", inner)):
        cloud.add(name, (cx, HORIZON + 0.06, -0.05), offset[mask],
                  tangent[mask], F[mask], 0.04,
                  0.020 + 0.009 * F[mask], start, 0.32 + 0.58 * F[mask],
                  grav=0.022)
    add_riser(cloud, colour, (cx, HORIZON + 0.30, -0.05), start,
              rise=0.5, launch_y=HORIZON - 0.04)
    keep = np.arange(len(A)) % 3 == 0
    cloud.add(colour, (cx, HORIZON - 0.06, -0.33),
              offset[keep] * [1.0, -0.55, 0.0],
              tangent[keep] * [1.0, -0.55, 0.0], F[keep], 0.0,
              (0.020 + 0.009 * F[keep]) * 1.3, start + 0.35,
              np.full(keep.sum(), 0.06), refl=True)


def build_bridge():
    """Full-width Danjiang line, far shore, river and city silhouette.

    Births stage the build: deck grows left to right (0.1-1.4s),
    pylon rises (0.7-2.2s), cables appear in sequence (1.8-3.4s),
    lamps light last (3.6-4.5s).
    """
    geo, births = {}, {}
    nu, sides = 48, 10
    y = np.linspace(DECK_Y - 0.03, TOWER_TOP, nu)
    k = (y - y[0]) / (y[-1] - y[0])
    path = np.stack([TOWER_X + 0.04 * k ** 2, y, np.full(nu, 0.18)], -1)
    sheets = [tube(path, lerp(0.046, 0.013, k ** 0.8), sides=sides)]
    born = [0.7 + 1.5 * k]
    for px in (TOWER_X, 1.55, -2.75):    # short pier stubs
        yp = np.linspace(DECK_Y - 0.16, DECK_Y, nu)
        sheets.append(tube(np.stack(
            [np.full(nu, px), yp, np.full(nu, 0.18)], -1), 0.020,
            sides=sides))
        born.append(0.4 + 1.8 * (px + 3.95) / 7.9
                    + np.zeros(nu))
    geo["tower"] = np.stack(sheets)
    births["tower"] = np.stack(
        [np.broadcast_to(b[:, None], (nu, sides)) for b in born])

    x = np.linspace(-3.95, 3.95, 130)
    camber = DECK_Y + 0.015 * (1 - (x / 3.95) ** 2)
    z = np.linspace(0.10, 0.26, 8)
    top = np.stack([np.broadcast_to(x[:, None], (130, 8)),
                    np.broadcast_to(camber[:, None], (130, 8)),
                    np.broadcast_to(z[None], (130, 8))], -1)
    v = np.linspace(0, 1, 8)
    fascia = np.stack([np.broadcast_to(x[:, None], (130, 8)),
                       camber[:, None] - 0.058 * (1 - v[None]),
                       np.full((130, 8), 0.265)], -1)
    geo["deck"] = np.stack([top, fascia])
    grow = 0.1 + 1.3 * (x + 3.95) / 7.9  # deck builds end to end
    births["deck"] = np.broadcast_to(grow[:, None], (2, 130, 8)).copy()

    cables, cable_born = [], []
    anchors = [(xx, lerp(DECK_Y + 0.06, TOWER_TOP - 0.05,
                         ((xx - TOWER_X) / 2.45) ** 0.85))
               for xx in np.linspace(-0.62, 1.52, 10)]         # long
    anchors += [(xx, lerp(DECK_Y + 0.06, -0.22,
                          ((TOWER_X - xx) / 1.55) ** 0.85))
                for xx in np.linspace(-2.42, -1.16, 7)]        # short
    for i, (ax, ay) in enumerate(anchors):
        top_p = np.array([TOWER_X + 0.04 * ((ay - DECK_Y)
                                            / (TOWER_TOP - DECK_Y)) ** 2,
                          ay, 0.18])
        foot = np.array([ax, DECK_Y + 0.015, 0.20])
        cables.append(tube(lerp(top_p, foot,
                                np.linspace(0, 1, 34)[:, None]),
                           0.0072, sides=6))
        cable_born.append(1.8 + 1.6 * i / (len(anchors) - 1))
    geo["cables"] = np.stack(cables)
    births["cables"] = np.broadcast_to(
        np.array(cable_born)[:, None, None], (len(cables), 34, 6)).copy()

    # far shore: a thin dark band under the bridge line
    mx = np.linspace(-3.95, 3.95, 130)
    ridge = HORIZON + 0.02 + 0.03 * np.sin(mx * 1.7)
    mv = np.linspace(0, 1, 10)
    shore = np.stack([np.broadcast_to(mx[:, None], (130, 10)),
                      lerp(HORIZON - 0.10, ridge[:, None], mv[None]),
                      np.full((130, 10), -0.68)], -1)
    # city silhouette along the bottom: stepped rooftops, near-black
    rng = np.random.default_rng(5)
    blocks = np.repeat(rng.uniform(-1.88, -1.68, 26), 5)[:130]
    city = np.stack([np.broadcast_to(mx[:, None], (130, 10)),
                     lerp(-2.24, blocks[:, None], mv[None]),
                     np.full((130, 10), 0.42)], -1)
    geo["mountain"] = np.stack([shore, city])
    births["mountain"] = np.full((2, 130, 10), -3.0)

    rx = np.linspace(-3.95, 3.95, 160)
    ry = np.linspace(-1.86, HORIZON + 0.01, 30)
    RX, RY = np.meshgrid(rx, ry, indexing="ij")
    geo["river"] = np.stack(
        [RX, RY, -0.60 + 0.01 * np.sin(RX * 6 + RY * 9)], -1)[None]
    births["river"] = np.full((1, 160, 30), -3.0)
    return geo, births


def deck_lamps(rng):
    """Bridge lamps lighting last, deck edge, city windows."""
    x = np.linspace(-3.88, 3.88, 41)
    pos = [np.stack([x, np.full(41, DECK_Y + 0.038),
                     np.full(41, 0.27)], -1)]
    born = [3.6 + 0.9 * (x + 3.95) / 7.9]
    size = [np.full(41, 0.022)]
    ex = np.linspace(-3.95, 3.95, 110)
    pos.append(np.stack([ex, np.full(110, DECK_Y + 0.010),
                         np.full(110, 0.275)], -1))
    born.append(3.5 + 0.9 * (ex + 3.95) / 7.9)
    size.append(np.full(110, 0.015))
    wx = rng.uniform(-3.9, 3.9, 130)
    wy = rng.uniform(-2.08, -1.82, 130)
    pos.append(np.stack([wx, wy, np.full(130, 0.46)], -1))
    born.append(np.full(130, 0.4))
    size.append(rng.uniform(0.013, 0.022, 130))
    return (np.concatenate(pos), np.concatenate(born),
            np.concatenate(size))


def spark_envelope(age, end, tone):
    """Brightness over a spark's life: flash, burn, fade out.

    age is seconds since the burst (negative before it: invisible).
    Outer sparks (higher tone) live a little longer.
    """
    end = end * (0.88 + 0.24 * tone)
    return smooth(0.0, 0.05, age) * (1 - smooth(end * 0.52, end, age))


def point_sheets(pos, tangent, size):
    """Tiny sheets; empirically the glyph runs across the tangent,
    so feed the perpendicular to lay dashes along the filament."""
    half = (size / 2)[:, None]
    across = np.stack([-tangent[:, 1], tangent[:, 0],
                       np.zeros(len(pos))], -1)
    row = np.stack([pos - across * half, pos + across * half],
                   1)[:, :, None]
    return row + np.stack([-tangent * half, tangent * half],
                          1)[:, None]


class Tamsui(Episode):
    title = "tamsui"
    duration = 15.0
    width, height = 1920, 1080
    fov = 30.0
    rest_time = 11.2
    drift_share = 0.0
    fill, glow, halo = 0.06, 0.24, 0.95
    sparkle = 0.7
    parts = [Part("mountain", "mountain", glyph=0.026, density=0.95,
                  lift=0.55),
             Part("river", "river", glyph=0.030, density=1.0,
                  lift=0.45),
             Part("tower", "bridge", glyph=0.017, density=1.15,
                  lift=0.82),
             Part("deck", "deck", glyph=0.019, density=1.1, lift=0.82),
             Part("cables", "cable", glyph=0.012, density=1.2,
                  thin=True, lift=0.92),
             Part("lamps", "warm", single=True, chars="█", lift=1.2),
             Part("willow", "willow", single=True, chars="==--*",
                  lift=1.5),
             Part("red", "red", single=True, chars="==--*", lift=1.5),
             Part("gold", "gold", single=True, chars="==--*", lift=1.5),
             Part("pink", "pink", single=True, chars="==--*", lift=1.5),
             Part("green", "green", single=True, chars="==--*",
                  lift=1.5),
             Part("cyan", "cyan", single=True, chars="==--*", lift=1.5),
             Part("violet", "violet", single=True, chars="==--*",
                  lift=1.5)]
    palette = {
        "bridge": ((0.02, 0.05, 0.08), (0.14, 0.34, 0.44),
                   (0.78, 0.92, 0.97)),
        "cable": ((0.03, 0.06, 0.09), (0.30, 0.55, 0.66),
                  (0.95, 0.99, 1.00)),
        "deck": ((0.01, 0.03, 0.06), (0.09, 0.25, 0.34),
                 (0.58, 0.80, 0.88)),
        "river": ((0.00, 0.02, 0.07), (0.03, 0.18, 0.38),
                  (0.36, 0.60, 0.86)),
        "mountain": ((0.00, 0.01, 0.03), (0.02, 0.06, 0.10),
                     (0.10, 0.20, 0.28)),
        "warm": ((0.25, 0.12, 0.00), (1.00, 0.62, 0.16),
                 (1.00, 0.88, 0.55)),
        "willow": ((0.42, 0.34, 0.18), (0.96, 0.84, 0.56),
                   (1.00, 1.00, 0.97)),
        "red": ((0.34, 0.02, 0.03), (1.00, 0.10, 0.14),
                (1.00, 0.58, 0.48)),
        "gold": ((0.36, 0.16, 0.00), (1.00, 0.52, 0.06),
                 (1.00, 0.88, 0.42)),
        "pink": ((0.34, 0.03, 0.18), (1.00, 0.22, 0.62),
                 (1.00, 0.72, 0.92)),
        "green": ((0.02, 0.30, 0.10), (0.12, 0.95, 0.38),
                  (0.68, 1.00, 0.78)),
        "cyan": ((0.00, 0.22, 0.34), (0.06, 0.76, 1.00),
                 (0.62, 0.96, 1.00)),
        "violet": ((0.16, 0.05, 0.36), (0.48, 0.24, 1.00),
                   (0.84, 0.70, 1.00)),
    }
    lights = Lights(key=(-0.45, 0.85, 0.75), ambient=0.42, rim=0.5)
    light_target = (0.0, -0.2, 0.0)

    def setup(self):
        if getattr(self, "ready", False):
            return
        self.ready = True
        rng = np.random.default_rng(2027)
        self.geo, self.geo_births = build_bridge()
        self.lamp_pos, self.lamp_born, self.lamp_size = deck_lamps(rng)
        cloud = Cloud()
        for i, (cx, cy, r, start, z, p, s) in enumerate(
                senrin_layout(rng)):
            primary, secondary = (p, s) if p else PAIRS[i % len(PAIRS)]
            add_flower(cloud, rng, cx, cy, r, primary, secondary,
                       start, z)
        add_willow(cloud, rng)
        add_water_fan(cloud, rng, -3.05, "pink", 9.8, scale=0.9)
        add_water_fan(cloud, rng, 2.75, "violet", 10.4, scale=0.8)
        self.cloud = cloud.build()
        self.part_index = {p.name: i for i, p in enumerate(self.parts)}

    def cues(self):
        return [Cue(0.0, build_bridge, "building danjiang bridge"),
                Cue(2.6, deck_lamps, "cables and lamps lighting"),
                Cue(5.2, senrin_layout, "senrin blooms opening"),
                Cue(7.5, sampling.lay_text, "typesetting filaments"),
                Cue(9.3, add_willow, "silver willow brocade"),
                Cue(10.4, add_water_fan, "fireworks on the water"),
                Cue(12.4, add_flower, "second wave refreshing"),
                Cue(14.0, renderer.Studio.render_frame, "rendering")]

    def cloud_pose(self, data, t):
        # Sparks burst from the centre: fast launch, drag braking
        # (full radius in ~0.8s), then gravity droop.  Each point's
        # offset is its own velocity, so points fly outward as
        # individual lights -- no pre-laid disc slowly scaling up.
        age = np.maximum(t - data["start"], 0.0)
        expand = (1 - np.exp(-3.1 * age)) + 0.022 * age
        pos = data["centre"] + data["offset"] * np.where(
            data["burst"], expand, 1.0)[:, None]
        pos[:, 1] -= data["grav"] * age ** 2 \
            * (0.35 + 0.65 * data["frac"]) * smooth(0.12, 0.85, age)
        pos[:, 0] += np.where(
            data["refl"],
            0.020 * np.sin(2.8 * t + pos[:, 1] * 9 + pos[:, 0] * 2)
            * smooth(0.0, 0.4, t - data["start"]),
            0.0)
        tangent = data["tangent"].copy()
        tangent[:, 1] -= 2.2 * data["grav"] * age   # trails bend down
        rise = data["rise"] > 0
        if rise.any():
            # u: 0 at launch, 1 at burst; fast launch, easing to
            # the apex.  Trail points lag (frac) behind the head.
            u = np.clip((t - (data["start"][rise]
                              - data["rise"][rise]))
                        / data["rise"][rise] - data["frac"][rise],
                        0.0, 1.0)
            e = 1.0 - (1.0 - u) ** 2.2
            launch = data["offset"][rise]
            pos[rise] = launch + (data["centre"][rise] - launch) \
                * e[:, None]
            pos[rise, 0] += 0.05 * np.sin(np.pi * e)  # slight arc
            tangent[rise] = np.array([0.06, 1.0, 0.0])
        return point_sheets(pos, unit(tangent), data["size"])

    def pose(self, t):
        self.setup()
        pose = dict(self.geo)
        pose["lamps"] = point_sheets(
            self.lamp_pos, np.tile([1.0, 0.0, 0.0],
                                   (len(self.lamp_pos), 1)),
            self.lamp_size)
        for colour in COLOURS + ("willow",):
            pose[colour] = self.cloud_pose(self.cloud[colour], t)
        return pose

    def births(self):
        self.setup()
        births = dict(self.geo_births)
        births["lamps"] = np.broadcast_to(
            self.lamp_born[:, None, None],
            (len(self.lamp_born), 2, 2)).copy()
        for colour in COLOURS + ("willow",):
            data = self.cloud[colour]
            born = data["start"] - 1.25   # see finish(): age-1.25
            born = np.where(data["rise"] > 0,
                            data["start"] - data["rise"] - 1.35,
                            born)
            births[colour] = np.broadcast_to(
                born[:, None, None], (len(born), 2, 2)).copy()
        return births

    def tones(self):
        self.setup()
        rng = np.random.default_rng(11)
        tones = {}
        for name, sheet in self.geo.items():
            shape = sheet.shape[:3]
            u = np.linspace(0, 1, shape[1])[None, :, None]
            v = np.linspace(0, 1, shape[2])[None, None, :]
            if name == "mountain":
                base = np.zeros(shape)
                base[0] = 0.08 + 0.16 * v[0]
                base[1] = 0.0
            elif name == "river":
                glow = np.exp(-(sheet[0, :, :, 0] / 1.9) ** 2)
                base = (0.08 + 0.26 * v[0] + 0.30 * glow * v[0])[None]
            elif name == "tower":
                base = 0.38 + 0.34 * u
            elif name == "cables":
                base = 0.62 + 0.0 * u + 0.0 * v
            else:                                    # deck
                base = np.zeros(shape)
                base[0] = 0.34 + 0.22 * v[0]
                base[1] = 0.38 + 0.42 * v[0]
            tones[name] = np.clip(
                base + rng.uniform(-0.07, 0.07, shape), 0, 1)
        lamp_tone = np.concatenate([
            rng.uniform(0.6, 1.0, 151), rng.uniform(0.05, 0.2, 130)])
        tones["lamps"] = np.broadcast_to(
            lamp_tone[:, None, None], (len(lamp_tone), 2, 2)).copy()
        for colour in COLOURS + ("willow",):
            data = self.cloud[colour]
            tones[colour] = np.broadcast_to(
                data["tone"][:, None, None],
                (len(data["tone"]), 2, 2)).copy()
        return tones

    def tint(self, t, tone, text):
        self.text_birth, self.text_part, self.text_tone = \
            text.birth, text.part, tone
        return np.where(tone > 2.5, 0.95, tone)

    def finish(self, t, gain, loose):
        gain, loose = gain.copy(), loose.copy()
        part, birth, tone = self.text_part, self.text_birth, \
            self.text_tone
        age = t - birth
        refl = tone < 0.15
        burst_age = age - 1.25   # births lead the burst (see births)
        riser = tone > 2.5
        if riser.any():
            # tone = 3 + rise_duration + lag*0.01 (see add_riser)
            rd = np.floor((tone[riser] - 3.0) * 10) / 10
            lag = ((tone[riser] - 3.0) - rd) * 100
            a = burst_age[riser] - rd - 0.10  # born rd+1.35 early
            on = smooth(-rd - 0.02, -rd + 0.10, a) \
                * (1 - smooth(-0.03, 0.06, a))
            gain[riser] = 4.2 * on * (1 - 2.6 * lag) \
                * (0.82 + 0.30 * np.sin(31 * a + birth[riser] * 47))
            loose[riser] = 1.0
        for colour in COLOURS:
            mask = (part == self.part_index[colour]) & ~refl & ~riser
            a = burst_age[mask]
            gain[mask] = 2.35 * spark_envelope(a, 4.0, tone[mask]) * (
                1.22 - 0.42 * smooth(0.0, 1.2, a)) * (
                0.90 + 0.20 * np.sin(13 * a + birth[mask] * 29)
                + 0.22 * smooth(2.0, 3.6, a)
                * np.sin(23 * a + birth[mask] * 41))
            loose[mask] = 1.0
            mask = (part == self.part_index[colour]) & refl
            gain[mask] = 0.80 * spark_envelope(
                burst_age[mask], 4.0, tone[mask]) * (
                0.82 + 0.26 * np.sin(2.6 * t + birth[mask] * 17))
            loose[mask] = 1.0
        mask = (part == self.part_index["willow"]) & ~refl & ~riser
        a = burst_age[mask]
        gain[mask] = 2.65 * spark_envelope(a, 5.4, tone[mask]) * (
            1.20 - 0.40 * smooth(0.0, 1.4, a)) * (
            0.90 + 0.20 * np.sin(11 * a + birth[mask] * 23)
            + 0.22 * smooth(3.0, 5.0, a)
            * np.sin(21 * a + birth[mask] * 37))
        loose[mask] = 1.0
        mask = (part == self.part_index["willow"]) & refl
        gain[mask] = 1.28 * spark_envelope(
            burst_age[mask], 5.4, tone[mask]) * (
            0.84 + 0.24 * np.sin(2.4 * t + birth[mask] * 19))
        loose[mask] = 1.0
        mask = part == self.part_index["lamps"]
        gain[mask] = 1.15 + 0.16 * np.sin(1.7 * t + birth[mask] * 23)
        settle = smooth(4.8, 6.6, t)    # 0 while building, 1 for senrin
        for name in ("tower", "deck", "cables"):
            mask = part == self.part_index[name]
            gain[mask] *= lerp(2.1, 1.0, settle)
        for name in ("river", "mountain"):
            mask = part == self.part_index[name]
            gain[mask] *= lerp(0.22, 1.0, settle)
        mask = (part == self.part_index["lamps"]) & (tone < 0.3)
        gain[mask] *= settle             # city windows arrive later
        return gain, loose

    def camera(self, t):
        # nearer while the bridge builds, then pull back for senrin
        pull = smooth(4.6, 6.6, t)
        dist = lerp(5.70, 8.10, pull)
        aim = np.array([lerp(-0.55, 0.0, pull),
                        lerp(-0.40, 0.03, pull), 0.0])
        turn = lerp(0.05, 0.0, pull)
        way = unit(np.array([np.sin(turn), 0.05, np.cos(turn)]))
        return aim + way * dist, aim, 0.0
