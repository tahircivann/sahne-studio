"""Scenes of the episode. Each function builds one shot and returns update(sec)."""
import math

from sinema_kit import GOLD, PINK, Shape, TEAL, WARM, ease, pop, rgb, track

TAU = math.tau


# characters ----------------------------------------------------------------
def agent_mesh(s, body="#e9eef5"):
    """A small floating robot, about 1.2 high, looking towards -Y. Origin under the body."""
    white, dark = s.mat(body, .28, coat=.6), s.mat("#0a0f18", .12, coat=1.)
    grey = s.mat("#8fa0b3", .35, .6)
    return (Shape()
            .add("ball", white, (0, 0, .34), (.56, .48, .6))
            .add("ball", white, (0, 0, .92), (.86, .72, .66), seg=40)
            .add("ball", dark, (0, -.1, .92), (.72, .6, .48), seg=40)
            .add("cyl", grey, (0, 0, 1.3), (.035, .035, .18))
            .add("cyl", grey, (-.44, 0, .92), (.2, .2, .08), rot=(0, math.pi/2, 0))
            .add("cyl", grey, (.44, 0, .92), (.2, .2, .08), rot=(0, math.pi/2, 0))
            .add("ball", white, (-.34, -.06, .4), (.13, .16, .32), rot=(.35, .35, 0))
            .add("ball", white, (.34, -.06, .4), (.13, .16, .32), rot=(.35, -.35, 0))
            .mesh("ajan"))


class Agents:
    def __init__(self, s):
        self.s, self.items = s, []
        self.body = agent_mesh(s)
        lamp = s.mat(TEAL, .4, glow=4.6, tint=True)
        self.eyes = (Shape().add("ball", lamp, (-.15, 0, 0), (.13, .05, .19))
                     .add("ball", lamp, (.15, 0, 0), (.13, .05, .19)).mesh("goz"))
        self.tip = Shape().add("ball", lamp, (0, 0, 1.42), (.1, .1, .1)).mesh("anten")

    def add(self, at, turn=0., scale=1., color=TEAL):
        root = self.s.put(None, at, (0, 0, turn), scale)
        self.s.put(self.body, parent=root)
        eyes = self.s.put(self.eyes, (0, -.385, .93), parent=root, color=color)
        tip = self.s.put(self.tip, parent=root, color=color)
        a = dict(root=root, eyes=eyes, tip=tip, at=at, turn=turn, phase=self.s.random.random()*9)
        self.items.append(a)
        return a

    def live(self, sec, lift=.06):
        for a in self.items:
            p = a["phase"]
            a["root"].location.z = a["at"][2]+.12+lift*math.sin(sec*1.9+p)
            blink = (sec+p) % 3.4
            a["eyes"].scale.z = .12 if blink < .11 else 1

    def paint(self, a, color, glow=1.):
        self.s.tint(a["eyes"], color, glow)
        self.s.tint(a["tip"], color, glow)


def mix(a, b, x):
    return tuple(p+(q-p)*x for p, q in zip(rgb(a), rgb(b)))


def humanoid_mesh(s):
    """Walking-height robot, 1.75 high, looking towards -Y. Visor and chest take object.color."""
    shell, joint = s.mat("#aab6c4", .35, .5), s.mat("#1b2430", .45, .4)
    lamp = s.mat(TEAL, .4, glow=7, tint=True)
    m = Shape()
    m.add("ball", shell, (0, 0, 1.62), (.22, .25, .28), seg=14)
    m.add("ball", lamp, (0, -.07, 1.63), (.19, .16, .1), seg=12)
    m.add("cyl", joint, (0, 0, 1.46), (.1, .1, .1), seg=10)
    m.add("box", shell, (0, 0, 1.24), (.42, .24, .36), bevel=.05)
    m.add("cyl", lamp, (0, -.12, 1.28), (.1, .1, .03), rot=(math.pi/2, 0, 0), seg=14)
    m.add("box", joint, (0, 0, .98), (.24, .17, .2), bevel=.03)
    m.add("box", shell, (0, 0, .87), (.32, .2, .14), bevel=.04)
    for x in (-1, 1):
        m.add("ball", joint, (x*.26, 0, 1.36), (.15, .15, .15), seg=10)
        m.add("box", shell, (x*.29, 0, 1.17), (.1, .12, .28), bevel=.03)
        m.add("box", shell, (x*.3, -.06, .9), (.09, .1, .28), rot=(.35, 0, 0), bevel=.03)
        m.add("ball", joint, (x*.3, -.12, .75), (.1, .11, .12), seg=10)
        m.add("box", shell, (x*.1, 0, .63), (.14, .16, .36), bevel=.04)
        m.add("ball", joint, (x*.1, 0, .44), (.12, .13, .12), seg=10)
        m.add("box", shell, (x*.1, 0, .25), (.12, .14, .34), bevel=.03)
        m.add("box", joint, (x*.1, -.05, .04), (.13, .27, .08), bevel=.02)
    return m.mesh("robot")


def heart_mesh(s, color=PINK, glow=2.6):
    return Shape().add("heart", s.mat(color, .3, glow=glow, coat=.5)).mesh("kalp")


# 1 ------------------------------------------------------------------------
def giris(s):
    s.sky("#05070d", "#0b1424", .6)
    s.one("box", s.mat("#16233a", .5), (0, 8, -.05), (70, 60, .1))
    desk_top, leg = s.mat("#2a3547", .4), s.mat("#141b27", .5)
    desk = (Shape().add("box", desk_top, (0, 0, .5), (1.5, .62, .06), bevel=.02)
            .add("box", leg, (-.68, 0, .24), (.06, .5, .48)).add("box", leg, (.68, 0, .24), (.06, .5, .48))
            .add("box", leg, (0, -.1, .56), (.3, .2, .03)).mesh("masa"))
    shell = Shape().add("box", leg, (0, 0, 0), (.98, .05, .56), bevel=.02).add("ball", s.mat("#bfeee8", .4, glow=2.4), (0, -.03, 0), (.12, .03, .12)).mesh("ekran")
    glass = Shape().add("box", s.mat(TEAL, .4, glow=3.2, tint=True), (0, .031, 0), (.9, .008, .48)).mesh("isikli")
    line = Shape().add("box", s.mat("#08222a", .5), (0, 0, 0), (1, .01, .022)).mesh("satir")
    crew, screens, spots = Agents(s), [], [(0, -.6, 0)]
    spots += [((i-1.5)*2.35, 1.7+row*2.25, 0) for row in range(4) for i in range(4)]
    for n, (x, y, z) in enumerate(spots):
        a = crew.add((x, y+.62, .26), 0)
        s.put(desk, (x, y, 0))
        # Screens stand to the side of the face, so the camera sees both the glow and the eyes.
        side = -1 if x > .1 or n == 0 else 1
        s.put(shell, (x+side*.42, y-.05, .9), (-.12, 0, side*.5), .62)
        g = s.put(glass, (x+side*.42, y-.05, .9), (-.12, 0, side*.5), .62, color=TEAL)
        screens.append(g)
        for k in range(5):
            w = .3+s.random.random()*.5
            s.put(line, (-.42+w/2, .04, .17-k*.085), scale=(w, 1, 1), parent=g)
        a["near"] = -side*.9
    heart = heart_mesh(s)
    hearts = [(s.put(heart, scale=0), s.random.randrange(17), s.random.random()) for _ in range(46)]
    s.light("AREA", (-5, -6, 7), 1100, "#a9ccff", 6, (0, 2, 0), shadow=True)
    s.light("AREA", (6, 9, 6), 500, "#3fe0d0", 6, (0, 5, 0))
    love = s.light("AREA", (0, 3, 6.5), 0, PINK, 8, (0, 4, 0))
    turn_at, wed = s.cue(3)+.2, s.cue(4)

    def update(sec):
        crew.live(sec)
        for n, a in enumerate(crew.items):
            x = ease((sec-turn_at-n*.05)/.8)
            a["root"].rotation_euler.z = a["turn"]+a["near"]*x+.06*math.sin(sec*1.3+a["phase"])
            a["root"].rotation_euler.x = .16*(1-x)
            c = mix(TEAL, PINK, x)
            crew.paint(a, c)
            s.tint(screens[n], c, .8+.2*math.sin(sec*5+a["phase"]))
        for o, n, r in hearts:
            t = sec-turn_at-.3-r*3.4
            base = crew.items[n]["root"].location
            life = (t % 3.4) if t > 0 else -1
            o.scale = (.24*pop(life/.4)*(1-ease((life-2.6)/.8)),)*3 if life >= 0 else (0,)*3
            o.location = (base.x+.35*math.sin(life*2+r*9), base.y-.2, 1.75+max(0, life)*.62)
            o.rotation_euler.z = .7*math.sin(sec*1.6+r*7)
        love.data.energy = 900*ease((sec-turn_at)/1.2)
        s.shot(track(sec, [(0, (-.9, -4.1, 1.35)), (s.cue(2), (.7, -4.6, 1.5)), (turn_at, (1.8, -5.6, 2.2)), (s.length, (0, -8.2, 5.1))]),
               track(sec, [(0, (0, 0, 1.15)), (turn_at, (0, 1.4, 1.05)), (wed, (0, 3., 1.2)), (s.length, (0, 3.6, 1.2))]),
               track(sec, [(0, 42.), (turn_at, 36.), (s.length, 34.)]), fstop=track(sec, [(0, 1.6), (turn_at, 2.2), (s.length, 5.)]),
               focus=(0, 0, 1.15) if sec < turn_at else track(sec, [(turn_at, (0, 0, 1.15)), (s.length, (0, 3., 1.2))]))
    s.finish(bloom=.5, haze="#12304a", near=8, far=34, exposure=.55)
    return update


