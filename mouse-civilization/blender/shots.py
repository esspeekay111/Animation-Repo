# Shot list for draft 3 ("What if living organisms existed inside a computer mouse?"): narrator-led.
# Every step: the narrator explains -> the real mouse part (exterior, cutaway, sensor die, screen) ->
# into the department -> the workforce does the job -> a two-line joke. All times come from beats.py
# (the lines and the narrator's words), so re-recording the voices re-times every shot.
import math, os
import bpy
from mathutils import Vector
import chars
import world as Wd
import inputs as I
import beats as B
import realparts as RP

D = math.radians
FPS = B.FPS

S, L, M_, SW, U, T = Wd.SENSOR, Wd.LED, Wd.MCU, Wd.SW_L, Wd.USB, Wd.TOWER
HOME = {  # where each leader works (feet), and facing (rot z)
    'lumo': ((S[0] - 2.5, S[1] - 2.8, Wd.SENSOR_TOP), 0.3),
    'zippy': ((L[0] + 0.3, L[1] - 2.1, 1.8), 0.0),
    'cortex': ((M_[0], M_[1] - 1.0, 4.5), 0.0),
    'bloop': ((SW[0] + 1.6, SW[1] - 1.8, Wd.SW_TOP), -0.4),
    'volt': ((T[0] - 0.2, T[1] - 0.7, 2.52), 0.5),
}
SPEAKER = {'lumo': 'LUMO', 'zippy': 'ZIPPY', 'cortex': 'CORTEX', 'bloop': 'BLOOP', 'volt': 'VOLT'}
CROWD = None          # set by render.py: tracking and speaker shots use real workers
PICTURES = I.picture_times()
REPORTS = I.report_times()


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def wobble(t, seed, f=1.0):
    return math.sin(t * f * 2.3 + seed) * 0.5 + math.sin(t * f * 3.9 + seed * 2.1) * 0.3 + math.sin(t * f * 7.3 + seed * 0.7) * 0.2


def env(speaker, t):
    return B.mouth(speaker, t)


def w(line, word, k=0, frac=0.0):
    return B.word_t(line, word, k, frac)


S_, E_ = B.START, B.END
SC = B.SCENES
C = RP.CUT
DI = RP.DIE


def cv(v):
    return tuple(C + Vector(v))


def dv(v):
    return tuple(DI + Vector(v))


# screen-insert cameras: the cursor's last approach onto the 'Projects' icon, and the game's centre
_icon = RP.screen_point(RP.ICON_PX[0] + 230, RP.ICON_PX[1] - 160, 0)
_game = RP.screen_point(1920, 980, 0)

