from collections import defaultdict
from dataclasses import dataclass, field

def block_of(hour):              # 0 = 00-08, 1 = 08-16, 2 = 16-24
    return hour // 8

@dataclass
class BlockStats:
    day: str
    block: int
    vehicles: int = 0
    wait_sum: float = 0.0        # waitingTime
    delay_sum: float = 0.0       # timeLoss + departDelay
    cycle_sum: float = 0.0
    cycle_n: int = 0
    green_sum: dict = field(default_factory=lambda: defaultdict(float))  # "S1".."S4"
    green_n: dict = field(default_factory=lambda: defaultdict(int))

    def row(self):
        avg = lambda s, n: round(s / n, 2) if n else None
        return {
            "day": self.day, "block": self.block,
            "vehicles_per_hour": round(self.vehicles / 8, 1),
            "avg_cycle_s": avg(self.cycle_sum, self.cycle_n),
            **{f"green_{s.lower()}_s": avg(self.green_sum[s], self.green_n[s])
               for s in ("S1", "S2", "S3", "S4")},
            "avg_wait_s": avg(self.wait_sum, self.vehicles),
            "avg_delay_s": avg(self.delay_sum, self.vehicles),
        }

stats = {}   # (day, block) -> BlockStats
