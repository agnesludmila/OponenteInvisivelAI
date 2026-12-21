"""
jogador.py — Classe do Jogador / Ogro (Integrante 1 + ajustes Integrante 2)

Responsabilidades:
  - Leitura do teclado (WASD / Setas para movimentação livre; Espaço ou J para atacar)
  - Movimentação contínua com normalização diagonal (Vector2 + delta time)
  - Colisão suave por eixos (X e Y) contra as muralhas do cenário e obstáculos (Integrante 2)
  - Controle das animações (idle, walk_front, walk_back, attack)
  - Discretização da ação atual ('CIMA', 'BAIXO', 'ESQUERDA', 'DIREITA', 'PARADO')
    para alimentar agente.observar(acao_jogador, pos_jogador) (Integrantes 4 e 5)
"""

import pygame
from config import (
    AREA_JOGAVEL,
    COOLDOWN_ATAQUE,
    COR_DEBUG_ATAQUE,
    COR_DEBUG_HITBOX,
    POSICAO_INICIAL_JOGADOR,
    VELOCIDADE_JOGADOR,
)
from animacoes import carregar_animacoes_ogro


class Jogador:
    """Representa o personagem controlável (Ogro inspirado no Shrek)."""

    def __init__(self, x=None, y=None):
        pos_x, pos_y = POSICAO_INICIAL_JOGADOR
        if x is not None:
            pos_x = x
        if y is not None:
            pos_y = y

        self.animacoes = carregar_animacoes_ogro(escala=1.0)

        # Posição precisa em ponto flutuante (centro da hitbox dos pés)
        self.pos = pygame.math.Vector2(float(pos_x), float(pos_y))
        self.direcao = pygame.math.Vector2(0, 0)
        self.ultima_direcao = pygame.math.Vector2(0, 1)  # Começa olhando para frente
        self.velocidade = VELOCIDADE_JOGADOR

        # Hitbox nos pés (visão top-down 3/4: evita colisão artificial com a cabeça)
        self.hitbox = pygame.Rect(0, 0, 38, 24)
        self.hitbox.center = (int(self.pos.x), int(self.pos.y))

        # Estado de orientação e combate
        self.olhando_esquerda = False
        self.atacando = False
        self.timer_cooldown_ataque = 0.0

        # Começa sem espada: só ataca após coletar no mapa (cenario.py)
        self.tem_espada = False

        # Sombra oval sutil sob os pés do ogro (pré-renderizada uma única vez)
        self._sombra = pygame.Surface((46, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(self._sombra, (10, 12, 14, 115), (0, 0, 46, 16))

    @property
    def rect(self):
        return self.hitbox

    @property
    def posicao(self):
        return (self.hitbox.centerx, self.hitbox.centery)

    @property
    def acao_discreta(self):
        if self.direcao.length_squared() == 0:
            return "PARADO"
        if abs(self.direcao.x) > abs(self.direcao.y):
            return "DIREITA" if self.direcao.x > 0 else "ESQUERDA"
        return "BAIXO" if self.direcao.y > 0 else "CIMA"

    @property
    def hitbox_ataque(self):
        if not self.atacando:
            return None
        indice = self.animacoes.animacao_ativa.indice_atual
        if indice not in (1, 2, 3):
            return None

        largura_golpe = 92
        altura_golpe = 78
        desloc_x = int(self.ultima_direcao.x * 36)
        desloc_y = int(self.ultima_direcao.y * 30)
        rect_ataque = pygame.Rect(0, 0, largura_golpe, altura_golpe)
        rect_ataque.center = (
            self.hitbox.centerx + desloc_x,
            self.hitbox.centery - 10 + desloc_y,
        )
        return rect_ataque

    def pegar_espada(self):
        """Chamado quando o jogador coleta a espada no mapa."""
        self.tem_espada = True

    def resetar(self, x=None, y=None, tem_espada=False):
        """Reinicia posição e estado do jogador ao recomeçar a partida."""
        pos_x, pos_y = POSICAO_INICIAL_JOGADOR
        if x is not None:
            pos_x = x
        if y is not None:
            pos_y = y
        self.pos.update(float(pos_x), float(pos_y))
        self.hitbox.center = (int(self.pos.x), int(self.pos.y))
        self.direcao.update(0, 0)
        self.ultima_direcao.update(0, 1)
        self.olhando_esquerda = False
        self.atacando = False
        self.timer_cooldown_ataque = 0.0
        self.tem_espada = tem_espada
        self.animacoes.definir_estado("idle", reiniciar=True)

    def iniciar_ataque(self):
        """Dispara a animação de ataque com espada se o jogador possuir a espada e sem cooldown."""
        if not self.tem_espada or self.atacando or self.timer_cooldown_ataque > 0:
            return False
        self.atacando = True
        self.timer_cooldown_ataque = COOLDOWN_ATAQUE
        self.animacoes.definir_estado("attack", reiniciar=True)
        return True

    def _ler_direcao_teclado(self, teclas):
        dx = 0
        dy = 0
        if teclas[pygame.K_a] or teclas[pygame.K_LEFT]:
            dx -= 1
        if teclas[pygame.K_d] or teclas[pygame.K_RIGHT]:
            dx += 1
        if teclas[pygame.K_w] or teclas[pygame.K_UP]:
            dy -= 1
        if teclas[pygame.K_s] or teclas[pygame.K_DOWN]:
            dy += 1

        self.direcao.update(dx, dy)
        if self.direcao.length_squared() > 0:
            self.direcao = self.direcao.normalize()
            self.ultima_direcao = self.direcao.copy()
            if dx < 0:
                self.olhando_esquerda = True
            elif dx > 0:
                self.olhando_esquerda = False

    def _mover_e_colidir(self, dt, obstaculos):
        fator_vel = 0.45 if self.atacando else 1.0
        passo_x = self.direcao.x * self.velocidade * fator_vel * dt
        passo_y = self.direcao.y * self.velocidade * fator_vel * dt

        # 1) Eixo X
        self.pos.x += passo_x
        self.hitbox.centerx = int(round(self.pos.x))

        if self.hitbox.left < AREA_JOGAVEL.left:
            self.hitbox.left = AREA_JOGAVEL.left
            self.pos.x = float(self.hitbox.centerx)
        elif self.hitbox.right > AREA_JOGAVEL.right:
            self.hitbox.right = AREA_JOGAVEL.right
            self.pos.x = float(self.hitbox.centerx)

        for obs in obstaculos:
            if self.hitbox.colliderect(obs):
                if passo_x > 0:
                    self.hitbox.right = obs.left
                elif passo_x < 0:
                    self.hitbox.left = obs.right
                self.pos.x = float(self.hitbox.centerx)

        # 2) Eixo Y
        self.pos.y += passo_y
        self.hitbox.centery = int(round(self.pos.y))

        if self.hitbox.top < AREA_JOGAVEL.top:
            self.hitbox.top = AREA_JOGAVEL.top
            self.pos.y = float(self.hitbox.centery)
        elif self.hitbox.bottom > AREA_JOGAVEL.bottom:
            self.hitbox.bottom = AREA_JOGAVEL.bottom
            self.pos.y = float(self.hitbox.centery)

        for obs in obstaculos:
            if self.hitbox.colliderect(obs):
                if passo_y > 0:
                    self.hitbox.bottom = obs.top
                elif passo_y < 0:
                    self.hitbox.top = obs.bottom
                self.pos.y = float(self.hitbox.centery)

    def _atualizar_animacao(self, dt):
        if self.atacando:
            self.animacoes.atualizar(dt)
            if self.animacoes.terminou:
                self.atacando = False
            else:
                return

        if self.direcao.length_squared() > 0:
            if self.direcao.y < -0.1:
                self.animacoes.definir_estado("walk_back")
            else:
                self.animacoes.definir_estado("walk_front")
        else:
            self.animacoes.definir_estado("idle")

        self.animacoes.atualizar(dt)

    def atualizar(self, dt, teclas, obstaculos=None):
        if obstaculos is None:
            obstaculos = []

        if self.timer_cooldown_ataque > 0:
            self.timer_cooldown_ataque = max(0.0, self.timer_cooldown_ataque - dt)

        self._ler_direcao_teclado(teclas)
        self._mover_e_colidir(dt, obstaculos)
        self._atualizar_animacao(dt)

    def desenhar(self, tela, debug=False):
        sombra_rect = self._sombra.get_rect(
            center=(self.hitbox.centerx, self.hitbox.bottom - 3)
        )
        tela.blit(self._sombra, sombra_rect)

        virar = self.olhando_esquerda and self.animacoes.estado_atual != "walk_back"
        sprite = self.animacoes.imagem_atual(virar_horizontal=virar)
        sprite_rect = sprite.get_rect(
            midbottom=(self.hitbox.centerx, self.hitbox.bottom + 9)
        )
        tela.blit(sprite, sprite_rect)

        if debug:
            pygame.draw.rect(tela, COR_DEBUG_HITBOX, self.hitbox, 2)
            golpe = self.hitbox_ataque
            if golpe is not None:
                pygame.draw.rect(tela, COR_DEBUG_ATAQUE, golpe, 2)
