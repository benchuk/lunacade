import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, lfilter

SR = 48000
DUR = 16.041667
N = int(SR*DUR)
BPM = 125.0
BEAT = 60/BPM
BAR = 4*BEAT
rng = np.random.default_rng(7)
t_all = np.arange(N)/SR

def midi(n): return 440*2**((n-69)/12)
def env_ad(n, a, d, sus=0.0, r=0.01):
    t = np.arange(n)/SR
    e = np.minimum(1, t/max(a,1e-5)) * np.exp(-t/d)
    return e
def place(buf, sig, start, gain=1.0, pan=0.0):
    i = int(start*SR)
    if i >= len(buf): return
    s = sig[:len(buf)-i]
    l = np.sqrt((1-pan)/2)*np.sqrt(2); r = np.sqrt((1+pan)/2)*np.sqrt(2)
    buf[i:i+len(s),0] += s*gain*l
    buf[i:i+len(s),1] += s*gain*r
def bp(x, lo, hi, order=4):
    sos = butter(order, [lo, hi], btype='band', fs=SR, output='sos'); return sosfilt(sos, x)
def lp(x, fc, order=4):
    sos = butter(order, fc, btype='low', fs=SR, output='sos'); return sosfilt(sos, x)
def hp(x, fc, order=4):
    sos = butter(order, fc, btype='high', fs=SR, output='sos'); return sosfilt(sos, x)

drums = np.zeros((N,2)); bass = np.zeros((N,2)); arp = np.zeros((N,2)); pad = np.zeros((N,2)); fx = np.zeros((N,2))
kick_times = []

def kick(dur=0.35):
    n=int(dur*SR); t=np.arange(n)/SR
    f = 45 + 130*np.exp(-t/0.035)
    ph = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(ph)*np.exp(-t/0.16)
    click = rng.normal(0,1,n)*np.exp(-t/0.004)*0.4
    s = np.tanh(1.8*(body+click))
    return s*np.minimum(1, t/0.001)
def snare(dur=0.25):
    n=int(dur*SR); t=np.arange(n)/SR
    noise = bp(rng.normal(0,1,n), 1200, 9000)*np.exp(-t/0.09)
    tone = (np.sin(2*np.pi*190*t)+0.6*np.sin(2*np.pi*330*t))*np.exp(-t/0.05)
    return noise*0.9 + tone*0.5
def clap(dur=0.3):
    n=int(dur*SR); t=np.arange(n)/SR
    s = np.zeros(n)
    for k,off in enumerate([0,0.011,0.022]):
        i=int(off*SR); m=n-i
        s[i:] += bp(rng.normal(0,1,m), 900, 5000)*np.exp(-np.arange(m)/SR/0.012)
    s += bp(rng.normal(0,1,n), 900, 5000)*np.exp(-t/0.12)*0.6
    return s
def hat(dur=0.06, open_=False):
    d = 0.22 if open_ else dur
    n=int(d*SR); t=np.arange(n)/SR
    s = hp(rng.normal(0,1,n), 7000)
    return s*np.exp(-t/(0.12 if open_ else 0.018))

# ---- Arrangement ----
# chords (midi roots): A minor | F | C | G   (vi-IV-I-V in C)
prog = [ [57,60,64], [53,57,60], [48,52,55,60], [55,59,62] ]
roots = [45, 41, 36, 43]  # bass roots
nbars = int(np.ceil(DUR/BAR))

# kick pattern
for b in range(int(DUR/BEAT)+1):
    tb = b*BEAT
    if tb >= 14.85: break
    bar = int(tb/BAR)
    # intro: kick from beat 2 (0.48s)
    if tb < 0.47: continue
    # small breakdown: no kick in the riser before fly-in? keep drive, drop kick only last beat before impact 3.84
    if 3.6 < tb < 3.8: continue
    place(drums, kick(), tb, 0.95); kick_times.append(tb)

# claps/snares on 2 & 4
for b in range(int(DUR/BEAT)+1):
    tb=b*BEAT
    if tb >= DUR-0.3: break
    if b % 2 == 1 and tb > 1.4:
        place(drums, snare(), tb, 0.45)
        place(drums, clap(), tb, 0.35, pan=0.1)

# hats: 16ths, offbeat open hats
step = BEAT/4
for k in range(int(DUR/step)+1):
    tk = k*step
    if tk >= DUR-0.1 or tk < 0.47: continue
    if k % 4 == 2:  # offbeat 8th -> open hat
        place(drums, hat(open_=True), tk, 0.16, pan=0.25)
    else:
        v = 0.12 if k % 2 == 0 else 0.07
        place(drums, hat(), tk, v, pan=-0.2)

# ---- Bass: sidechained 16th saw bass ----
def saw(freq, n, detune=0.0):
    t=np.arange(n)/SR
    ph = (freq*(1+detune)*t) % 1.0
    return 2*ph-1
for k in range(int(DUR/step)+1):
    tk = k*step
    if tk >= 14.85 or tk < 0.47: continue
    bar = int(tk/BAR) % 4
    root = roots[bar]
    note = root + (12 if k % 4 == 3 else 0)
    n = int(step*0.95*SR); t=np.arange(n)/SR
    s = saw(midi(note), n) + 0.5*saw(midi(note), n, 0.006)
    s = lp(s, 900 if tk < 3.84 else 1400)
    s *= np.exp(-t/0.12)*np.minimum(1,t/0.003)
    place(bass, s, tk, 0.32)

