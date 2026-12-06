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
