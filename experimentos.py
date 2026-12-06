"""Validación experimental del Proyecto Oráculo (semanas 9-10).

Todo corre en CPU con oráculos sintéticos y semillas fijas:
    python experimentos.py            # todos los experimentos
    python experimentos.py e1 e4      # solo algunos
    python experimentos.py c_sh c_nodos c_contra   # casos de control de la guía
Escribe resultados/*.json y figuras/*.png.

Para cada algoritmo se mide el tiempo real (time.perf_counter, mediana de 3
repeticiones) con al menos 5 tamaños crecientes, y se compara con la función teórica
f(·) deducida en el informe: se ajusta c = mediana(t/f), se grafica t frente a c·f, el
cociente t/f y la pendiente log-log.
"""
import itertools
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.busqueda import (Consultor, ascenso_coordenadas, backtracking, cota_parcial,
                          costo_successive_halving, max_candidatos, muestrear_configs,
                          successive_halving)
from src.nuevos import (RANURAS_DOC, OraculoInteracciones, recocido_simulado,
                        reparto_uniforme, ucb1)
from src.oraculo_sintetico import OraculoSintetico

RAIZ = Path(__file__).parent
RES, FIG = RAIZ / "resultados", RAIZ / "figuras"
RES.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)
RAN = RANURAS_DOC + ("temperatura",)
COLOR = "#a64d79"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def cronometrar(fn, reps=3):
    """Mediana de `reps` corridas; si una corrida dura menos de 0,1 s se usan 9."""
    tiempos, salida = [], None
    t0 = time.perf_counter()
    salida = fn()
    tiempos.append(time.perf_counter() - t0)
    if tiempos[0] < 0.1:
        reps = 9
    for _ in range(reps - 1):
        t0 = time.perf_counter()
        salida = fn()
        tiempos.append(time.perf_counter() - t0)
    return statistics.median(tiempos), salida


def pendiente(x, y):
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])


