"""
tela_inicial.py — Tela Inicial (Menu) em Pixel Art (Integrante 1)

Exibe o cenário pixel art de abertura inspirado no universo do ogro e do castelo
do dragão, com o título do jogo, botão PLAY interativo (hover + clique ou ENTER/ESPAÇO)
e mini-preview animado do Ogro e da Espada.
"""

import math
import pygame
from config import (
    ALTURA_TELA,
    COR_BRANCO,
    COR_DOURADO,
    COR_PRETO,
    COR_VERDE_OGRO,
    LARGURA_TELA,
)
from animacoes import (
    carregar_animacoes_espada,
    carregar_animacoes_ogro,
    carregar_imagem,
)


def _desenhar_texto_contorno(tela, fonte, texto, cor_texto, cor_contorno, centro, espessura=3):
    """Renderiza texto com contorno pixelado grosso para alta legibilidade sobre artes."""
    surf_contorno = fonte.render(texto, False, cor_contorno)
    surf_texto = fonte.render(texto, False, cor_texto)

    for dx in range(-espessura, espessura + 1):
        for dy in range(-espessura, espessura + 1):
            if dx == 0 and dy == 0:
                continue
            if abs(dx) + abs(dy) <= espessura + 1:
                rect = surf_contorno.get_rect(center=(centro[0] + dx, centro[1] + dy))
                tela.blit(surf_contorno, rect)

    rect_principal = surf_texto.get_rect(center=centro)
    tela.blit(surf_texto, rect_principal)


class TelaInicial:
    """Controla a renderização e interação da tela de menu inicial."""

    def __init__(self):
        self.fundo = carregar_imagem("ui/tela_inicial.png", tamanho=(LARGURA_TELA, ALTURA_TELA), com_transparencia=False)
        self.btn_play = carregar_imagem("ui/btn_play.png", com_transparencia=True)
        self.btn_play_hover = carregar_imagem("ui/btn_play_hover.png", com_transparencia=True)

        self.btn_rect_base = self.btn_play.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA - 118))
        self.btn_rect = self.btn_rect_base.copy()
        self.mouse_sobre_botao = False
        self.tempo = 0.0

        # Miniaturas animadas decorativas na tela inicial
        self.anim_ogro = carregar_animacoes_ogro(escala=1.25)
        self.anim_espada = carregar_animacoes_espada(escala=1.15)

        # Fontes pixel-friendly (usa fonte monoespaçada/bold do sistema)
        self.fonte_titulo = pygame.font.SysFont("consolas", 52, bold=True)
        self.fonte_subtitulo = pygame.font.SysFont("consolas", 22, bold=True)
        self.fonte_dica = pygame.font.SysFont("consolas", 16, bold=True)

        # Faixa sutil inferior para legibilidade das instruções
        self._faixa_rodape = pygame.Surface((LARGURA_TELA, 34), pygame.SRCALPHA)
        self._faixa_rodape.fill((12, 10, 18, 170))

    def processar_evento(self, evento):
        """
        Retorna True se o jogador clicou em PLAY ou apertou ENTER / ESPAÇO.
        """
        if evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                return True
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.btn_rect.collidepoint(evento.pos):
                return True
        return False

    def atualizar(self, dt):
        self.tempo += dt
        self.anim_ogro.atualizar(dt)
        self.anim_espada.atualizar(dt)

        pos_mouse = pygame.mouse.get_pos()
        self.mouse_sobre_botao = self.btn_rect_base.collidepoint(pos_mouse)

        # Flutuação suave no botão PLAY
        flutuacao = int(round(math.sin(self.tempo * 3.2) * (3 if self.mouse_sobre_botao else 2)))
        self.btn_rect = self.btn_rect_base.move(0, flutuacao)

    def desenhar(self, tela):
        # 1. Fundo pixel art da tela inicial
        tela.blit(self.fundo, (0, 0))

        # 2. Título épico na parte superior limpa do céu
        _desenhar_texto_contorno(
            tela,
            self.fonte_titulo,
            "OPONENTE INVISÍVEL",
            COR_DOURADO,
            COR_PRETO,
            (LARGURA_TELA // 2, 76),
            espessura=4,
        )
        _desenhar_texto_contorno(
            tela,
            self.fonte_subtitulo,
            "Resgate no Castelo do Dragão",
            COR_VERDE_OGRO,
            COR_PRETO,
            (LARGURA_TELA // 2, 122),
            espessura=2,
        )

        # 3. Ogro e Espada animados nas laterais da ponte (dando vida ao menu)
        sprite_ogro = self.anim_ogro.imagem_atual()
        tela.blit(sprite_ogro, sprite_ogro.get_rect(midbottom=(LARGURA_TELA // 2 - 205, ALTURA_TELA - 66)))

        sprite_espada = self.anim_espada.imagem_atual()
        tela.blit(sprite_espada, sprite_espada.get_rect(center=(LARGURA_TELA // 2 + 200, ALTURA_TELA - 118)))

        # 4. Botão PLAY interativo
        img_botao = self.btn_play_hover if self.mouse_sobre_botao else self.btn_play
        tela.blit(img_botao, self.btn_rect)

        # 5. Barra discreta de controles no rodapé
        tela.blit(self._faixa_rodape, (0, ALTURA_TELA - 34))
        dica = "Clique em PLAY ou pressione ENTER  |  WASD / Setas: Mover  |  Espaço: Atacar"
        surf_dica = self.fonte_dica.render(dica, True, COR_BRANCO)
        tela.blit(surf_dica, surf_dica.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA - 17)))
