"""
fogo.py — Projétil Bola de Fogo do Dragão (Integrante 3)

Responsabilidades:
  - Voar em linha reta na direção do disparo
  - Sumir ao bater nas muralhas ou nas colunas
  - Ter uma hitbox para a colisão com o jogador
"""

import pygame
from config import AREA_JOGAVEL, COR_VERMELHO_DRAGAO
from animacoes import Animacao, ControladorAnimacoes, carregar_sequencia_frames

VELOCIDADE_FOGO = 360.0  # pixels por segundo
ALTURA_VOO = 34  # px: desenha a bola acima da hitbox (altura da boca do dragão)

# Os frames são carregados só uma vez e compartilhados por todas as bolas de fogo
_frames_fogo = None


def _criar_animacao_fogo():
    global _frames_fogo
    if _frames_fogo is None:
        _frames_fogo = carregar_sequencia_frames("efeitos", "fireball", 4, escala=1.0)
    return ControladorAnimacoes(
        {"voando": Animacao(_frames_fogo, fps=12.0, loop=True)},
        estado_inicial="voando",
    )


class ProjetilFogo:
    """Uma bola de fogo disparada pelo Dragão."""

    def __init__(self, x, y, direcao):
        self.pos = pygame.math.Vector2(float(x), float(y))
        self.direcao = pygame.math.Vector2(direcao)
        if self.direcao.length_squared() > 0:
            self.direcao = self.direcao.normalize()
        else:
            self.direcao.update(0, 1)

        self.velocidade = VELOCIDADE_FOGO
        self.animacoes = _criar_animacao_fogo()

        # Hitbox no "chão", na mesma altura das hitboxes dos pés dos personagens
        self.hitbox = pygame.Rect(0, 0, 22, 18)
        self.hitbox.center = (int(self.pos.x), int(self.pos.y))
        self.ativo = True

    def atualizar(self, dt, obstaculos):
        if not self.ativo:
            return

        self.pos += self.direcao * self.velocidade * dt
        self.hitbox.center = (int(round(self.pos.x)), int(round(self.pos.y)))
        self.animacoes.atualizar(dt)

        # Some ao sair da área jogável ou bater em uma coluna
        if not AREA_JOGAVEL.colliderect(self.hitbox):
            self.ativo = False
            return
        for obs in obstaculos:
            if self.hitbox.colliderect(obs):
                self.ativo = False
                return

    def coletar_desenhos(self, debug=False):
        def _desenhar(tela):
            img = self.animacoes.imagem_atual()
            tela.blit(
                img,
                img.get_rect(
                    center=(self.hitbox.centerx, self.hitbox.centery - ALTURA_VOO)
                ),
            )
            if debug:
                pygame.draw.rect(tela, COR_VERMELHO_DRAGAO, self.hitbox, 1)

        return [(self.hitbox.bottom, _desenhar)]
