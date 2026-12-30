"""Plays a move, step by step: for the window, and for a GIF or a video"""
import editing

WAIT = .5       # Seconds at the end, so you can see the last pose


def impact(document, partner=None):
    """The second when it hits, or None. If there is another fighter, the move
    has to reach them. If not, it is the start of the red part."""
    hit = document.hit
    if not hit:
        return None
    if partner:
        result = partner.check()
        return result and result.time
    return hit['from']


class Playing:
    """
    time: of the move
    way: how far the fighter has gone
    spots: where all bones are now
    hits: if the move has hit in the last step
    """

    def __init__(self, document, partner=None):
        self.document, self.partner = document, partner
        self.move = document.move()
        self.springs = editing.Springs()
        self.time = self.waited = self.way = 0
        self.spots = document.body.places(document.pose_at(0), self.springs)
        if partner:
            partner.start()
        self.impact = impact(document, partner)
        self.before = -1        # So it can hit in the first moment too
        self.hits = False

    def step(self, dt, early=0):
        """early: so many seconds before the hit, hits is already True"""
        document, time = self.document, self.time + dt
        if document.loop:
            time %= document.length
        elif time >= document.length:
            self.waited += dt
            time = document.length
            if self.waited > WAIT:
                time = self.waited = self.way = 0
        again = time < self.time
        if self.partner:
            if again:
                self.way = 0        # So he comes as close as the first time
            self.partner.tick(time, dt)
        self.hits = self.passes(time, again, early)
        self.time = self.before = time
        pose = document.pose_at(time, self.move)
        if not self.waited:
            self.way += pose['travel'] * dt
        # Small steps, or the springs aren't exact
        steps = max(1, round(dt * 60))
        for _ in range(steps):
            self.spots = document.body.places(pose, self.springs, dt / steps)

    def passes(self, time, again, early):
        if self.impact is None:
            return False
        moment = max(self.impact - early, 0)
        if again:
            return moment > self.before or moment <= time
        return self.before < moment <= time