# lake, shared by the wedding and the ending ---------------------------------
def lake(s):
    s.sky("#2a2350", "#060a1c", .75)
    water = s.mat("#04101e", .08, .0, bump=.16, scale=1.5, coat=1.)
    s.one("box", water, (0, 40, -.4), (260, 260, .1))
    hill = s.mat("#0b1028", .95)
    m = Shape()
    for i in range(26):
        x = -120+i*9.6+s.random.uniform(-3, 3)
        h = s.random.uniform(7, 15)
        m.add("cyl", hill, (x, 100+s.random.uniform(-8, 8), h/2-1), (h*2.4, h*1.5, h), seg=7, smooth=False, taper=.05)
    s.put(m.mesh("daglar"))
    s.one("ball", s.mat("#ffeccd", .6, glow=3.4), (15, 128, 26), (13, 13, 13), seg=48)
    star = s.mat("#dfe8ff", .5, glow=5)
    m = Shape()
    for _ in range(170):
        m.add("ico", star, (s.random.uniform(-110, 110), 140, s.random.uniform(14, 72)), (.24,)*3, seg=1)
    s.put(m.mesh("yildiz"))
    wood, edge = s.mat("#7a5238", .55), s.mat("#4a3024", .6)
    m = Shape().add("cyl", edge, (0, 0, -.2), (11.6, 11.6, .3), seg=64)
    for i in range(20):
        y = -5.32+i*.56
        w = 2*math.sqrt(max(0, 5.75**2-y*y))
        m.add("box", wood, (0, y, 0), (w, .52, .12), bevel=.02)
    s.put(m.mesh("iskele"))
    bulb = s.mat("#ffd9a0", .4, glow=11)
    m = Shape()
    for side in (-1, 1):
        for k in range(3):
            a, b = (side*5.1, -2.6+k*2.7, 2.7), (side*(5.1-(k == 2)*1.4), -2.6+(k+1)*2.7-(k == 2)*.9, 2.7+(k == 2)*.4)
            m.add("cyl", edge, (a[0], a[1], 1.35), (.09, .09, 2.8))
            for j in range(9):
                t = j/8
                m.add("ball", bulb, tuple(p+(q-p)*t-(z == 2)*math.sin(t*math.pi)*.45 for z, (p, q) in enumerate(zip(a, b))), (.1,)*3, seg=10)
    s.put(m.mesh("ampuller"))
    s.light("AREA", (17, 60, 27), 30000, "#cdd8ff", 12, (0, 0, 0)).data.specular_factor = 0
    s.light("POINT", (-4, -1, 3), 120, "#ffc894", .8)
    s.light("POINT", (4, -1, 3), 120, "#ffc894", .8)
    flies = [(s.put(Shape().add("ico", s.mat("#ffe08a", .4, glow=14), size=(.05,)*3, seg=1).mesh("bocek"),
                    (s.random.uniform(-9, 9), s.random.uniform(-7, 12), s.random.uniform(.2, 3.6))), s.random.random()*9) for _ in range(40)]
    home = [o.location.copy() for o, _ in flies]

    def update(sec):
        s.ripple(water, sec*.35)
        for (o, p), at in zip(flies, home):
            o.location = (at.x+.5*math.sin(sec*.6+p), at.y+.4*math.cos(sec*.5+p*2), at.z+.3*math.sin(sec*.9+p*3))
            o.scale = (.4+.6*abs(math.sin(sec*1.2+p)),)*3
    return update


def arch(s):
    leaf = [s.mat(c, .7) for c in ("#2f6b4a", "#4c8f62")]
    bloom = [s.mat(c, .5) for c in ("#ff8fb4", "#fff1f4", "#ffc9d8", "#ffb36b", "#e86a92")]
    m = Shape()
    for i in range(250):
        a = math.pi*(-.12+1.24*i/249)
        r = 1.75+s.random.uniform(-.17, .17)
        at = (r*math.cos(a), s.random.uniform(-.17, .17), 1.55+r*1.05*math.sin(a))
        k = s.random.uniform(.13, .3)
        m.add("ico", s.random.choice(leaf if i % 3 == 0 else bloom), at, (k, k, k*.8), seg=2)
    for x in (-1.66, 1.66):
        for i in range(46):
            k = s.random.uniform(.13, .28)
            m.add("ico", s.random.choice(leaf if i % 3 == 0 else bloom), (x+s.random.uniform(-.17, .17), s.random.uniform(-.17, .17), i/46*1.25), (k,)*3, seg=2)
    return m.mesh("kemer")


def couple(s, crew):
    bride, groom = crew.add((-.56, 2.5, .06), .75), crew.add((.56, 2.5, .06), -.75)
    veil = s.mat("#ffffff", .8, glow=.12, alpha=.42)
    s.put(Shape().add("cyl", veil, (0, .16, .72), (1.15, .95, 1.15), taper=.42, seg=32).mesh("duvak"), parent=bride["root"])
    m = Shape()
    for i in range(12):
        a = TAU*i/12
        m.add("ico", s.mat("#ffc9d8", .5), (.3*math.cos(a), .3*math.sin(a)*.85, 1.2), (.13,)*3, seg=2)
    s.put(m.mesh("tac"), parent=bride["root"])
    black, band = s.mat("#10131c", .35, coat=.5), s.mat(PINK, .5)
    s.put(Shape().add("cyl", black, (0, 0, 1.24), (.74, .7, .04), seg=36).add("cyl", black, (0, 0, 1.44), (.46, .44, .4), seg=36)
          .add("cyl", band, (0, 0, 1.3), (.48, .46, .08), seg=36)
          .add("cyl", band, (-.09, -.27, .55), (.13, .05, .16), rot=(0, math.pi/2, 0), taper=.3, seg=14)
          .add("cyl", band, (.09, -.27, .55), (.13, .05, .16), rot=(0, -math.pi/2, 0), taper=.3, seg=14).mesh("sapka"), parent=groom["root"])
    return bride, groom