# ---- Arp: bright 16th pluck ----
arp_pat = [0,1,2,3,2,1,2,3]
for k in range(int(DUR/step)+1):
    tk = k*step
    if tk >= 14.85 or tk < 0.96: continue
    bar = int(tk/BAR) % 4
    ch = prog[bar]
    idx = arp_pat[k % 8]
    note = ch[idx % len(ch)] + 12 + (12 if (k//16) % 2 == 1 and idx==3 else 0)
    n = int(0.22*SR); t=np.arange(n)/SR
    f = midi(note)
    s = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t) + 0.15*np.sin(2*np.pi*3*f*t) + 0.25*(2*((f*1.004*t)%1)-1)
    s *= np.exp(-t/0.07)*np.minimum(1,t/0.002)
    g = 0.16 if tk < 3.84 else 0.2
    place(arp, s, tk, g, pan=0.35 if k%2 else -0.35)

# ---- Pad chords ----
for bar in range(nbars+1):
    tb = bar*BAR
    if tb >= DUR: break
    ch = prog[bar % 4]
    n = int(BAR*SR); t=np.arange(n)/SR
    s = np.zeros(n)
    for m in ch:
        f = midi(m+12)
        s += saw(f, n, 0.004) + saw(f, n, -0.004) + 0.5*np.sin(2*np.pi*f*t)
    s = lp(s, 1800)
    envp = np.minimum(1, t/0.15)*np.minimum(1, (BAR-t)/0.1 + 0.0).clip(0)
    s *= envp
    place(pad, s, tb, 0.05)

# ---- FX: risers into fly-in (~3.84) and fly-out (~10.1) ----
def riser(end, length=1.6):
    n=int(length*SR); t=np.arange(n)/SR; p=t/length
    noise = rng.normal(0,1,n)
    # sweeping band
    out = np.zeros(n)
    chunks=32
    for c in range(chunks):
        a=int(c*n/chunks); b=int((c+1)*n/chunks)+200
        b=min(b,n)
        fc = 400*2**(4*(c/chunks))
        out[a:b] += bp(noise[max(0,a-200):b], fc*0.7, min(fc*1.4, SR/2-100))[:b-a]
    out *= p**2
    # rising tone
    f = 200*2**(2.5*p)
    tone = np.sin(2*np.pi*np.cumsum(f)/SR)*p**2*0.4
    s = out*0.5 + tone
    s[-int(0.01*SR):] *= np.linspace(1,0,int(0.01*SR))
    return s, end-length
def impact(dur=1.2):
    n=int(dur*SR); t=np.arange(n)/SR
    boom = np.sin(2*np.pi*np.cumsum(40+60*np.exp(-t/0.08))/SR)*np.exp(-t/0.35)
    nz = lp(rng.normal(0,1,n), 3000)*np.exp(-t/0.25)
    return np.tanh(boom*1.5 + nz*0.6)
def crash(dur=1.5):
    n=int(dur*SR); t=np.arange(n)/SR
    return hp(rng.normal(0,1,n), 4000)*np.exp(-t/0.5)

for end in [3.84, 11.68]:
    s, st = riser(end)
    if st < 0: s = s[int(-st*SR):]; st = 0
    place(fx, s, st, 0.35)
    place(fx, impact(), end, 0.6)
    place(fx, crash(), end, 0.18, pan=0.2)

# opening sparkle whoosh (game launch ~1.5s)
s, st = riser(1.6, 0.8); place(fx, s, max(st,0), 0.18)

# ---- Final sting at 13.92: big A minor/major chord + kick ----
sting_t = 14.88
place(drums, kick(0.6), sting_t, 1.0)
place(fx, crash(2.0), sting_t, 0.3)
n = int((DUR-sting_t)*SR); t=np.arange(n)/SR
s = np.zeros(n)
for m in [45, 57, 60, 64, 69, 72]:
    f = midi(m)
    s += saw(f, n, 0.005) + saw(f, n, -0.005) + np.sin(2*np.pi*f/2*t)*0.5
s = lp(s, 3500)
env_s = np.minimum(1, t/0.005)*np.exp(-t/1.2)
fade = np.clip((DUR - sting_t - t)/0.35, 0, 1)
sting = np.zeros((N,2)); place(sting, s*env_s*fade, sting_t, 0.12)

# ---- Sidechain on bass/pad/arp ----
duck = np.ones(N)
for kt in kick_times:
    i=int(kt*SR); L=int(0.3*SR)
    tt=np.arange(L)/SR
    d = 1 - 0.75*np.exp(-tt/0.09)
    d[:int(0.003*SR)] = np.linspace(1, 0.25, int(0.003*SR))
    e=min(N, i+L)
    duck[i:e] = np.minimum(duck[i:e], d[:e-i])
for buf in (bass, pad):
    buf *= duck[:,None]
arp *= (0.5+0.5*duck)[:,None]

mix = drums + bass + arp + pad + fx + sting
# simple stereo delay on arp for width
d = int(0.75*BEAT*SR)
mix[d:,0] += 0.12*arp[:-d,1]; mix[d:,1] += 0.12*arp[:-d,0]
# master: gentle saturation, fades
mix = np.tanh(mix*1.1)
fi = int(0.05*SR); mix[:fi] *= np.linspace(0,1,fi)[:,None]
fo = int(0.25*SR); mix[-fo:] *= np.linspace(1,0,fo)[:,None]
mix /= np.max(np.abs(mix))
mix *= 10**(-1.0/20)
wavfile.write("music_v2.wav", SR, (mix*32767).astype(np.int16))
print("kick_times", [round(k,2) for k in kick_times])
