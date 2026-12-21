"""
main.py — Loop Principal Integrado (Integrantes 1 a 5)

Projeto: Oponente Invisível — NPC Adaptativo com Dedução de Intenções (UEPB / IA)
"""

import sys
import pygame

from config import (
    ALTURA_TELA,
    AREA_JOGAVEL,
    COR_BRANCO,
    COR_DEBUG_PAREDE,
    COR_DOURADO,
    COR_VERDE_OGRO,
    COR_VERMELHO_DRAGAO,
    FPS,
    IA_JANELA_MEMORIA,
    IA_MARGEM_ERRO,
    IA_PASSO_PROJECAO,
    IA_RAIO_ATAQUE,
    IA_TAXA_EXPLORACAO,
    INTERVALO_DECISAO_IA,
    INTERVALO_OBSERVACAO_IA,
    LARGURA_TELA,
    PAREDE_BASE,
    PAREDE_DIREITA,
    PAREDE_ESQUERDA,
    PAREDE_TOPO,
    TITULO_JANELA,
)
from agente_ia import AgenteIA
from animacoes import carregar_imagem
from cenario import GerenciadorCenario
from dragao import Dragao
from jogador import Jogador
from tela_inicial import TelaInicial


def desenhar_hud(
    tela,
    fonte,
    fonte_alerta,
    fps_atual,
    jogador,
    cenario,
    dragao,
    decisao_ia,
    modo_debug,
):
    """HUD completo do Integrante 5 com métricas da IA e alertas de combate."""
    # Barra superior escura semitransparente
    barra = pygame.Surface((LARGURA_TELA, 48), pygame.SRCALPHA)
    barra.fill((14, 12, 20, 195))
    tela.blit(barra, (0, 0))
    pygame.draw.line(tela, (90, 74, 52), (0, 48), (LARGURA_TELA, 48), 1)

    # Linha 1: Status do jogo e controles
    espada_txt = "SIM" if jogador.tem_espada else "NÃO"
    cor_espada = COR_VERDE_OGRO if jogador.tem_espada else COR_BRANCO
    debug_txt = "ON" if modo_debug else "OFF"

    lbl_fps = fonte.render(f"FPS: {fps_atual:3.0f}  |", True, COR_BRANCO)
    lbl_espada = fonte.render(f"Espada: {espada_txt}  |", True, cor_espada)
    status_dragao = (
        "DERROTADO" if dragao.derrotado else f"{dragao.vida}/{dragao.vida_max}"
    )
    cor_dragao = COR_VERDE_OGRO if dragao.derrotado else COR_VERMELHO_DRAGAO
    lbl_dragao = fonte.render(f"Dragão: {status_dragao}", True, cor_dragao)
    lbl_controles = fonte.render(
        f"[Espaço] Atacar   [R] Reiniciar   [F3] Debug:{debug_txt}   [ESC] Menu",
        True,
        (205, 200, 190),
    )

    tela.blit(lbl_fps, (12, 6))
    tela.blit(lbl_espada, (12 + lbl_fps.get_width() + 10, 6))
    tela.blit(lbl_dragao, (12 + lbl_fps.get_width() + lbl_espada.get_width() + 20, 6))
    tela.blit(lbl_controles, (LARGURA_TELA - lbl_controles.get_width() - 12, 6))

    # Linha 2: Métricas do Agente IA
    if decisao_ia:
        plano = decisao_ia.get("plano", "PATRULHAR")
        intencao = decisao_ia.get("intencao_prevista", "PARADO")
        confianca = decisao_ia.get("confianca", 0.0) * 100.0
        taxa = decisao_ia.get("taxa_acerto", 0.0) * 100.0
        texto_ia = (
            f"IA Plano: {plano:<11} | "
            f"Prevê: {intencao:<8} ({confianca:4.1f}%) | "
            f"Taxa de Acerto: {taxa:4.1f}%"
        )
    else:
        texto_ia = (
            "IA Plano: INICIANDO   | Prevê: ---      ( 0.0%) | Taxa de Acerto:  0.0%"
        )

    surf_ia = fonte.render(texto_ia, True, COR_DOURADO)
    tela.blit(surf_ia, (12, 26))

    # Aviso de ataque iminente / Dragão cuspindo fogo
    alerta_ataque = dragao.atacando or (decisao_ia and decisao_ia.get("deve_atacar"))
    if (
        alerta_ataque
        and cenario.estado_partida == "JOGANDO"
        and not dragao.derrotado
        and not dragao.atordoado
    ):
        pulso = (pygame.time.get_ticks() // 160) % 2 == 0
        cor_fundo = (170, 32, 28, 225) if pulso else (120, 24, 24, 190)
        aviso_surf = fonte_alerta.render("⚠ ATAQUE DE FOGO!", True, COR_BRANCO)
        caixa_aviso = pygame.Surface((aviso_surf.get_width() + 20, 26), pygame.SRCALPHA)
        caixa_aviso.fill(cor_fundo)
        pygame.draw.rect(caixa_aviso, COR_VERMELHO_DRAGAO, caixa_aviso.get_rect(), 1)
        rect_aviso = caixa_aviso.get_rect(topright=(LARGURA_TELA - 12, 24))
        tela.blit(caixa_aviso, rect_aviso)
        tela.blit(aviso_surf, aviso_surf.get_rect(center=rect_aviso.center))

    # Mensagens temporárias do cenário (ex.: coleta de espada / sem espada)
    if cenario.mensagem_feedback:
        msg_surf = fonte.render(cenario.mensagem_feedback, True, COR_DOURADO)
        caixa = pygame.Surface((msg_surf.get_width() + 24, 28), pygame.SRCALPHA)
        caixa.fill((14, 12, 20, 215))
        pygame.draw.rect(caixa, COR_DOURADO, caixa.get_rect(), 1)
        rect = caixa.get_rect(center=(LARGURA_TELA // 2, 70))
        tela.blit(caixa, rect)
        tela.blit(msg_surf, msg_surf.get_rect(center=rect.center))


def desenhar_overlay_fim(tela, fonte_titulo, fonte_sub, cenario, agente_ia):
    """Desenha o aviso de vitória/derrota e o resumo da taxa de acerto da IA."""
    sombra = pygame.Surface((LARGURA_TELA, ALTURA_TELA), pygame.SRCALPHA)
    sombra.fill((10, 8, 14, 180))
    tela.blit(sombra, (0, 0))

    venceu = cenario.estado_partida == "VENCEU"
    titulo = "VITÓRIA!" if venceu else "DERROTA!"
    cor_titulo = COR_VERDE_OGRO if venceu else COR_VERMELHO_DRAGAO

    taxa_final = agente_ia.taxa_acerto() * 100.0
    resumo_ia = f"Desempenho da IA — Acerto: {taxa_final:.1f}% ({agente_ia.acertos}/{agente_ia.avaliacoes} previsões)"

    surf_t = fonte_titulo.render(titulo, True, cor_titulo)
    surf_m = fonte_sub.render(cenario.motivo_fim, True, COR_BRANCO)
    surf_ia = fonte_sub.render(resumo_ia, True, (220, 220, 230))
    surf_r = fonte_sub.render(
        "Pressione [R] para reiniciar rápido  |  [ESC] para o menu", True, COR_DOURADO
    )

    tela.blit(
        surf_t, surf_t.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 - 64))
    )
    tela.blit(surf_m, surf_m.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 - 8)))
    tela.blit(
        surf_ia, surf_ia.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 + 28))
    )
    tela.blit(
        surf_r, surf_r.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 + 72))
    )


