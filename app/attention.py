"""Session logic without any UI, so it can be tested without a camera. Times in ms."""
from dataclasses import dataclass

JOBS = [(0, "Hopeful applicant"), (5, "Intern who fetches coffee"), (15, "Junior engineer"),
        (25, "Senior engineer"), (45, "Head of research"), (60, "Nobel Prize winner")]


@dataclass
class Segment:
    state: str
    ms: float
    at: float


@dataclass
class Lapse:
    at: float
    ms: float
    level: int


class Attention:
    def __init__(self, limits):
        self.limits = limits  # seconds away for alarm levels 1, 2, 3
        self.t = None
        self.state = self.cand = "screen"
        self.cand_t = 0
        self.total = self.focus = self.streak = self.best = self.away_ms = 0
        self.level = 0
        self.open = None
        self.segs, self.lapses = [], []

    def step(self, label, now):
        if self.t is None:
            self.t = self.cand_t = now
            self.state = self.cand = label
        dt = min(now - self.t, 1500)
        self.t = now
        self.total += dt
        if label != self.cand:
            self.cand, self.cand_t = label, now
        # Ignore blinks and single bad frames: a change must last 0.6 s
        if self.cand != self.state and now - self.cand_t >= 600:
            self.state = self.cand

        if self.segs and self.segs[-1].state == self.state:
            self.segs[-1].ms += dt
        else:
            self.segs.append(Segment(self.state, dt, self.total - dt))

        if self.state == "away":
            self.away_ms += dt
            self.level = sum(self.away_ms >= limit * 1000 for limit in self.limits)
            if self.level and not self.open:
                self.open = Lapse(self.total - self.away_ms, 0, 1)
                self.lapses.append(self.open)
            if self.open:
                self.open.ms, self.open.level = self.away_ms, self.level
            if self.level:
                self.streak = 0
        else:
            self.forgive()
            self.focus += dt
            self.streak += dt
            self.best = max(self.best, self.streak)

    def forgive(self):
        self.away_ms, self.level, self.open = 0, 0, None

    def suspend(self, now):
        """Break or camera failure: time passes without being counted."""
        self.forgive()
        self.t = now


def career(focus_ms, demo=False):
    """(job title, progress 0..1 to the next one). In demo mode a second counts as a minute."""
    minutes = focus_ms / 60000 * (60 if demo else 1)
    i = max(k for k, (start, _) in enumerate(JOBS) if minutes >= start)
    if i + 1 == len(JOBS):
        return JOBS[i][1], 1.0
    return JOBS[i][1], (minutes - JOBS[i][0]) / (JOBS[i + 1][0] - JOBS[i][0])


def mmss(ms):
    s = int(ms // 1000)
    return f"{s // 60:02d}:{s % 60:02d}"
