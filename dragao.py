"""
dragao.py — Corpo e ações do NPC / Dragão (Integrante 3)

Responsabilidades:
- Movimentação do Dragão pelo mapa (livre, com delta time)
- Colisão com as muralhas (AREA_JOGAVEL) e com as colunas (obstáculos)
- Ataque: disparo de bolas de fogo (fogo.py) com cooldown
- Execução dos comandos recebidos da IA:
        dragao.atualizar(dt, alvo, obstaculos)
    onde `alvo` pode ser:
- uma direção: "CIMA", "BAIXO", "ESQUERDA", "DIREITA" ou "PARADO"
- um ponto-alvo: (x, y)
- None (fica parado)
    e dragao.atacar(alvo) dispara fogo na direção/ponto indicado.
"""

import pygame
from config import AREA_JOGAVEL, COR_VERMELHO_DRAGAO, LARGURA_TELA
from animacoes import carregar_animacoes_dragao
from fogo import ProjetilFogo

# ==============================================================================
# PARÂMETROS DO DRAGÃO (o Integrante 5 pode calibrar aqui)
# ==============================================================================
VELOCIDADE_DRAGAO = 180.0  # pixels por segundo
POSICAO_INICIAL_DRAGAO = (LARGURA_TELA - 150, 180)
DISTANCIA_CHEGOU = 6  # px: perto disso, considera que chegou no ponto-alvo
COOLDOWN_FOGO = 1.2  # segundos entre um disparo e outro
FRAME_DISPARO = 2  # frame da animação em que o fogo sai da boca
VIDA_MAX_DRAGAO = 3
TEMPO_ATORDOADO = 0.65  # segundos parado ao levar golpe
TEMPO_INVULNERABILIDADE = 1.60  # segundos invulnerável para se reposicionar

# Converte a direção em texto (contrato da IA) em vetor
DIRECOES = {
    "CIMA": (0, -1),
    "BAIXO": (0, 1),
    "ESQUERDA": (-1, 0),
    "DIREITA": (1, 0),
    "PARADO": (0, 0),
}


