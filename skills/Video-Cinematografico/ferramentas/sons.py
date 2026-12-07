"""Efeitos sonoros e cama musical SINTETIZADOS (sem direito autoral nenhum: são gerados aqui, na hora).

uso:
  python ferramentas/sons.py kit   --projeto P          (whoosh, whoosh_curto, impacto, riser, tique, pulso -> 02-audio/efeitos/)
  python ferramentas/sons.py drone --projeto P --dur 600 [--tom D] [--clima sombrio|epico|misterio]
        -> 02-audio/trilha/drone_<tom>.wav  (cama tonal grave, sem chiado; serve de trilha reserva)

Para música de verdade use bibliotecas livres (veja guias/05-midia-e-direitos.md): YouTube Audio Library,
Pixabay Music, Free Music Archive (CC), Incompetech (CC BY, dar crédito). Coloque o arquivo em 02-audio/trilha/
e aponte em decupagem.json > audio > musica.
"""
import argparse
from pathlib import Path

import numpy as np

from comum import projeto, salvar_wav

SR = 48000
NOTAS = {"C": 65.41, "C#": 69.30, "D": 73.42, "D#": 77.78, "E": 82.41, "F": 87.31, "F#": 92.50, "G": 98.00,
         "G#": 103.83, "A": 110.00, "A#": 116.54, "B": 123.47}


def passa_baixa(x, corte_hz):
    """filtro de um polo com corte variável (corte_hz pode ser um array)."""
    corte = np.broadcast_to(np.asarray(corte_hz, np.float64), x.shape)
    a = np.exp(-2 * np.pi * corte / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = a[i] * acc + (1 - a[i]) * x[i]
        y[i] = acc
    return y


def normalizar(y, pico_db=-1.0):
    m = np.max(np.abs(y)) or 1.0
    return y / m * 10 ** (pico_db / 20)


def estereo(y, pan=None):
    if pan is None:
        return np.stack([y, y], 1)
    pan = np.clip(pan, -1, 1)
    return np.stack([y * np.sqrt((1 - pan) / 2), y * np.sqrt((1 + pan) / 2)], 1)


def whoosh(dur=0.9, seed=1):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    ruido = rng.standard_normal(n)
    corte = 300 + 5000 * np.sin(np.pi * t) ** 2
    y = passa_baixa(ruido, corte) - passa_baixa(ruido, corte * 0.25)
    env = np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) ** 2
    return estereo(normalizar(y * env), pan=np.linspace(-0.7, 0.7, n))


def impacto(dur=2.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 32 + 40 * np.exp(-t * 9)
    fase = 2 * np.pi * np.cumsum(f) / SR
    corpo = np.sin(fase) * np.exp(-t * 2.2)
    rng = np.random.default_rng(3)
    estalo = passa_baixa(rng.standard_normal(n), 900) * np.exp(-t * 28) * 2.5
    cauda = passa_baixa(rng.standard_normal(n), 180) * np.exp(-t * 1.6) * 0.8
    return estereo(normalizar(np.tanh(1.6 * (corpo + estalo + cauda))))


def riser(dur=2.8):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    f = 110 * 2 ** (t * 3)
    tom = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    rng = np.random.default_rng(5)
    ar = passa_baixa(rng.standard_normal(n), 400 + 6000 * t ** 2) * 0.6
    env = t ** 2.2
    return estereo(normalizar((tom * 0.5 + ar) * env))


def tique(dur=0.06):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 90) + 0.5 * np.sin(2 * np.pi * 3600 * t) * np.exp(-t * 140)
    return estereo(normalizar(y, -3))


def pulso(dur=4.0, bpm=60):
    n = int(dur * SR)
    y = np.zeros(n)
    batida = int(60 / bpm * SR)
    k = np.arange(int(0.35 * SR)) / SR
    b = np.sin(2 * np.pi * (48 + 30 * np.exp(-k * 20)) * k) * np.exp(-k * 10)
    for ini in range(0, n - len(k), batida):
        y[ini:ini + len(k)] += b
        s = ini + int(0.22 * SR)
        if s + len(k) < n:
            y[s:s + len(k)] += 0.6 * b
    return estereo(normalizar(y))


def drone(dur=180.0, tom="D", clima="sombrio"):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = NOTAS.get(tom.upper(), 73.42)
    intervalos = {"sombrio": [1, 1.5, 2, 2.4], "epico": [1, 1.5, 2, 3], "misterio": [1, 1.414, 2, 2.67]}.get(clima, [1, 1.5, 2])
    y = np.zeros(n)
    for k, iv in enumerate(intervalos):
        for det in (-0.12, 0.12):
            f = f0 * iv + det * (k + 1)
            lfo = 0.6 + 0.4 * np.sin(2 * np.pi * t / (11 + 4 * k) + k)
            y += np.sin(2 * np.pi * f * t + k) * lfo / (k + 1)
    y += 0.35 * np.sin(2 * np.pi * f0 / 2 * t)
    fade = int(min(6, dur / 4) * SR)
    env = np.ones(n)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    esq = normalizar(y * env, -6)
    dir_ = np.roll(esq, int(0.013 * SR))
    return np.stack([esq, dir_], 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["kit", "drone"])
    ap.add_argument("--projeto", default="")
    ap.add_argument("--dur", type=float, default=180)
    ap.add_argument("--tom", default="D")
    ap.add_argument("--clima", default="sombrio", choices=["sombrio", "epico", "misterio"])
    a = ap.parse_args()
    base = projeto(a.projeto) / "02-audio" if a.projeto else Path("sons_gerados").resolve()
    if a.cmd == "kit":
        pasta = base / "efeitos"
        for nome, y in [("whoosh", whoosh()), ("whoosh_curto", whoosh(0.45, 2)), ("impacto", impacto()),
                        ("riser", riser()), ("tique", tique()), ("pulso", pulso())]:
            salvar_wav(pasta / f"{nome}.wav", y, SR)
            print("efeito:", pasta / f"{nome}.wav")
    else:
        arq = base / "trilha" / f"drone_{a.tom}_{a.clima}.wav"
        salvar_wav(arq, drone(a.dur, a.tom, a.clima), SR)
        print("trilha reserva:", arq)


if __name__ == "__main__":
    main()