def main():
    pygame.init()
    pygame.display.set_caption(TITULO_JANELA)

    tela = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
    relogio = pygame.time.Clock()

    try:
        icone = carregar_imagem("ogre/idle/ogre_idle_1.png", com_transparencia=True)
        pygame.display.set_icon(icone)
    except FileNotFoundError:
        pass

    fonte_hud = pygame.font.SysFont("consolas", 14, bold=True)
    fonte_alerta = pygame.font.SysFont("consolas", 13, bold=True)
    fonte_fim_titulo = pygame.font.SysFont("consolas", 54, bold=True)
    fonte_fim_sub = pygame.font.SysFont("consolas", 20, bold=True)

    # Recursos principais
    tela_inicial = TelaInicial()
    fundo_arena = carregar_imagem(
        "cenario/arena_fundo.png",
        tamanho=(LARGURA_TELA, ALTURA_TELA),
        com_transparencia=False,
    )
    jogador = Jogador()
    cenario = GerenciadorCenario()
    dragao = Dragao()
    obstaculos = cenario.obstaculos

    # Instância do Agente Inteligente (Integrante 4 + integração Integrante 5)
    agente_ia = AgenteIA(
        janela_memoria=IA_JANELA_MEMORIA,
        taxa_exploracao=IA_TAXA_EXPLORACAO,
        margem_erro=IA_MARGEM_ERRO,
        passo_projecao=IA_PASSO_PROJECAO,
        raio_ataque=IA_RAIO_ATAQUE,
        limites_arena=(PAREDE_ESQUERDA, PAREDE_TOPO, PAREDE_DIREITA, PAREDE_BASE),
    )

    # Timers e estado da integração da IA
    timer_observacao_ia = 0.0
    timer_decisao_ia = INTERVALO_DECISAO_IA  # força 1ª decisão imediata
    ultima_acao_ia = "PARADO"
    decisao_ia = None
    espada_notificada_ia = False

    estado_jogo = "MENU"
    modo_debug = False
    rodando = True

    def reiniciar_partida():
        nonlocal timer_observacao_ia, timer_decisao_ia, ultima_acao_ia, decisao_ia, espada_notificada_ia
        cenario.resetar(jogador)
        dragao.resetar()
        agente_ia.resetar()
        timer_observacao_ia = 0.0
        timer_decisao_ia = INTERVALO_DECISAO_IA
        ultima_acao_ia = "PARADO"
        decisao_ia = None
        espada_notificada_ia = False

    def tentar_atacar():
        if not jogador.tem_espada:
            cenario.definir_feedback(
                "Pegue a espada primeiro para atacar!", duracao=1.6
            )
            return
        if jogador.iniciar_ataque():
            agente_ia.observar("ATACAR", jogador.posicao)

    # ==========================================================================
    # LOOP PRINCIPAL (60 FPS)
    # ==========================================================================
    while rodando:
        dt = min(relogio.tick(FPS) / 1000.0, 0.05)

        # ------------------------------------------------------------------
        # 1. EVENTOS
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
                    reiniciar_partida()
                    estado_jogo = "JOGANDO"

            elif estado_jogo == "JOGANDO":
                if evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        estado_jogo = "MENU"
                    elif evento.key == pygame.K_r:
                        reiniciar_partida()
                    elif (
                        evento.key in (pygame.K_SPACE, pygame.K_j)
                        and cenario.estado_partida == "JOGANDO"
                    ):
                        tentar_atacar()
                    elif evento.key == pygame.K_F3:
                        modo_debug = not modo_debug
                elif (
                    evento.type == pygame.MOUSEBUTTONDOWN
                    and evento.button == 1
                    and cenario.estado_partida == "JOGANDO"
                ):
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

                # Golpe da espada do jogador no Dragão
                golpe = jogador.hitbox_ataque
                if (
                    golpe is not None
                    and not dragao.derrotado
                    and golpe.colliderect(dragao.hitbox)
                ):
                    if dragao.receber_dano(jogador.posicao):
                        if dragao.derrotado:
                            cenario.definir_feedback(
                                "Dragão derrotado! Resgate a Fiona!", duracao=2.5
                            )
                        else:
                            cenario.definir_feedback(
                                f"Dragão atordoado! ({dragao.vida}/{dragao.vida_max} de vida)",
                                duracao=1.0,
                            )

                cenario.atualizar(
                    dt,
                    jogador,
                    colisao_perigo=dragao.acertou(jogador.hitbox),
                    dragao_derrotado=dragao.derrotado,
                )

                # Informa a IA uma única vez quando a espada é coletada
                if cenario.espada_coletada and not espada_notificada_ia:
                    agente_ia.registrar_item("espada")
                    agente_ia.observar("COLETAR", jogador.posicao)
                    espada_notificada_ia = True

                # 2.1 Observação periódica / mudança de direção do jogador
                timer_observacao_ia += dt
                acao_atual = "ATACAR" if jogador.atacando else jogador.acao_discreta
                if (
                    acao_atual != ultima_acao_ia
                    or timer_observacao_ia >= INTERVALO_OBSERVACAO_IA
                ):
                    agente_ia.observar(acao_atual, jogador.posicao)
                    ultima_acao_ia = acao_atual
                    timer_observacao_ia = 0.0

                # 2.2 Decisão e execução apenas enquanto o Dragão estiver vivo
                if not dragao.derrotado:
                    timer_decisao_ia += dt
                    if timer_decisao_ia >= INTERVALO_DECISAO_IA:
                        decisao_ia = agente_ia.decidir(dragao.posicao, jogador.posicao)
                        timer_decisao_ia = 0.0

                    alvo_dragao = decisao_ia["alvo"] if decisao_ia else jogador.posicao
                    if (
                        decisao_ia
                        and decisao_ia.get("deve_atacar")
                        and not dragao.atordoado
                    ):
                        alvo_fogo = decisao_ia.get("alvo_ataque") or jogador.posicao
                        dragao.atacar(alvo_fogo)

                dragao.atualizar(
                    dt, alvo_dragao if not dragao.derrotado else None, obstaculos
                )
            else:
                cenario.atualizar(dt, jogador)

        # ------------------------------------------------------------------
        # 3. RENDERIZAÇÃO
        # ------------------------------------------------------------------
        if estado_jogo == "MENU":
            tela_inicial.desenhar(tela)

        elif estado_jogo == "JOGANDO":
            tela.blit(fundo_arena, (0, 0))

            fila_desenho = [
                (jogador.hitbox.bottom, lambda s: jogador.desenhar(s, debug=modo_debug))
            ]
            fila_desenho.extend(cenario.coletar_desenhos())
            fila_desenho.extend(dragao.coletar_desenhos(debug=modo_debug))

            fila_desenho.sort(key=lambda item: item[0])
            for _, fn_desenhar in fila_desenho:
                fn_desenhar(tela)

            # Debug visual das hitboxes e da previsão da IA (tecla F3)
            if modo_debug:
                pygame.draw.rect(tela, COR_DEBUG_PAREDE, AREA_JOGAVEL, 2)
                for obs in obstaculos:
                    pygame.draw.rect(tela, COR_DOURADO, obs, 2)
                if not cenario.espada_coletada:
                    pygame.draw.rect(tela, COR_DOURADO, cenario.hitbox_espada, 1)
                pygame.draw.rect(tela, COR_VERDE_OGRO, cenario.hitbox_fiona, 1)

                if decisao_ia and decisao_ia.get("alvo") is not None:
                    ax, ay = int(decisao_ia["alvo"][0]), int(decisao_ia["alvo"][1])
                    pygame.draw.line(tela, (255, 110, 90), dragao.posicao, (ax, ay), 1)
                    pygame.draw.circle(tela, (255, 110, 90), (ax, ay), 7, 2)

            desenhar_hud(
                tela,
                fonte_hud,
                fonte_alerta,
                relogio.get_fps(),
                jogador,
                cenario,
                dragao,
                decisao_ia,
                modo_debug,
            )

            if cenario.estado_partida in ("VENCEU", "PERDEU"):
                desenhar_overlay_fim(
                    tela, fonte_fim_titulo, fonte_fim_sub, cenario, agente_ia
                )

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