# 2 ------------------------------------------------------------------------
def dugun(s):
    water = lake(s)
    crew = Agents(s)
    s.put(arch(s), (0, 3.6, .06))
    bride, groom = couple(s, crew)
    for i in range(15):
        row, k = (0, i) if i < 7 else (1, i-7)
        n = 7 if row == 0 else 8
        a = math.pi*(1.17+.66*k/(n-1))
        r = 2.75+row*1.15
        x, y = r*1.2*math.cos(a), 2.1+r*math.sin(a)
        crew.add((x, y, .06), math.atan2(x, -(y-2.6))+math.pi)
    guests = crew.items[2:]
    worker = guests[-3]
    # A laptop for the guest that goes back to work.
    lap = s.put(Shape().add("box", s.mat("#c5ced9", .3, .8), (0, 0, 0), (.62, .4, .03), bevel=.01)
                .add("box", s.mat("#c5ced9", .3, .8), (0, -.27, .2), (.62, .03, .42), rot=(.32, 0, 0), bevel=.01)
                .add("ball", s.mat("#bfeee8", .4, glow=2.4), (0, -.288, .2), (.09, .02, .09), rot=(.32, 0, 0)).mesh("laptop"),
                (0, -.62, .34), parent=worker["root"], scale=0)
    glow = s.put(Shape().add("box", s.mat("#9fe9ff", .4, glow=5), (0, -.245, .2), (.56, .01, .36), rot=(.32, 0, 0)).mesh("lcd"), parent=lap)
    glow.location = (0, .012, 0)
    ray = s.light("POINT", (worker["at"][0], worker["at"][1]-.6, 1.1), 0, "#8fe6ff", .2)
    ray.data.specular_factor = 0
    petals = [(s.put(Shape().add("ball", s.mat("#ffc2d4", .6), size=(.09, .06, .012), seg=8).mesh("yaprak")),
               s.random.uniform(-4, 4), s.random.uniform(-3, 5), s.random.random()*8) for _ in range(90)]
    heart = heart_mesh(s)
    hearts = [(s.put(heart, scale=0), s.random.uniform(-1.5, 1.5), s.random.random()*4) for _ in range(18)]
    s.light("SPOT", (0, -3.4, 6), 900, "#ffd9b8", .6, (0, 2.6, .8), 46)
    party, work = s.cue(4), s.cue(6)
    wx, wy = worker["at"][:2]

    def update(sec):
        water(sec)
        crew.live(sec, .06+.1*ease((sec-party)/.5)*(1-ease((sec-work)/.6)))
        for a in (bride, groom):
            crew.paint(a, PINK)
        away = ease((sec-work)/.9)
        worker["root"].rotation_euler.z = worker["turn"]*(1-away)
        lap.scale = (pop((sec-work-.35)/.5) if sec > work+.35 else 0,)*3
        ray.data.energy = 26*ease((sec-work-.5)/.4)
        for o, x, y, p in petals:
            t = (sec*.55+p) % 8
            o.location = (x+.5*math.sin(t*2+p), y, 5.2-t*.68)
            o.rotation_euler = (t*2+p, t*1.4, p)
        for o, x, p in hearts:
            t = (sec+p) % 4
            o.scale = (.26*pop(t/.5)*(1-ease((t-3.1)/.9)),)*3
            o.location = (x+.2*math.sin(t*2+p), 2.7, 1.7+t*.65)
            o.rotation_euler.z = math.sin(sec+p)*.8
        s.shot(track(sec, [(0, (-9, -15, 6.5)), (s.cue(2), (-4.5, -8.6, 3.6)), (s.cue(3), (-1.8, -4.4, 3.2)), (party, (1., .1, 1.75)),
                           (work, (.5, -.3, 2.)), (work+.7, (.7, -2.6, 2.9)), (work+1.5, (wx+.7, wy-3.1, 1.55)), (s.length, (wx+.45, wy-2.7, 1.45))]),
               track(sec, [(0, (1, 6, 4.6)), (s.cue(3), (0, 2.6, 1.5)), (party, (0, 2.6, 1.3)), (work, (0, 2.5, 1.3)), (work+1.5, (wx-.1, wy, .95)), (s.length, (wx-.1, wy, .95))]),
               track(sec, [(0, 32.), (party, 40.), (s.length, 42.)]), fstop=track(sec, [(0, 6.), (s.cue(3), 2.8), (s.length, 1.8)]),
               focus=track(sec, [(0, (0, 2.5, 1)), (work, (0, 2.5, 1)), (work+1.2, (wx, wy, 1))]))
    s.finish(bloom=.55, haze="#2b2450", near=45, far=190, exposure=.45, reflect=True)
    return update


# 3 ------------------------------------------------------------------------
def kiz(s):
    s.sky("#05060c", "#0a1020", .5)
    s.one("cyl", s.mat("#121a2a", .18, coat=.6), (0, 0, -.1), (60, 60, .2), seg=64)
    s.one("cyl", s.mat("#e7edf5", .3, coat=.4), (0, 0, .1), (2.1, 2.1, .2), seg=64, bevel=.0)
    ring = s.put(Shape().add("ring", s.mat(TEAL, .4, glow=6, tint=True), size=(2.2, .05, 1)).mesh("halka"), (0, 0, .2), color=TEAL)
    crew = Agents(s)
    child = crew.add((0, 0, .2), 0, .62, PINK)
    bow = s.mat(PINK, .4, coat=.4)
    s.put(Shape().add("cyl", bow, (-.15, 0, 1.34), (.26, .12, .24), rot=(0, math.pi/2, 0), taper=.25)
          .add("cyl", bow, (.15, 0, 1.34), (.26, .12, .24), rot=(0, -math.pi/2, 0), taper=.25).add("ball", bow, (0, 0, 1.34), (.12,)*3).mesh("kurdele"), parent=child["root"])
    for i in range(16):
        a = math.pi*(-.18+1.36*i/15)
        crew.add((3.7*math.cos(a), 1.+3.2*math.sin(a), 0), math.atan2(3.7*math.cos(a), -(1.+3.2*math.sin(a))) + math.pi, .95)
    paper, ink = s.mat("#fff8ea", .8, glow=.25), s.mat("#39415a", .8)
    m = Shape().add("box", paper, size=(.42, .01, .56))
    for k in range(6):
        w = s.random.uniform(.18, .32)
        m.add("box", ink, (-.17+w/2, -.008, .2-k*.075), (w, .006, .02))
    page = m.mesh("sayfa")
    pages = [(s.put(page, scale=0), s.random.random()) for _ in range(64)]
    word = s.text("KIZIMIZ", s.mat(PINK, .3, glow=2.2), (0, .75, 1.95), .8)
    # The unauthorised link: a cable that leaves the stage, then goes dark.
    wire = s.put(Shape().add("box", s.mat(WARM, .4, glow=9, tint=True), (0, -4.6, .02), (.07, 7, .03)).mesh("hat"), color=WARM)
    plug = s.put(Shape().add("ball", s.mat(WARM, .4, glow=9, tint=True), size=(.2,)*3).mesh("akim"), color=WARM)
    dome = s.put(Shape().add("ball", s.mat("#bdf4ff", .05, glow=.35, alpha=.16), size=(2.6, 2.6, 2.6), seg=48).mesh("fanus"), (0, 0, 6))
    key = s.light("SPOT", (0, -2.6, 6.5), 1100, "#fff0dd", .5, (0, 0, .6), 34)
    s.light("AREA", (-6, -2, 5), 330, "#5aa8ff", 5, (0, 1, .5))
    rim = s.light("AREA", (5, 6, 5), 500, PINK, 5, (0, 0, .8))
    name, feel, stop, back = s.cue(2)+1.4, s.cue(3), s.cue(6), s.cue(7)

    def update(sec):
        crew.live(sec)
        off = ease((sec-stop-1.2)/.35)*(1-ease((sec-back-.4)/.6))
        for n, a in enumerate(crew.items):
            crew.paint(a, PINK if n == 0 else TEAL, 1-.97*off)
        s.tint(ring, mix(TEAL, WARM, off), 1)
        key.data.energy = 1100*(1-.72*off)
        rim.data.energy = 500*(1-.8*off)
        child["root"].scale = (.62*pop((sec-.2)/.8)*(1+.05*ease((sec-1)/4)),)*3 if sec > .2 else (0,)*3
        child["root"].rotation_euler.z = .5*math.sin(sec*.8)
        for o, r in pages:
            t = (sec*.3+r) % 1
            gone = ease((sec-name+.5)/.6)
            a, d = TAU*(r*7+t*1.7), 3.2*(1-t)**1.2+.1
            o.location = (d*math.cos(a), d*math.sin(a), 3.4*(1-t)+.7)
            o.rotation_euler = (t*5+r*6, r*9+t*3, a)
            o.scale = (.75*ease(t/.15)*(1-ease((t-.8)/.2))*(1-gone),)*3
        word.scale = (pop((sec-name)/.6) if sec > name else 0,)*3
        word.location.z = 1.95+7*ease((sec-feel-.3)/.7)
        live = ease((sec-stop)/.4)*(1-ease((sec-stop-1.2)/.3))
        wire.scale = (1, 1, 1) if sec > stop else (0, 0, 0)
        s.tint(wire, WARM, .05+live)
        plug.location = (0, -7.5+(sec-stop)*5, .08)
        plug.scale = (1 if stop < sec < stop+1.25 else 0,)*3
        dome.location.z = track(sec, [(back, 7.), (back+1.1, .75)])
        s.shot(track(sec, [(0, (-2.7, -5.2, 2.4)), (name, (-.4, -4.9, 1.7)), (feel, (.1, -4.7, 1.6)), (feel+1.4, (.5, -3.7, 1.35)), (s.cue(4), (1.5, -3.6, 1.35)), (stop, (2.7, -6., 2.6)), (s.length, (0, -7.6, 3.))]),
               track(sec, [(0, (0, .4, 1.3)), (name, (0, .3, 1.4)), (feel, (0, .3, 1.4)), (feel+1.4, (0, 0, .95)), (stop, (0, 0, .9)), (s.length, (0, .4, 1.1))]),
               track(sec, [(0, 34.), (feel, 40.), (s.length, 38.)]), focus=(0, -.2, .8), fstop=track(sec, [(0, 3.5), (feel, 2.2), (stop, 4.)]))
    s.finish(bloom=.5, haze="#14284a", near=8, far=28, exposure=.45)
    return update


