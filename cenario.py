"""
cenario.py — Mapa, itens e gerenciamento de estados (Integrante 2)

Responsabilidades:
  - Construir o layout da fase (obstáculos/colunas dentro da AREA_JOGAVEL)
  - Posicionar e gerenciar a coleta da espada (habilita o ataque do jogador)
  - Posicionar a Fiona e verificar a condição de vitória
  - Gerenciar regras de derrota (gancho para Dragão/projéteis) e reinício rápido
"""

import pygame
from animacoes import (
    carregar_animacoes_espada,
    carregar_animacoes_fiona,
    carregar_imagem,
)
from config import AREA_JOGAVEL, LARGURA_TELA, POSICAO_INICIAL_JOGADOR


class GerenciadorCenario:
    """Controla obstáculos, objetivos (espada e Fiona), estados e reinício."""

    def __init__(self, pos_espada=(175, 420), pos_fiona=(LARGURA_TELA // 2, 165)):
        self.pos_espada = pos_espada
        self.pos_fiona = pos_fiona

        self.anim_espada = carregar_animacoes_espada(escala=1.0)
        self.anim_fiona = carregar_animacoes_fiona(escala=1.0)

        # Sprite opcional das colunas do cenário
        try:
            self.sprite_coluna = carregar_imagem(
                "cenario/coluna.png", com_transparencia=True
            )
        except FileNotFoundError:
            self.sprite_coluna = None

        # Sombra oval sutil sob itens/personagens do cenário
        self._sombra_pequena = pygame.Surface((40, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(self._sombra_pequena, (10, 12, 14, 110), (0, 0, 40, 14))

        # Obstáculos/colunas e hitboxes de interação
        self.obstaculos = self._criar_colunas()

        self.hitbox_espada = pygame.Rect(0, 0, 36, 36)
        self.hitbox_espada.center = self.pos_espada

        self.hitbox_fiona = pygame.Rect(0, 0, 44, 34)
        self.hitbox_fiona.center = self.pos_fiona

        # Estado da partida e mensagens temporárias
        self.espada_coletada = False
        self.estado_partida = "JOGANDO"  # "JOGANDO", "VENCEU", "PERDEU"
        self.motivo_fim = ""
        self.mensagem_feedback = ""
        self.timer_feedback = 0.0

    def _criar_colunas(self):
        """Cria colunas espaçadas sem bloquear spawn inicial, espada ou Fiona."""
        coords = [
            (255, 250),
            (769, 250),
            (360, 390),
            (664, 390),
        ]
        rects = []
        for cx, cy in coords:
            r = pygame.Rect(0, 0, 46, 32)
            r.center = (cx, cy)
            if AREA_JOGAVEL.contains(r):
                rects.append(r)
        return rects

    def definir_feedback(self, texto, duracao=1.8):
        """Exibe um aviso curto na tela (ex.: falta de espada ou coleta)."""
        self.mensagem_feedback = texto
        self.timer_feedback = duracao

    def resetar(self, jogador):
        """Reinício rápido da partida: devolve espada, reseta jogador e estados."""
        self.espada_coletada = False
        self.estado_partida = "JOGANDO"
        self.motivo_fim = ""
        self.mensagem_feedback = ""
        self.timer_feedback = 0.0

        self.anim_espada.definir_estado("idle", reiniciar=True)
        self.anim_fiona.definir_estado("idle", reiniciar=True)

        # Jogador inicia sem espada para exigir a coleta no mapa
        jogador.resetar(
            x=POSICAO_INICIAL_JOGADOR[0],
            y=POSICAO_INICIAL_JOGADOR[1],
            tem_espada=False,
        )

    def atualizar(
        self,
        dt,
        jogador,
        colisao_perigo=False,
        motivo_perigo="Atingido pelo Dragão",
        dragao_derrotado=False,
    ):
        """Atualiza animações dos objetivos, coleta da espada e condições de fim."""
        if self.timer_feedback > 0:
            self.timer_feedback = max(0.0, self.timer_feedback - dt)
            if self.timer_feedback == 0:
                self.mensagem_feedback = ""

        if self.estado_partida != "JOGANDO":
            return

        self.anim_espada.atualizar(dt)
        self.anim_fiona.atualizar(dt)

        # 1) Coleta da espada -> libera ataque do jogador
        if not self.espada_coletada and jogador.hitbox.colliderect(self.hitbox_espada):
            self.espada_coletada = True
            jogador.pegar_espada()
            self.definir_feedback("Espada coletada! Derrote o Dragão!", duracao=2.2)

        # 2) Vitória ao alcançar a Fiona (exige espada coletada E Dragão derrotado)
        if jogador.hitbox.colliderect(self.hitbox_fiona):
            if self.espada_coletada and dragao_derrotado:
                self.estado_partida = "VENCEU"
                self.motivo_fim = "Você derrotou o Dragão e resgatou a Fiona!"
                return
            elif not self.espada_coletada:
                self.definir_feedback("Pegue a espada primeiro!", duracao=1.5)
            else:
                self.definir_feedback(
                    "Derrote o Dragão antes de resgatar a Fiona!", duracao=1.5
                )

        # 3) Derrota
        if colisao_perigo:
            self.estado_partida = "PERDEU"
            self.motivo_fim = motivo_perigo

    def coletar_desenhos(self):
        """Retorna tuplas (y_ordenacao, funcao_desenho) para ordenação top-down 3/4."""
        itens = []

        for obs in self.obstaculos:

            def _draw_col(tela, rect=obs):
                if self.sprite_coluna is not None:
                    img_rect = self.sprite_coluna.get_rect(
                        midbottom=(rect.centerx, rect.bottom + 8)
                    )
                    tela.blit(self.sprite_coluna, img_rect)
                else:
                    pygame.draw.rect(tela, (95, 92, 105), rect)

            itens.append((obs.bottom, _draw_col))

        def _draw_fiona(tela):
            tela.blit(
                self._sombra_pequena,
                self._sombra_pequena.get_rect(
                    center=(self.pos_fiona[0], self.pos_fiona[1] + 2)
                ),
            )
            img = self.anim_fiona.imagem_atual()
            tela.blit(
                img, img.get_rect(midbottom=(self.pos_fiona[0], self.pos_fiona[1] + 10))
            )

        itens.append((self.pos_fiona[1], _draw_fiona))

        if not self.espada_coletada:

            def _draw_espada(tela):
                tela.blit(
                    self._sombra_pequena,
                    self._sombra_pequena.get_rect(
                        center=(self.pos_espada[0], self.pos_espada[1] + 16)
                    ),
                )
                img = self.anim_espada.imagem_atual()
                tela.blit(
                    img,
                    img.get_rect(center=(self.pos_espada[0], self.pos_espada[1] - 12)),
                )

            itens.append((self.pos_espada[1], _draw_espada))

        return itens
