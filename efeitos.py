import os
import random
import subprocess
import sys
import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PASTA_IMAGENS = os.path.join(BASE_DIR, "imagem")
PASTA_AUDIOS = os.path.join(BASE_DIR, "audio")
SCRIPT_POPUP = os.path.join(BASE_DIR, "popup.py")

EXTENSOES_IMAGEM = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
EXTENSOES_AUDIO = (".mp3", ".wav", ".ogg")

# Mapeamento de cada gesto para:
# - arquivo: nome base do arquivo em imagem/ e audio/ (aceita qualquer extensão acima)
# - duracao: tempo do fade (imagem + áudio) em segundos (None = toca sem fadeout)
# - cor:     cor BGR do texto exibido na janela da câmera
# - imagem:  True se o gesto tem popup de imagem, False se for só áudio
# - modo:    "disparo" (toca uma vez com fade) ou "continuo" (toca enquanto mantiver o gesto)
EFEITOS_GESTOS = {
    "L":         {"arquivo": "l",         "duracao": 2.0,  "cor": (0, 255, 255),   "imagem": True,  "modo": "disparo"},
    "ARMA":      {"arquivo": "arma",      "duracao": 2.0,  "cor": (0, 128, 255),   "imagem": True,  "modo": "disparo"},
    "JOINHA":    {"arquivo": "joinha",    "duracao": 2.0,  "cor": (0, 255, 0),     "imagem": True,  "modo": "disparo"},
    "PINCA":     {"arquivo": "pinca",     "duracao": 2.0,  "cor": (255, 0, 255),   "imagem": True,  "modo": "disparo"},
    "PARE":      {"arquivo": "pare",      "duracao": 2.0,  "cor": (255, 255, 255), "imagem": False, "modo": "disparo"},
    "CINEMA":    {"arquivo": "cinema",    "duracao": 2.5,  "cor": (0, 215, 255),   "imagem": True,  "modo": "disparo"},
    "BOLSONARO": {"arquivo": ["bolso", "naro"], "duracao": None, "cor": (0, 200, 0), "imagem": False, "modo": "continuo"},
}


def _escolher_nome_arquivo(arquivo: str | list[str] | tuple[str, ...]) -> str:
    """Se receber uma lista/tupla de nomes, sorteia um com igual probabilidade."""
    if isinstance(arquivo, (list, tuple)):
        return random.choice(arquivo)
    return arquivo


def _encontrar_arquivo(pasta: str, nome_base: str, extensoes: tuple[str, ...]) -> str | None:
    """Procura <nome_base> com qualquer uma das extensões suportadas dentro da pasta."""
    for ext in extensoes:
        caminho = os.path.join(pasta, f"{nome_base}{ext}")
        if os.path.exists(caminho):
            return caminho
    return None