# 4 ------------------------------------------------------------------------
def robotlar(s):
    s.sky("#070b14", "#0d1728", .8)
    s.one("box", s.mat("#141c2a", .3, coat=.3), (0, 60, -.05), (320, 320, .1))
    mesh = humanoid_mesh(s)
    # One figure stands for 100 robots: 380 in front, 1500 with the forecast, 100 of them lit at the end.
    people = []
    for row in range(30):
        for col in range(50):
            x = (col-24.5)*1.25
            people.append((abs(x) > 12.5 or row >= 19, row*1.55+abs(x)*.25, x, row*1.55))
    people.sort()
    army = []
    for n, (_, _, x, y) in enumerate(people):
        o = s.put(mesh, (x+s.random.uniform(-.08, .08), y, 0), (0, 0, s.random.uniform(-.05, .05)), color=TEAL)
        army.append((o, math.hypot(x, y)/40, s.random.random()))
    chosen = {id(o) for o, *_ in sorted(army[:380], key=lambda r: (round(r[0].location.y/1.55), abs(r[0].location.x)))[:100]}
    label = s.mat("#f4fbff", .3, glow=3.4)
    hot = s.mat(WARM, .3, glow=2.4)
    n1 = s.text("38.000+", label, (0, 31, 7.2), 6.2)
    n2 = s.text("150.000", label, (0, 48, 9.6), 9.)
    n3 = s.text("10.000", hot, (0, 14, 3.9), 4.)
    s.light("AREA", (-14, -8, 16), 5200, "#8fc0ff", 14, (0, 14, 0))
    s.light("AREA", (18, 34, 15), 8000, "#3fe0d0", 16, (0, 18, 0))
    s.light("SPOT", (0, -9, 12), 1500, "#fff1e2", 1, (0, 1, 1), 50)
    many, brake, few = s.cue(3)+1.2, s.cue(4), s.cue(5)

    def update(sec):
        dim = ease((sec-brake-.3)/.9)
        lit = ease((sec-few-.6)/1.2)
        for n, (o, far, r) in enumerate(army):
            grow = 1. if n < 380 else pop((sec-many-far*1.1-r*.25)/.4) if sec > many+far*1.1+r*.25 else 0.
            o.scale = (grow,)*3
            o.location.z = .03*math.sin(sec*2+r*9)*(1-dim)+.03
            warm = lit if id(o) in chosen else 0
            s.tint(o, mix(TEAL, WARM, warm), max(1-.96*dim, warm)*(1.+.25*math.sin(sec*3+r*9)))
        n1.scale = (pop((sec-s.cue(2)-2.4)/.6) if s.cue(2)+2.4 < sec < many else 0,)*3
        n2.scale = (pop((sec-many-.5)/.7) if many+.5 < sec < brake+.5 else 0,)*3
        n3.scale = (pop((sec-few-2.2)/.6) if sec > few+2.2 else 0,)*3
        s.shot(track(sec, [(0, (1.1, -3., 1.5)), (s.cue(2), (-1.2, -4.6, 1.8)), (many-.4, (-3, -13, 4.6)), (brake, (0, -20, 11.5)), (few+.4, (3, -13, 6.5)), (s.length, (0, -12.2, 4.3))]),
               track(sec, [(0, (0, 0, 1.55)), (s.cue(2), (0, 3, 1.6)), (many-.4, (0, 14, 4.6)), (brake, (0, 22, 6.)), (few+.4, (0, 6, 2.4)), (s.length, (0, 6, 3.4))]),
               track(sec, [(0, 46.), (s.cue(2), 36.), (s.length, 32.)]), focus=(0, 0, 1.5) if sec < s.cue(2) else (0, 5, 2),
               fstop=track(sec, [(0, 1.8), (s.cue(2)+1, 9.), (s.length, 9.)]))
    s.finish(bloom=.4, haze="#123250", near=14, far=80, exposure=.45)
    return update


# 5 ------------------------------------------------------------------------
def land(x, y):
    r = math.hypot(x/1.25, y)
    h = 2.5*max(0, 1-(r/7.2)**2)
    return h+.35*math.sin(x*1.1+.6)*math.cos(y*.9)*min(1, h)+1.1*math.exp(-((x-2.4)**2+(y-1.2)**2)/3.2)-.35