# ------------------------------------------------------------------ shots
# kind: 'in' (inside the mouse), 'ext' (outside; the hand is there), 'cut' (the cutaway mouse), 'die', 'screen'
# cam: keys (fraction of shot, location, target, lens); fstop; focus: point, leader name or 'spk:<SPEAKER>'
# spk: (SPEAKER, distance, degrees off the speaker-to-leader line, camera height, look height, lens): a close-up on a speaking worker
SHOTS = [
    # 1 · THE HOOK
    dict(id='H1', start=0.0, end=w('n1_hook', 'entire'), kind='ext', nohand=True,
         cam=[(0, (-140, -150, 60), (0, 0, 10), 50), (1, (-8, -30, 34), (0, 10, 22), 50)], fstop=4.0, focus=(0, 0, 20),
         note='A real mouse on a desk; the camera drifts in until black plastic fills the frame'),
    dict(id='H2', start=w('n1_hook', 'entire'), end=w('n1_hook', 'hidden'),
         cam=[(0, (1.5, 4.0, 23.0), (-1.5, -3.0, 4.0), 20), (1, (-4, -14, 15), (-4, 0, 1), 18)], fstop=4.0, focus=(-3, -2, 0),
         note='Through the shell by the scroll wheel: a whole city at work'),
    dict(id='H2c', start=w('n1_hook', 'hidden'), end=I.QUAKE - 0.55,
         cam=[(0, (-27.0, 0.0, 11.0), (4.0, -1.0, 0.5), 18), (1, (-25.0, 2.0, 10.5), (4.0, 0.0, 0.5), 18)], fstop=4.0, focus=(-8, -1, 1),
         note='Across the whole board: all five departments and their leaders at work'),
    dict(id='H2b', start=I.QUAKE - 0.55, end=I.QUAKE, cam=[(0, (-4.0, 1.8, 10.8), (-11, 10, 7.6), 22), (1, (-4.3, 2.2, 10.6), (-11, 10, 7.6), 23)],
         fstop=2.8, focus='bloop', note='Bloop supervising the click crew... the sky starts to move'),
    dict(id='H3', start=I.QUAKE, end=S_['h_bloop_hold'] + 0.25, cam=[(0, (-7.0, 2.5, 8.4), (-11, 9.5, 6.0), 24), (1, (-4.0, -2.5, 12.5), (-9, 6, 3), 20)],
         fstop=4.0, focus=(-10, 8, 5), quake=1.0, note='CLICK: the whole city shakes, creatures fall, dust flies'),
    dict(id='H4', start=S_['h_bloop_hold'] + 0.25, end=S_['h_worker_sky'] - 0.1,
         cam=[(0, (-7.4, 6.6, 7.6), (-9.4, 9.2, 7.25), 40), (1, (-7.6, 6.9, 7.55), (-9.4, 9.2, 7.25), 42)],
         fstop=1.4, focus='bloop', quake=0.6, note='Bloop: "INCOMING CLICK! EVERYBODY HOLD ON!"'),
    dict(id='H5', start=S_['h_worker_sky'] - 0.1, end=S_['h_volt_human'] - 0.15,
         cam=[(0, (-6.3, 9.1, 7.4), (-8.2, 10.6, 6.8), 30), (1, (-6.4, 9.2, 7.35), (-8.2, 10.6, 6.8), 31)],
         fstop=2.0, focus=(-8.2, 10.5, 6.7), quake=0.6, note='Knocked flat: "WHY IS THE SKY FALLING?!"'),
    dict(id='H6', start=S_['h_volt_human'] - 0.15, end=SC[2][0],
         cam=[(0, (14.9, -10.2, 3.9), (16.8, -6.7, 3.4), 36), (1, (15.1, -9.7, 3.8), (16.8, -6.7, 3.4), 38)],
         fstop=1.4, focus='volt', note='Volt: "IT\'S JUST THE HUMAN! GET BACK TO WORK!"'),

    # 2 · STEP 1: THE LED LIGHTS THE SURFACE
    dict(id='R2a', start=SC[2][0], end=w('n2_led', 'process'), kind='ext', lag=0.07,
         cam=[(0, (-130, -95, 46), (0, 18, 6), 40), (1, (-122, -90, 40), (0, 18, 4), 40)], fstop=5.6, focus=(0, 10, 8),
         note='"When you move a modern optical mouse..." the hand glides the mouse'),
    dict(id='R2b', start=w('n2_led', 'process'), end=w('n2_led', 'a', 1), kind='ext', nohand=True,
         cam=[(0, (74, -30, -6.9), (10, -2, -7.4), 30), (1, (64, -26, -7.0), (10, -2, -7.4), 30)], fstop=2.8, focus=(40, -10, -7.6),
         note='"...the process starts underneath it": a red glow on the desk under the mouse'),
    dict(id='C2a', start=w('n2_led', 'a', 1), end=w('n2_led', 'surface'), kind='cut',
         cam=[(0, cv((115, 85, 52)), cv((0, -4, 12)), 38), (1, cv((26, -10, 4.5)), cv((0, -8, 2.0)), 45)], fstop=4.0, focus=cv((0, -8, 2.0)),
         note='Cutaway: "A tiny LED illuminates..." the LED fires down the clear light pipe'),
    dict(id='C2b', start=w('n2_led', 'surface'), end=w('n2_led', 'optical', 1), kind='cut',
         cam=[(0, cv((22, -7, 3.2)), cv((0, -2.5, 0.6)), 40), (1, cv((20, -4, 2.6)), cv((0, -0.5, 0.4)), 42)], fstop=2.8, focus=cv((0, -1, 0.4)),
         note='"...the surface below": a low, raking beam lights the wood grain; every fibre casts a shadow'),
    dict(id='2Z', start=w('n2_led', 'optical', 1), end=S_['d2_yellow_q'] - 0.1,
         cam=[(0, (2.4, -14.5, 4.0), (-3.0, -7.2, 1.4), 24), (1, (1.6, -13.6, 3.6), (-3.0, -7.0, 1.6), 25)], fstop=2.8, focus=(-2.4, -8.4, 1.2),
         note='Zippy\'s district on the real LED: yellow workers inspect the assembly, the meters light up'),
    dict(id='2Z2', start=S_['d2_yellow_q'] - 0.1, end=S_['d2_zippy_a'] - 0.1, spk=('YELLOW WORKER', 1.35, -28, 0.25, 0.45, 35),
         fstop=1.4, focus='spk:YELLOW WORKER', note='Yellow worker: "Why does the human keep changing the lighting conditions?!"'),
    dict(id='2Z3', start=S_['d2_zippy_a'] - 0.1, end=SC[3][0],
         cam=[(0, (-3.4, -11.2, 3.0), (-4.8, -7.4, 2.6), 35), (1, (-3.6, -10.6, 2.95), (-4.8, -7.4, 2.6), 37)],
         fstop=1.4, focus='zippy', note='Zippy: "Because apparently, we don\'t get weekends!"'),

    # 3 · STEP 2: THE SENSOR CAPTURES IMAGES
    dict(id='C3a', start=SC[3][0], end=w('n3_sensor', 'to'), kind='cut',
         cam=[(0, cv((18, 2, 1.6)), cv((0, 2, 1.2)), 45), (1, cv((18, 2, 8.5)), cv((0, 2, 8.0)), 45)], fstop=2.8, focus=cv((0, 2, 4.5)),
         note='"Next, reflected light passes through the optical system...": up from the desk through the lens'),
    dict(id='C3b', start=w('n3_sensor', 'to'), end=w('n3_sensor', 'the', 1), kind='cut',
         cam=[(0, cv((12, 2, 10.6)), cv((0, 2, 10.0)), 50), (1, cv((5.5, 2, 10.8)), cv((0, 2, 10.6)), 55)], fstop=2.0, focus=cv((0, 2, 10.6)),
         note='"...to a tiny image sensor": into the sensor chip, its window looking down'),
    dict(id='D3', start=w('n3_sensor', 'the', 1), end=w('n3_sensor', 'of'), kind='die',
         cam=[(0, dv((0, -16, 22)), dv((0, 0, 4.6)), 60), (1, dv((0, -10, 13)), dv((0, 0, 4.6)), 60)], fstop=4.0, focus=dv((0, 0, 4.6)),
         note='"The sensor captures successive images": the pixel grid shows the desk, image after image'),
    dict(id='3L', start=w('n3_sensor', 'of'), end=S_['d3_blue_q'] - 0.1,
         cam=[(0, (1.6, -8.0, 4.0), (2.4, 1.0, 5.0), 24), (1, (1.7, -7.5, 4.1), (2.4, 1.0, 5.0), 25)], fstop=2.8, focus=(3.3, 2.0, 5.8),
         note='Lumo\'s district: blue workers watch the images arrive on the displays'),
    dict(id='3L2', start=S_['d3_blue_q'] - 0.1, end=S_['d3_lumo_a'] - 0.1, spk=('BLUE WORKER', 1.35, 28, 0.3, 0.45, 35),
         fstop=1.4, focus='spk:BLUE WORKER', note='Blue worker: "Why does the floor look different every second?"'),
    dict(id='3L3', start=S_['d3_lumo_a'] - 0.1, end=SC[4][0],
         cam=[(0, (1.5, -6.7, 3.7), (0.5, -3.75, 3.3), 35), (1, (1.4, -6.4, 3.7), (0.5, -3.75, 3.3), 37)],
         fstop=1.4, focus='lumo', note='Lumo: "Because the human refuses to sit still!"'),

    # 4 · STEP 3: THE MOUSE CALCULATES MOVEMENT
    dict(id='4T', start=SC[4][0], end=w('n4_proc', 'compares'),
         cam=[(0, (-0.6, -3.4, 3.6), (-8.0, -2.4, 0.1), 26), (1, (-2.2, -3.6, 3.2), (-10.5, -3.6, 0.1), 26)], fstop=2.8, focus=(-6.0, -2.1, 0.1),
         note='"The mouse\'s processing circuitry...": image signals race along the trace to Processing'),
    dict(id='4W', start=w('n4_proc', 'compares'), end=w('n4_proc', 'tracking'),
         cam=[(0, (-18.0, -12.0, 6.4), (-18, -4.4, 7.4), 18), (1, (-18.0, -11.0, 6.8), (-18, -4.4, 7.4), 19)], fstop=4.0, focus=(-18, -4.6, 7.4),
         note='"...compares these consecutive images": previous and new image side by side, the patch found in both'),
    dict(id='4F', start=w('n4_proc', 'tracking'), end=I.LEFT_AT - 0.35,
         cam=[(0, (-8.5, -23, 8.5), (-18, -7, 3.2), 26), (1, (-13.0, -16.5, 6.6), (-18, -7.2, 4.6), 30)], fstop=2.8, focus=(-18, -9, 3),
         note='"By tracking how the surface patterns shift": the green floor at full stretch'),
    dict(id='X4', start=I.LEFT_AT - 0.35, end=I.RIGHT_AT + 0.55, kind='ext', lag=0.08,
         cam=[(0, (-110, -100, 52), (0, 18, 6), 40), (1, (-108, -98, 51), (0, 18, 6), 40)], fstop=5.6, focus=(0, 10, 8),
         note='Outside: the hand jinks the mouse left, then right'),
    dict(id='4X', start=I.RIGHT_AT + 0.55, end=S_['d4_green_q'] - 0.1,
         cam=[(0, (-18.6, -9.8, 6.7), (-19.3, -4.4, 6.5), 30), (1, (-18.7, -9.4, 6.7), (-19.3, -4.4, 6.5), 31)], fstop=2.8, focus=(-19.3, -4.5, 6.5),
         note='"...the direction and distance the mouse has moved": X flips from -14 to +12'),
    dict(id='4G', start=S_['d4_green_q'] - 0.1, end=S_['d4_cortex_a'] - 0.1, spk=('GREEN WORKER', 1.35, -28, 0.3, 0.45, 35),
         fstop=1.4, focus='spk:GREEN WORKER', note='Green worker: "Can we calculate why the human keeps moving this thing in circles?"'),
    dict(id='4C', start=S_['d4_cortex_a'] - 0.1, end=SC[5][0],
         cam=[(0, (-17.1, -10.8, 5.5), (-18, -8, 5.3), 35), (1, (-17.15, -10.4, 5.5), (-18, -8, 5.3), 37)],
         fstop=1.4, focus='cortex', note='Cortex: "That\'s above our pay grade!"'),

    # 5 · STEP 4: THE CLICK
    dict(id='X5', start=SC[5][0], end=w('n5_click', 'when'), kind='ext',
         cam=[(0, (-86, 14, 52), (-12, 34, 27), 35), (1, (-84, 15, 51), (-12, 34, 27), 36)], fstop=4.0, focus=(-14, 33, 29),
         note='"But movement isn\'t the only thing a mouse detects." The hand rests, a finger on the button'),
    dict(id='C5a', start=w('n5_click', 'when'), end=w('n5_click', 'activates'), kind='cut',
         cam=[(0, cv((85, 75, 52)), cv((0, 30, 22)), 40), (1, cv((60, 58, 40)), cv((0, 30, 18)), 42)], fstop=4.0, focus=cv((0, 31, 20)),
         note='Cutaway: "When you press a mouse button, its physical mechanism..." the button pivots down'),
    dict(id='C5b', start=w('n5_click', 'activates'), end=w('n5_click', 'registering', frac=0.5), kind='cut',
         cam=[(0, cv((21, 24, 11.5)), cv((0, 30.5, 10.0)), 45), (1, cv((18, 25, 11.0)), cv((0, 30.5, 10.0)), 48)], fstop=2.8, focus=cv((0, 30.5, 10.5)),
         note='"...activates a tiny microswitch": the actuator meets the plunger, the spring snaps shut'),
    dict(id='5B', start=w('n5_click', 'registering', frac=0.5), end=S_['d5_red_warn'] - 0.1,
         cam=[(0, (-6.0, 3.6, 9.4), (-12, 10.6, 7.2), 24), (1, (-6.3, 3.9, 9.2), (-12, 10.6, 7.2), 24)], fstop=2.4, focus=(-12, 10, 7),
         mode='brace_click', note='"...registering a click": the whole click department lights up'),
    dict(id='5R', start=S_['d5_red_warn'] - 0.1, end=S_['d5_bloop_again'] - 0.1,
         spk=('RED WORKER', 1.6, 30, 0.2, 0.6, 32), fstop=2.0, focus='spk:RED WORKER',
         note='Little red worker, pointing up: "Another click incoming!"'),
    dict(id='5BL', start=S_['d5_bloop_again'] - 0.1, end=SC[6][0],
         cam=[(0, (-7.4, 6.6, 7.6), (-9.4, 9.2, 7.25), 40), (1, (-7.6, 6.9, 7.55), (-9.4, 9.2, 7.25), 42)],
         fstop=1.4, focus='bloop', note='Bloop: "WHAT?! AGAIN?!" ...CLICK'),

    # 6 · STEP 5: TO THE COMPUTER
    dict(id='C6a', start=SC[6][0], end=w('n6_usb', 'movement'), kind='cut',
         cam=[(0, cv((30, 22, 26)), cv((-1, 48, 8.5)), 40), (1, cv((24, 28, 21)), cv((-1, 47, 8.5)), 42)], fstop=4.0, focus=cv((-1.5, 44, 8.6)),
         note='"Finally, the mouse controller processes..." the controller chip beside the cable'),
    dict(id='C6b', start=w('n6_usb', 'movement'), end=w('n6_usb', 'and', 1), kind='cut',
         cam=[(0, cv((11, 33, 14)), cv((-1.5, 42.5, 8.4)), 40), (1, cv((9.5, 35, 13)), cv((-1.5, 43.0, 8.4)), 44)], fstop=2.8, focus=cv((-1.5, 42.5, 8.5)),
         note='"...the movement and button information": pulses from the sensor and the switch meet at the controller'),
    dict(id='6V', start=w('n6_usb', 'and', 1), end=w('n6_usb', 'through'),
         cam=[(0, (10, -5, 7), (4, -12.5, 0.6), 24), (1, (9, -6, 6), (4, -12.5, 0.6), 25)], fstop=2.8, focus=(4, -12.6, 0.7),
         note='"...and sends it to your computer": Volt\'s team watches the reports go out of the controller'),
    dict(id='X6', start=w('n6_usb', 'through'), end=w('n6_usb', "that's"), kind='ext', nohand=True,
         cam=[(0, (25, -70, 6), (-20, -300, 10), 28), (1, (22, -90, 5), (-22, -310, 10), 28)], fstop=5.6, focus=(-5, -160, -6),
         note='"...through the USB connection": pulses race along the real cable to the computer'),
    dict(id='SC6', start=w('n6_usb', "that's"), end=S_['d6_orange_ok'] - 0.1, kind='screen',
         cam=[(0, tuple(_icon + Vector((0, 300, 8))), tuple(_icon), 50), (1, tuple(_icon + Vector((0, 270, 6))), tuple(_icon), 50)],
         fstop=8.0, focus=tuple(_icon), note='"That\'s how your cursor moves and your clicks are registered on the screen"'),
    dict(id='6O', start=S_['d6_orange_ok'] - 0.1, end=S_['d6_volt_sat'] - 0.1, spk=('ORANGE WORKER', 1.35, 28, 0.35, 0.45, 35),
         fstop=1.6, focus='spk:ORANGE WORKER', note='Orange worker: "Transmission successful!"'),
    dict(id='6VS', start=S_['d6_volt_sat'] - 0.1, end=SC[7][0],
         cam=[(0, (15.6, -9.9, 3.7), (16.8, -6.7, 3.4), 40), (1, (15.8, -9.4, 3.6), (16.8, -6.7, 3.4), 40)],
         fstop=1.4, focus='volt', note='Volt: "Excellent! Another satisfied human!"'),

    # 7 · THE FINAL CHAOS
    dict(id='7Ma', start=SC[7][0], end=w('n7_gaming', 'incredibly'),
         cam=[(0, (1.6, -8.0, 4.0), (2.4, 1.0, 5.0), 24), (1, (1.8, -7.6, 4.0), (2.4, 1.0, 5.0), 24)], fstop=2.8, focus=(3.3, 2.0, 5.8),
         note='"And all of this happens..." Lumo\'s displays'),
    dict(id='7Mb', start=w('n7_gaming', 'incredibly'), end=w('n7_gaming', 'every'),
         cam=[(0, (2.4, -14.5, 4.0), (-3.0, -7.2, 1.4), 24), (1, (2.0, -14.0, 3.8), (-3.0, -7.2, 1.4), 24)], fstop=2.8, focus=(-2.4, -8.4, 1.2),
         note='"...incredibly quickly" Zippy\'s meters'),
    dict(id='7Mc', start=w('n7_gaming', 'every'), end=w('n7_gaming', 'use'),
         cam=[(0, (-18.0, -12.0, 6.4), (-18, -4.4, 7.4), 18), (1, (-18.0, -11.6, 6.5), (-18, -4.4, 7.4), 18)], fstop=4.0, focus=(-18, -4.6, 7.4),
         note='"...every time" Cortex\'s wall'),
    dict(id='7Md', start=w('n7_gaming', 'use'), end=w('n7_gaming', 'but'),
         cam=[(0, (19.6, -12.8, 4.4), (16.4, -7.6, 3.0), 30), (1, (19.2, -12.0, 4.2), (16.5, -7.4, 3.1), 34)], fstop=2.4, focus='volt',
         note='"...you use your mouse." Volt\'s tower and beacon'),
    dict(id='X7', start=w('n7_gaming', 'but'), end=I.SHAKE_START + 0.75, kind='ext', lag=0.07,
         cam=[(0, (-40, -150, 95), (0, 10, 8), 40), (1, (-38, -146, 93), (0, 10, 8), 42)], fstop=5.6, focus=(0, 10, 10),
         note='"But things get a little crazy when the human starts gaming!" The hand whips the mouse in circles'),
    dict(id='7A', start=I.SHAKE_START + 0.75, end=S_['d7_volt_keep'] - 0.1,
         cam=[(0, (1.5, -6.7, 3.7), (0.5, -3.75, 3.3), 30), (1, (1.4, -6.4, 3.7), (0.5, -3.75, 3.3), 32)],
         fstop=1.4, focus='lumo', shake=1.0, note='Lumo\'s team: the images flicker past'),
    dict(id='7V', start=S_['d7_volt_keep'] - 0.1, end=S_['d7_red_quit'] - 0.1,
         cam=[(0, (15.6, -9.9, 3.7), (16.8, -6.7, 3.4), 36), (1, (15.7, -9.6, 3.65), (16.8, -6.7, 3.4), 38)],
         fstop=1.4, focus='volt', shake=1.0, note='Volt: "EVERYBODY KEEP WORKING! THE HUMAN IS PLAYING A GAME!"'),
    dict(id='7Q', start=S_['d7_red_quit'] - 0.1, end=S_['d7_all_no'] - 0.08,
         spk=('RED WORKER', 1.5, 35, 0.3, 0.45, 32), fstop=2.0, focus='spk:RED WORKER',
         shake=0.6, note='The little red worker: "I QUIT!" and stomps off'),
    dict(id='7N', start=S_['d7_all_no'] - 0.08, end=I.GAME_SCREEN,
         cam=[(0, (-6.2, 5.2, 8.4), (-9.4, 9.6, 7.0), 26), (1, (-6.3, 5.4, 8.35), (-9.4, 9.6, 7.0), 26)], fstop=2.8, focus='bloop',
         shake=0.6, note='Everyone: "NOOOOO!"'),
    dict(id='SC7', start=I.GAME_SCREEN, end=I.STOP, kind='screen',
         cam=[(0, tuple(_game + Vector((0, 230, 4))), tuple(_game), 50), (1, tuple(_game + Vector((0, 215, 4))), tuple(_game), 50)],
         fstop=8.0, focus=tuple(_game), note='The game: the crosshair whips around too fast to follow'),
    dict(id='X7s', start=I.STOP, end=I.STOP + 0.75, kind='ext', lag=0.07,
         cam=[(0, (-30, -120, 70), (0, 10, 8), 46), (1, (-30, -119, 70), (0, 10, 8), 46)], fstop=5.6, focus=(0, 10, 10),
         note='The hand stops dead'),
    dict(id='7E', start=I.STOP + 0.75, end=B.DURATION,
         cam=[(0, (15.6, -9.6, 3.55), (16.8, -6.7, 3.35), 46), (1, (15.8, -9.2, 3.5), (16.8, -6.7, 3.35), 50)],
         fstop=1.4, focus='volt', note='Volt turns to us, exhausted: "And he still thinks this mouse costs too much!" ...click'),
]