def ajustar(filas, clave_x, etiqueta_x, etiqueta_f, titulo, archivo, logx=True):
    """Figura de dos paneles: t medido frente a c·f y cociente t/f."""
    x = np.array([f[clave_x] for f in filas], float)
    t = np.array([f["tiempo_s"] for f in filas])
    fx = np.array([f["f_teorica"] for f in filas], float)
    c = float(np.median(t / fx))
    for f in filas:
        f["cociente_t_f"] = f["tiempo_s"] / f["f_teorica"]
        f["c_por_f"] = c * f["f_teorica"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    ax[0].plot(x, t, "o-", color=COLOR, label="tiempo medido")
    ax[0].plot(x, c * fx, "s--", color="#444444", label=f"c·f  ({etiqueta_f})")
    ax[0].set_xlabel(etiqueta_x)
    ax[0].set_ylabel("tiempo (s)")
    if logx:
        ax[0].set_xscale("log")
        ax[0].set_yscale("log")
    ax[0].legend()
    ax[0].grid(alpha=.3)
    ax[0].set_title("Tiempo medido frente a c·f")
    ax[1].plot(x, t / fx / c, "o-", color=COLOR)
    ax[1].axhline(1, color="#444444", ls="--")
    ax[1].set_ylim(0, 2)
    if logx:
        ax[1].set_xscale("log")
    ax[1].set_xlabel(etiqueta_x)
    ax[1].set_ylabel("(t / f) / c")
    ax[1].grid(alpha=.3)
    ax[1].set_title("Cociente normalizado (≈1 si el crecimiento coincide)")
    fig.suptitle(titulo)
    fig.tight_layout()
    fig.savefig(FIG / archivo, dpi=150)
    plt.close(fig)
    return c, pendiente(x, t), pendiente(x, fx)


# ---------------------------------------------------------------- E1 backtracking
def e1():
    """Backtracking con temperatura: peor caso (sin poda) y con poda, variando k y n."""
    filas_k, filas_n = [], []
    d, n = 5, 30
    for k in (2, 3, 4, 5, 6):
        o = OraculoSintetico({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, n, semilla=k)
        f = n * (sum(k**j for j in range(1, d + 1)) + 3 * k**d)

        def peor():
            c = Consultor(o.evaluar, o.instancias)
            cota = lambda p: (c.medir(p, n), math.inf)[1]
            return backtracking(c, o.opciones, cota, base={}, ranuras=RAN), c.generaciones

        def poda():
            c = Consultor(o.evaluar, o.instancias)
            r = backtracking(c, o.opciones, cota_parcial(c, n), base={}, ranuras=RAN)
            return r, c.generaciones

        t_peor, (r1, g1) = cronometrar(peor, reps=1 if k >= 5 else 3)
        t_poda, (r2, g2) = cronometrar(poda)
        filas_k.append({"k": k, "C": 3 * k**d, "f_teorica": f, "gen_peor": g1,
                        "tiempo_s": t_peor, "gen_poda": g2, "tiempo_poda_s": t_poda,
                        "nodos_poda": r2.detalle["nodos"], "podas": r2.detalle["podas"],
                        "precision_poda": r2.precision,
                        "exacto": r2.precision == 1.0})
        print("E1 k", filas_k[-1])
    for n in (25, 50, 100, 200, 400):
        k = 4
        o = OraculoSintetico({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, n, semilla=11)
        f = n * (sum(k**j for j in range(1, d + 1)) + 3 * k**d)

        def peor():
            c = Consultor(o.evaluar, o.instancias)
            cota = lambda p: (c.medir(p, n), math.inf)[1]
            backtracking(c, o.opciones, cota, base={}, ranuras=RAN)
            return c.generaciones

        t, g = cronometrar(peor)
        filas_n.append({"n": n, "f_teorica": f, "gen_peor": g, "tiempo_s": t})
        print("E1 n", filas_n[-1])
    ck = ajustar(filas_k, "C", "|C| = 3·k^5 (k = 2..6), n = 30",
                 "n(Σk^j + 3k^5)", "Backtracking + temperatura: peor caso frente a |C|",
                 "e1_backtracking_C.png")
    cn = ajustar(filas_n, "n", "n (k = 4, |C| = 3072)", "n(Σk^j + 3k^5)",
                 "Backtracking + temperatura: peor caso frente a n", "e1_backtracking_n.png")
    # figura de la poda
    fig, ax = plt.subplots(figsize=(6, 3.8))
    C = [f["C"] for f in filas_k]
    ax.plot(C, [f["gen_peor"] for f in filas_k], "s--", color="#444444", label="peor caso (sin poda)")
    ax.plot(C, [f["gen_poda"] for f in filas_k], "o-", color=COLOR, label="con poda por cota")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.grid(alpha=.3); ax.legend()
    ax.set_xlabel("|C|"); ax.set_ylabel("generaciones")
    ax.set_title("Backtracking: efecto de la poda (n = 30)")
    fig.tight_layout(); fig.savefig(FIG / "e1_poda.png", dpi=150); plt.close(fig)
    out = {"por_k": filas_k, "por_n": filas_n,
           "ajuste_C": dict(zip(("c", "pend_med", "pend_teo"), ck)),
           "ajuste_n": dict(zip(("c", "pend_med", "pend_teo"), cn))}
    json.dump(out, open(RES / "e1_backtracking.json", "w"), indent=1)
    return out


# ---------------------------------------------------------------- E2 successive halving
def e2():
    """Successive Halving sobre el espacio extendido con temperatura (k = 8)."""
    n0, k = 2, 8
    N = 2**15
    o = OraculoSintetico({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, N, semilla=5)
    filas = []
    for C in (96, 384, 1536, 6144, 24576):
        cands = muestrear_configs({**o.opciones}, C, semilla=C, ranuras=RAN[:-1],
                                  temperaturas=(0,))
        # muestrear_configs agrega 'temperatura'; se muestrea la temperatura aparte
        rng = random.Random(C)
        cands = []
        vistos = set()
        while len(cands) < C:
            cfg = {r: rng.randrange(k) for r in RANURAS_DOC}
            cfg["temperatura"] = rng.randrange(3)
            key = tuple(cfg.values())
            if key not in vistos:
                vistos.add(key); cands.append(cfg)
        R = math.floor(math.log2(C))  # rondas con la regla max(1, floor(v/2))
        n_max = n0 * 2**(R - 1)
        f_eval = costo_successive_halving(C, n0)
        f_formula = C * n0 * R

        def corrida():
            c = Consultor(o.evaluar, o.instancias)
            r = successive_halving(c, cands, n0, n_max=n_max)
            return r, c.generaciones

        t, (r, g) = cronometrar(corrida, reps=1 if C > 5000 else 3)
        filas.append({"C": C, "R": R, "f_teorica": f_eval, "C_n0_R": f_formula,
                      "gen_con_cache": g,
                      "gen_formula_cache": costo_successive_halving(C, n0, reutiliza=True),
                      "tiempo_s": t, "precision": r.precision})
        print("E2", filas[-1])
    aj = ajustar(filas, "C", "|C| (muestra del espacio extendido, n0 = 2)",
                 "Σ⌈|C|/2^r⌉·n0·2^r", "Successive Halving + temperatura: tiempo frente a |C|",
                 "e2_halving_C.png")
    # independencia de n (con tope) para |C| = 384
    C = 384
    rng = random.Random(1)
    cands = [{**{r: rng.randrange(k) for r in RANURAS_DOC}, "temperatura": rng.randrange(3)}
             for _ in range(C)]
    filas_n = []
    for n in (64, 128, 256, 512, 1024, 2048):
        filas_n.append({"n": n, "gen_sin_cache": costo_successive_halving(C, n0, n_max=n),
                        "C_n0_R": C * n0 * math.floor(math.log2(C))})
    out = {"por_C": filas, "por_n": filas_n,
           "ajuste": dict(zip(("c", "pend_med", "pend_teo"), aj))}
    json.dump(out, open(RES / "e2_halving.json", "w"), indent=1)
    return out


# ---------------------------------------------------------------- E3 coordenadas y SA
def e3():
    k = 8
    filas_c, filas_sa = [], []
    opc = {**{r: k for r in RANURAS_DOC}, "temperatura": 3}
    sk = 5 * k + 3
    for n0 in (100, 200, 400, 800, 1600):
        o = OraculoSintetico(opc, n0, semilla=n0)
        ini = {r: 0 for r in RAN}

        def corrida():
            c = Consultor(o.evaluar, o.instancias)
            r = ascenso_coordenadas(c, o.opciones, ini, ranuras=RAN, max_pasadas=3)
            return r, c

        t, (r, c) = cronometrar(corrida)
        I = len(r.detalle["pasadas"])
        filas_c.append({"n0": n0, "I": I, "f_teorica": n0 * (1 + I * sk),
                        "gen": c.generaciones, "tiempo_s": t, "precision": r.precision})
        print("E3c", filas_c[-1])
    o = OraculoSintetico(opc, 50, semilla=3)
    for L in (500, 1000, 2000, 4000, 8000):
        ini = {r: 0 for r in RAN}

        def corrida():
            c = Consultor(o.evaluar, o.instancias)
            r = recocido_simulado(c, o.opciones, ini, RAN, n=50, iteraciones=L, semilla=1)
            return r, c

        t, (r, c) = cronometrar(corrida)
        filas_sa.append({"L": L, "f_teorica": 50 * (L + 1), "gen": c.generaciones,
                         "tiempo_s": t, "precision": r.precision})
        print("E3sa", filas_sa[-1])
    ac = ajustar(filas_c, "n0", "n0 (instancias por evaluación), Σk_i = 43",
                 "n0(1 + I·Σk_i)", "Descenso por coordenadas: tiempo frente a n0",
                 "e3_coordenadas_n0.png")
    asa = ajustar(filas_sa, "L", "L (iteraciones), n0 = 50", "n0(L + 1)",
                  "Recocido simulado: tiempo frente a L", "e3_recocido_L.png")
    out = {"coordenadas": filas_c, "recocido": filas_sa,
           "ajuste_coordenadas": dict(zip(("c", "pend_med", "pend_teo"), ac)),
           "ajuste_recocido": dict(zip(("c", "pend_med", "pend_teo"), asa))}
    json.dump(out, open(RES / "e3_coordenadas_recocido.json", "w"), indent=1)
    return out


def incumbente_por_gasto(registro, oraculo, rejilla):
    """Precisión real de la mejor configuración (según lo medido) tras g generaciones.

    Solo compite lo medido con el mayor número de instancias visto hasta ese momento.
    """
    curva, i, mejor, n_ref = [], 0, None, 0
    cache = {}
    for g in rejilla:
        while i < len(registro) and registro[i]["acumuladas"] <= g:
            fila = registro[i]
            if fila["n"] > n_ref:
                n_ref, mejor = fila["n"], None
            if fila["n"] == n_ref and (mejor is None or fila["precision"] > mejor[1]):
                mejor = (fila["config"], fila["precision"])
            i += 1
        if mejor is None:
            curva.append(np.nan)
        else:
            key = tuple(sorted(mejor[0].items()))
            if key not in cache:
                cache[key] = oraculo.precision_real(mejor[0])
            curva.append(cache[key])
    return curva


def e3_convergencia(semillas=20, B=20000, n=50, tau0=0.05, alfa=0.998):
    """Convergencia con el mismo B: coordenadas, recocido y Successive Halving, con
    interacción entre rol y estrategia y ruido de 5%."""
    k = 8
    opc = {**{r: k for r in RANURAS_DOC}, "temperatura": 3}
    rejilla = np.linspace(0, B, 101)
    curvas = {"Descenso por coordenadas": [], "Recocido simulado": [],
              "Successive Halving + temperatura": []}
    finales = {m: [] for m in curvas}
    optimos = {m: 0 for m in curvas}
    atrapado = 0
    for s in range(semillas):
        o = OraculoInteracciones(opc, n, semilla=100 + s, dano=0.3, ruido=0.05,
                                 trampa=0.3, dano_trampa=0.05)
        rng = random.Random(s)
        ini = {r: rng.randrange(len(o.opciones[r])) for r in RAN}
        res = {}
        c = Consultor(o.evaluar, o.instancias, presupuesto=B, semilla=s)
        # Descenso por coordenadas tal como lo define el enunciado: desde una
        # configuración inicial, hasta converger (o agotar B), sin reinicios.
        mejor = ascenso_coordenadas(c, o.opciones, ini, ranuras=RAN, max_pasadas=50, n=n)
        atrapado += int(mejor.mejor["rol"] == o.a0 and mejor.mejor["estrategia"] == o.b0)
        res["Descenso por coordenadas"] = (c, mejor)
        c = Consultor(o.evaluar, o.instancias, presupuesto=B, semilla=s)
        r = recocido_simulado(c, o.opciones, {q: random.Random(s).randrange(len(o.opciones[q])) for q in RAN},
                              RAN, n=n, iteraciones=6000, tau0=tau0, alfa=alfa, semilla=s)
        res["Recocido simulado"] = (c, r)
        c = Consultor(o.evaluar, o.instancias, presupuesto=B, semilla=s)
        C = max_candidatos(B, 2, n)
        rr = random.Random(1000 + s)
        cands, vistos = [], set()
        while len(cands) < C:
            cfg = {q: rr.randrange(len(o.opciones[q])) for q in RAN}
            kk = tuple(cfg.values())
            if kk not in vistos:
                vistos.add(kk); cands.append(cfg)
        r = successive_halving(c, cands, 2, n_max=n)
        res["Successive Halving + temperatura"] = (c, r)
        opt = o.precision_real(o.optimo)
        for m, (c, r) in res.items():
            curvas[m].append(incumbente_por_gasto(c.registro, o, rejilla))
            pr = o.precision_real(r.mejor)
            finales[m].append({"precision_real": pr, "optimo": opt, "gen": c.generaciones})
            optimos[m] += int(pr == opt)
        print("E3conv semilla", s, {m: finales[m][-1]["precision_real"] for m in finales})
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    estilos = {"Descenso por coordenadas": ("#444444", "--"), "Recocido simulado": (COLOR, "-"),
               "Successive Halving + temperatura": ("#3d85c6", "-.")}
    resumen = {}
    for m, cs in curvas.items():
        a = np.array(cs, float)
        med = np.nanmean(a, 0)
        ax.plot(rejilla, med, estilos[m][1], color=estilos[m][0], label=m)
        p = [f["precision_real"] for f in finales[m]]
        resumen[m] = {"media": statistics.mean(p), "desv": statistics.pstdev(p),
                      "optimo_global": optimos[m], "semillas": semillas,
                      "gen_media": statistics.mean(f["gen"] for f in finales[m])}
    ax.set_xlabel("generaciones gastadas (B = %d)" % B)
    ax.set_ylabel("precisión real de la mejor configuración")
    ax.set_title("Convergencia con el mismo presupuesto (media de %d semillas)" % semillas)
    ax.grid(alpha=.3); ax.legend(loc="lower right")
    fig.tight_layout(); fig.savefig(FIG / "e3_convergencia.png", dpi=150); plt.close(fig)
    out = {"B": B, "n": n, "tau0": tau0, "alfa": alfa, "resumen": resumen,
           "coordenadas_en_trampa": atrapado}
    json.dump(out, open(RES / "e3_convergencia.json", "w"), indent=1)
    print(out)
    return out


# ---------------------------------------------------------------- E4 reparto
def e4(semillas=100, K=64, n=400):
    k = 8
    opc = {**{r: k for r in RANURAS_DOC}, "temperatura": 3}
    budgets = [K * m for m in (2, 4, 8, 16, 32, 64)]
    datos = {"Uniforme": {B: [] for B in budgets}, "UCB1": {B: [] for B in budgets},
             "Successive Halving": {B: [] for B in budgets}}
    for s in range(semillas):
        o = OraculoSintetico(opc, n, semilla=500 + s, dano=0.15)
        rng = random.Random(s)
        cands, vistos = [], set()
        while len(cands) < K:
            cfg = {q: rng.randrange(len(o.opciones[q])) for q in RAN}
            kk = tuple(cfg.values())
            if kk not in vistos:
                vistos.add(kk); cands.append(cfg)
        tabla = [[o._pasa(c, inst, 1)[0] for inst in o.instancias] for c in cands]
        verdad = [sum(f) / n for f in tabla]
        mejor = max(verdad)
        pasa = lambda j, i: tabla[j][i]
        for B in budgets:
            j, g, _ = reparto_uniforme(pasa, cands, B, n, random.Random(10 * s + 1))
            datos["Uniforme"][B].append((verdad[j], mejor, g))
            j, g, _ = ucb1(pasa, cands, B, n, random.Random(10 * s + 2))
            datos["UCB1"][B].append((verdad[j], mejor, g))
            # Successive Halving con el mayor n0 que cabe en B (instancias barajadas)
            orden = random.Random(10 * s + 3).sample(range(n), n)
            if costo_successive_halving(K, 1, n_max=n, reutiliza=True) > B:
                continue  # ni con n0 = 1 cabe en B: no aplica
            n0 = 1
            while costo_successive_halving(K, n0 + 1, n_max=n, reutiliza=True) <= B:
                n0 += 1
            vivos, r, previo, gasto = list(range(K)), 0, 0, 0
            while len(vivos) > 1:
                nr = min(n0 * 2**r, n)
                gasto += len(vivos) * (nr - previo)
                med = sorted(vivos, key=lambda q: -sum(tabla[q][orden[i]] for i in range(nr)))
                vivos = med[: max(1, len(vivos) // 2)]
                previo, r = nr, r + 1
            datos["Successive Halving"][B].append((verdad[vivos[0]], mejor, gasto))
        print("E4 semilla", s)
    resumen = {}
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    est = {"Uniforme": ("#444444", "s--"), "UCB1": (COLOR, "o-"),
           "Successive Halving": ("#3d85c6", "^-.")}
    for m in datos:
        resumen[m] = []
        for B in budgets:
            v = datos[m][B]
            if not v:
                continue
            arrep = [b - a for a, b, _ in v]
            resumen[m].append({"B": B, "precision_media": statistics.mean(a for a, _, _ in v),
                               "desv": statistics.pstdev([a for a, _, _ in v]),
                               "arrepentimiento_simple": statistics.mean(arrep),
                               "p_mejor": sum(1 for a, b, _ in v if a == b) / len(v),
                               "gen_media": statistics.mean(g for _, _, g in v)})
        x = [r["B"] for r in resumen[m]]
        ax[0].errorbar(x, [r["precision_media"] for r in resumen[m]],
                       yerr=[r["desv"] for r in resumen[m]], fmt=est[m][1], color=est[m][0],
                       capsize=3, label=m)
        ax[1].plot(x, [r["arrepentimiento_simple"] for r in resumen[m]], est[m][1],
                   color=est[m][0], label=m)
    mejor_media = statistics.mean(v[1] for v in datos["UCB1"][budgets[0]])
    ax[0].axhline(mejor_media, color="#999999", ls=":", label="mejor configuración (media)")
    for a in ax:
        a.set_xscale("log", base=2); a.grid(alpha=.3); a.set_xlabel("presupuesto B (|C| = %d)" % K)
    ax[0].set_ylabel("precisión real de la elegida"); ax[0].legend(fontsize=8)
    ax[1].set_ylabel("arrepentimiento simple")
    ax[1].legend(fontsize=8)
    fig.suptitle("Reparto del presupuesto: media ± desviación en %d semillas" % semillas)
    fig.tight_layout(); fig.savefig(FIG / "e4_reparto.png", dpi=150); plt.close(fig)

    # tiempo: UCB1 O(B·|C|) frente a uniforme O(B)
    filas_t = []
    B = 8192
    for Kt in (16, 32, 64, 128, 256, 512):
        rng = random.Random(Kt)
        # n = B instancias: ningún brazo agota sus instancias, así UCB1 hace las B rondas
        p = [rng.random() * 0.5 for _ in range(Kt)]
        tabla = [[rng.random() < q for _ in range(B)] for q in p]
        pasa = lambda j, i: tabla[j][i]
        t_u, _ = cronometrar(lambda: reparto_uniforme(pasa, list(range(Kt)), B, B, random.Random(0)))
        t_b, _ = cronometrar(lambda: ucb1(pasa, list(range(Kt)), B, B, random.Random(0)))
        filas_t.append({"C": Kt, "B": B, "f_teorica": B * Kt, "tiempo_s": t_b, "tiempo_uniforme_s": t_u})
        print("E4t", filas_t[-1])
    aj = ajustar(filas_t, "C", "|C| (B = 8192)", "B·|C|", "UCB1: tiempo de CPU frente a |C|",
                 "e4_ucb1_tiempo.png")
    out = {"K": K, "n": n, "semillas": semillas, "resumen": resumen, "tiempo": filas_t,
           "ajuste_tiempo": dict(zip(("c", "pend_med", "pend_teo"), aj))}
    json.dump(out, open(RES / "e4_reparto.json", "w"), indent=1)
    return out


# ---------------------------------------------------------------- casos de control (guía)
def _lista(c):
    return [dict(zip(RAN, t)) for t in c]


def control_sh():
    """Eliminación sucesiva con n0 = 1 y n = 100: 280 376 consultas con 32 768
    configuraciones (T = 0,0) y 841 428 con 98 304 (T = 0,0, 0,3 y 0,7)."""
    n0, n, k = 1, 100, 8
    o = OraculoSintetico({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, n, semilla=1)
    filas = []
    for nombre, nt, esperado in (("32768 (T=0,0)", 1, 280376), ("98304 (T=0,0/0,3/0,7)", 3, 841428)):
        cands = _lista(itertools.product(*([range(k)] * 5), range(nt)))
        c = Consultor(o.evaluar, o.instancias)
        t0 = time.perf_counter()
        r = successive_halving(c, cands, n0, n_max=n)
        t = time.perf_counter() - t0
        rondas = r.detalle["rondas"]
        consumo = sum(x["candidatos"] * x["n_r"] for x in rondas)
        filas.append({"espacio": nombre, "C": len(cands), "n0": n0, "n": n,
                      "consumo_rondas": consumo, "formula": costo_successive_halving(len(cands), n0, n),
                      "esperado_guia": esperado, "coincide": consumo == esperado,
                      "generaciones_con_cache": c.generaciones, "rondas": len(rondas),
                      "tiempo_s": t, "traza_rondas": rondas})
        print("CONTROL SH", {k_: v for k_, v in filas[-1].items() if k_ != "traza_rondas"})
    json.dump(filas, open(RES / "control_sh.json", "w"), indent=1)
    return filas


def control_nodos(n=100):
    """Backtracking (referencia exacta): nodos visitados con 32 768 y 98 304
    configuraciones, en el peor caso (cota que nunca poda) y con poda admisible."""
    k, filas = 8, []
    o = OraculoSintetico({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, n, semilla=1)
    for nombre, ran, base, nt in (("32768 (T=0,0)", RANURAS_DOC, {"temperatura": 0}, 1),
                                  ("98304 (T=0,0/0,3/0,7)", RAN, {}, 3)):
        fila = {"espacio": nombre, "C": nt * k**5, "n": n,
                "nodos_teoricos_peor": sum(k**j for j in range(len(ran))) + nt * k**5
                if nt > 1 else sum(k**j for j in range(len(ran) + 1))}
        for modo in ("peor", "poda"):
            c = Consultor(o.evaluar, o.instancias)
            cota = (lambda p, c=c: (c.medir(p, n), math.inf)[1]) if modo == "peor"                 else cota_parcial(c, n)
            t0 = time.perf_counter()
            r = backtracking(c, o.opciones, cota, base=base, ranuras=ran, n=n)
            fila[modo] = {"nodos": r.detalle["nodos"], "hojas": r.detalle["hojas"],
                          "podas": r.detalle["podas"], "generaciones": c.generaciones,
                          "precision": r.precision, "tiempo_s": time.perf_counter() - t0}
        print("CONTROL NODOS", fila)
        filas.append(fila)
    json.dump(filas, open(RES / "control_nodos.json", "w"), indent=1)
    return filas


def control_contraejemplo(n=100, semillas=20):
    """Descenso por coordenadas desde el par trampa (A1, B1) = (rol a0, estrategia b0),
    con las demás ranuras al azar: ninguna coordenada de rol o estrategia mejora por
    separado y el descenso se queda en (A1, B1). El recocido simulado parte del mismo
    punto; se cuenta en cuántas semillas llega al óptimo global (garantía asintótica)."""
    k = 8
    o = OraculoInteracciones({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, n, semilla=100,
                             dano=0.3, trampa=0.3, dano_trampa=0.05)
    cd, sa = [], []
    for sem in range(semillas):
        rng = random.Random(sem)
        ini = {q: rng.randrange(len(o.opciones[q])) for q in RAN}
        ini["rol"], ini["estrategia"] = o.a0, o.b0
        c = Consultor(o.evaluar, o.instancias)
        t0 = time.perf_counter()
        r = ascenso_coordenadas(c, o.opciones, ini, ranuras=RAN, max_pasadas=50, n=n)
        cd.append({"semilla": sem, "se_queda_en_el_par": (r.mejor["rol"], r.mejor["estrategia"]) == (o.a0, o.b0),
                   "pasadas": len(r.detalle["pasadas"]), "generaciones": c.generaciones,
                   "precision_inicio": o.precision_real(ini), "precision_real": o.precision_real(r.mejor),
                   "tiempo_s": time.perf_counter() - t0})
        c2 = Consultor(o.evaluar, o.instancias)
        t0 = time.perf_counter()
        r2 = recocido_simulado(c2, o.opciones, ini, RAN, n=n, iteraciones=6000, tau0=0.05,
                               alfa=0.998, semilla=sem)
        sa.append({"semilla": sem, "final_rol_estrategia": [r2.mejor["rol"], r2.mejor["estrategia"]],
                   "precision_real": o.precision_real(r2.mejor), "generaciones": c2.generaciones,
                   "tiempo_s": time.perf_counter() - t0})
    opt = o.precision_real(o.optimo)
    out = {"par_inicial": {"rol": o.a0, "estrategia": o.b0},
           "optimo": {"rol": o.optimo["rol"], "estrategia": o.optimo["estrategia"], "precision": opt},
           "coordenadas": {"semillas": semillas, "se_quedan_en_el_par": sum(x["se_queda_en_el_par"] for x in cd),
                           "llegan_al_optimo": sum(x["precision_real"] == opt for x in cd),
                           "precision_media": statistics.mean(x["precision_real"] for x in cd), "corridas": cd},
           "recocido": {"semillas": semillas, "llegan_al_optimo": sum(x["precision_real"] == opt for x in sa),
                        "precision_media": statistics.mean(x["precision_real"] for x in sa), "corridas": sa}}
    print("CONTROL CONTRAEJEMPLO", out["par_inicial"], out["optimo"],
          {m: {k_: v for k_, v in out[m].items() if k_ != "corridas"} for m in ("coordenadas", "recocido")})
    json.dump(out, open(RES / "control_contraejemplo.json", "w"), indent=1)
    return out


if __name__ == "__main__":
    todos = {"e1": e1, "e2": e2, "e3": e3, "e3c": e3_convergencia, "e4": e4,
             "c_sh": control_sh, "c_nodos": control_nodos, "c_contra": control_contraejemplo}
    pedidos = sys.argv[1:] or list(todos)
    for p in pedidos:
        t0 = time.time()
        todos[p]()
        print(p, "listo en %.1f s" % (time.time() - t0))
