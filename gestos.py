from mao import Mao

# ==============================================================================
# GESTOS DE 1 MÃO (funcionam com qualquer mão, espelhada ou não)
# ==============================================================================
def gesto_L(mao: Mao) -> bool:
    """Polegar para o lado e indicador para cima."""
    return (
        mao.dedos_abertos() == {"polegar", "indicador"}
        and mao.direcao("indicador") == "cima"
        and mao.direcao("polegar") in ("esquerda", "direita")
    )


def gesto_arma(mao: Mao) -> bool:
    """Mão deitada: indicador para o lado e polegar para cima."""
    return (
        mao.dedos_abertos() == {"polegar", "indicador"}
        and mao.direcao("indicador") in ("esquerda", "direita")
        and mao.direcao("polegar") == "cima"
    )


def gesto_joinha(mao: Mao) -> bool:
    """Apenas o polegar aberto apontando para cima."""
    return (
        mao.dedos_abertos() == {"polegar"}
        and mao.direcao("polegar") == "cima"
    )


def gesto_pinca(mao: Mao) -> bool:
    """Pontas do polegar e do indicador encostando."""
    return mao.distancia("polegar", "indicador") < 0.35


def gesto_pare(mao: Mao) -> bool:
    """Mão aberta na vertical (como um 'pare')."""
    return (
        len(mao.dedos_abertos()) == 5
        and mao.direcao("indicador") == "cima"
        and mao.direcao("medio") == "cima"
    )


# ==============================================================================
# GESTOS DE 2 MÃOS
# ==============================================================================
def _duas_palmas_para_frente(mao1: Mao, mao2: Mao) -> bool:
    """
    Verifica se as duas mãos estão com as palmas voltadas para frente.
    Com as palmas para frente, os indicadores/polegares ficam voltados para o centro:
      - Mão à esquerda da tela: base do indicador à DIREITA da base do mínimo.
      - Mão à direita da tela:  base do indicador à ESQUERDA da base do mínimo.
    """
    mao_esquerda, mao_direita = sorted([mao1, mao2], key=lambda m: m.x_pulso())
    palma_esquerda_frente = mao_esquerda.indicador_a_direita_do_minimo()
    palma_direita_frente = not mao_direita.indicador_a_direita_do_minimo()
    return palma_esquerda_frente and palma_direita_frente


def _sinal_dois(mao: Mao) -> bool:
    """Indicador e médio abertos na vertical (sinal de '2' / paz e amor)."""
    return (
        mao.dedos_abertos() == {"indicador", "medio"}
        and mao.direcao("indicador") == "cima"
        and mao.direcao("medio") == "cima"
    )


def gesto_cinema(mao1: Mao, mao2: Mao) -> bool:
    """Duas mãos abertas em posição vertical com as palmas voltadas para frente."""
    return gesto_pare(mao1) and gesto_pare(mao2) and _duas_palmas_para_frente(mao1, mao2)


def gesto_bolsonaro(mao1: Mao, mao2: Mao) -> bool:
    """Gesto '22': dois sinais de paz e amor na vertical com as palmas para frente."""
    return _sinal_dois(mao1) and _sinal_dois(mao2) and _duas_palmas_para_frente(mao1, mao2)


# ==============================================================================
# REGISTRO E DETECÇÃO
# ==============================================================================
GESTOS_DUAS_MAOS = [
    ("CINEMA", gesto_cinema),
    ("BOLSONARO", gesto_bolsonaro),
]

GESTOS_UMA_MAO = [
    ("L", gesto_L),
    ("ARMA", gesto_arma),
    ("JOINHA", gesto_joinha),
    ("PINCA", gesto_pinca),
    ("PARE", gesto_pare),
]


def detectar_gesto(maos: list[Mao]) -> str | None:
    """
    Avalia as mãos detectadas no frame e retorna o nome do gesto reconhecido, ou None.
    Gestos de duas mãos têm prioridade sobre gestos de uma mão.
    """
    if len(maos) >= 2:
        for nome, verificador in GESTOS_DUAS_MAOS:
            if verificador(maos[0], maos[1]):
                return nome

    for mao in maos:
        for nome, verificador in GESTOS_UMA_MAO:
            if verificador(mao):
                return nome

    return None