def shot_at(t):
    for s in SHOTS:
        if s['start'] <= t < s['end']:
            return s
    return SHOTS[-1]


def key_time(s):
    """storyboard frame: a speaking moment near the middle of the shot."""
    return s.get('key', s['start'] + (s['end'] - s['start']) * 0.55)


def leader_shake(n, t):
    """(hop, alert) for a leader at home: Bloop rides the switch."""
    import crowd
    (x, y, _), _ = HOME[n]
    return crowd.shake_at(x, y, t, on_switch=(n == 'bloop'))


# ------------------------------------------------------------------ cast
class Cast:
    def __init__(self, W):
        self.W = W
        self.L = {}
        mouth = chars.MOUTH()
        for n, (loc, rz) in HOME.items():
            r, J = chars.make_leader(n)
            r.location = loc
            r.rotation_euler = (0, 0, rz)
            # a dark opening inside the mouth that grows with the voice
            talk = chars.sphere(0.07, (0, -0.012, 0.0), mouth, J['mouth'], scale=(1.15, 0.4, 0.05))
            J['talk'] = talk
            self.L[n] = (r, J)

    def update(self, t, shot):
        import crowd
        pr = I.pressure(t)
        no = env('EVERYONE', t)
        for n, (r, J) in self.L.items():
            loc, rz = HOME[n]
            r.location = loc
            r.rotation_euler = (0, 0, rz)
            for k, o in J.items():
                if isinstance(o, bpy.types.Object) and k not in ('root', 'talk') and not k.startswith('brow') and not k.startswith('lid'):
                    o.rotation_euler = (0, 0, 0)
            seed = hash(n) % 17
            chars.pose(J, chars.STANCE)
            e = max(env(SPEAKER[n], t), 0.9 * no)
            hop, alert = leader_shake(n, t)
            if n == 'volt':          # Volt does not flinch
                hop, alert = hop * 0.3, alert * 0.25
            # breathing, idle sway, antennae (snap up and quiver when a click thumps through)
            J['spine'].rotation_euler = (0.03 * wobble(t, seed, 0.4), 0, 0.04 * wobble(t, seed + 1, 0.3))
            talk_nod = 0.12 * math.sin(t * 1.6 + seed) * min(1, e * 3)
            J['head'].rotation_euler = (0.06 * wobble(t, seed + 2, 0.5) - 0.12 * e, 0, 0.12 * wobble(t, seed + 3, 0.3) + talk_nod)
            for i, a in enumerate(J['antennae']):
                q = alert * 0.25 * math.sin(t * 40 + i * 1.7)
                a.rotation_euler = (0.1 * wobble(t, seed + i, 1.2 + 2 * pr) - 0.35 * alert + q,
                                    0.1 * wobble(t, seed + 5 + i, 0.8 + 2 * pr) + (0.15 if i else -0.15) * alert, 0)
            J['talk'].scale = (1.15, 0.4, 0.05 + 0.95 * e)
            r.location = (loc[0], loc[1], loc[2] + hop)
            # blink every ~3 s, and on every click
            ph = (t + seed * 0.37) % 3.1
            blink = 1.0 if ph < 0.12 or 0.6 < alert < 0.85 else 0.0
            lid_extra = 0.0
            g = 0.25 * e * (1 + math.sin(t * 5 + seed))
            if n == 'lumo':
                chars.pose(J, chars.HOLD_FRONT)          # his handheld monitor
                look = 0.0
                for p in PICTURES:
                    if p <= t < p + 0.25:
                        look = max(look, 1 - (t - p) / 0.25)
                h = J['head'].rotation_euler
                J['head'].rotation_euler = (h[0] + 0.18 - 0.12 * look, h[1], h[2] + 0.05 * look)   # eyes on the monitor
                if e > 0.05:   # gestures at the displays while he talks
                    J['shoulder1'].rotation_euler = (D(-100) + 0.2 * math.sin(t * 4), D(-25), 0)
                    J['elbow1'].rotation_euler = (D(-15), 0, 0)
            elif n == 'zippy':
                up = smooth((t - (I.LED_ON - 0.15)) / 0.25)
                J['shoulder1'].rotation_euler = lerp((D(-40), D(-10), 0), (D(-20), D(-150), 0), up)
                J['elbow1'].rotation_euler = lerp((D(-60), 0, 0), (0, D(-20), 0), up)
                J['shoulder-1'].rotation_euler = (D(-20) - g, D(25), 0)
                J['elbow-1'].rotation_euler = (D(-40) - g, 0, 0)
                if e > 0.05:   # "...we don't get weekends!": a shrug with the free hand
                    J['shoulder-1'].rotation_euler = (D(-35), D(60) + 0.3 * math.sin(t * 6), 0)
                    J['elbow-1'].rotation_euler = (D(-70), 0, 0)
            elif n == 'cortex':
                chars.pose(J, chars.HOLD_FRONT)
                if S_['d4_cortex_a'] - 0.1 < t < E_['d4_cortex_a'] + 0.4:   # "above our pay grade": points up
                    k = smooth((t - S_['d4_cortex_a'] + 0.1) / 0.25)
                    J['shoulder1'].rotation_euler = lerp(J['shoulder1'].rotation_euler, (D(-160), D(-20), 0), k)
                    J['elbow1'].rotation_euler = (D(-5), 0, 0)
            elif n == 'bloop':
                # wound up by every click: arms fly up at the thump, then flap; wilder with each rapid click
                f = max(alert, 0.35 + 0.65 * I.frantic_click(t), 0.3 * e)
                q = t * (6 + 6 * f)
                J['shoulder1'].rotation_euler = (D(-90) + 0.9 * f * math.sin(q), D(-40) + 0.4 * math.sin(q * 1.3), 0)
                J['elbow1'].rotation_euler = (D(-50) + 0.5 * math.sin(q * 1.7), 0, 0)
                J['shoulder-1'].rotation_euler = (D(-120) + 0.7 * f * math.sin(q * 1.1 + 1), D(50), 0)
                J['elbow-1'].rotation_euler = (D(-70), 0, 0)
                J['spine'].rotation_euler = (0.08 * math.sin(q * 0.5) - 0.2 * alert, 0.06 * math.sin(q * 0.7), 0.15 * f * math.sin(q * 0.4))
                J['head'].rotation_euler = (-0.15 + 0.08 * math.sin(q * 1.9) - 0.25 * alert, 0, 0.3 * f * math.sin(q * 0.6))
                r.location = (loc[0] + 0.02 * f * math.sin(q * 3.1), loc[1] + 0.02 * f * math.sin(q * 2.7), loc[2] + hop)
            elif n == 'volt':
                J['shoulder1'].rotation_euler = (D(-75), D(-15), 0)  # walkie at chest
                J['elbow1'].rotation_euler = (D(-95), 0, 0)
                J['shoulder-1'].rotation_euler = (D(-10) - g, D(18), 0)
                J['elbow-1'].rotation_euler = (D(-30) - g, 0, 0)
                # the end: the hand stops; he turns slowly to us, slumped, eyelids heavy
                k = smooth((t - (I.STOP + 0.9)) / 0.7)
                if k > 0:
                    cam = Vector((15.7, -9.4, 3.52))
                    face = crowd.heading_to(cam.x - loc[0], cam.y - loc[1])
                    r.rotation_euler = (0, 0, rz + (face - rz) * k)
                    J['spine'].rotation_euler = (J['spine'].rotation_euler[0] + 0.28 * k, 0, J['spine'].rotation_euler[2])
                    J['head'].rotation_euler = (J['head'].rotation_euler[0] - 0.12 * k, 0, J['head'].rotation_euler[2] * (1 - 0.6 * k))
                    J['shoulder1'].rotation_euler = lerp(J['shoulder1'].rotation_euler, (D(-20), D(-10), 0), k)
                    J['elbow1'].rotation_euler = lerp(J['elbow1'].rotation_euler, (D(-25), 0, 0), k)
                    J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-5), D(12), 0), k)
                    lid_extra = 28 * k
                    for a in J['antennae']:
                        a.rotation_euler = (a.rotation_euler[0] + 0.5 * k, a.rotation_euler[1], 0)
                    tw = t - I.FINAL_CLICK      # the last click: one eye twitches
                    if 0 <= tw < 0.35:
                        lid_extra += 30 * abs(math.sin(tw * 40)) * (1 - tw / 0.35)
            if no > 0.05 and n != 'volt':   # "NOOOOO!": everyone reaches out after the quitter
                k = min(1.0, no * 2)
                J['shoulder1'].rotation_euler = lerp(J['shoulder1'].rotation_euler, (D(-95), D(-35), 0), k)
                J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-95), D(35), 0), k)
                J['elbow1'].rotation_euler = (D(-10), 0, 0)
                J['elbow-1'].rotation_euler = (D(-10), 0, 0)
            for lid in J.get('lids', []):
                base = -55 * J['spec'].get('lids', 0.0) * -1
                lid.rotation_euler = (D(base + 60 * blink + lid_extra), 0, 0)
            qk = I.quake(t)
            if qk > 0.05 and n != 'bloop':   # the first click: arms fly up in surprise; Volt grabs the rail
                k = min(1.0, qk * 1.5)
                if n == 'volt':
                    J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-70), D(30), 0), k)
                    J['elbow-1'].rotation_euler = lerp(J['elbow-1'].rotation_euler, (D(-20), 0, 0), k)
                else:
                    J['shoulder1'].rotation_euler = lerp(J['shoulder1'].rotation_euler, (D(-20), D(-150), 0), k)
                    J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-20), D(150), 0), k)
                    J['head'].rotation_euler = (J['head'].rotation_euler[0] - 0.3 * k, 0, J['head'].rotation_euler[2])
            if pr > 0 and n not in ('volt', 'bloop'):  # everyone else strains to keep up
                J['spine'].rotation_euler = (J['spine'].rotation_euler[0] + 0.1 * pr * wobble(t, seed, 4),
                                             J['spine'].rotation_euler[1] + 0.12 * pr * wobble(t, seed + 3, 3.5), J['spine'].rotation_euler[2])
            if n == 'zippy' and pr > 0.3:  # both hands clamp the light stick overhead
                J['shoulder-1'].rotation_euler = (D(-10), D(140), 0)
                J['elbow-1'].rotation_euler = (0, D(30), 0)


