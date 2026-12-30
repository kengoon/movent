"""
Makes the sounds of the splash screen, and those of a move that hits. Nothing is recorded or downloaded:
every sound is calculated here. After a change, run

    python sounds/make.py

rise.wav: the air before the kick. It ends in the moment when the foot hits.
hit.wav: the hit. Its parts belong to what you see:

    what you see             what you hear
    the foot hits            a deep punch
    the flash                a bone that breaks: a few very short cracks
    the picture shakes       a rumble that shakes just as fast
    the sparks fly away      small pieces that fall, on the left and the right
    the light goes out       a deep tone that gets quiet slowly

punch.wav: a hand or a foot hits. It is short, because you hear it very often.
blade.wav: the sword hits.
"""
import array
import math
import pathlib
import random
import wave

RATE = 44100
FOLDER = pathlib.Path(__file__).resolve().parent
RISE = .74          # Seconds
SHAKE = 75          # The same number as in draw_art of splash.py
TURN = 2 * math.pi


class Band:
    """Lets only the tones around one pitch through"""
    def __init__(self):
        self.low = self.band = 0

    def __call__(self, value, pitch, narrow=.5):
        speed = 2 * math.sin(math.pi * min(pitch, 7000) / RATE)
        self.low += speed * self.band
        self.band += speed * (value - self.low - narrow * self.band)
        return self.band


def empty(seconds):
    return [0.] * int(seconds * RATE), [0.] * int(seconds * RATE)


def put(sound, i, value, side=0.):
    """side: -1 is left, 1 is right"""
    if i < len(sound[0]):
        sound[0][i] += value * math.sqrt((1 - side) / 2)
        sound[1][i] += value * math.sqrt((1 + side) / 2)


def rise(dice):
    """The leg flies through the air, from the left to the right"""
    sound, air, wind = empty(RISE), Band(), Band()
    turn = 0
    for i in range(len(sound[0])):
        time = i / RATE
        part = time / RISE
        noise = dice.uniform(-1, 1)
        # First a quiet wind. The kick begins at about a half.
        kick = max(part - .42, 0) / .58
        # The last moment is quiet: the hit sounds stronger after it
        end = min((RISE - time) / .035, 1)
        value = 1.1 * kick ** 2.2 * air(noise, 350 + 3600 * kick ** 1.6, .45)
        value += .10 * part * wind(noise, 240 + 500 * part, .3)
        # A deep tone that goes up
        turn += TURN * (55 + 75 * part ** 2) / RATE
        value += .22 * part ** 2 * (math.sin(turn) + .5 * math.sin(2 * turn))
        put(sound, i, value * end * min(time / .05, 1), -.5 + 1.1 * kick)
    return sound


def crack(sound, dice, start, strong, side):
    """One very short crack, like dry wood"""
    pitches = [(dice.uniform(.85, 1.15) * pitch, much, quiet)
               for pitch, much, quiet in (
                   (820, .8, 95), (1650, 1, 130), (2900, .8, 190),
                   (4700, .5, 260))]
    first = int(start * RATE)
    for i in range(int(.06 * RATE)):
        time = i / RATE
        value = sum(much * math.exp(-time * quiet) * math.sin(
            TURN * pitch * time) for pitch, much, quiet in pitches)
        value += 1.6 * dice.uniform(-1, 1) * math.exp(-time * 420)
        put(sound, first + i, strong * value, side)


