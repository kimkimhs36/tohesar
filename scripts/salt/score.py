"""An original 14-second score. Render stereo 48 kHz without samples."""
import wave
import numpy as np

RATE = 48000
LENGTH = 14


def compose(path):
    rng = np.random.default_rng(911)
    t = np.arange(RATE * LENGTH) / RATE
    phase = 2 * np.pi
    room = np.zeros((len(t), 2))
    # Soft felt hammers. Each string has independent tuning and decay.
    for time, note, volume in [
        (.16, 50, .56), (.26, 57, .35), (.62, 64, .40), (1.56, 69, .30),
        (3.52, 45, .46), (3.58, 64, .31), (4.70, 59, .30),
        (5.08, 62, .38), (6.14, 66, .32), (7.53, 69, .41),
        (8.74, 43, .61), (8.81, 50, .46), (8.93, 59, .41),
        (9.12, 66, .34), (10.26, 64, .37), (11.42, 57, .26)
    ]:
        u = t[int(time * RATE):] - time
        u = np.maximum(u, 0)
        hz = 440 * 2 ** ((note - 69) / 12)
        pan = (note - 56) / 55
        tone = np.zeros_like(u)
        for n, gain in enumerate([1, .48, .23, .086, .054, .025], 1):
            angle = phase * hz * n * (1 + .00012 * n*n) * u
            tone += gain * (np.sin(angle) + .48 * np.sin(angle * 1.0017)) * np.exp(-(.51 + n*.39)*u)
        tone *= (1 - np.exp(-89*u)) * volume
        room[-len(u):] += tone[:, None] * [1-pan, 1+pan]
    # Early reflections and a diffuse stereo tail.
    mix = room.copy()
    for ch in range(2):
        ir = rng.normal(size=RATE * 3) * np.exp(-t[:RATE*3] * 2.2)
        ir[:2300] = 0
        ir /= np.linalg.norm(ir)
        mix[:, ch] += np.fft.irfft(np.fft.rfft(room[:, ch], 2**20)
                                    * np.fft.rfft(ir, 2**20))[:len(t)] * .42
    # Low engine note rising with the turn, wind through the open window.
    turn = np.exp(-((t-7.6)/1.85)**2)
    motor = phase*np.cumsum(46 + 16*turn + .7*np.sin(t*5)) / RATE
    for ch in range(2):
        air = np.interp(t, np.arange(0, LENGTH, 1/1800), rng.normal(size=1800*LENGTH))
        rush = sum(np.exp(-((t-hit)/width)**2) for hit,width in [(3.47,.28),(4.7,.35),(8.61,.67)])
        mix[:,ch] += (.021 + .055*rush + .018*turn)*air
        mix[:,ch] += (.04+.11*turn)*sum(np.sin(motor*k+ch*.09)/k for k in (1,2,3,5,8))
    mix *= (np.clip(t/.30, 0, 1) * np.clip((LENGTH-t)/2.3, 0, 1)**1.5)[:,None]
    with wave.open(str(path), 'wb') as wav:
        wav.setparams((2, 2, RATE, 0, 'NONE', 'NONE'))
        wav.writeframes((mix * (25300 / np.max(np.abs(mix)))).astype('<i2').tobytes())