# ------------------------------------------------------------------ world events
def along(pts, u):
    """point at fraction u along an open polyline."""
    segs = [(Vector(a), Vector(b)) for a, b in zip(pts, pts[1:])]
    lens = [(b - a).length for a, b in segs]
    s = u * sum(lens)
    for (a, b), Ln in zip(segs, lens):
        if s <= Ln:
            return a.lerp(b, s / Ln if Ln else 0), (b - a).normalized()
        s -= Ln
    a, b = segs[-1]
    return b, (b - a).normalized()


def post_gap(t):
    """how far the button's post hovers above the plunger: it winds up before a slam, springs back after the
    release, and rattles in the rapid clicks. (The slow press before CLICK_1 is in inputs.press.)"""
    g = 0.0
    if I.QUAKE - 0.55 < t < I.QUAKE - 0.15:       # the hook: the 'sky' lifts, then slams down
        g = 2.4 * smooth((t - (I.QUAKE - 0.55)) / 0.35)
    elif I.QUAKE - 0.15 <= t < I.QUAKE:
        u = (t - (I.QUAKE - 0.15)) / 0.15
        g = 2.4 * (1 - u * u)
    if I.RELEASE <= t < I.RELEASE + 0.6:          # springs back up with a little overshoot
        x = t - I.RELEASE
        g = max(g, 0.7 * math.sin(x * 18) * math.exp(-x / 0.15))
    for c, w0, h in ((I.CLICK_2, 1.2, 1.8), (I.CLICK_3, 0.5, 0.9), (I.FINAL_CLICK, 0.4, 0.6)):
        if c - w0 < t < c - 0.12:
            g = max(g, h * smooth((t - (c - w0)) / (w0 - 0.2)))
        elif c - 0.12 <= t < c:
            u = (t - (c - 0.12)) / 0.12
            g = max(g, h * (1 - u * u))
    for c in I.RAPID_CLICKS:
        if c - 0.12 < t < c:
            u = (t - (c - 0.12)) / 0.12
            g = max(g, 0.5 * math.sin(math.pi * u) if u < 0.5 else 0.5 * (1 - ((u - 0.5) / 0.5) ** 2))
    return g


