"""
animacoes.py — Carregador e Controlador de Animações em Pixel Art

"""

import os
import pygame
from config import PASTA_IMAGENS


def carregar_imagem(caminho_relativo, tamanho=None, com_transparencia=True):
    caminho_completo = os.path.join(PASTA_IMAGENS, *caminho_relativo.replace("\\", "/").split("/"))
    if not os.path.isfile(caminho_completo):
        raise FileNotFoundError(f"Imagem não encontrada: {caminho_completo}")

    superficie = pygame.image.load(caminho_completo)
    if pygame.display.get_surface() is not None:
        superficie = superficie.convert_alpha() if com_transparencia else superficie.convert()

    if tamanho is not None:
        superficie = pygame.transform.scale(superficie, tamanho)
    return superficie


def carregar_sequencia_frames(subpasta, prefixo, quantidade=4, escala=1.0):
    frames = []
    for i in range(1, quantidade + 1):
        caminho = os.path.join(subpasta, f"{prefixo}_{i}.png")
        img = carregar_imagem(caminho, com_transparencia=True)
        if escala != 1.0:
            nova_largura = max(1, int(round(img.get_width() * escala)))
            nova_altura = max(1, int(round(img.get_height() * escala)))
            # pygame.transform.scale mantém a nitidez de pixel art (nearest-neighbor)
            img = pygame.transform.scale(img, (nova_largura, nova_altura))
        frames.append(img)
    return frames


class Animacao:
    """Controla a reprodução de uma única animação quadro a quadro."""

    def __init__(self, frames, fps=8.0, loop=True):
        if not frames:
            raise ValueError("A animação precisa receber pelo menos 1 frame.")
        self.frames = frames
        self.frames_espelhados = [pygame.transform.flip(f, True, False) for f in frames]
        self.fps = fps
        self.loop = loop
        self.tempo_acumulado = 0.0
        self.indice_atual = 0
        self.terminou = False

    def resetar(self):
        """Volta a animação para o primeiro frame."""
        self.tempo_acumulado = 0.0
        self.indice_atual = 0
        self.terminou = False

    def atualizar(self, dt):
        """Avança a animação com base no tempo decorrido `dt` (em segundos)."""
        if self.terminou or self.fps <= 0 or len(self.frames) <= 1:
            return

        duracao_frame = 1.0 / self.fps
        self.tempo_acumulado += dt

        while self.tempo_acumulado >= duracao_frame:
            self.tempo_acumulado -= duracao_frame
            if self.indice_atual + 1 < len(self.frames):
                self.indice_atual += 1
            elif self.loop:
                self.indice_atual = 0
            else:
                self.indice_atual = len(self.frames) - 1
                self.terminou = True
                break

    def frame_atual(self, virar_horizontal=False):
        """Retorna a pygame.Surface do frame atual (normal ou espelhado horizontalmente)."""
        if virar_horizontal:
            return self.frames_espelhados[self.indice_atual]
        return self.frames[self.indice_atual]


class ControladorAnimacoes:
    def __init__(self, animacoes_dict, estado_inicial="idle"):
        self.animacoes = animacoes_dict
        self.estado_atual = estado_inicial
        if estado_inicial not in self.animacoes:
            raise KeyError(f"Estado inicial '{estado_inicial}' não existe nas animações.")

    def definir_estado(self, novo_estado, reiniciar=False):
        """Troca o estado da animação (só reinicia se o estado mudar ou reiniciar=True)."""
        if novo_estado not in self.animacoes:
            raise KeyError(f"Estado de animação inválido: '{novo_estado}'")
        if novo_estado != self.estado_atual or reiniciar:
            self.estado_atual = novo_estado
            self.animacoes[self.estado_atual].resetar()

    def atualizar(self, dt):
        """Atualiza o timer da animação ativa."""
        self.animacoes[self.estado_atual].atualizar(dt)

    def imagem_atual(self, virar_horizontal=False):
        """Retorna a imagem (Surface) atual pronta para desenhar com tela.blit()."""
        return self.animacoes[self.estado_atual].frame_atual(virar_horizontal=virar_horizontal)

    @property
    def animacao_ativa(self):
        return self.animacoes[self.estado_atual]

    @property
    def terminou(self):
        """True quando uma animação sem loop (ex.: ataque) chega ao último frame."""
        return self.animacoes[self.estado_atual].terminou


# ==============================================================================
# FÁBRICAS PRONTAS PARA TODOS OS PERSONAGENS E ITENS DO JOGO
# ==============================================================================

def carregar_animacoes_ogro(escala=1.0):
    return ControladorAnimacoes(
        {
            "idle": Animacao(carregar_sequencia_frames("ogre/idle", "ogre_idle", 4, escala), fps=5.5, loop=True),
            "walk_front": Animacao(carregar_sequencia_frames("ogre/walk_front", "ogre_walk_front", 4, escala), fps=9.0, loop=True),
            "walk_back": Animacao(carregar_sequencia_frames("ogre/walk_back", "ogre_walk_back", 4, escala), fps=9.0, loop=True),
            "attack": Animacao(carregar_sequencia_frames("ogre/attack", "ogre_attack", 4, escala), fps=12.0, loop=False),
        },
        estado_inicial="idle",
    )


def carregar_animacoes_dragao(escala=1.0):
    return ControladorAnimacoes(
        {
            "idle": Animacao(carregar_sequencia_frames("dragon/idle", "dragon_idle", 4, escala), fps=6.0, loop=True),
            "walk_front": Animacao(carregar_sequencia_frames("dragon/walk_front", "dragon_walk_front", 4, escala), fps=8.0, loop=True),
            "walk_back": Animacao(carregar_sequencia_frames("dragon/walk_back", "dragon_walk_back", 4, escala), fps=8.0, loop=True),
            "attack_fire": Animacao(carregar_sequencia_frames("dragon/attack_fire", "dragon_attack_fire", 4, escala), fps=8.5, loop=False),
        },
        estado_inicial="idle",
    )


def carregar_animacoes_fiona(escala=1.0):
    return ControladorAnimacoes(
        {
            "idle": Animacao(carregar_sequencia_frames("princess/idle", "princess_idle", 4, escala), fps=5.0, loop=True),
        },
        estado_inicial="idle",
    )


def carregar_animacoes_espada(escala=1.0):
    return ControladorAnimacoes(
        {
            "idle": Animacao(carregar_sequencia_frames("sword/idle", "sword_idle", 4, escala), fps=6.5, loop=True),
        },
        estado_inicial="idle",
    )


def carregar_animacoes_fogo(escala=1.0):
    return ControladorAnimacoes(
        {
            "voando": Animacao(carregar_sequencia_frames("efeitos", "fireball", 4, escala), fps=12.0, loop=True),
        },
        estado_inicial="voando",
    )
