from ale_adapter import ArcadeAdapter


class Adapter(ArcadeAdapter):
    ENV_ID = "ALE/Seaquest-v5"

    def __init__(self, instance, assets=None):
        super().__init__(instance, assets)
        self.refill_required = instance["family"] != "patrol"
        self.opening_lives = self.info["lives"]
        self.refill_completed = False
        self.lost_before_refill = False

    def step(self, action):
        transition = super().step(action)
        if self.refill_required and not (self.refill_completed or self.lost_before_refill):
            # Native Seaquest RAM tracks submarine depth and the oxygen gauge.
            ram = self.env.unwrapped.ale.getRAM()
            self.lost_before_refill = self.info["lives"] < self.opening_lives
            self.refill_completed = not self.lost_before_refill and int(ram[97]) <= 17 and int(ram[102]) == 64
        return transition

    def eligible(self):
        return not self.refill_required or self.refill_completed

    def observe(self):
        return {**super().observe(), "refill_completed": self.refill_completed}

    def metrics(self):
        return {**super().metrics(), "refill_completed": self.refill_completed}