def quake_props(W, t):
    """dust kicked up by the first click, warning lamps flashing everywhere, loose kit rattling."""
    import crowd
    qk = I.quake(t)
    for i, o in enumerate(W.get('dust', [])):
        bx, by, bz = o['base']
        d = math.hypot(bx - crowd.SWITCH_POS[0], by - crowd.SWITCH_POS[1])
        tau = t - (I.QUAKE + d / 45.0)
        if tau < 0 or tau > 6.5:
            o.location = (0, 0, -60)
            continue
        h = o['rise'] * (1 - math.exp(-tau / 0.18)) * math.exp(-tau / 3.0)
        if bz == Wd.SW_TOP and t > I.RELEASE:   # the release puffs the switch roof again
            tau2 = t - I.RELEASE
            h += 0.5 * o['rise'] * (1 - math.exp(-tau2 / 0.15)) * math.exp(-tau2 / 2.0)
        sd = o['seed']
        o.location = (bx + o['drift'][0] * (1 - math.exp(-tau / 0.8)) + 0.08 * wobble(t, sd, 0.7),
                      by + o['drift'][1] * (1 - math.exp(-tau / 0.8)) + 0.08 * wobble(t, sd + 3, 0.6),
                      bz + 0.02 + h)
    flash = 1.0 if (qk > 0.05 and int(t * 5) % 2 == 0) else 0.0
    if 'warn_mat' in W:
        W['warn_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.4 + 30 * flash
    shake = qk + 0.35 * I.pressure(t)
    for i, (o, base) in enumerate(W.get('rattle', [])):
        if shake <= 0.01:
            o.location = base
            continue
        a = 0.07 * shake
        o.location = (base[0] + a * wobble(t, i, 9), base[1] + a * wobble(t, i + 7, 8.3), base[2] + a * abs(wobble(t, i + 13, 10.1)))


def emit(m, k):
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = k


def xy_state(t):
    """what Cortex's wall shows: the latest X/Y result."""
    v = I.speed(t - 0.1)
    if I.pressure(t) > 0.3:
        return ['xy38_-21', 'xy-41_17', 'xy27_33'][int(t * 6) % 3]
    if v < 0.05:
        return 'xy0_0'
    if I.LEFT_AT - 0.1 <= t < I.RIGHT_AT + 0.1:
        return 'xy-14_2'
    if I.RIGHT_AT + 0.1 <= t < I.RIGHT_AT + 1.6:
        return 'xy12_-1'
    dx, dy = I.direction(t - 0.1)
    a = math.atan2(dy, dx)
    if I.CIRCLES[0][0] <= t < I.CIRCLES[0][1]:
        return ['xy9_9', 'xy-9_9', 'xy-9_-9', 'xy9_-9'][int(((a % math.tau) / math.tau) * 4) % 4]
    return 'xy12_-1' if dx >= 0 else 'xy-14_2'


def events(W, t, shot):
    pr = I.pressure(t)
    quake_props(W, t)
    lv = RP.led_level(t)
    if pr > 0:
        lv *= 1 - 0.35 * pr * abs(wobble(t, 3, 9))
    W['led_light'].data.energy = 2.5e3 * lv
    emit(W['led_mat'], 5 * lv)
    # illumination meter: bars light with the LED (and flicker when the hand goes wild)
    n_on = int(round(8 * lv))
    for i, m in enumerate(W['illum_bars']):
        emit(m, 6.0 if i < n_on else 0.0)
    # sensor displays: a new sample image each time the picture changes
    n = sum(1 for p in PICTURES if p <= t)
    idx = n % 6
    for i, p in enumerate(W['proj']):
        p.hide_render = i != idx
    for k, faces in enumerate(W['row_screens']):
        for pics in faces:
            j = (idx + k * 2) % 6
            for i, p in enumerate(pics):
                p.hide_render = i != j
    # Cortex's wall: the result of the comparison
    st = xy_state(t)
    for key, p in W['xy_states'].items():
        p.hide_render = key != st
    # click: the post slams the plunger on every click
    press = I.press(t)
    W['plungers'][0].location.z = Wd.SW_TOP + 0.6 - 0.45 * press
    W['actuators'][0].location.z = Wd.SW_TOP + 1.3 + 7.0 - 0.45 * press + post_gap(t)
    since = [t - c for c in I.CLICKS if c <= t]
    alarm = 0.0
    if since and since[-1] < 1.6:
        alarm = 1.0 if int(since[-1] * 8) % 2 == 0 else 0.0
    if I.frantic_click(t) > 0 and int(t * 8) % 2 == 0:
        alarm = 1.0
    emit(W['alarm_mat'], 0.5 + 25 * alarm)
    W['alarm_light'].data.energy = 600 * alarm
    needle = -50
    for c in I.CLICKS:
        if c <= t:
            needle = max(needle, -50 + 100 * math.exp(-(t - c) / 0.6) * smooth((t - c) / 0.06))
    W['needle_pivot'].rotation_euler = (D(90), D(needle), 0)
    # signals (glowing pulses only, nobody carries data): images sensor -> processing, movement processing ->
    # controller, button switch -> controller, reports controller -> USB header -> down the cable wires
    pulses = W['pulses']
    for q in pulses:
        q.location = (0, 0, -50)
    k = 0

    def put(path, u):
        nonlocal k
        if 0 <= u < 1 and k < len(pulses):
            p, d = along(path, u)
            pulses[k].location = p
            pulses[k].rotation_euler = (0, 0, math.atan2(d.y, d.x))
            k += 1
    for p in PICTURES:
        put(W['trace_sensor'], (t - p) / 0.4)
    for c in I.CLICKS:
        put(W['trace_click'], (t - c) / 0.35)
    for r in REPORTS:
        put(W['trace_report'], (t - (r - 0.45)) / 0.35)
        put(W['trace_usb'], (t - (r - 0.1)) / 0.1)
    wp = W['wire_pulses']
    for q in wp:
        q.location = (0, 0, -50)
    live = [(j, r) for j, r in enumerate(REPORTS) if 0 <= t - r < 0.9]
    for slot, (j, r) in enumerate(live[-len(wp):]):
        p, d = along(W['wires'][j % 4], (t - r) / 0.9)
        wp[slot].location = (p.x, p.y, p.z)
        wp[slot].rotation_euler = (0, math.atan2(-d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x))
    # transmission console: a traffic bar flashes with every report
    recent = sum(1 for r in REPORTS if 0 <= t - r < 0.3)
    for i, m in enumerate(W['tx_bars']):
        emit(m, 8.0 if i < min(10, recent * 2) else 0.3)
    for i, scr in enumerate(W['tx_screens']):
        emit(scr.active_material, 0.6 + 1.2 * min(1.0, recent / 2))
    # beacon pulse (faster when the cable is busy)
    emit(W['beacon_mat'], 3 + 6 * (0.5 + 0.5 * math.sin(I.reports(t) * 2.5)))
    # outside: the desk slides under the mouse as the hand moves it
    if 'desk_map' in W:
        dx, dy = I.desk_offset(t)
        W['desk_map'].inputs['Location'].default_value = (0.004 * dx, 0.05 * dy, 0)
    RP.update(W, t, REPORTS)


def fingers(W, t):
    """the hand arrives (off screen) just before the first click and holds the button down until the release;
    index finger on the left button, middle on the right, thumb on the side. It lifts before each click."""
    contact = Vector((-14.2, 34.2, 29.3))
    k = smooth((t - (I.HAND_LANDS - 1.2)) / 1.2)
    rest = 0.5 * smooth((t - I.HAND_LANDS) / 0.25)
    W['hand'].location = contact + Vector((-3, 8, 24)) * (1 - k) - Vector((0, 0, 1)) * rest
    lift = 0.0
    for c, a in ((I.CLICK_2, 3.5), (I.CLICK_3, 2.5), (I.FINAL_CLICK, 2.0)):
        if c - 0.7 < t < c:
            lift = max(lift, a * smooth((t - (c - 0.7)) / 0.3) * (1 - smooth((t - (c - 0.3)) / 0.24)))
    W['finger'].location = (0, 0, lift - 2.4 * I.press(t))  # exaggerated so the press reads on screen


def speaker_worker(name):
    for w_ in CROWD.workers:
        if w_.get('featured') == name:
            return w_
    raise KeyError(name)


def camera(cam, t, shot, cast):
    s0, s1 = shot['start'], shot['end']
    u = smooth((t - s0) / (s1 - s0))
    fp = None
    if 'spk' in shot:
        # in front of the speaker's face: they turn to the leader they are talking to, so the camera sits
        # on that side, swung `side` degrees off the line between them, and pushes in slowly
        import crowd
        name, dist, side, height, look_z, lens = shot['spk']
        w_ = speaker_worker(name)
        p = Vector(w_['root'].location) if w_.get('pos') is None else Vector((w_['pos'][0], w_['pos'][1], w_['z']))
        lx, ly, _ = crowd.LISTENER[name]
        a = math.atan2(ly - p.y, lx - p.x) + math.radians(side)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        loc = p + d * (dist - 0.12 * u) + Vector((0, 0, height))
        tgt = p + Vector((0, 0, look_z))
        fp = p + Vector((0, 0, 0.45))
    elif 'follow' in shot:
        dept, which, off, look = shot['follow']
        w_ = follow_target(dept, which, s0)
        import crowd
        acc = Vector((0, 0, 0))
        for i in range(9):  # smoothed: the camera glides, it does not snap at the runner's corners
            acc += crowd.walker_pos(w_, t + (i - 4) * 0.06)[0]
        p = acc / 9
        loc = p + Vector(off)
        tgt = p + Vector(look)
        lens = shot.get('lens', 30)
        fp = p + Vector((0, 0, 0.3))
    else:
        keys = shot['cam']
        a, b = keys[0], keys[-1]
        loc = Vector(lerp(a[1], b[1], u))
        tgt = Vector(lerp(a[2], b[2], u))
        lens = a[3] + (b[3] - a[3]) * u
    if shot.get('lag'):  # outside: the camera trails the mouse a little, so its moves read on screen
        dx0, dy0 = I.desk_offset(t)
        dx1, dy1 = I.desk_offset(t - shot['lag'])
        off = Vector((dx1 - dx0, dy1 - dy0, 0))
        loc += off
        tgt += off
    sh = shot.get('shake', 0.0) * I.pressure(t)
    if sh:
        k = 0.06 * sh
        loc += Vector((k * wobble(t, 1, 6), k * wobble(t, 2, 5.5), k * wobble(t, 3, 6.5)))
        tgt += Vector((k * 1.5 * wobble(t, 4, 7), 0, k * 1.5 * wobble(t, 5, 6.2)))
    qs = shot.get('quake', 0.0) * I.quake(t)
    if qs > 0.01:   # the first click: the whole city shakes (strong for a moment, then settling)
        k = 0.22 * qs
        loc += Vector((k * wobble(t, 11, 11), k * wobble(t, 12, 10), k * wobble(t, 13, 12)))
        tgt += Vector((k * 1.4 * wobble(t, 14, 13), 0, k * 1.4 * wobble(t, 15, 12.5)))
    if shot.get('kind', 'in') == 'in':  # every click jolts the camera, harder the closer it is to the switch
        dsw = math.hypot(loc.x - SW[0], loc.y - SW[1])
        amp = 0.16 * math.exp(-dsw / 12.0)
        for c in I.CLICKS:
            d = t - c
            if 0 < d < 0.8:
                j = amp * min(2.5, I.THUMP.get(c, 1.0)) * math.exp(-d * 7) * math.cos(d * 48)
                loc.z += j
                tgt.z += 0.6 * j
    cam.location = loc
    Wd.look_at(cam, tgt)
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = shot.get('fstop', 2.8)
    f = shot.get('focus')
    if fp is not None and not isinstance(f, str):
        pass
    elif isinstance(f, str) and f.startswith('spk:'):
        w_ = speaker_worker(f[4:])
        bpy.context.view_layer.update()
        fp = w_['J']['head'].matrix_world.translation
    elif isinstance(f, str):
        r, J = cast.L[f]
        bpy.context.view_layer.update()
        fp = J['head'].matrix_world.translation
    elif f is not None:
        fp = Vector(f)
    cam.data.dof.focus_distance = max(0.05, (fp - loc).length)


_FOLLOW = {}


def follow_target(dept, which, t0):
    key = (dept, which, t0)
    if key not in _FOLLOW:
        walkers = [x for x in CROWD.workers if x['dept'] == dept and x['beh'] == 'walk']
        _FOLLOW[key] = walkers[which]
    return _FOLLOW[key]
