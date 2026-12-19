"""
main.py — Loop Principal do Jogo (Integrante 1 + integração Integrante 2)

Projeto: Oponente Invisível — NPC Adaptativo com Dedução de Intenções (UEPB / IA)

O que já está pronto neste arquivo base (Integrante 1 + Integrante 2):
  - Configuração da janela Pygame (1024x576, 60 FPS estáveis com delta time)
  - Tela inicial em pixel art com botão PLAY
  - Loop principal com máquina de estados ('MENU' -> 'JOGANDO') e estados da partida
    ('JOGANDO', 'VENCEU', 'PERDEU') com reinício rápido pela tecla R
  - Jogador (Ogro) com movimentação livre, bloqueio de ataque sem espada e colisões
  - Sistema de animações já carregado para TODA a equipe (Ogro, Dragão, Fiona, Espada e Fogo)
  - Ganchos comentados nos pontos exatos para os Integrantes 3, 4 e 5 plugarem seus módulos

Controles atuais:
  - WASD ou Setas : Mover o Ogro livremente
  - Espaço ou J   : Atacar com a espada (requer espada coletada)
  - R             : Reinício rápido da partida
  - P             : Mostrar/ocultar preview animado do Dragão e fogo
  - F3            : Mostrar/ocultar caixas de colisão (debug)
  - ESC           : Voltar ao menu inicial (ou sair no menu)
"""

import sys
import pygame

from config import (
    ALTURA_TELA,
    AREA_JOGAVEL,
    COR_BRANCO,
    COR_DEBUG_PAREDE,
    COR_DOURADO,
    COR_PRETO,
    COR_VERDE_OGRO,
    COR_VERMELHO_DRAGAO,
    FPS,
    INTERVALO_OBSERVACAO_IA,
    LARGURA_TELA,
    MOSTRAR_PREVIEW_ENTIDADES,
    TITULO_JANELA,
)
from animacoes import (
    carregar_animacoes_dragao,
    carregar_animacoes_espada,
    carregar_animacoes_fiona,
    carregar_animacoes_fogo,
    carregar_imagem,
)
from cenario import GerenciadorCenario
from dragao import Dragao
from jogador import Jogador
from tela_inicial import TelaInicial


