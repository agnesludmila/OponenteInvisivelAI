# OponenteInvisivelAI

Protótipo em Python (**Pygame**) do projeto **Oponente Invisível — NPC Adaptativo com Dedução de Intenções** (UEPB — Inteligência Artificial).

## Como rodar

```bash
pip install pygame
python main.py
```

## Controles (Integrante 1)

- **W A S D** ou **Setas**: movimentação livre do Ogro
- **Espaço**, **J** ou **Clique esquerdo**: ataque com espada
- **P**: mostrar/ocultar preview animado do Dragão, Fiona e Espada
- **F3**: mostrar/ocultar caixas de colisão (debug)
- **ESC**: voltar ao menu inicial

## Estrutura do projeto (Guia para a Equipe)

- `main.py` — Loop principal (60 FPS), máquina de estados (`MENU`, `JOGANDO`) e ganchos prontos para conectar os módulos dos Integrantes 2, 3, 4 e 5.
- `config.py` — Dimensões da tela (`1024x576`), limites das paredes (`AREA_JOGAVEL`, `PAREDES_CENARIO`), velocidade do jogador e constantes compartilhadas.
- `jogador.py` — Classe `Jogador` com movimentação livre, normalização diagonal, colisões com paredes/obstáculos, ataque com `hitbox_ataque` e `acao_discreta` (`"CIMA"`, `"BAIXO"`, `"ESQUERDA"`, `"DIREITA"`, `"PARADO"`).
- `tela_inicial.py` — Tela de menu em pixel art com botão `PLAY`.
- `animacoes.py` — **Todas as animações já prontas para a equipe usar**:
  - `carregar_animacoes_ogro()` *(Integrante 1)*
  - `carregar_animacoes_fiona()` e `carregar_animacoes_espada()` *(Integrante 2)*
  - `carregar_animacoes_dragao()` e `carregar_animacoes_fogo()` *(Integrante 3)*
  - `carregar_imagem("cenario/coluna.png")` *(obstáculo pronto para o Integrante 2)*
- `imagens/` — Sprites em pixel art separados por pasta (`ogre/`, `dragon/`, `princess/`, `sword/`, `cenario/`, `efeitos/`, `ui/`).
