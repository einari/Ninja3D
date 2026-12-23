"""One set of painted materials for the levels of the game: the names of both kits (sets/toonkit.py of the demo, stages/kit.py
of Core), all airbrushed and flat, so that the houses of 2035 and of East City stand in the same picture."""
from sets import toonkit as T

NIGHT = dict(   # the blue night of 2035
    stucco='#565e78', stucco_dark='#434963', stucco_warm='#6a6480', stucco_lit='#6f7590', masonry='#6c7490', masonry_dark='#4a4f6a', bricks='#5d5068', dressed='#8089a6',
    flags='#6a7088', cobbles='#646a84', road='#4a4e64', debris='#5a5a70', rock='#6f7690', rock_dark='#454a62', wood='#6a4a38', wood_dark='#3c2c30', door='#c0a040', shutter='#46607c', tile='#6a4458', cloth='#5a3a78', mortar='#2c2f46')
DUSK = dict(    # East City under its pink sky
    stucco='#c08058', stucco_dark='#7c4c48', stucco_warm='#d88c48', stucco_lit='#c07a60', masonry='#b88858', masonry_dark='#6a4448', bricks='#8a4a40', dressed='#d8b080',
    flags='#a87c68', cobbles='#90645c', road='#8a5e5c', debris='#80564c', rock='#a87860', rock_dark='#64403f', wood='#7a5030', wood_dark='#3c2224', door='#2c8464', shutter='#2a7c5c', tile='#c8583c', cloth='#7a3a80', mortar='#4c2a30')
ROOFS = dict(   # the towers under the magenta night (Core's roofs)
    stucco='#8a5c70', stucco_dark='#573a56', stucco_warm='#a86c60', stucco_lit='#b47a78', masonry='#94687a', masonry_dark='#5c3c58', bricks='#7a4450', dressed='#c090a0',
    flags='#80586c', cobbles='#6c4860', road='#84607c', debris='#6a4a60', rock='#8c6474', rock_dark='#503650', wood='#74503c', wood_dark='#38222c', door='#3a8a70', shutter='#3a6c70', tile='#a84c48', cloth='#5a4a9a', mortar='#3a2438', puddle='#40305c')
SWAMP = dict(   # the palace swamp, teal
    stucco='#5c7c68', stucco_dark='#34504a', stucco_warm='#8a8458', stucco_lit='#8c9c68', masonry='#6c8c80', masonry_dark='#3a544e', bricks='#5c5a4c', dressed='#90b0a0',
    flags='#587468', cobbles='#506a5c', road='#4a6050', debris='#48604c', rock='#688478', rock_dark='#365048', wood='#6c6440', wood_dark='#2c3024', door='#7a6a34', shutter='#5a7a4c', tile='#6a5440', cloth='#5c4080', mortar='#1f302c')


def shade(h, k):
    c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(v * k)))) for v in c)


