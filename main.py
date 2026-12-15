import os
import time
import urllib.request
import cv2
import mediapipe as mp
from mao import Mao
from gestos import detectar_gesto
from efeitos import EFEITOS_GESTOS, GerenciadorEfeitos

# ==============================================================================
# 1. CONFIGURAÇÕES DE DETECÇÃO
# ==============================================================================
# Tempo (em segundos) mantendo o gesto antes de disparar o popup/áudio.
# Evita disparos acidentais (ex.: ao levantar as duas mãos para DUAS_MAOS_ABERTAS).
TEMPO_CONFIRMACAO = 0.1

# Intervalo mínimo (em segundos) entre um disparo e o próximo.
COOLDOWN_SEGUNDOS = 1.0

# Tolerância (em segundos) para não cortar áudio contínuo se a câmera piscar 1-2 frames.
TOLERANCIA_CONTINUO = 0.25

# ==============================================================================
# 2. INICIALIZAÇÃO DO MEDIAPIPE (Tasks API - 2 MÃOS) E DO DROIDCAM
# ==============================================================================
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

if not os.path.exists(MODEL_PATH):
    print("Baixando modelo hand_landmarker.task...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)

mp_draw = mp.tasks.vision.drawing_utils
HAND_CONNECTIONS = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS

options = mp.tasks.vision.HandLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=mp.tasks.vision.RunningMode.VIDEO,
    num_hands=2,
    min_hand_detection_confidence=0.7,
    min_hand_presence_confidence=0.7,
    min_tracking_confidence=0.7,
)
hands = mp.tasks.vision.HandLandmarker.create_from_options(options)
efeitos = GerenciadorEfeitos()

# DROIDCAM: Use 0 (ou 1/2) se estiver conectado via DroidCam Client no PC
# cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
# Ou use o IP direto do Wi-Fi:
cap = cv2.VideoCapture("http://192.168.100.10:4747/video")

# ==============================================================================
# 3. LOOP PRINCIPAL
# ==============================================================================
JANELA = "Detector de Gestos"
timestamp_ms = 0

gesto_atual = None
inicio_gesto = 0.0
ultimo_disparo = 0.0
ja_disparou_este_gesto = False
ultimo_visto_continuo = 0.0

while True:
    ret, frame = cap.read()
    if not ret:
        print("Não foi possível capturar o vídeo. Verifique o DroidCam.")
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    timestamp_ms = max(timestamp_ms + 1, int(time.monotonic() * 1000))
    resultados = hands.detect_for_video(mp_image, timestamp_ms)

    maos: list[Mao] = []
    if resultados.hand_landmarks:
        for hand_landmarks in resultados.hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, HAND_CONNECTIONS)
            maos.append(Mao(hand_landmarks, w, h))

    gesto = detectar_gesto(maos)
    agora = time.monotonic()

    # Controle de gestos contínuos (ex.: BOLSONARO):
    # toca enquanto o gesto é mantido e interrompe se parar de fazê-lo.
    continuo_ativo = efeitos.gesto_continuo_ativo()
    if continuo_ativo:
        if gesto == continuo_ativo:
            ultimo_visto_continuo = agora
        elif (agora - ultimo_visto_continuo) >= TOLERANCIA_CONTINUO:
            efeitos.parar_continuo()

    if gesto != gesto_atual:
        gesto_atual = gesto
        inicio_gesto = agora
        ja_disparou_este_gesto = False

    if gesto:
        config = EFEITOS_GESTOS.get(gesto, {})
        cor = config.get("cor", (255, 255, 255))
        cv2.putText(frame, f"{gesto}!", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.5, cor, 4)

        tempo_mantido = agora - inicio_gesto
        modo = config.get("modo", "disparo")

        if modo == "continuo":
            if efeitos.gesto_continuo_ativo() != gesto and tempo_mantido >= TEMPO_CONFIRMACAO:
                efeitos.iniciar_continuo(gesto)
                ultimo_visto_continuo = agora
        else:
            em_cooldown = (agora - ultimo_disparo) < COOLDOWN_SEGUNDOS
            if not ja_disparou_este_gesto and not em_cooldown and tempo_mantido >= TEMPO_CONFIRMACAO:
                efeitos.disparar(gesto)
                ultimo_disparo = agora
                ja_disparou_este_gesto = True

    cv2.imshow(JANELA, frame)

    # Encerra ao pressionar 'q', ESC ou clicar no 'X' da janela
    tecla = cv2.waitKey(1) & 0xFF
    if tecla in (ord("q"), ord("Q"), 27) or cv2.getWindowProperty(JANELA, cv2.WND_PROP_VISIBLE) < 1:
        break

efeitos.encerrar()
hands.close()
cap.release()
cv2.destroyAllWindows()