class PreviewEntidadesEquipe:
    """
    VITRINE DE APOIO PARA OS INTEGRANTES 2 e 3:
    Mantém animadas na arena referências do Dragão e da bola de fogo
    enquanto o módulo dedicado do NPC não é conectado.
    """

    def __init__(self):
        self.anim_fiona = carregar_animacoes_fiona(escala=1.0)
        self.anim_espada = carregar_animacoes_espada(escala=1.0)
        self.anim_dragao = carregar_animacoes_dragao(escala=1.0)
        self.anim_fogo = carregar_animacoes_fogo(escala=1.0)

        # Posições ilustrativas na arena
        self.pos_fiona = (LARGURA_TELA // 2, 165)
        self.pos_espada = (175, 420)
        self.pos_dragao = (LARGURA_TELA - 210, 260)

        # Alternância demonstrativa do dragão (idle <-> attack_fire)
        self._timer_demo_dragao = 0.0
        self._fogo_ativo = False
        self._fogo_pos = pygame.math.Vector2(self.pos_dragao[0], self.pos_dragao[1] + 24)

        # Sombras no chão
        self._sombra_pequena = pygame.Surface((40, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(self._sombra_pequena, (10, 12, 14, 110), (0, 0, 40, 14))

        self._sombra_dragao = pygame.Surface((76, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(self._sombra_dragao, (10, 12, 14, 125), (0, 0, 76, 22))

    def atualizar(self, dt):
        self.anim_fiona.atualizar(dt)
        self.anim_espada.atualizar(dt)
        self.anim_dragao.atualizar(dt)

        # Demonstração periódica do ataque de fogo do Dragão (a cada 3 segundos)
        self._timer_demo_dragao += dt
        if self.anim_dragao.estado_atual == "idle" and self._timer_demo_dragao >= 3.0:
            self.anim_dragao.definir_estado("attack_fire", reiniciar=True)
            self._timer_demo_dragao = 0.0
            self._fogo_ativo = True
            self._fogo_pos.update(self.pos_dragao[0], self.pos_dragao[1] + 28)
        elif self.anim_dragao.estado_atual == "attack_fire" and self.anim_dragao.terminou:
            self.anim_dragao.definir_estado("idle", reiniciar=True)

        if self._fogo_ativo:
            self.anim_fogo.atualizar(dt)
            self._fogo_pos.y += 220.0 * dt
            if self._fogo_pos.y > AREA_JOGAVEL.bottom - 10:
                self._fogo_ativo = False

    def coletar_desenhos(self):
        """
        Retorna uma lista de tuplas (y_ordenacao, funcao_desenho) para desenhar
        tudo com profundidade top-down 3/4 correta em relação ao Jogador.
        """
        itens = []

        # Dragão
        def desenhar_dragao(tela):
            tela.blit(self._sombra_dragao, self._sombra_dragao.get_rect(center=(self.pos_dragao[0], self.pos_dragao[1] + 4)))
            img = self.anim_dragao.imagem_atual()
            tela.blit(img, img.get_rect(midbottom=(self.pos_dragao[0], self.pos_dragao[1] + 14)))

        itens.append((self.pos_dragao[1], desenhar_dragao))

        # Bola de fogo (quando disparada na demonstração)
        if self._fogo_ativo:
            def desenhar_fogo(tela):
                img = self.anim_fogo.imagem_atual()
                tela.blit(img, img.get_rect(center=(int(self._fogo_pos.x), int(self._fogo_pos.y))))

            itens.append((int(self._fogo_pos.y), desenhar_fogo))

        return itens


def desenhar_barra_status(tela, fonte, fps_atual, jogador, cenario, mostrar_preview, modo_debug):
    """HUD minimalista provisório do Integrante 1 (Integrante 5 substituirá pelo HUD completo)."""
    barra = pygame.Surface((LARGURA_TELA, 28), pygame.SRCALPHA)
    barra.fill((14, 12, 20, 175))
    tela.blit(barra, (0, 0))

    espada_txt = "SIM" if jogador.tem_espada else "NAO"
    preview_txt = "ON" if mostrar_preview else "OFF"
    debug_txt = "ON" if modo_debug else "OFF"
    texto = (
        f"FPS: {fps_atual:4.0f}  |  "
        f"Espada: {espada_txt:<3}  |  "
        f"Ação IA: {jogador.acao_discreta:<8}  |  "
        f"Pos: {jogador.posicao}  |  "
        f"[Espaço] Atacar  [R] Reiniciar  [P] Preview:{preview_txt}  [F3] Debug:{debug_txt}  [ESC] Menu"
    )
    surf = fonte.render(texto, True, COR_BRANCO)
    tela.blit(surf, (12, 6))

    if cenario.mensagem_feedback:
        msg_surf = fonte.render(cenario.mensagem_feedback, True, COR_DOURADO)
        caixa = pygame.Surface((msg_surf.get_width() + 24, 30), pygame.SRCALPHA)
        caixa.fill((14, 12, 20, 210))
        rect = caixa.get_rect(center=(LARGURA_TELA // 2, 54))
        tela.blit(caixa, rect)
        tela.blit(msg_surf, msg_surf.get_rect(center=rect.center))


def desenhar_overlay_fim(tela, fonte_titulo, fonte_sub, cenario):
    """Desenha o aviso de vitória ou derrota com instrução de reinício rápido."""
    sombra = pygame.Surface((LARGURA_TELA, ALTURA_TELA), pygame.SRCALPHA)
    sombra.fill((10, 8, 14, 175))
    tela.blit(sombra, (0, 0))

    venceu = cenario.estado_partida == "VENCEU"
    titulo = "VITÓRIA!" if venceu else "DERROTA!"
    cor_titulo = COR_VERDE_OGRO if venceu else COR_VERMELHO_DRAGAO

    surf_t = fonte_titulo.render(titulo, True, cor_titulo)
    surf_m = fonte_sub.render(cenario.motivo_fim, True, COR_BRANCO)
    surf_r = fonte_sub.render("Pressione [R] para reiniciar rápido  |  [ESC] para o menu", True, COR_DOURADO)

    tela.blit(surf_t, surf_t.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 - 50)))
    tela.blit(surf_m, surf_m.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 + 6)))
    tela.blit(surf_r, surf_r.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 + 54)))


def main():
    pygame.init()
    pygame.display.set_caption(TITULO_JANELA)

    tela = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
    relogio = pygame.time.Clock()

    # Define o sprite do Ogro como ícone da janela
    try:
        icone = carregar_imagem("ogre/idle/ogre_idle_1.png", com_transparencia=True)
        pygame.display.set_icon(icone)
    except FileNotFoundError:
        pass

    fonte_hud = pygame.font.SysFont("consolas", 14, bold=True)
    fonte_fim_titulo = pygame.font.SysFont("consolas", 54, bold=True)
    fonte_fim_sub = pygame.font.SysFont("consolas", 20, bold=True)

    # Recursos principais
    tela_inicial = TelaInicial()
    fundo_arena = carregar_imagem("cenario/arena_fundo.png", tamanho=(LARGURA_TELA, ALTURA_TELA), com_transparencia=False)
    jogador = Jogador()
    cenario = GerenciadorCenario()
    preview_equipe = PreviewEntidadesEquipe()

    # ==========================================================================
    # GANCHOS DE INTEGRAÇÃO PARA OS PRÓXIMOS INTEGRANTES
    # ==========================================================================
    # [Integrante 2] Obstáculos, espada, Fiona e estados gerenciados por `cenario`
    obstaculos = cenario.obstaculos

    # [Integrante 3] Instância do Dragão (NPC)
    dragao = Dragao()
    DISTANCIA_ATAQUE_PROVISORIA = 260  # px: provisório até a IA decidir quando atacar

    # [Integrante 4 e 5] Instância do Agente Inteligente (agente_ia.py)
    # from agente_ia import AgenteIA
    # agente_ia = AgenteIA()
    agente_ia = None
    timer_observacao_ia = 0.0
    ultima_acao_ia = "PARADO"

    # Estado atual da máquina de estados ('MENU', 'JOGANDO')
    estado_jogo = "MENU"
    mostrar_preview = MOSTRAR_PREVIEW_ENTIDADES
    modo_debug = False
    rodando = True

    def tentar_atacar():
        """Valida se o jogador tem a espada antes de disparar o ataque."""
        if not jogador.tem_espada:
            cenario.definir_feedback("Pegue a espada primeiro para atacar!", duracao=1.6)
            return
        jogador.iniciar_ataque()

    # ==========================================================================
    # LOOP PRINCIPAL (60 FPS)
    # ==========================================================================
    while rodando:
        # Delta time limitado a 0.05s para evitar saltos de física se a janela travar/arrastar
        dt = min(relogio.tick(FPS) / 1000.0, 0.05)

        # ------------------------------------------------------------------
        # 1. PROCESSAMENTO DE EVENTOS
        # ------------------------------------------------------------------
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                rodando = False
                break

            if estado_jogo == "MENU":
                if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                    rodando = False
                    break
                if tela_inicial.processar_evento(evento):
                    cenario.resetar(jogador)
                    dragao.resetar()
                    estado_jogo = "JOGANDO"

            elif estado_jogo == "JOGANDO":
                if evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        estado_jogo = "MENU"
                    elif evento.key == pygame.K_r:
                        cenario.resetar(jogador)
                        dragao.resetar()
                    elif evento.key in (pygame.K_SPACE, pygame.K_j) and cenario.estado_partida == "JOGANDO":
                        tentar_atacar()
                    elif evento.key == pygame.K_p:
                        mostrar_preview = not mostrar_preview
                    elif evento.key == pygame.K_F3:
                        modo_debug = not modo_debug
                elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and cenario.estado_partida == "JOGANDO":
                    tentar_atacar()

        if not rodando:
            break

        # ------------------------------------------------------------------
        # 2. ATUALIZAÇÃO DE LÓGICA
        # ------------------------------------------------------------------
        if estado_jogo == "MENU":
            tela_inicial.atualizar(dt)

        elif estado_jogo == "JOGANDO":
            if cenario.estado_partida == "JOGANDO":
                teclas = pygame.key.get_pressed()
                jogador.atualizar(dt, teclas, obstaculos=obstaculos)
                cenario.atualizar(dt, jogador, colisao_perigo=dragao.acertou(jogador.hitbox))

                if mostrar_preview:
                    preview_equipe.atualizar(dt)

                # [Contrato de Integração da IA — Integrantes 4 e 5]
                timer_observacao_ia += dt
                acao_atual = jogador.acao_discreta
                if acao_atual != ultima_acao_ia or timer_observacao_ia >= INTERVALO_OBSERVACAO_IA:
                    if agente_ia is not None:
                        agente_ia.observar(acao_atual, jogador.posicao)
                    ultima_acao_ia = acao_atual
                    timer_observacao_ia = 0.0

                # [Integrante 3] Dragão: usa a IA quando ela existir;
                # até lá, comportamento provisório (persegue e cospe fogo de perto)
                if agente_ia is not None:
                    alvo_dragao = agente_ia.decidir(dragao.posicao, jogador.posicao)
                else:
                    alvo_dragao = jogador.posicao

                distancia = pygame.math.Vector2(jogador.posicao).distance_to(dragao.posicao)
                if distancia < DISTANCIA_ATAQUE_PROVISORIA:
                    dragao.atacar(jogador.posicao)

                dragao.atualizar(dt, alvo_dragao, obstaculos)
            else:
                cenario.atualizar(dt, jogador)

        # ------------------------------------------------------------------
        # 3. RENDERIZAÇÃO
        # ------------------------------------------------------------------
        if estado_jogo == "MENU":
            tela_inicial.desenhar(tela)

        elif estado_jogo == "JOGANDO":
            tela.blit(fundo_arena, (0, 0))

            # Ordenação por Y (visão top-down 3/4: quem está mais abaixo aparece na frente)
            fila_desenho = [(jogador.hitbox.bottom, lambda s: jogador.desenhar(s, debug=modo_debug))]
            fila_desenho.extend(cenario.coletar_desenhos())
            fila_desenho.extend(dragao.coletar_desenhos(debug=modo_debug))
            if mostrar_preview:
                fila_desenho.extend(preview_equipe.coletar_desenhos())

            fila_desenho.sort(key=lambda item: item[0])
            for _, fn_desenhar in fila_desenho:
                fn_desenhar(tela)

            # Debug visual das paredes/limites jogáveis (tecla F3)
            if modo_debug:
                pygame.draw.rect(tela, COR_DEBUG_PAREDE, AREA_JOGAVEL, 2)
                for obs in obstaculos:
                    pygame.draw.rect(tela, COR_DOURADO, obs, 2)
                if not cenario.espada_coletada:
                    pygame.draw.rect(tela, COR_DOURADO, cenario.hitbox_espada, 1)
                pygame.draw.rect(tela, COR_VERDE_OGRO, cenario.hitbox_fiona, 1)

            desenhar_barra_status(tela, fonte_hud, relogio.get_fps(), jogador, cenario, mostrar_preview, modo_debug)

            if cenario.estado_partida in ("VENCEU", "PERDEU"):
                desenhar_overlay_fim(tela, fonte_fim_titulo, fonte_fim_sub, cenario)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()