def hit(dice):
    sound = empty(1.9)
    count = len(sound[0])
    turn, rumble, stones = 0, Band(), Band()
    for i in range(count):
        time = i / RATE
        # The punch: a tone that falls very fast. tanh makes it rough, so
        # small speakers can play it too.
        turn += TURN * (56 + 150 * math.exp(-time * 26)) / RATE
        value = .72 * math.tanh(2.8 * math.sin(turn) * math.exp(-time * 7.5))
        value += .7 * math.sin(TURN * 210 * time) * math.exp(-time * 34)
        # The shaking
        noise = dice.uniform(-1, 1)
        shake = .12 + .88 * abs(math.sin(time * SHAKE))
        value += 1.5 * shake * math.exp(-time * 6) * (
            2 * rumble(noise, 170, .5) + 2.4 * stones(noise, 460, .5))
        # The deep tone at the end
        tail = min(time / .06, 1) * math.exp(-time * 2.6)
        value += .17 * tail * sum(math.sin(TURN * pitch * time + n) / (n + 1)
                                  for n, pitch in enumerate((110, 165, 220)))
        put(sound, i, value)
    # The bone breaks: not one crack, but some that are very close
    for start, strong, side in (
            (0, 1.2, 0), (.011, .8, .3), (.019, 1, -.2), (.034, .7, .4),
            (.052, .8, -.1), (.083, .5, .5), (.121, .32, -.4)):
        crack(sound, dice, start, strong, side)
    # Small pieces fall
    for _ in range(26):
        start = .07 + .62 * dice.random() ** 1.5
        pitch, side = dice.uniform(1800, 5200), dice.uniform(-.9, .9)
        strong = .34 * math.exp(-start * 2.6) * dice.uniform(.4, 1)
        for i in range(int(.035 * RATE)):
            time = i / RATE
            put(sound, int(start * RATE) + i, strong * math.exp(-time * 150)
                * math.sin(TURN * pitch * time), side)
    return sound


def punch(dice):
    """The same deep punch and two cracks, but without all that falls"""
    sound, turn, skin = empty(.42), 0, Band()
    for i in range(len(sound[0])):
        time = i / RATE
        turn += TURN * (58 + 150 * math.exp(-time * 32)) / RATE
        value = .8 * math.tanh(2.6 * math.sin(turn) * math.exp(-time * 13))
        value += .6 * math.sin(TURN * 210 * time) * math.exp(-time * 38)
        value += 1.8 * skin(dice.uniform(-1, 1), 900, .6) * math.exp(
            -time * 60)
        put(sound, i, value)
    crack(sound, dice, 0, .7, 0)
    crack(sound, dice, .012, .4, .2)
    return sound


def blade(dice):
    """Metal: tones that don't fit together, and a cut through the air"""
    sound, air = empty(.6), Band()
    for i in range(len(sound[0])):
        time = i / RATE
        value = sum(much * math.sin(TURN * pitch * time)
                    * math.exp(-time * quiet) for pitch, much, quiet in (
                        (1870, .30, 9), (2930, .26, 11), (4310, .20, 14),
                        (5870, .13, 19)))
        value += 1.5 * air(dice.uniform(-1, 1),
                           5200 * math.exp(-time * 9) + 500, .5) * math.exp(
                               -time * 22)
        value += .5 * math.sin(TURN * 120 * time) * math.exp(-time * 26)
        put(sound, i, value)
    crack(sound, dice, 0, .5, 0)
    return sound


def room(sound, much):
    """The sound comes back from the walls, a bit later on the right"""
    for side, walls in zip(sound, (
            (.0297, .0371, .0411, .0437), (.0313, .0389, .0427, .0453))):
        back = [0.] * len(side)
        for wall in walls:
            far, soft = int(wall * RATE), 0
            line = side[:]
            for i in range(far, len(line)):
                soft += .35 * (line[i - far] - soft)    # Walls make it duller
                line[i] += .74 * soft
                back[i] += .74 * soft
        for i, value in enumerate(back):
            side[i] += much * value


def write(name, sound, loud, dense, fade):
    """loud: the highest point, from 0 to 1. dense: how much the quiet parts come
    closer to the loud ones. fade: seconds at the end that get quiet"""
    top = max(abs(value) for side in sound for value in side)
    count = len(sound[0])
    data = array.array('h')
    for i in range(count):
        end = min((count - 1 - i) / (fade * RATE), 1)
        for side in sound:
            value = math.tanh(dense * side[i] / top) / math.tanh(dense)
            data.append(round(32767 * loud * end * value))
    with wave.open(str(FOLDER / name), 'wb') as file:
        file.setnchannels(2)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(data.tobytes())


if __name__ == '__main__':
    dice = random.Random(3)     # Always the same
    air = rise(dice)
    room(air, .06)
    write('rise.wav', air, .55, 1.6, .004)
    bang = hit(dice)
    room(bang, .10)
    write('hit.wav', bang, .9, 4, .5)
    short = punch(dice)
    room(short, .05)
    write('punch.wav', short, .85, 2.6, .12)
    metal = blade(dice)
    room(metal, .06)
    write('blade.wav', metal, .7, 1.8, .2)