class Dragao:
    """NPC controlado pela IA: anda, colide e cospe fogo."""

    def __init__(self, x=None, y=None):
        pos_x, pos_y = POSICAO_INICIAL_DRAGAO
        if x is not None:
            pos_x = x
        if y is not None:
            pos_y = y

        self.animacoes = carregar_animacoes_dragao(escala=1.0)

        # Posição precisa (centro da hitbox dos pés)
        self.pos = pygame.math.Vector2(float(pos_x), float(pos_y))
        self.direcao = pygame.math.Vector2(0, 0)
        self.ultima_direcao = pygame.math.Vector2(0, 1)  # começa olhando para baixo
        self.velocidade = VELOCIDADE_DRAGAO

        # Hitbox nos pés (o dragão é maior que o ogro)
        self.hitbox = pygame.Rect(0, 0, 56, 30)
        self.hitbox.center = (int(self.pos.x), int(self.pos.y))

        # Ataque de fogo
        self.projeteis = []
        self.atacando = False
        self.timer_cooldown = 0.0
        self._direcao_tiro = pygame.math.Vector2(0, 1)
        self._ja_disparou = False

        # Estado de combate / derrota
        self.vida_max = VIDA_MAX_DRAGAO
        self.vida = VIDA_MAX_DRAGAO
        self.derrotado = False
        self.timer_atordoamento = 0.0
        self.timer_invulnerabilidade = 0.0

        # Sombra no chão
        self._sombra = pygame.Surface((76, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(self._sombra, (10, 12, 14, 125), (0, 0, 76, 22))

    # --------------------------------------------------------------------------
    # Propriedades úteis para a IA e para o main.py
    # --------------------------------------------------------------------------
    @property
    def rect(self):
        return self.hitbox

    @property
    def posicao(self):
        return (self.hitbox.centerx, self.hitbox.centery)

    @property
    def atordoado(self):
        return self.timer_atordoamento > 0

    @property
    def invulneravel(self):
        return self.timer_invulnerabilidade > 0

    def receber_dano(self, pos_atacante=None):
        """Aplica 1 de dano ao Dragão, ativa atordoamento e invulnerabilidade."""
        if self.derrotado or self.invulneravel:
            return False

        self.vida = max(0, self.vida - 1)
        self.atacando = False
        self._ja_disparou = False
        self.direcao.update(0, 0)

        # Leve recuo ao ser atingido
        if pos_atacante is not None:
            empurrao = self.pos - pygame.math.Vector2(
                float(pos_atacante[0]), float(pos_atacante[1])
            )
            if empurrao.length_squared() > 0:
                empurrao = empurrao.normalize() * 18
                self.pos += empurrao
                self.hitbox.center = (int(round(self.pos.x)), int(round(self.pos.y)))
                self.hitbox.clamp_ip(AREA_JOGAVEL)
                self.pos.update(float(self.hitbox.centerx), float(self.hitbox.centery))

        if self.vida == 0:
            self.derrotado = True
            self.timer_atordoamento = 0.0
            self.timer_invulnerabilidade = 0.0
            self.projeteis.clear()
            self.animacoes.definir_estado("idle", reiniciar=True)
        else:
            self.timer_atordoamento = TEMPO_ATORDOADO
            self.timer_invulnerabilidade = TEMPO_INVULNERABILIDADE
            self.animacoes.definir_estado("idle", reiniciar=True)

        return True

    # --------------------------------------------------------------------------
    # Comandos
    # --------------------------------------------------------------------------
    def _interpretar_alvo(self, alvo):
        """Transforma o comando da IA (texto ou ponto) em um vetor de direção."""
        if alvo is None:
            self.direcao.update(0, 0)
            return

        # Caso 1: direção em texto ("CIMA", "BAIXO"...)
        if isinstance(alvo, str):
            dx, dy = DIRECOES.get(alvo.upper(), (0, 0))
            self.direcao.update(dx, dy)

        # Caso 2: ponto-alvo (x, y)
        else:
            destino = pygame.math.Vector2(float(alvo[0]), float(alvo[1]))
            diferenca = destino - self.pos
            if diferenca.length() <= DISTANCIA_CHEGOU:
                self.direcao.update(0, 0)
            else:
                self.direcao = diferenca.normalize()

        if self.direcao.length_squared() > 0:
            self.ultima_direcao = self.direcao.copy()

    def atacar(self, alvo):
        if (
            self.derrotado
            or self.atordoado
            or self.atacando
            or self.timer_cooldown > 0
            or alvo is None
        ):
            return False

        if isinstance(alvo, str):
            direcao = pygame.math.Vector2(DIRECOES.get(alvo.upper(), (0, 0)))
        else:
            direcao = pygame.math.Vector2(float(alvo[0]), float(alvo[1])) - self.pos

        if direcao.length_squared() == 0:
            direcao = self.ultima_direcao.copy()

        self._direcao_tiro = direcao.normalize()
        self.ultima_direcao = self._direcao_tiro.copy()
        self.atacando = True
        self._ja_disparou = False
        self.timer_cooldown = COOLDOWN_FOGO
        self.animacoes.definir_estado("attack_fire", reiniciar=True)
        return True

    def _disparar_fogo(self):
        """Cria a bola de fogo um pouco à frente do dragão."""
        saida = self.pos + self._direcao_tiro * 30
        self.projeteis.append(ProjetilFogo(saida.x, saida.y, self._direcao_tiro))

    def _atualizar_ataque(self, dt):
        """Enquanto ataca, o dragão fica parado e solta o fogo no frame certo."""
        self.animacoes.atualizar(dt)
        if (
            not self._ja_disparou
            and self.animacoes.animacao_ativa.indice_atual >= FRAME_DISPARO
        ):
            self._disparar_fogo()
            self._ja_disparou = True
        if self.animacoes.terminou:
            self.atacando = False
            self.animacoes.definir_estado("idle", reiniciar=True)

    def _atualizar_projeteis(self, dt, obstaculos):
        for fogo in self.projeteis:
            fogo.atualizar(dt, obstaculos)
        self.projeteis = [fogo for fogo in self.projeteis if fogo.ativo]

    def acertou(self, hitbox_jogador):
        """Dragão derrotado ou atordoado não causa dano por contato."""
        if self.derrotado:
            return False
        if not self.atordoado and self.hitbox.colliderect(hitbox_jogador):
            return True
        for fogo in self.projeteis:
            if fogo.hitbox.colliderect(hitbox_jogador):
                fogo.ativo = False
                return True
        return False

    def _mover_e_colidir(self, dt, obstaculos):
        passo_x = self.direcao.x * self.velocidade * dt
        passo_y = self.direcao.y * self.velocidade * dt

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
        if self.direcao.length_squared() > 0:
            if self.direcao.y < -0.1:
                self.animacoes.definir_estado("walk_back")
            else:
                self.animacoes.definir_estado("walk_front")
        else:
            self.animacoes.definir_estado("idle")
        self.animacoes.atualizar(dt)

    def atualizar(self, dt, alvo=None, obstaculos=None):
        if obstaculos is None:
            obstaculos = []

        # Se foi derrotado, permanece imóvel onde caiu
        if self.derrotado:
            self.direcao.update(0, 0)
            self.atacando = False
            return

        if self.timer_cooldown > 0:
            self.timer_cooldown = max(0.0, self.timer_cooldown - dt)
        if self.timer_invulnerabilidade > 0:
            self.timer_invulnerabilidade = max(0.0, self.timer_invulnerabilidade - dt)

        # Durante o atordoamento, fica parado sem agir
        if self.timer_atordoamento > 0:
            self.timer_atordoamento = max(0.0, self.timer_atordoamento - dt)
            self.direcao.update(0, 0)
            self._atualizar_projeteis(dt, obstaculos)
            return

        if self.atacando:
            self.direcao.update(0, 0)
            self._atualizar_ataque(dt)
        else:
            self._interpretar_alvo(alvo)
            self._mover_e_colidir(dt, obstaculos)
            self._atualizar_animacao(dt)

        self._atualizar_projeteis(dt, obstaculos)

    def resetar(self):
        self.pos.update(*POSICAO_INICIAL_DRAGAO)
        self.hitbox.center = (int(self.pos.x), int(self.pos.y))
        self.direcao.update(0, 0)
        self.ultima_direcao.update(0, 1)
        self.projeteis.clear()
        self.atacando = False
        self.timer_cooldown = 0.0
        self._ja_disparou = False
        self.vida = self.vida_max
        self.derrotado = False
        self.timer_atordoamento = 0.0
        self.timer_invulnerabilidade = 0.0
        self.animacoes.definir_estado("idle", reiniciar=True)

    def coletar_desenhos(self, debug=False):
        def _desenhar(tela):
            # Efeito visual de piscar durante a janela de invulnerabilidade
            if (
                self.invulneravel
                and not self.derrotado
                and (pygame.time.get_ticks() // 90) % 2 == 0
            ):
                img = self.animacoes.imagem_atual().copy()
                img.set_alpha(130)
            elif self.derrotado:
                img = self.animacoes.imagem_atual().copy()
                img.set_alpha(150)
            else:
                img = self.animacoes.imagem_atual()

            tela.blit(
                self._sombra,
                self._sombra.get_rect(
                    center=(self.hitbox.centerx, self.hitbox.bottom - 4)
                ),
            )
            tela.blit(
                img,
                img.get_rect(midbottom=(self.hitbox.centerx, self.hitbox.bottom + 10)),
            )

            if debug:
                pygame.draw.rect(tela, COR_VERMELHO_DRAGAO, self.hitbox, 2)

        itens = [(self.hitbox.bottom, _desenhar)]
        for fogo in self.projeteis:
            itens.extend(fogo.coletar_desenhos(debug))
        return itens