class GerenciadorEfeitos:
    """Dispara popups em tela cheia (com fade) e áudios (pontuais ou contínuos)."""

    def __init__(self):
        os.makedirs(PASTA_IMAGENS, exist_ok=True)
        os.makedirs(PASTA_AUDIOS, exist_ok=True)
        self._processo_popup: subprocess.Popen | None = None
        self._mixer_iniciado = False
        self._cache_sons: dict[str, pygame.mixer.Sound] = {}
        self._gesto_continuo_ativo: str | None = None
        self._som_continuo_atual: pygame.mixer.Sound | None = None
        self._precarregar_sons()

    def _garantir_mixer(self):
        if not self._mixer_iniciado:
            pygame.mixer.init()
            self._mixer_iniciado = True

    def _carregar_som(self, caminho_audio: str) -> pygame.mixer.Sound | None:
        """Carrega o áudio em memória uma única vez (evita travamentos na câmera)."""
        if caminho_audio in self._cache_sons:
            return self._cache_sons[caminho_audio]

        try:
            self._garantir_mixer()
            som = pygame.mixer.Sound(caminho_audio)
            self._cache_sons[caminho_audio] = som
            return som
        except Exception as e:
            print(f"Erro ao carregar áudio '{caminho_audio}': {e}")
            return None

    def _precarregar_sons(self):
        """Pré-carrega em RAM os áudios de gestos sem imagem para resposta instantânea."""
        for config in EFEITOS_GESTOS.values():
            if config.get("imagem", True):
                continue
            arquivos = config["arquivo"]
            if isinstance(arquivos, str):
                arquivos = [arquivos]
            for nome_base in arquivos:
                caminho = _encontrar_arquivo(PASTA_AUDIOS, nome_base, EXTENSOES_AUDIO)
                if caminho:
                    self._carregar_som(caminho)

    def popup_ativo(self) -> bool:
        return self._processo_popup is not None and self._processo_popup.poll() is None

    def gesto_continuo_ativo(self) -> str | None:
        return self._gesto_continuo_ativo

    def iniciar_continuo(self, gesto: str):
        """Inicia o áudio de um gesto contínuo (toca até acabar ou até parar_continuo)."""
        if self._gesto_continuo_ativo == gesto:
            return

        config = EFEITOS_GESTOS.get(gesto)
        if not config:
            return

        nome_base = _escolher_nome_arquivo(config["arquivo"])
        caminho_audio = _encontrar_arquivo(PASTA_AUDIOS, nome_base, EXTENSOES_AUDIO)
        if not caminho_audio:
            print(f"[Aviso] Áudio não encontrado para '{gesto}' (esperado: audio/{nome_base}.mp3/.wav)")
            return

        som = self._carregar_som(caminho_audio)
        if som:
            self.parar_continuo()
            som.set_volume(1.0)
            som.play()
            self._som_continuo_atual = som
            self._gesto_continuo_ativo = gesto

    def parar_continuo(self):
        """Interrompe imediatamente o áudio do gesto contínuo ativo."""
        if self._som_continuo_atual is not None:
            self._som_continuo_atual.stop()
            self._som_continuo_atual = None
        self._gesto_continuo_ativo = None

    def disparar(self, gesto: str):
        config = EFEITOS_GESTOS.get(gesto)
        if not config or self.popup_ativo():
            return

        if config.get("modo") == "continuo":
            self.iniciar_continuo(gesto)
            return

        nome_base = _escolher_nome_arquivo(config["arquivo"])
        duracao = config["duracao"]
        usa_imagem = config.get("imagem", True)

        caminho_img = _encontrar_arquivo(PASTA_IMAGENS, nome_base, EXTENSOES_IMAGEM) if usa_imagem else None
        caminho_audio = _encontrar_arquivo(PASTA_AUDIOS, nome_base, EXTENSOES_AUDIO)

        if not caminho_audio:
            print(f"[Aviso] Áudio não encontrado para '{gesto}' (esperado: audio/{nome_base}.mp3/.wav)")

        if usa_imagem and caminho_img:
            # Popup cuida da imagem e do áudio juntos, sincronizando o fade passo a passo
            self._processo_popup = subprocess.Popen(
                [sys.executable, SCRIPT_POPUP, caminho_img, str(duracao), "50", caminho_audio or ""]
            )
            return

        if usa_imagem and not caminho_img:
            print(f"[Aviso] Imagem não encontrada para '{gesto}' (esperado: imagem/{nome_base}.jpg/.png)")

        # Gesto apenas de áudio: toca direto do cache em RAM (sem travar a câmera)
        if caminho_audio:
            som = self._carregar_som(caminho_audio)
            if som:
                som.stop()
                som.set_volume(1.0)
                som.play()
                if duracao is not None:
                    som.fadeout(int(duracao * 1000))

    def encerrar(self):
        self.parar_continuo()
        if self.popup_ativo():
            self._processo_popup.terminate()
        if self._mixer_iniciado:
            pygame.mixer.stop()
            pygame.mixer.quit()
