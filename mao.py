import math

# Índices dos 21 landmarks do MediaPipe Hands:
# 0 = Pulso
# Polegar:   base=2, meio=3, ponta=4
# Indicador: base=5, meio=6, ponta=8
# Médio:     base=9, meio=10, ponta=12
# Anelar:    base=13, meio=14, ponta=16
# Mínimo:    base=17, meio=18, ponta=20

PULSO = 0
BASE_INDICADOR = 5
BASE_MEDIO = 9
BASE_MINIMO = 17

DEDOS = {
    "polegar":   {"base": 2,  "meio": 3,  "ponta": 4},
    "indicador": {"base": 5,  "meio": 6,  "ponta": 8},
    "medio":     {"base": 9,  "meio": 10, "ponta": 12},
    "anelar":    {"base": 13, "meio": 14, "ponta": 16},
    "minimo":    {"base": 17, "meio": 18, "ponta": 20},
}


class Mao:
    """Wrapper legível para os 21 landmarks de uma mão detectada pelo MediaPipe."""

    def __init__(self, landmarks, largura_frame: int, altura_frame: int):
        self.lm = landmarks
        self.largura = largura_frame
        self.altura = altura_frame
        self._abertos_cache = None

    def _dist_pontos(self, idx_a: int, idx_b: int) -> float:
        a, b = self.lm[idx_a], self.lm[idx_b]
        return math.hypot(a.x - b.x, a.y - b.y)

    def _tamanho_palma(self) -> float:
        """Distância do pulso até a base do dedo médio (escala de referência)."""
        return max(self._dist_pontos(PULSO, BASE_MEDIO), 1e-6)

    def dedo_aberto(self, dedo: str) -> bool:
        """Retorna True se o dedo estiver esticado (independe de mão esquerda/direita ou rotação)."""
        pontos = DEDOS[dedo]
        if dedo == "polegar":
            # Polegar aberto: ponta mais longe da base do mindinho do que a articulação do meio
            return self._dist_pontos(pontos["ponta"], BASE_MINIMO) > self._dist_pontos(
                pontos["meio"], BASE_MINIMO
            )

        # Outros dedos: ponta mais longe do pulso do que a articulação do meio
        return self._dist_pontos(pontos["ponta"], PULSO) > self._dist_pontos(
            pontos["meio"], PULSO
        )

    def dedos_abertos(self) -> set[str]:
        """Retorna o conjunto com os nomes dos dedos abertos (ex.: {'polegar', 'indicador'})."""
        if self._abertos_cache is None:
            self._abertos_cache = {dedo for dedo in DEDOS if self.dedo_aberto(dedo)}
        return self._abertos_cache

    def direcao(self, dedo: str) -> str:
        """Retorna para onde o dedo aponta na tela: 'cima', 'baixo', 'esquerda' ou 'direita'."""
        pontos = DEDOS[dedo]
        base = self.lm[pontos["base"]]
        ponta = self.lm[pontos["ponta"]]

        dx = ponta.x - base.x
        dy = ponta.y - base.y  # No OpenCV, Y cresce para baixo

        if abs(dy) > abs(dx):
            return "cima" if dy < 0 else "baixo"
        return "direita" if dx > 0 else "esquerda"

    def distancia(self, dedo_a: str, dedo_b: str) -> float:
        """
        Distância entre as pontas de dois dedos, normalizada pelo tamanho da palma.
        Valores típicos: < 0.35 indica pontas encostando (ex.: gesto de pinça).
        """
        ponta_a = DEDOS[dedo_a]["ponta"]
        ponta_b = DEDOS[dedo_b]["ponta"]
        return self._dist_pontos(ponta_a, ponta_b) / self._tamanho_palma()

    def posicao_ponta(self, dedo: str) -> tuple[int, int]:
        """Retorna as coordenadas (x, y) em pixels da ponta do dedo na imagem."""
        ponta = self.lm[DEDOS[dedo]["ponta"]]
        return int(ponta.x * self.largura), int(ponta.y * self.altura)

    def x_pulso(self) -> float:
        """Posição horizontal normalizada do pulso (0.0 = esquerda, 1.0 = direita)."""
        return self.lm[PULSO].x

    def indicador_a_direita_do_minimo(self) -> bool:
        """True quando a base do indicador está à direita da base do mínimo na imagem."""
        return self.lm[BASE_INDICADOR].x > self.lm[BASE_MINIMO].x
