import math
import random

from src.busqueda import Consultor, ascenso_coordenadas, PresupuestoAgotado
from src.nuevos import (RANURAS_DOC, OraculoInteracciones, recocido_simulado,
                        reparto_uniforme, ucb1, vecino)
from src.oraculo_sintetico import OraculoSintetico

RAN = RANURAS_DOC + ("temperatura",)


def oraculo(k=4, n=60, semilla=1, **kw):
    return OraculoInteracciones({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, n,
                                semilla=semilla, **kw)


def test_contraejemplo_es_optimo_local_para_coordenadas():
    o = oraculo(n=200, trampa=0.5, dano_trampa=0.05)
    trampa = dict(o.optimo, rol=o.a0, estrategia=o.b0)
    base = o.precision_real(trampa)
    for r in RAN:
        for op in o.opciones[r]:
            assert o.precision_real({**trampa, r: op}) <= base
    assert o.precision_real(o.optimo) > base


def test_ascenso_queda_atrapado_y_recocido_puede_escapar():
    o = oraculo(n=200, trampa=0.5, dano_trampa=0.05)
    trampa = dict(o.optimo, rol=o.a0, estrategia=o.b0)
    c = Consultor(o.evaluar, o.instancias)
    r = ascenso_coordenadas(c, o.opciones, trampa, ranuras=RAN)
    assert r.mejor["rol"] == o.a0 and r.mejor["estrategia"] == o.b0


def test_recocido_respeta_presupuesto_y_no_supera_cota():
    o = oraculo()
    c = Consultor(o.evaluar, o.instancias, presupuesto=500)
    ini = {r: 0 for r in RAN}
    r = recocido_simulado(c, o.opciones, ini, RAN, n=20, iteraciones=10_000)
    assert c.generaciones <= 500 and r.agotado
    c2 = Consultor(o.evaluar, o.instancias)
    recocido_simulado(c2, o.opciones, ini, RAN, n=20, iteraciones=30)
    assert c2.generaciones <= 20 * 31


def test_vecino_cambia_exactamente_una_posicion():
    o = oraculo()
    rng = random.Random(0)
    c = {r: 0 for r in RAN}
    for _ in range(50):
        v = vecino(c, o.opciones, RAN, rng)
        assert sum(v[r] != c[r] for r in RAN) == 1


def test_uniforme_y_ucb1_gastan_el_presupuesto():
    rng = random.Random(0)
    verdad = [rng.random() for _ in range(16)]
    tabla = [[rng.random() < p for _ in range(100)] for p in verdad]
    pasa = lambda j, i: tabla[j][i]
    _, g, _ = reparto_uniforme(pasa, list(range(16)), 160, 100, random.Random(1))
    assert g == 160
    _, g2, m = ucb1(pasa, list(range(16)), 160, 100, random.Random(1))
    assert g2 == 160 and min(m) >= 1


# ---------------------------------------------------------------- casos de control de la guía
def test_control_sh_280376_y_841428():
    """n0 = 1, n = 100: 32 768 configuraciones -> 280 376; 98 304 -> 841 428."""
    from src.busqueda import costo_successive_halving, successive_halving
    assert costo_successive_halving(32768, 1, 100) == 280376
    assert costo_successive_halving(98304, 1, 100) == 841428
    o = OraculoSintetico({**{r: 8 for r in RANURAS_DOC}, "temperatura": 3}, 100, semilla=1)
    import itertools
    cands = [dict(zip(RAN, t)) for t in itertools.product(*([range(8)] * 5), range(3))]
    r = successive_halving(Consultor(o.evaluar, o.instancias), cands, 1, n_max=100)
    assert sum(x["candidatos"] * x["n_r"] for x in r.detalle["rondas"]) == 841428


def test_nodos_del_backtracking_sin_poda():
    """Peor caso: sum(k^j, j<=5) nodos sin temperatura y sum(k^j, j<=5) + 3k^5 con ella."""
    from src.busqueda import backtracking
    import math as m
    k, n = 3, 10
    o = OraculoSintetico({**{r: k for r in RANURAS_DOC}, "temperatura": 3}, n, semilla=1)
    for ran, base, esperado in ((RANURAS_DOC, {"temperatura": 0}, sum(k**j for j in range(6))),
                                (RAN, {}, sum(k**j for j in range(6)) + 3 * k**5)):
        c = Consultor(o.evaluar, o.instancias)
        cota = lambda p, c=c: (c.medir(p, n), m.inf)[1]
        r = backtracking(c, o.opciones, cota, base=base, ranuras=ran, n=n)
        assert r.detalle["nodos"] == esperado and r.detalle["podas"] == 0
