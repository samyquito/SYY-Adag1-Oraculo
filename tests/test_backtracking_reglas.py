"""Reglas de la sustentación individual sobre el backtracking (oráculo sintético)."""

import math

from src.busqueda import (
    RANURAS,
    Consultor,
    backtracking,
    backtracking_reglas,
    cota_parcial,
    elegir_opciones,
)
from src.oraculo_sintetico import OraculoSintetico

RAN = RANURAS + ("temperatura",)


def caso(k=3, n=25, semilla=3):
    return OraculoSintetico({r: k for r in RAN}, n, semilla=semilla)


def consultor(o, presupuesto=None):
    return Consultor(o.evaluar, o.instancias, presupuesto)


def correr(o, cota=None, presupuesto=None, **banderas):
    c = consultor(o, presupuesto)
    if cota is None:
        cota = cota_parcial(c)
    r = backtracking_reglas(c, o.opciones, cota, base={}, ranuras=RAN, **banderas)
    return r, c


def test_elegir_opciones_ordena_por_cota_descendente():
    parcial = {"temperatura": 0}
    opciones = {"rol": [0, 1, 2]}
    cotas = {0: 0.2, 1: 0.9, 2: 0.5}

    def cota(h):
        return cotas[h["rol"]]

    hijos = elegir_opciones(parcial, "rol", opciones, cota, es_ultima=False)
    assert [h["rol"] for _, _, h in hijos] == [1, 2, 0]


def test_sin_banderas_coincide_con_el_backtracking_entregado():
    o = caso()
    r0, _ = correr(o)
    c = consultor(o)
    r_orig = backtracking(c, o.opciones, cota_parcial(c), base={}, ranuras=RAN)
    assert r0.mejor == r_orig.mejor
    assert r0.precision == r_orig.precision
    assert r0.detalle["nodos"] == r_orig.detalle["nodos"]
    assert r0.detalle["hojas"] == r_orig.detalle["hojas"]
    assert r0.detalle["podas"] == r_orig.detalle["podas"]


def test_regla_1_no_empeora_y_acepta_un_cambio_mejor():
    o = caso(k=4, semilla=1)
    r0, _ = correr(o)
    r1, c1 = correr(o, regla1=True)
    assert r1.mejor is not None
    assert r1.precision >= r0.precision
    assert c1.generaciones >= r0.detalle["hojas"]
    assert o.evaluar(r1.mejor).precision == r1.precision


def test_regla_2_solo_expande_dos_hijos_por_categoria():
    o = caso(k=4, n=20, semilla=5)
    r2, _ = correr(o, cota=lambda p: 1.0, regla2=True)
    r0, _ = correr(o, cota=lambda p: 1.0)
    assert r2.detalle["nodos"] < r0.detalle["nodos"]
    assert r2.mejor is not None
    assert 0.0 <= r2.precision <= 1.0


def test_regla_3_parte_la_primera_categoria_en_dos_grupos():
    o = caso(k=4, n=20, semilla=7)
    r3, _ = correr(o, regla3=True)
    assert r3.mejor is not None
    assert "grupos" in r3.detalle
    assert len(r3.detalle["grupos"]) == 2
    assert r3.detalle["grupos"][0]["tamano"] == 2
    assert r3.detalle["grupos"][1]["tamano"] == 2
    r0, _ = correr(o)
    assert r3.precision == r0.precision
    assert r3.mejor["rol"] == o.optimo["rol"]


def test_las_tres_reglas_juntas_respetan_el_presupuesto():
    o = caso(k=3, n=20, semilla=2)
    r, c = correr(o, presupuesto=80, regla1=True, regla2=True, regla3=True)
    assert c.generaciones <= 80
    assert r.generaciones == c.generaciones
    assert r.precision >= 0.0
    if r.agotado:
        assert r.generaciones <= 80


def test_las_tres_reglas_juntas_devuelven_una_configuracion():
    o = caso(k=3, n=20, semilla=4)
    r, _ = correr(o, regla1=True, regla2=True, regla3=True)
    assert r.mejor is not None
    assert set(r.mejor) >= set(RAN)
    assert 0.0 <= r.precision <= 1.0
    assert o.evaluar(r.mejor).precision == r.precision
