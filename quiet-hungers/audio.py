import os

import pygame

import settings

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# Относительная громкость треков (выравнивает их по силе звука); итог = gain * общая громкость
TRACK_GAIN = {"menu.ogg": 0.6, "game.ogg": 1.0}

_current = None


def refresh_volume():
    """Применяет громкость из настроек к играющему треку."""
    gain = TRACK_GAIN.get(_current, 1.0)
    try:
        pygame.mixer.music.set_volume(gain * settings.volume)
    except pygame.error:
        pass


def play_music(name, fade_ms=1000):
    """Запускает трек из assets/ по кругу. Если он уже играет, ничего не делает."""
    global _current
    if name == _current:
        return
    path = os.path.join(ASSET_DIR, name)
    if not os.path.exists(path):
        print(f"Музыка не найдена: {path}")
        return
    try:
        pygame.mixer.music.load(path)
        _current = name
        refresh_volume()
        pygame.mixer.music.play(-1, fade_ms=fade_ms)
    except pygame.error as e:
        print(f"Не удалось запустить музыку: {e}")
