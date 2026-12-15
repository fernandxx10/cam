import sys
import tkinter as tk
from PIL import Image, ImageTk
import pygame


def fade_image_popup(
    image_path: str,
    duration_seconds: float = 2.0,
    steps: int = 50,
    audio_path: str | None = None,
):
    """
    Exibe uma imagem em tela cheia com fade out sincronizado com o fade out do áudio.
    """
    audio_ativo = False
    if audio_path:
        try:
            pygame.mixer.init()
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.set_volume(1.0)
            audio_ativo = True
        except Exception as e:
            print(f"Erro ao carregar áudio '{audio_path}': {e}")

    root = tk.Tk()
    root.attributes("-fullscreen", True)
    alpha_inicial = 0.85
    root.attributes("-alpha", alpha_inicial)
    root.overrideredirect(True)
    root.attributes("-topmost", True)

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    def encerrar():
        if audio_ativo:
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        root.destroy()

    try:
        img = Image.open(image_path)
        img_width, img_height = img.size

        ratio = min(screen_width / img_width, screen_height / img_height)
        new_width = int(img_width * ratio)
        new_height = int(img_height * ratio)

        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        photo_img = ImageTk.PhotoImage(img)

        label = tk.Label(root, image=photo_img, bg="black")
        label.pack(expand=True, fill="both")
        label.image = photo_img

        fade_delay_ms = max(1, int((duration_seconds * 1000) / steps))

        if audio_ativo:
            pygame.mixer.music.play()

        def perform_fade(passo_atual: int):
            if passo_atual < steps:
                progresso = max(0.0, 1.0 - (passo_atual / steps))
                root.attributes("-alpha", alpha_inicial * progresso)
                if audio_ativo:
                    pygame.mixer.music.set_volume(progresso)
                root.after(fade_delay_ms, lambda: perform_fade(passo_atual + 1))
            else:
                encerrar()

        perform_fade(0)

    except FileNotFoundError:
        print(f"Erro: imagem '{image_path}' não encontrada.")
        encerrar()
        return
    except Exception as e:
        print(f"Erro ao exibir popup: {e}")
        encerrar()
        return

    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python popup.py <caminho_da_imagem> [duracao_segundos] [passos] [caminho_do_audio]")
        sys.exit(1)

    caminho_img = sys.argv[1]
    duracao = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    passos = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    caminho_audio = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else None
    fade_image_popup(caminho_img, duration_seconds=duracao, steps=passos, audio_path=caminho_audio)