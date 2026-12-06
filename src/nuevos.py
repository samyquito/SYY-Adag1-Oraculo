"""Algoritmos y oráculos agregados en la segunda entrega (Proyecto Oráculo, ADAG1).

- OraculoInteracciones: oráculo sintético con interacción entre dos categorías, que
  produce un óptimo local para la búsqueda por coordenadas (contraejemplo del informe).
- recocido_simulado: metaheurística (variante 4.5) sobre la tupla de decisiones.
- reparto_uniforme y ucb1: Algoritmo 4, reparto del presupuesto B (variante UCB1).

Unidad de costo: una generación, es decir, un par (configuración, instancia) nuevo.
"""
import math
import random

from .busqueda import PresupuestoAgotado, ResultadoBusqueda
from .oraculo_sintetico import OraculoSintetico

RANURAS_DOC = ("rol", "estrategia", "formato", "verificacion", "recordatorio")
TEMPS = (0.0, 0.3, 0.7)  # índices 0, 1, 2 de la ranura "temperatura"


class OraculoInteracciones(OraculoSintetico):
    """Oráculo sintético con una interacción entre dos categorías (por defecto rol y
    estrategia).

    Sean a* y b* las opciones óptimas de las dos categorías. Para una fracción `trampa`
    de instancias, la respuesta falla si exactamente una de las dos está en su opción
    óptima (o exclusivo). Además, hay un par trampa (a0, b0) con daño casi nulo. Desde
    (a0, b0), cambiar una sola coordenada hacia el óptimo empeora la precisión, aunque
    cambiar las dos la mejora: es un óptimo local para el descenso por coordenadas.
    """

    def __init__(self, opciones_por_ranura, n_instancias, semilla=0, dano=0.3,
                 imposibles=0.0, ruido=0.0, par=("rol", "estrategia"), trampa=0.3,
                 dano_trampa=0.02):
        super().__init__(opciones_por_ranura, n_instancias, semilla, dano, imposibles, ruido)
        rng = random.Random(semilla + 7919)
        self.par = par
        r1, r2 = par
        self.a0 = rng.choice([o for o in self.opciones[r1] if o != self.optimo[r1]])
        self.b0 = rng.choice([o for o in self.opciones[r2] if o != self.optimo[r2]])
        for ranura, op in ((r1, self.a0), (r2, self.b0)):
            self.rompe[ranura, op] = frozenset(
                i for i in range(n_instancias) if rng.random() < dano_trampa)
        self.xor = frozenset(i for i in range(n_instancias) if rng.random() < trampa)

    def _pasa(self, config, instancia, semilla):
        pasa, violo = super()._pasa(config, instancia, semilla)
        r1, r2 = self.par
        if r1 in config and r2 in config and instancia["id"] in self.xor:
            uno = config[r1] == self.optimo[r1]
            dos = config[r2] == self.optimo[r2]
            if uno != dos:
                # La interacción también se somete al ruido del oráculo base: se
                # aplica como fallo determinista antes del ruido.
                return False, "familia:interaccion"
        return pasa, violo

    def precision_real(self, config):
        """Precisión sin ruido sobre todas las instancias (solo para evaluar)."""
        ruido, self.ruido = self.ruido, 0.0
        try:
            return self.evaluar(config, self.instancias, 0).precision
        finally:
            self.ruido = ruido


def vecino(config, opciones, ranuras, rng):
    """Operador de mutación: cambia una sola posición de la tupla a otra opción."""
    ranura = rng.choice([r for r in ranuras if len(opciones[r]) > 1])
    nueva = rng.choice([o for o in opciones[ranura] if o != config[ranura]])
    return {**config, ranura: nueva}


def recocido_simulado(consultor, opciones, inicial, ranuras, n=None, iteraciones=1000,
                      tau0=0.1, alfa=0.995, semilla=0):
    """Recocido simulado sobre la tupla (rol, ..., recordatorio, temperatura).

    En cada iteración se mide un vecino con n instancias y se acepta con probabilidad
    min(1, exp(Δ/τ)), con enfriamiento geométrico τ_{t+1} = α τ_t. Costo: a lo sumo
    n (L + 1) generaciones con L iteraciones; los vecinos repetidos no se cobran.
    """
    rng = random.Random(semilla)
    actual = dict(inicial)
    agotado = False
    traza = []
    try:
        a_act = consultor.medir(actual, n).precision
        mejor, a_mejor = dict(actual), a_act
        tau = tau0
        for t in range(iteraciones):
            cand = vecino(actual, opciones, ranuras, rng)
            a_c = consultor.medir(cand, n).precision
            delta = a_c - a_act
            if delta >= 0 or rng.random() < math.exp(delta / max(tau, 1e-12)):
                actual, a_act = cand, a_c
                if a_act > a_mejor:
                    mejor, a_mejor = dict(actual), a_act
            tau *= alfa
            traza.append({"t": t, "tau": tau, "actual": a_act, "mejor": a_mejor})
    except PresupuestoAgotado:
        agotado = True
    return ResultadoBusqueda("recocido_simulado", mejor, a_mejor, consultor.generaciones,
                             agotado, {"iteraciones": len(traza)})


def reparto_uniforme(pasa, configs, presupuesto, n, rng):
    """Reparto uniforme: m = floor(B/|C|) instancias por configuración (las mismas m
    instancias, elegidas al azar, para todas). Elige la de mayor precisión estimada.

    pasa(j, i) -> bool indica si la configuración j acierta la instancia i.
    Costo: |C|·m <= B generaciones.
    """
    K = len(configs)
    m = presupuesto // K
    if m < 1:
        raise ValueError("B < |C|: el reparto uniforme no alcanza una consulta por brazo")
    muestra = rng.sample(range(n), min(m, n))
    medias = [sum(pasa(j, i) for i in muestra) / len(muestra) for j in range(K)]
    mejor = max(medias)
    elegido = rng.choice([j for j in range(K) if medias[j] == mejor])
    return elegido, K * len(muestra), medias


def ucb1(pasa, configs, presupuesto, n, rng):
    """UCB1 (Auer, Cesa-Bianchi y Fischer, 2002) para repartir B consultas.

    Cada brazo es una configuración; tirar del brazo j es evaluarla en una instancia
    nueva (sin reemplazo, en orden aleatorio propio). Primero se tira una vez de cada
    brazo; después, en la ronda t, se elige el brazo con mayor índice
        x̄_j + sqrt(2 ln t / m_j).
    Recomendación final: el brazo más consultado (empates por media).
    Costo: exactamente B consultas; trabajo de CPU O(B·|C|) al recalcular índices.
    """
    K = len(configs)
    if presupuesto < K:
        raise ValueError("B < |C|: UCB1 necesita al menos una consulta por brazo")
    ordenes = [rng.sample(range(n), n) for _ in range(K)]
    m = [0] * K
    s = [0] * K

    def tirar(j):
        i = ordenes[j][m[j]]
        s[j] += pasa(j, i)
        m[j] += 1

    for j in range(K):
        tirar(j)
    t = K
    while t < presupuesto:
        t += 1
        log_t = math.log(t)
        mejor_j, mejor_idx = -1, -1.0
        for j in range(K):
            if m[j] >= n:
                continue  # su precisión ya es exacta sobre las n instancias
            idx = s[j] / m[j] + math.sqrt(2.0 * log_t / m[j])
            if idx > mejor_idx:
                mejor_j, mejor_idx = j, idx
        if mejor_j < 0:
            break
        tirar(mejor_j)
    elegido = max(range(K), key=lambda j: (m[j], s[j] / m[j]))
    return elegido, sum(m), m
