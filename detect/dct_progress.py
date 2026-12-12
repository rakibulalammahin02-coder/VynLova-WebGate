import sys
import time


def show_progress(percent, label="", width=20, finish=False):
    from vlsg import C_CYAN, C_DIM, C_GREEN, C_RESET, USE_COLOR, fmt_text

    pct = max(0, min(100, int(percent)))
    filled = int(round((pct / 100) * width))
    empty = width - filled

    if USE_COLOR:
        bar_color = C_GREEN if pct >= 100 else C_CYAN
        bar = f"[{bar_color}{'█' * filled}{C_DIM}{'░' * empty}{C_RESET}]"
    else:
        bar = f"[{'█' * filled}{'░' * empty}]"

    suffix = f" {fmt_text(label)}" if label else ""
    line = f"\r{bar} {pct}%{suffix}"

    # Pad with spaces to overwrite any leftover characters from longer previous labels
    sys.stdout.write(f"{line:<72}")
    if finish or pct >= 100:
        sys.stdout.write("\n")
    sys.stdout.flush()


class ProgressTracker:
    def __init__(self, width=20):
        self.width = width
        self.current = 0
        self.active = False

    def update(self, percent, label=""):
        self.active = True
        self.current = max(0, min(100, int(percent)))
        show_progress(self.current, label=label, width=self.width, finish=False)

    def step(self, target_percent, label="", delay=0.04):
        target = max(0, min(100, int(target_percent)))
        if target <= self.current:
            self.update(target, label)
            return
        for p in range(self.current + 1, target + 1, 4):
            self.update(p, label)
            if delay > 0:
                time.sleep(delay)
        self.update(target, label)

    def done(self, label="Done"):
        show_progress(100, label=label, width=self.width, finish=True)
        self.active = False
        self.current = 0

    def abort(self):
        if self.active:
            sys.stdout.write("\r" + (" " * 72) + "\r")
            sys.stdout.flush()
            self.active = False
            self.current = 0