def kit(E, p, bright=1.0):
    p = {k: shade(v, bright) for k, v in p.items()}
    def paint(name, base, tile=3.0, scale=4, seed=1, amount=0.6, streaks=0.0, dark=0.84, light=1.12, post=3):
        T.painted(E, name, base, tile=tile, dark=shade(base, dark), light=shade(base, light), scale=scale, seed=seed, amount=amount, streaks=streaks, posterize=post)

    def stones(name, base, tile, rows, cols, seed, mortar=None, var=0.08, line=3, edge=1.2):
        img = T.blocks('t_' + name, (base, shade(base, 1 - var), shade(base, 1 + var), shade(base, 1 - var * 0.5)), mortar or shade(base, 0.62), rows=rows, cols=cols, seed=seed, line=line, edge=shade(base, edge), mottle_amt=0.22)
        E.mat(name, color='#ffffff', image=img, tile=tile, roughness=1.0)
        next(n for n in E.mats[name][0].node_tree.nodes if n.type == 'TEX_IMAGE').interpolation = 'Linear'

    flat = lambda n, c, **k: T.flat(E, n, c, **k)
    paint('stucco', p['stucco'], 7, 3, 17, 0.6, 0.4)
    paint('stucco_dark', p['stucco_dark'], 7, 3, 19, 0.6, 0.4)
    paint('stucco_warm', p['stucco_warm'], 7, 3, 18, 0.6, 0.4)
    paint('stucco_lit', p['stucco_lit'], 6, 3, 20, 0.6, 0.2)
    stones('masonry', p['masonry'], 3.2, 8, 5, 3)
    stones('masonry_dark', p['masonry_dark'], 3.2, 8, 5, 12)
    stones('bricks', p['bricks'], 2.4, 16, 6, 14, var=0.10, line=4)
    stones('dressed', p['dressed'], 1.8, 3, 2, 5, var=0.04)
    stones('flags', p['flags'], 3.4, 5, 4, 7, var=0.07)
    stones('cobbles', p['cobbles'], 2.8, 12, 9, 9, var=0.13, line=6)
    paint('road', p['road'], 6, 5, 8, 0.7, dark=0.88)
    paint('debris', p['debris'], 2.4, 8, 10, 0.9, dark=0.8, light=1.18)
    paint('concrete', p['masonry'], 4, 4, 9, 0.6)
    paint('rock', p['rock'], 2.0, 4, 22, 0.8, dark=0.78)
    paint('rock_dark', p['rock_dark'], 2.0, 4, 24, 0.8, dark=0.78)
    paint('beam', p['wood_dark'], 1.6, 4, 30, 0.6)
    paint('board', p['wood'], 1.4, 5, 32, 0.8, dark=0.74)
    paint('door', p['door'], 1.4, 3, 33, 0.4)
    paint('door_leaf', shade(p['door'], 0.82), 1.4, 3, 34, 0.4)
    paint('shutter', p['shutter'], 1.0, 4, 34, 0.6)
    paint('terracotta', p['tile'], 1.0, 4, 35, 0.7)
    paint('crate', '#96703f', 1.0, 4, 41, 0.8, dark=0.72)
    paint('barrel', '#8f8e3c', 1.4, 3, 36, 0.7, dark=0.62)
    paint('steel', '#4c5670', 1.6, 3, 38, 0.6)
    paint('plank_vent', shade(p['stucco'], 0.95), 1.4, 4, 64, 0.6)
    for n, c in (('under', shade(p['wood_dark'], 0.6)), ('cable', '#0a0910'), ('iron', '#1d1c28'), ('void', '#06060c'), ('dark', '#0b0a16'), ('rubber', '#23242f'), ('barrel_rim', '#5c5a28'), ('charred', '#1c1210'), ('steel_lit', '#6f7b99'),
                 ('brass', '#c89838'), ('cardboard', '#9a744a'), ('glass', '#141626'), ('crack', '#b8c0d8'), ('armchair', '#b03448'), ('city_roof', '#5c2444'), ('pipe', '#5a6684'), ('cable_y', '#c8a020'), ('metal', '#38506e'),
                 ('dressed_smooth', shade(p['dressed'], 0.9)), ('spike', '#1c2036'), ('spike_edge', '#5c6684'), ('torn', shade(p['stucco'], 0.6)), ('deep', shade(p['stucco'], 0.25)), ('rim', shade(p['stucco'], 1.2)),
                 ('puddle', p.get('puddle', '#2c3860')), ('kerb', shade(p['dressed'], 0.86)), ('paper', '#8f8aa0'), ('line', '#8a8a9c')):
        flat(n, c, double=n in ('cloth', 'paper', 'glass'))
    flat('cloth', p['cloth'], double=True)
    flat('lamp_glow', '#ffe6a0', unlit=True)
    flat('window_lit', '#ffcf84', unlit=True)
    flat('window_cold', '#8ab4e8', unlit=True)
    flat('ember', '#ff6a20', unlit=True)
    flat('red_light', '#ff2020', unlit=True)
    flat('unlit_lamp', '#f0f4ff', unlit=True)
    # cars and wrecks
    paint('van', '#5666a4', 2.2, 4, 80, 0.8, dark=0.7)
    paint('beetle', '#94605a', 1.8, 4, 81, 0.9, dark=0.66)
    paint('car', '#a83a34', 2.0, 4, 82, 0.7, dark=0.7)
    paint('car2', '#5a6a88', 2.0, 4, 83, 0.7, dark=0.7)
    for n, c in (('car_glass', '#171a30'), ('car_dark', '#0e0e1c'), ('car_hub', '#7a7e98'), ('car_lamp', '#d8d4b0'), ('car_tail', '#8a1c20'), ('car_bar_red', '#c01c28'), ('car_bar_blue', '#2a40c0'), ('tyre', '#1b1c28')):
        flat(n, c)
    # the bar (sets/street.py)
    for n, c in (('lit_leaf', '#7a6a90'), ('lit_leaf2', '#9a90b0'), ('lit_frame', '#8a80a4'), ('lit_reveal', '#3c3860'), ('lit_line', '#262340'), ('lit_box', '#6a6488'), ('lit_plinth', '#6c4c78'), ('lit_wall', '#74688c'), ('sign_box', '#5c2c58'), ('sign_board', '#3a1840'), ('sign_red', '#d02850')):
        flat(n, c, double=n == 'sign_red')
    for n in ('a', 'b', 'c', 'frame', 'door'):
        flat(f'unlit_neon_{n}', '#ff48bc', unlit=True)
    # the fence (sets/alley.py)
    stones('not_turn_fence_plank', '#9b6a70', 1.6, 1, 10, 29, line=4)
    flat('not_turn_fence_board', '#6a4048')
    # the roofs (stages/roof.py)
    paint('felt', p['road'], 4, 5, 91, 0.6, dark=0.88)
    paint('slate', '#3c6468', 1.0, 4, 92, 0.9, dark=0.7)
    flat('tarp', '#6a7a54', double=True)
    paint('boiler', '#2c5a52', 1.4, 3, 94, 0.7, dark=0.7)
    flat('den_glow', '#70ffc8', unlit=True)
    stones('tower', p['masonry_dark'], 3.0, 7, 4, 95)
    stones('side', p['masonry'], 2.6, 6, 4, 90)
    paint('warm_rock', p['rock'], 1.8, 4, 96, 0.8, dark=0.76)
    # the swamp (stages/palace.py)
    paint('mud', '#4c6a4e', 4, 6, 100, 1.0, dark=0.74, light=1.2)
    paint('slime', '#2c9a70', 5, 4, 101, 0.8, dark=0.8, light=1.3)
    paint('bark', '#56685a', 2.4, 5, 102, 0.9, dark=0.66)
    paint('planks', '#746c44', 1.4, 5, 111, 0.8, dark=0.72)
    paint('hut', '#80703e', 1.4, 5, 112, 0.8, dark=0.72)
    paint('shingle', '#6c4c3c', 1.0, 4, 113, 0.8, dark=0.7)
    stones('gate', '#6ca4b8', 2.6, 5, 3, 114)
    paint('gate_rock', '#78b0c0', 1.8, 4, 115, 0.8, dark=0.74)
    flat('ice', '#70e0ff', unlit=True)
    paint('junk', '#6c6a58', 1.4, 4, 116, 0.9, dark=0.66)
    paint('pot', '#487a62', 2.0, 4, 117, 0.8, dark=0.7)
    paint('drum', '#98a834', 1.2, 4, 118, 0.8, dark=0.7)
    paint('moss', '#3c7054', 1.6, 5, 119, 1.0, dark=0.66)
    flat('leaf', '#348458', double=True)
    flat('leaf_dark', '#1c5440', double=True)
    flat('lantern', '#ffe080', unlit=True)
    flat('window_glow', '#ffd878', unlit=True)
    flat('far_light', '#e8ff90', unlit=True)
    for n, c in (('sign_red2', '#a8483c'), ('sign_violet', '#7a4a9c'), ('sign_orange', '#c0702c')):
        flat(n, c)
    flat('ink', '#140c10')
    flat('skull', '#d0ccb0')
    # the shrine (stages/shrine.py)
    paint('wall', '#94503a', 4.5, 4, 120, 0.8, 0.3)
    paint('floor', '#80506c', 2.2, 5, 121, 0.8, dark=0.74)
    paint('old_wood', '#7c4c28', 1.4, 5, 122, 0.8, dark=0.7)
    paint('sofa', '#4c58a8', 0.8, 3, 123, 0.5)
    for n, c in (('wax', '#f2dcae'), ('bird', '#b08a70'), ('jar', '#6a8a4a'), ('jar_red', '#8a2030'), ('doll', '#7a6a9a'), ('ooze', '#28b458')):
        flat(n, c)
    for n, c in (('candle_flame', '#ffd060'), ('toxic', '#48ff78'), ('sigil', '#ff2848'), ('night_window', '#a0285c')):
        flat(n, c, unlit=True)


def far(E, tones, lit='#ffd890', seed=50):
    """The city beyond, in three flat tones, paler with distance: far_0..2, and its few lit windows"""
    for i, c in enumerate(tones):
        T.painted(E, f'far_{i}', c, tile=26, dark=shade(c, 0.86), light=shade(c, 1.1), scale=4, seed=seed + i, amount=0.7, posterize=3, unlit=True)
    T.flat(E, 'far_lit', lit, unlit=True)