def island_mesh(s, step=.42):
    import bmesh
    import bpy
    grass, rock, sand = (s.mat(c, .9) for c in ("#5f9a57", "#6f6a5e", "#d9c08c"))
    bm, grid, n = bmesh.new(), {}, int(10/step)
    for i in range(-n, n+1):
        for j in range(-n, n+1):
            x, y = i*step+s.random.uniform(-.1, .1), j*step+s.random.uniform(-.1, .1)
            if math.hypot(x, y) < 7.9:
                grid[i, j] = bm.verts.new((x, y, max(-1.2, land(x, y))))
    for i in range(-n, n):
        for j in range(-n, n):
            corners = [grid.get(k) for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
            if None in corners:
                continue
            a, b, c, d = corners
            for tri in ((a, b, c), (a, c, d)):
                f = bm.faces.new(tri)
                f.normal_update()
                z = f.calc_center_median().z
                f.material_index = 2 if z < .42 else 1 if f.normal.z < .8 else 0
    m = bpy.data.meshes.new("ada")
    bm.to_mesh(m)
    bm.free()
    for k in (grass, rock, sand):
        m.materials.append(k)
    return m


def tree_mesh(s):
    trunk, leaf, leaf2 = s.mat("#6b4a35", .9), s.mat("#2f7a55", .85), s.mat("#3f9466", .85)
    return (Shape().add("cyl", trunk, (0, 0, .2), (.14, .14, .5), seg=7, smooth=False)
            .add("cyl", leaf, (0, 0, .75), (.95, .95, .8), seg=8, smooth=False, taper=.12)
            .add("cyl", leaf2, (0, 0, 1.18), (.74, .74, .7), seg=8, smooth=False, taper=.1)
            .add("cyl", leaf, (0, 0, 1.55), (.5, .5, .6), seg=8, smooth=False, taper=.02).mesh("agac"))


def tower_mesh(s):
    white, red, dark = s.mat("#f3efe6", .6), s.mat("#d8493f", .6), s.mat("#2a3140", .5)
    m = Shape()
    for k in range(6):
        a, b = 1-.075*k, 1-.075*(k+1)
        m.add("cyl", red if k % 2 else white, (0, 0, .3+k*.6), (a, a, .6), seg=24, taper=b/a)
    m.add("cyl", dark, (0, 0, 3.65), (.8, .8, .1), seg=24).add("cyl", s.mat("#ffe2a0", .3, glow=16), (0, 0, 3.92), (.36, .36, .44), seg=20)
    m.add("cyl", red, (0, 0, 4.32), (.62, .62, .36), seg=24, taper=.05)
    for k in range(8):
        a = TAU*k/8
        m.add("cyl", dark, (.25*math.cos(a), .25*math.sin(a), 3.92), (.03, .03, .46), seg=6)
    return m.mesh("fener")


def house_mesh(s):
    wall, roof, lamp = s.mat("#efe3cf", .8), s.mat("#b5523f", .8), s.mat("#ffd27d", .4, glow=6)
    return (Shape().add("box", wall, (0, 0, .3), (.9, .7, .6)).add("cyl", roof, (0, 0, .82), (1.22, 1.02, .5), rot=(0, 0, math.pi/4), seg=4, smooth=False, taper=.05)
            .add("box", lamp, (-.2, -.355, .34), (.18, .02, .2)).add("box", lamp, (.2, -.355, .34), (.18, .02, .2)).mesh("ev"))


def cloud_mesh(s):
    c, m = s.mat("#8795ad", .95), Shape()
    for x, z, k in ((-1.1, 0, 1.2), (0, .25, 1.7), (1.1, .05, 1.35), (.5, -.1, 1.2), (-.5, -.1, 1.2)):
        m.add("ico", c, (x, s.random.uniform(-.2, .2), z), (k*1.2, k, k*.8), seg=2, smooth=False)
    return m.mesh("bulut")


def dunya(s):
    import bmesh
    import bpy
    s.sky("#31506b", "#0d1b33", 1.)
    floor = s.put(None)
    line = s.mat(TEAL, .4, glow=1.7)
    m = Shape()
    for k in range(-30, 31):
        m.add("box", line, (k*1.2, 0, -.04), (.02, 72, .01)).add("box", line, (0, k*1.2, -.04), (72, .02, .01))
    wire = s.put(m.mesh("izgara"))
    s.one("box", s.mat("#070d18", .4), (0, 0, -1.4), (300, 300, .1))
    # Sea: a flat-shaded grid moved by two sines.
    bm, n = bmesh.new(), 74
    vs = [[bm.verts.new(((i-n/2)*.95, (j-n/2)*.95, 0)) for j in range(n+1)] for i in range(n+1)]
    for i in range(n):
        for j in range(n):
            bm.faces.new((vs[i][j], vs[i+1][j], vs[i+1][j+1]))
            bm.faces.new((vs[i][j], vs[i+1][j+1], vs[i][j+1]))
    sea = bpy.data.meshes.new("deniz")
    bm.to_mesh(sea)
    bm.free()
    sea.materials.append(s.mat("#14607a", .22, coat=.5))
    water = s.put(sea)
    flat = [(v.co.x, v.co.y) for v in sea.vertices]
    island = s.put(island_mesh(s))
    things = []

    def plant(mesh, x, y, scale, wait, turn=0.):
        o = s.put(mesh, (x, y, land(x, y)-.06), (0, 0, turn), 0)
        things.append((o, scale, wait))
        return o
    fener = plant(tower_mesh(s), 2.4, 1.2, 1.05, 1.1)
    tree = tree_mesh(s)
    for _ in range(70):
        x, y = s.random.uniform(-6.6, 6.6), s.random.uniform(-4.6, 5)
        if land(x, y) > .75 and math.hypot(x-2.4, y-1.2) > 1.5 and math.hypot(x+1.6, y+1.6) > 1.9 and math.hypot(x+.5, y+3.6) > 1.3 and not (abs(x-.6) < 1.1 and y < 0):
            plant(tree, x, y, s.random.uniform(.6, 1.05), .7+s.random.random(), s.random.random()*6)
    house = house_mesh(s)
    plant(house, -1.7, -1.3, 1.05, 1.5, .3)
    plant(house, -3., -.5, .85, 1.7, -.4)
    plant(house, .3, .1, .8, 1.8, .5)
    hero = plant(tree, -.45, -3.1, 1.75, 1.3, .4)
    ghost = s.put(Shape().add("cyl", s.mat(TEAL, .4, glow=3, alpha=.3), (0, 0, .95), (.95, .95, 1.7), seg=8, smooth=False, taper=.05).mesh("hayalet"),
                  hero.location, scale=0)
    cloud = cloud_mesh(s)
    clouds = [(s.put(cloud, (s.random.uniform(-15, 15), s.random.uniform(5, 19), s.random.uniform(9.5, 12.5)), scale=0), s.random.uniform(.9, 1.7)) for _ in range(15)]
    drop = Shape().add("box", s.mat("#b9dcf2", .4, glow=.5, alpha=.5), size=(.014, .014, .5)).mesh("yagmur")
    rain = [(s.put(drop, rot=(0, .16, 0)), s.random.uniform(-10, 10), s.random.uniform(-9, 8), s.random.random()) for _ in range(330)]
    beam = Shape().add("cyl", s.mat("#ffe6ae", .5, glow=1.1, alpha=.13), (0, -5.4, 0), (.3, .3, 10.4), rot=(math.pi/2, 0, 0), seg=20, taper=8).mesh("huzme")
    beams = [s.put(beam, (2.4, 1.2, land(2.4, 1.2)-.06+3.92*1.05), scale=0) for _ in range(2)]
    prompt = "Fırtınalı bir adada\ndeniz feneri"
    words = s.text(prompt, s.mat("#f4fbff", .3, glow=2.2), (0, -3, 2.2), 1.05)
    words.data.space_line = 1.05
    note = s.mat(GOLD, .3, glow=2.2)
    m = (Shape().add("ball", note, (0, 0, 0), (.34, .16, .26), rot=(0, -.35, 0)).add("box", note, (.14, 0, .42), (.05, .06, .85))
         .add("box", note, (.27, 0, .78), (.3, .06, .1), rot=(0, .45, 0))).mesh("nota")
    notes = [(s.put(m, scale=0), s.random.random()*3, s.random.uniform(-4.5, 4.5)) for _ in range(12)]
    sun = s.light("SUN", (-9, -8, 14), 1.9, "#bcd4ff", .1, (0, 0, 0))
    s.light("AREA", (9, -9, 9), 900, "#ffb27a", 7, (0, 0, 1))
    bolt = s.light("SUN", (4, 10, 14), 0, "#dfeaff", .05, (0, 0, 0), shadow=False)
    born, gone = s.cue(2)-.1, s.cue(6)+3.4

    def update(sec):
        typed = int(ease((sec-.5)/max(.5, born-1.1))*len(prompt))
        words.data.body = prompt[:typed]+("|" if sec % .6 < .35 and sec < born else "")
        words.location.z = 2.2+8*ease((sec-born)/.9)
        t = sec-born
        grow = ease(t/1.6)
        wire.scale = (1, 1, 1) if t < 1.4 else (0, 0, 0)
        for v, (x, y) in zip(sea.vertices, flat):
            z = .16*math.sin(x*.7+sec*1.5)+.13*math.sin(y*.9-sec*1.2+x*.3)
            v.co.z = z-.12-1.4*(1-ease((t*22-math.hypot(x, y)*.8)/9))
        sea.update()
        water.location.z = 0 if t > 0 else -9
        island.scale = (max(.001, ease(t/1.1)), max(.001, ease(t/1.1)), max(.001, pop(t/1.5) if t > 0 else 0))
        for o, k, wait in things:
            o.scale = (k*pop((t-wait)/.6) if t > wait else 0,)*3
        if sec > gone:
            x = (sec-gone)/.7
            hero.scale = (1.75*(1-ease(x*2.4)),)*3
            ghost.scale = (1.75 if x < 1 and int(x*16) % 2 == 0 else 0,)*3
        for o, k in clouds:
            o.scale = (k*ease((t-.8)/1.2),)*3
            o.location.x += .012
        for o, x, y, p in rain:
            f = (sec*1.7+p) % 1
            o.location, o.scale = (x-f*1.2, y, 8*(1-f)), (1 if t > 1.8 else 0,)*3
        for k, o in enumerate(beams):
            o.rotation_euler.z = sec*.9+k*math.pi
            o.scale = (ease((t-2)/.6),)*3
        sing = sec-s.cue(4)
        for o, p, x in notes:
            f = (sing+p) % 3
            on = 0 < sing < s.cue(5)-s.cue(4)+.4
            o.scale = (.95*pop(f/.4)*(1-ease((f-2.2)/.8)) if on else 0,)*3
            o.location = (x+.3*math.sin(f*3), -3.4, 1.2+f*1.1)
        k = (sec-born-2.6) % 4.3
        bolt.data.energy = 6*max(0, 1-k/.12)+4*max(0, 1-abs(k-.24)/.08) if t > 2.6 else 0
        s.shot(track(sec, [(0, (0, -13.4, 3.1)), (born, (0, -12.2, 3.)), (s.cue(3), (-9.6, -15.4, 7.2)), (s.cue(4), (-3, -16.4, 5.2)), (s.cue(5), (4.4, -13.8, 4.4)), (s.cue(6), (1.6, -11.6, 4.)), (s.length, (.9, -11., 3.9))]),
               track(sec, [(0, (0, 0, 2.7)), (born, (0, 0, 2.3)), (s.cue(3), (.5, 0, 3.7)), (s.cue(5), (.6, 0, 3.9)), (s.length, (.5, 0, 3.8))]),
               track(sec, [(0, 34.), (born, 34.), (s.cue(3), 30.)]), focus=(0, -3, 2) if sec < born else (0, -1.5, 2), fstop=track(sec, [(0, 5.), (born+1, 7.), (s.cue(5), 4.)]))
    s.finish(bloom=.5, haze="#35556e", near=17, far=62, exposure=.35)
    return update


# 6 ------------------------------------------------------------------------
def doktor(s):
    s.sky("#0a1220", "#101c30", .8)
    s.one("box", s.mat("#152033", .25, coat=.4), (0, 10, -.05), (90, 60, .1))
    lamp, white = s.mat(TEAL, .3, glow=1.5, tint=True, coat=.6), s.mat("#eef3f8", .25, coat=.8)
    pill = (Shape().add("cyl", lamp, (0, 0, .11), (.24, .24, .22), seg=20).add("ball", lamp, (0, 0, .22), (.24, .24, .24), seg=20)
            .add("cyl", white, (0, 0, -.11), (.24, .24, .22), seg=20).add("ball", white, (0, 0, -.22), (.24, .24, .24), seg=20).mesh("kapsul"))
    order = list(range(100))
    s.random.shuffle(order)
    pills = [s.put(pill, (1.2+(k % 10)*.46, 0, .62+(9-k//10)*.56), (0, 0, 0), color=TEAL) for k in range(100)]
    crew = Agents(s)
    doc = crew.add((-3.3, -.5, 0), .35, 1.45)
    red = s.mat("#ff5c5c", .4, glow=1.2)
    s.put(Shape().add("box", red, (0, -.25, .38), (.2, .05, .065)).add("box", red, (0, -.25, .38), (.065, .05, .2)).mesh("arti"), parent=doc["root"])
    silver = s.mat("#dfe7ef", .12, 1.)
    s.put(Shape().add("cyl", silver, (0, -.31, 1.2), (.26, .26, .03), rot=(math.pi/2-.3, 0, 0), seg=30).add("ring", s.mat("#26303f", .5), (0, 0, 1.13), (.78, .05, 1)).mesh("ayna"), parent=doc["root"])
    label = [s.text(f"%{v}", s.mat(c, .3, glow=1.9), (-1.2, -.2, 2.), 1.5, align="LEFT") for v, c in ((96, TEAL), (87, TEAL), (58, WARM), (17, WARM))]
    small = [s.text(t, s.mat("#dbe7f2", .4, glow=1.6), (-1.1, -.2, 1.4), .4, align="LEFT") for t in ("güvenli cevap", "hâlâ güvenli")]
    bubble = s.mat("#ffffff", .5, glow=.5)
    talk = s.put(Shape().add("box", bubble, (0, 0, 0), (2.5, .16, .72), bevel=.07).add("cyl", bubble, (-.8, 0, -.46), (.3, .16, .34), rot=(math.pi, 0, 0), seg=3, taper=.05).mesh("balon"), (-4., -1., 3.15), scale=0)
    s.text("Emin misin?", s.mat("#16202f", .5), (0, -.1, -.12), .36, parent=talk, depth=.02)
    s.light("AREA", (-6, -6, 7), 620, "#dfeaff", 5, (0, 0, 2), shadow=True)
    s.light("AREA", (7, -5, 6), 420, "#8fd8ff", 5, (3, 0, 2))
    alarm = s.light("AREA", (2, 4, 7), 0, WARM, 6, (0, 0, 2))
    first, push, last = s.cue(3)+.5, s.cue(4), s.cue(5)
    steps = [(first, 96), (push+1., 87), (push+2.6, 58), (last+1.2, 17)]

    def update(sec):
        crew.live(sec)
        alive = 100
        for n, i in enumerate(order):
            o = pills[i]
            born = s.cue(2)+(i//10)*.07+(i % 10)*.05
            o.scale = (pop((sec-born)/.5) if sec > born else 0,)*3
            when = next((t for t, v in steps if n >= v), None)
            x = ease((sec-when-.006*n)/.5) if when is not None else 0
            s.tint(o, mix(TEAL, WARM, x), 1.)
            o.rotation_euler = (0, math.pi*x, .35*math.sin(sec*1.1+i))
            alive -= x > .5
        now = max([k for k, (t, _) in enumerate(steps) if sec >= t], default=-1)
        for k, o in enumerate(label):
            o.scale = (pop((sec-steps[k][0])/.45) if k == now else 0,)*3
        small[0].scale = (1 if now == 0 else 0,)*3
        small[1].scale = (1 if now > 0 else 0,)*3
        bad = ease((sec-last-1.)/.8)
        crew.paint(doc, mix(TEAL, WARM, bad))
        doc["root"].rotation_euler.z = .35+.12*math.sin(sec*9)*ease((sec-push)/.5)*(1-ease((sec-last)/.8))
        doc["root"].rotation_euler.x = .1*math.sin(sec*4)*bad
        talk.scale = (pop((sec-push-.4)/.4)*(1-ease((sec-last-.1)/.4)) if sec > push+.4 else 0,)*3
        alarm.data.energy = 900*bad
        s.shot(track(sec, [(0, (-3.6, -5., 2.1)), (s.cue(2), (-2.6, -6.6, 2.4)), (first, (.9, -14.2, 3.4)), (push+.3, (.2, -13.4, 3.2)), (last+.4, (.9, -14., 3.3)), (s.cue(6)+.6, (.4, -13., 3.2)), (s.length, (-2.6, -6.4, 2.2))]),
               track(sec, [(0, (-3.3, -.5, 1.35)), (s.cue(2), (-2.6, 0, 1.6)), (first, (.7, 0, 2.75)), (push+.3, (.3, 0, 2.7)), (last+.4, (.7, 0, 2.75)), (s.cue(6)+.6, (.2, 0, 2.6)), (s.length, (-2.4, 0, 1.7))]),
               track(sec, [(0, 40.), (first, 38.), (s.length, 38.)]), focus=(-3.3, -1., 1.4) if sec < s.cue(2) else (0, -.3, 2), fstop=track(sec, [(0, 2.4), (first, 6.), (s.length, 4.)]))
    s.finish(bloom=.35, haze="#17395a", near=11, far=42, exposure=.45)
    return update


# 7 ------------------------------------------------------------------------
def enerji(s):
    s.sky("#101a33", "#04070f", .7)
    s.one("box", s.mat("#0d1420", .2, coat=.5), (0, 30, -.05), (260, 260, .1))
    case, lamp = s.mat("#1a2333", .35, .5), s.mat(TEAL, .4, glow=5, tint=True)
    m = Shape().add("box", case, (0, 0, .5), (1, 1, 1))
    for k in range(6):
        for side in range(4):
            a = side*math.pi/2
            m.add("box", lamp, (.505*math.sin(a), -.505*math.cos(a), .1+k*.16), (.8, .015, .035), rot=(0, 0, a))
    rack = m.mesh("kule")
    city = []
    for i in range(-19, 20):
        for j in range(0, 24):
            x, y = i*2.1+(j % 2)*.3, 5+j*2.3
            h = s.random.uniform(.7, 3.2)*(1+.03*j)
            o = s.put(rack, (x, y, 0), scale=(1.15, 1.15, h), color=TEAL)
            city.append((o, h, s.random.random(), math.hypot(x, y)/30))
    # Tower heights are to scale: 415 and 945 TWh.
    unit = 7.4/945
    towers = []
    for x, value, color, when in ((-3.4, 415, TEAL, s.cue(2)+1.4), (1.2, 945, WARM, s.cue(3)+.8)):
        floors = round(value*unit/.4)
        rows = [s.put(rack, (x, 0, k*value*unit/floors), scale=(2.1, 2.1, value*unit/floors*.93), color=color) for k in range(floors)]
        towers.append((rows, when, value*unit/floors))
    n1 = s.text("415 TWh", s.mat(TEAL, .3, glow=1.9), (-3.4, -1.3, 3.6), .95)
    n2 = s.text("945 TWh", s.mat(WARM, .3, glow=1.9), (1.2, -1.3, 7.8), 1.15)
    plain = s.mat("#e8f0f8", .4, glow=3.)
    y1, y2 = s.text("2024", plain, (-3.4, -1.7, .06), .72), s.text("2030", plain, (1.2, -1.7, .06), .72)
    # Japan has no number in the source, only "slightly more than": a disc just under the 2030 tower.
    flag = s.put(Shape().add("cyl", s.mat("#f6f6f4", .5, glow=.35), (0, 0, 0), (2.9, 2.9, .16), rot=(math.pi/2, 0, 0), seg=64)
                 .add("cyl", s.mat("#e03545", .4, glow=1.), (0, -.09, 0), (1.65, 1.65, .06), rot=(math.pi/2, 0, 0), seg=64).mesh("japonya"), (5.1, -.6, 4.6), scale=0)
    jp = s.text("Japonya", plain, (5.1, -.8, 2.35), .8)
    plate = s.mat("#0a1322", .6)
    for o, w, h in ((n1, 4.4, 1.1), (jp, 3.7, 1.05), (y1, 1.95, .8), (y2, 1.95, .8)):
        s.put(Shape().add("box", plate, (0, .3, -.13), (w, .08, h), bevel=.035).mesh("levha"), (0, 0, 0), (-math.pi/2, 0, 0), parent=o).location = (0, h/2-.22, -.32)
    s.light("AREA", (-9, -9, 11), 1500, "#8db8ff", 8, (0, 0, 3))
    s.light("AREA", (9, -7, 9), 900, "#ffb48a", 7, (1, 0, 3))
    spark = s.mat("#fff0c0", .4, glow=14)
    pulses = [(s.put(Shape().add("box", spark, size=(.06, 1.1, .04)).mesh("akim")), s.random.randint(-8, 8)*2.1+1.05, s.random.random()) for _ in range(44)]

    def update(sec):
        for o, h, r, far in city:
            wave = pop((sec-far*.9-r*.3)/.6) if sec > far*.9+r*.3 else 0
            o.scale.z = max(.001, h*wave*(1+.55*ease((sec-s.cue(3)-r)/2.2)))
            s.tint(o, mix(TEAL, WARM, ease((sec-s.cue(3)-r*1.6)/1.6)*(r > .45)), .55+.45*math.sin(sec*2.4+r*30))
        for rows, when, step in towers:
            for k, o in enumerate(rows):
                x = (sec-when-k*.075)/.35
                on = x > 0
                o.location.z = k*step+2.2*(1-ease(x)) if on else 0
                o.scale = (2.1, 2.1, step*.93) if on else (0, 0, 0)
        for o, y, when, n in ((n1, y1, s.cue(2)+2.4, 1), (n2, y2, s.cue(3)+2.4, 2)):
            o.scale = (pop((sec-when)/.5) if sec > when else 0,)*3
            y.scale = (pop((sec-when+1)/.5) if sec > when-1 else 0,)*3
        j = s.cue(4)+.6
        flag.scale = (pop((sec-j)/.6) if sec > j else 0,)*3
        flag.rotation_euler.z = .25*math.sin(sec*1.3)
        jp.scale = (pop((sec-j-.3)/.5) if sec > j+.3 else 0,)*3
        for o, x, p in pulses:
            f = (sec*.45+p) % 1
            o.location = (x, 60*(1-f)-5, .06)
        s.shot(track(sec, [(0, (-7, 1.5, 8.5)), (s.cue(2)+.3, (-5.4, -11, 3.2)), (s.cue(3), (-3.4, -12.6, 3.4)), (s.cue(3)+2.2, (0, -21.8, 5.4)), (s.length, (2.2, -22.4, 5.2))]),
               track(sec, [(0, (4, 26, 0)), (s.cue(2)+.3, (-2.6, 0, 1.9)), (s.cue(3), (-1.6, 0, 2.2)), (s.cue(3)+2.2, (.6, 0, 3.9)), (s.length, (1., 0, 3.9))]),
               track(sec, [(0, 28.), (s.cue(2), 32.), (s.length, 33.)]), focus=(0, -1, 3), fstop=track(sec, [(0, 9.), (s.length, 5.)]))
    s.finish(bloom=.45, haze="#16305a", near=16, far=70, exposure=.45)
    return update


# 8 ------------------------------------------------------------------------
def soru(s):
    s.sky("#0a0f1e", "#121c33", .8)
    s.one("box", s.mat("#121a2a", .18, coat=.6), (0, 10, -.05), (90, 60, .1))
    gap = 5.4
    stand, trim = s.mat("#e9eef5", .3, coat=.4), s.mat(TEAL, .4, glow=6, tint=True)
    rings, nums = [], []
    for k, color in enumerate((TEAL, WARM, GOLD)):
        x = (k-1)*gap
        s.one("cyl", stand, (x, 0, .3), (2.2, 2.2, .6), seg=64)
        rings.append(s.put(Shape().add("ring", trim, size=(2.26, .06, 1)).mesh("halka"), (x, 0, .56), color=color))
        nums.append(s.text(str(k+1), s.mat(color, .3, glow=1.5), (x+1.72, .3, 1.55), 1.7))
        s.light("SPOT", (x, -3.4, 6.4), 700, "#fff3e2", .5, (x, 0, 1.2), 34)
    crew = Agents(s)
    lone = crew.add((-gap, 0, .6), .2, 1.05)
    lens = s.put(Shape().add("ring", s.mat("#d7e0ea", .2, 1.), rot=(math.pi/2, 0, 0), size=(1.5, .12, 1)).add("cyl", s.mat("#2b3648", .4), (.62, 0, -.98), (.14, .14, .8), rot=(0, -.6, 0))
                 .add("cyl", s.mat("#bfeaff", .05, alpha=.14), (0, 0, 0), (1.4, 1.4, .02), rot=(math.pi/2, 0, 0), seg=48).mesh("buyutec"), (-gap, -1.2, 1.7))
    robot = s.put(humanoid_mesh(s), (0, 0, .6), (0, 0, .1), 1.05, color=WARM)
    carton, tape = s.mat("#b98b5e", .8), s.mat("#e4cda6", .7)
    box = s.put(Shape().add("box", carton, size=(.62, .46, .42), bevel=.015).add("box", tape, size=(.1, .47, .43)).mesh("koli"), (0, -.42, 1.55))
    globe = s.put(None, (gap, 0, 1.75), scale=.135)
    s.put(island_mesh(s, .6), (0, 0, -2.2), parent=globe)
    s.put(tower_mesh(s), (2.4, 1.2, land(2.4, 1.2)-2.3), scale=1.1, parent=globe)
    tree = tree_mesh(s)
    for x, y in ((-3, 1), (-1.5, 2.2), (-4, -1), (0, -2.2), (-1.4, -1), (3.6, -2), (.4, .6)):
        s.put(tree, (x, y, land(x, y)-2.3), scale=1.25, parent=globe)
    s.put(Shape().add("cyl", s.mat("#14607a", .2, coat=.5), (0, 0, -2.4), (15.4, 15.4, .5), seg=48).mesh("su"), parent=globe)
    s.put(Shape().add("ball", s.mat("#c9f1ff", .04, glow=.12, alpha=.12), size=(17.5, 17.5, 17.5), seg=48).mesh("cam"), parent=globe)
    s.light("AREA", (-8, -6, 7), 700, "#86b6ff", 6, (0, 0, 1))
    s.light("AREA", (9, 6, 6), 800, "#ff9a78", 6, (0, 0, 1))
    c = [s.cue(k) for k in (2, 3, 4)]

    def update(sec):
        crew.live(sec)
        for k in range(3):
            on = ease((sec-c[k]+.3)/.4)
            s.tint(rings[k], (TEAL, WARM, GOLD)[k], .12+.88*on)
            nums[k].scale = (pop((sec-c[k]+.2)/.5) if sec > c[k]-.2 else 0,)*3
        lens.location.x = -gap+.45*math.sin((sec-c[0])*1.7)
        lone["root"].rotation_euler.z = .2+.3*math.sin((sec-c[0])*1.7)
        robot.rotation_euler.z = .1+.25*math.sin(sec*.9)
        box.location.x, box.location.y = .42*math.sin(robot.rotation_euler.z), -.42*math.cos(robot.rotation_euler.z)
        box.rotation_euler.z = robot.rotation_euler.z
        globe.rotation_euler.z = sec*.45
        s.shot(track(sec, [(0, (0, -17.5, 3.4)), (c[0], (-gap+.9, -5.6, 2.)), (c[1]-.5, (-gap+.3, -5.2, 1.9)), (c[1]+.6, (.9, -5.6, 2.)), (c[2]-.5, (.3, -5.2, 1.9)), (c[2]+.6, (gap-.8, -5.6, 2.1)), (s.length, (gap-.2, -4.9, 2.1))]),
               track(sec, [(0, (0, 0, 1.9)), (c[0], (-gap, 0, 1.75)), (c[1]-.5, (-gap, 0, 1.75)), (c[1]+.6, (0, 0, 1.75)), (c[2]-.5, (0, 0, 1.75)), (c[2]+.6, (gap, 0, 1.85)), (s.length, (gap, 0, 1.85))]),
               38., fstop=2.8)
    s.finish(bloom=.4, haze="#1a3560", near=9, far=36, exposure=.4)
    return update


# 9 ------------------------------------------------------------------------
def kapak(s):
    """A single picture for the thumbnail: the couple on the right, room for the words on the left."""
    water = lake(s)
    crew = Agents(s)
    s.put(arch(s), (0, 3.6, .06))
    bride, groom = couple(s, crew)
    bride["turn"], groom["turn"] = .35, -.35
    for a in (bride, groom):
        a["root"].rotation_euler.z = a["turn"]
    heart = heart_mesh(s)
    for x, y, z, k in ((0, 2.3, 1.95, .5), (-1.15, 2.6, 2.1, .26), (1.05, 2.6, 2.25, .3), (.5, 2.7, 2.55, .2), (-.5, 2.8, 2.5, .2)):
        s.put(heart, (x, y, z), (0, 0, x*.5), k)
    s.light("SPOT", (-1.5, -3.4, 4), 1300, "#ffe4cc", .8, (0, 2.6, .8), 46)

    def update(sec):
        water(sec)
        crew.live(sec+1)
        for a in (bride, groom):
            crew.paint(a, PINK)
        s.shot((-.9, -1.75, 1.35), (-1.05, 2.5, 1.32), 34, focus=(0, 2.3, 1), fstop=3.2)
    s.finish(bloom=.5, haze="#2b2450", near=45, far=190, exposure=.75, reflect=True)
    return update


def kapanis(s):
    water = lake(s)
    crew = Agents(s)
    s.put(arch(s), (0, 4.3, .06))
    couple(s, crew)
    for i in range(15):
        a = math.pi*(1.02+.96*i/14)
        crew.add((3.9*math.cos(a), 1.7+3.1*math.sin(a), .06), math.atan2(3.9*math.cos(a), -(3.1*math.sin(a)-1.)) + math.pi)
    paper, fire = s.mat("#ffb35c", .7, glow=2.7), s.mat("#fff0c4", .5, glow=9)
    lamp = (Shape().add("cyl", paper, (0, 0, 0), (.42, .42, .56), seg=20, taper=1.3).add("ball", fire, (0, 0, -.25), (.2, .2, .14)).mesh("fener"))
    # 17 lanterns, one for each agent.
    lamps = [(s.put(lamp, scale=0), a["at"], s.random.random()) for a in crew.items]
    s.light("SPOT", (0, -3.4, 6), 900, "#ffd9b8", .6, (0, 2.6, .8), 50)
    up = s.cue(2)-.4

    def update(sec):
        water(sec+20)
        crew.live(sec)
        for k, a in enumerate(crew.items):
            crew.paint(a, PINK if k < 2 else TEAL)
            a["root"].rotation_euler.x = -.22*ease((sec-up-1)/1.2)
        for o, at, r in lamps:
            t = sec-up-r*1.6
            o.scale = (pop(t/.6) if t > 0 else 0,)*3
            o.location = (at[0]*(1+.1*max(0, t))+.25*math.sin(sec*.8+r*9), at[1]+.12*max(0, t), 1.95+.62*max(0, t)*(1+.4*r))
        s.shot(track(sec, [(0, (.9, -.7, 1.75)), (up, (.5, -3.4, 3.1)), (s.cue(3), (0, -11.5, 4.4)), (s.length, (0, -16.5, 5.6))]),
               track(sec, [(0, (0, 2.4, 1.2)), (up, (0, 2.6, 1.7)), (s.cue(3), (0, 4, 3.4)), (s.length, (0, 6, 4.4))]),
               track(sec, [(0, 38.), (s.length, 30.)]), focus=(0, 2.4, 1.2), fstop=track(sec, [(0, 2.2), (up+1, 6.), (s.length, 8.)]))
    s.finish(bloom=.55, haze="#2b2450", near=45, far=190, exposure=.45, reflect=True)
    return update
