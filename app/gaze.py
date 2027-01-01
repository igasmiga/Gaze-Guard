"""Face landmarks -> gaze direction in degrees -> screen / notes / away.

Positive x = towards the right side of the camera image, positive y = up.
"""
import math
from dataclasses import dataclass

DEFAULT_GAIN = 140.0  # degrees per eye width; replaced by calibration when possible


@dataclass
class Features:
    yaw: float
    pitch: float
    ex: float
    ey: float
    open: float


@dataclass
class Calibration:
    gain: float
    screen: tuple  # x0, x1, y0, y1
    notes: tuple | None = None  # x, y


def median(values):
    s = sorted(values)
    return s[len(s) // 2] if s else 0.0


def features(lm, w, h):
    """lm: 478 landmarks with .x .y .z, normalised to the image size."""
    def p(i):
        return lm[i].x * w, lm[i].y * h, lm[i].z * w

    def sub(a, b):
        return [m - n for m, n in zip(a, b)]

    # Head: normal of the plane through both cheeks, forehead and chin
    x, y = sub(p(454), p(234)), sub(p(152), p(10))
    f = (-(x[1] * y[2] - x[2] * y[1]),
         -(x[2] * y[0] - x[0] * y[2]),
         -(x[0] * y[1] - x[1] * y[0]))
    yaw = math.degrees(math.atan2(f[0], -f[2]))
    pitch = math.degrees(math.atan2(-f[1], math.hypot(f[0], f[2])))

    # Eyes: iris position between the eye corners, as a fraction of eye width
    def eye(a, b, iris, up, lo):
        a, b, i, up, lo = p(a), p(b), p(iris), p(up), p(lo)
        ax, ay = b[0] - a[0], b[1] - a[1]
        length = math.hypot(ax, ay) or 1e-6
        dx, dy = i[0] - (a[0] + b[0]) / 2, i[1] - (a[1] + b[1]) / 2
        return ((dx * ax + dy * ay) / length ** 2,
                (dx * ay - dy * ax) / length ** 2,
                math.hypot(up[0] - lo[0], up[1] - lo[1]) / length)

    r, l = eye(33, 133, 468, 159, 145), eye(362, 263, 473, 386, 374)
    return Features(yaw, pitch, *((m + n) / 2 for m, n in zip(r, l)))


def gaze_of(f, gain):
    return f.yaw + gain * f.ex, f.pitch + gain * f.ey


def median_gaze(samples, gain):
    points = [gaze_of(f, gain) for f in samples]
    return median(x for x, _ in points), median(y for _, y in points)


def fit_gain(samples):
    """While you turn your head and keep looking at one dot, head and eye angles
    cancel out. The slope between them is this person's own eye gain."""
    n = len(samples)
    if n <= 10:
        return DEFAULT_GAIN
    my = sum(f.yaw for f in samples) / n
    me = sum(f.ex for f in samples) / n
    c = sum((f.yaw - my) * (f.ex - me) for f in samples)
    v = sum((f.ex - me) ** 2 for f in samples)
    if math.sqrt(v / n) <= .015:
        return DEFAULT_GAIN
    g = -c / v
    return g if 50 < g < 320 else DEFAULT_GAIN


def screen_zone(points):
    """Screen rectangle from the calibration dots, with a margin in degrees."""
    xs, ys = zip(*points)
    return min(xs) - 7, max(xs) + 7, min(ys) - 6, max(ys) + 6


def classify(f, cal):
    if f is None:
        return "away"
    x, y = gaze_of(f, cal.gain)
    x0, x1, y0, y1 = cal.screen
    if x0 <= x <= x1 and y0 <= y <= y1:
        return "screen"
    if cal.notes and abs(x - cal.notes[0]) <= 13 and abs(y - cal.notes[1]) <= 11:
        return "notes"
    return "away"
