import os
import wave
import numpy as np

OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\audio\sfx"
SR = 44100


def save_wav(name, samples):
    os.makedirs(OUT_DIR, exist_ok=True)
    peak = np.max(np.abs(samples)) + 1e-8
    data = np.clip(samples / peak * 0.85, -1.0, 1.0)
    pcm = (data * 32767.0).astype(np.int16)
    path = os.path.join(OUT_DIR, name)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print("  SFX:", name)


def env_exp(t, attack=0.005, decay=0.15):
    return np.minimum(t / max(attack, 1e-4), 1.0) * np.exp(-t / max(decay, 1e-4))


def bandpass_noise(n, low_cut=0.04, high_cut=0.25, seed=0):
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n)
    spec = np.fft.rfft(noise)
    freqs = np.linspace(0, 1, len(spec))
    mask = ((freqs >= low_cut) & (freqs <= high_cut)).astype(np.float64)
    # Soft rolloff
    return np.fft.irfft(spec * mask, n=n)


def main():
    print("Generating procedural SFX...")

    # Sword whooshes (3-hit combo escalating)
    for i, (dur, lo, hi, f0, f1) in enumerate([
        (0.18, 0.05, 0.28, 360, 150),
        (0.20, 0.06, 0.34, 460, 190),
        (0.30, 0.04, 0.42, 620, 140),
    ], start=1):
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        whoosh = bandpass_noise(len(t), lo, hi, seed=10 + i)
        sweep = np.sin(2 * np.pi * (f0 * t + 0.5 * (f1 - f0) * t * t / dur))
        env = np.sin(np.pi * t / dur) ** 1.3
        save_wav(f"sword_whoosh_{i}.wav", (whoosh * 0.75 + sweep * 0.35) * env)

    # Parry clang (crystal sword ring)
    dur = 0.45
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    clang = (
        np.sin(2 * np.pi * 1180 * t) * env_exp(t, 0.002, 0.20)
        + 0.7 * np.sin(2 * np.pi * 1790 * t) * env_exp(t, 0.002, 0.14)
        + 0.5 * np.sin(2 * np.pi * 2640 * t) * env_exp(t, 0.002, 0.10)
        + 0.4 * bandpass_noise(len(t), 0.15, 0.65, seed=21) * env_exp(t, 0.001, 0.03)
    )
    save_wav("parry_clang.wav", clang)

    # Parry stance
    dur = 0.16
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    save_wav("parry_stance.wav", np.sin(2 * np.pi * (700 + 300 * t / dur) * t) * env_exp(t, 0.01, 0.09))

    # Infuse Fire
    dur = 0.42
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    fire = (
        bandpass_noise(len(t), 0.02, 0.26, seed=31) * np.sin(np.pi * t / dur) ** 0.9
        + 0.35 * np.sin(2 * np.pi * (220 + 280 * t / dur) * t) * env_exp(t, 0.02, 0.24)
    )
    save_wav("infuse_fire.wav", fire)

    # Infuse Ice
    dur = 0.42
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    ice = (
        np.sin(2 * np.pi * 1320 * t) * env_exp(t, 0.01, 0.22)
        + 0.6 * np.sin(2 * np.pi * 1980 * t) * env_exp(t, 0.02, 0.18)
        + 0.4 * np.sin(2 * np.pi * 2640 * t) * env_exp(t, 0.04, 0.15)
    )
    save_wav("infuse_ice.wav", ice)

    # Infuse Lightning
    dur = 0.36
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    zap = bandpass_noise(len(t), 0.18, 0.72, seed=33) * (0.5 + 0.5 * np.sin(2 * np.pi * 42 * t))
    save_wav("infuse_lightning.wav", (zap + 0.4 * np.sin(2 * np.pi * 880 * t)) * env_exp(t, 0.005, 0.18))

    # Detonate Arcane Marks
    dur = 0.48
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    boom = (
        np.sin(2 * np.pi * (160 * np.exp(-5 * t) + 55) * t) * env_exp(t, 0.004, 0.26)
        + 0.65 * bandpass_noise(len(t), 0.02, 0.35, seed=44) * env_exp(t, 0.004, 0.18)
        + 0.35 * np.sin(2 * np.pi * 920 * t) * env_exp(t, 0.004, 0.14)
    )
    save_wav("detonate.wav", boom)

    # Hit thud
    dur = 0.14
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    hit = (
        np.sin(2 * np.pi * (180 * np.exp(-12 * t) + 48) * t) * env_exp(t, 0.002, 0.07)
        + 0.45 * bandpass_noise(len(t), 0.06, 0.45, seed=55) * env_exp(t, 0.001, 0.03)
    )
    save_wav("hit_thud.wav", hit)

    # Pickup chime
    dur = 0.28
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = np.where(t < 0.09, np.sin(2 * np.pi * 880 * t), np.sin(2 * np.pi * 1318.5 * (t - 0.09)))
    save_wav("pickup.wav", s * env_exp(t, 0.005, 0.14))

    # Dash swoosh
    dur = 0.18
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    save_wav("dash.wav", bandpass_noise(len(t), 0.06, 0.4, seed=66) * np.sin(np.pi * t / dur))

    # Enemy telegraph warning chirp
    dur = 0.22
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    save_wav("enemy_telegraph.wav", np.sin(2 * np.pi * (420 + 260 * t / dur) * t) * env_exp(t, 0.01, 0.12))

    print("ALL SFX GENERATED!")


if __name__ == "__main__":
    main()
