"""
config.py — Configurações globais do jogo (Integrante 1 + ajustes Integrante 2)

Centraliza dimensões da janela, FPS, caminhos das imagens,
limites de colisão das paredes do cenário e parâmetros do jogador.
Todos os integrantes podem importar estas constantes para manter
o projeto padronizado.
"""

import os
import pygame

# ==============================================================================
# CAMINHOS DO PROJETO (portátil para qualquer PC da equipe)
# ==============================================================================
PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_IMAGENS = os.path.join(PASTA_BASE, "imagens")

# ==============================================================================
# JANELA E LOOP PRINCIPAL
# ==============================================================================
LARGURA_TELA = 1024
ALTURA_TELA = 576
FPS = 60
TITULO_JANELA = "Oponente Invisível — Resgate no Castelo"

# ==============================================================================
# LIMITES DO CENÁRIO (MURALHAS DA ARENA — arena_fundo.png 1024x576)
# ==============================================================================
# Área interna onde os pés dos personagens podem caminhar livremente.
PAREDE_ESQUERDA = 36
PAREDE_DIREITA = LARGURA_TELA - 36  # 988
PAREDE_TOPO = 110  # Logo abaixo da parede superior com tochas
PAREDE_BASE = ALTURA_TELA - 34  # 542

AREA_JOGAVEL = pygame.Rect(
    PAREDE_ESQUERDA,
    PAREDE_TOPO,
    PAREDE_DIREITA - PAREDE_ESQUERDA,
    PAREDE_BASE - PAREDE_TOPO,
)

# Retângulos sólidos das 4 muralhas externas (útil para colisões do Dragão e projéteis)
PAREDES_CENARIO = [
    pygame.Rect(0, 0, LARGURA_TELA, PAREDE_TOPO),  # Parede superior
    pygame.Rect(
        0, PAREDE_BASE, LARGURA_TELA, ALTURA_TELA - PAREDE_BASE
    ),  # Parede inferior
    pygame.Rect(0, 0, PAREDE_ESQUERDA, ALTURA_TELA),  # Parede esquerda
    pygame.Rect(
        PAREDE_DIREITA, 0, LARGURA_TELA - PAREDE_DIREITA, ALTURA_TELA
    ),  # Parede direita
]

# ==============================================================================
# JOGADOR (OGRO / SHREK)
# ==============================================================================
VELOCIDADE_JOGADOR = 240.0  # pixels por segundo (movimentação livre)
COOLDOWN_ATAQUE = 0.45  # tempo mínimo entre ataques (segundos)
POSICAO_INICIAL_JOGADOR = (LARGURA_TELA // 2, ALTURA_TELA - 110)

# ==============================================================================
# CONTRATO DE INTEGRAÇÃO COM A IA (Integrantes 4 e 5)
# ==============================================================================
# Intervalo em segundos para enviar a ação discretizada do jogador para agente.observar()
INTERVALO_OBSERVACAO_IA = 0.30

# Intervalo em segundos para a IA recalcular o plano do Dragão (evita "tremor" a 60 FPS)
INTERVALO_DECISAO_IA = 0.25

# Parâmetros de calibração da IA (Integrante 5)
IA_JANELA_MEMORIA = 30
IA_TAXA_EXPLORACAO = 0.10
IA_MARGEM_ERRO = 0.08
IA_PASSO_PROJECAO = 52.0  # px à frente onde a IA tenta interceptar o jogador
IA_RAIO_ATAQUE = 260.0  # distância em px para o Dragão cuspir fogo

# ==============================================================================
# OPÇÕES DE DESENVOLVIMENTO / PREVIEW PARA A EQUIPE
# ==============================================================================
# Quando True, mostra na arena as animações prontas do Dragão, da Fiona e da Espada
# como referência visual para os Integrantes 2 e 3 (pode alternar no jogo com a tecla P).
# Deixado False por padrão para não duplicar Fiona e Espada gerenciadas em cenario.py.
MOSTRAR_PREVIEW_ENTIDADES = False

# ==============================================================================
# PALETA DE CORES (UI / HUD / DEBUG)
# ==============================================================================
COR_PRETO = (18, 16, 22)
COR_BRANCO = (248, 246, 238)
COR_DOURADO = (246, 206, 86)
COR_DOURADO_ESCURO = (138, 86, 22)
COR_VERDE_OGRO = (136, 196, 72)
COR_VERMELHO_DRAGAO = (224, 68, 56)
COR_DEBUG_HITBOX = (80, 255, 120)
COR_DEBUG_ATAQUE = (255, 220, 60)
COR_DEBUG_PAREDE = (255, 90, 90)
