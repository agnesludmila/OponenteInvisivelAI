from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import heapq
import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

Pos = Tuple[float, float]
GridPos = Tuple[int, int]
LimitesArena = Tuple[float, float, float, float]

ACOES_JOGADOR: Tuple[str, ...] = (
    "CIMA",
    "BAIXO",
    "ESQUERDA",
    "DIREITA",
    "PARADO",
    "ATACAR",
    "COLETAR",
    "ESCONDER",
)

VETORES_MOVIMENTO: Dict[str, Tuple[int, int]] = {
    "CIMA": (0, -1),
    "BAIXO": (0, 1),
    "ESQUERDA": (-1, 0),
    "DIREITA": (1, 0),
    "PARADO": (0, 0),
}


def normalizar_acao(acao: str) -> str:
    # Padroniza o nome da ação para o formato interno.
    chave = (acao or "PARADO").strip().upper()
    aliases = {
        "UP": "CIMA",
        "W": "CIMA",
        "NORTH": "CIMA",
        "DOWN": "BAIXO",
        "S": "BAIXO",
        "SOUTH": "BAIXO",
        "LEFT": "ESQUERDA",
        "A": "ESQUERDA",
        "WEST": "ESQUERDA",
        "RIGHT": "DIREITA",
        "D": "DIREITA",
        "EAST": "DIREITA",
        "STAY": "PARADO",
        "IDLE": "PARADO",
        "NONE": "PARADO",
        "ATTACK": "ATACAR",
        "COLLECT": "COLETAR",
        "HIDE": "ESCONDER",
    }
    acao_limpa = aliases.get(chave, chave)
    return acao_limpa if acao_limpa in ACOES_JOGADOR else "PARADO"


def direcao_entre(origem: Pos, destino: Pos) -> str:
    # Retorna a direção principal de origem até destino.
    dx = destino[0] - origem[0]
    dy = destino[1] - origem[1]
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return "PARADO"
    if abs(dx) >= abs(dy):
        return "DIREITA" if dx > 0 else "ESQUERDA"
    return "BAIXO" if dy > 0 else "CIMA"


def astar_proximo_passo(
    origem: GridPos,
    destino: GridPos,
    grid: Optional[Sequence[Sequence[int]]] = None,
) -> GridPos:
    # Acha o próximo passo no grid usando A* (ignora obstáculos).
    if origem == destino or not grid:
        return origem

    altura = len(grid)
    largura = len(grid[0]) if altura else 0
    if largura == 0:
        return origem

    def livre(p: GridPos) -> bool:
        # Confere se a célula está livre e dentro do grid.
        x, y = p
        return 0 <= x < largura and 0 <= y < altura and grid[y][x] == 0

    if not livre(destino):
        return origem

    # Monta a fila de quadradinhos a testar e anota de onde veio cada um e quantos passos custou.
    fila: List[Tuple[float, GridPos]] = [(0.0, origem)]
    veio_de: Dict[GridPos, Optional[GridPos]] = {origem: None}
    custo_g: Dict[GridPos, float] = {origem: 0.0}

    while fila:
        _, atual = heapq.heappop(fila)
        if atual == destino:
            # Reconstrói o caminho de trás pra frente e devolve só o próximo quadradinho para andar.
            caminho: List[GridPos] = []
            passo: Optional[GridPos] = atual
            while passo is not None:
                caminho.append(passo)
                passo = veio_de[passo]
            caminho.reverse()
            return caminho[1] if len(caminho) > 1 else origem

        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            viz = (atual[0] + dx, atual[1] + dy)
            if not livre(viz):
                continue
            novo_g = custo_g[atual] + 1.0
            if novo_g < custo_g.get(viz, float("inf")):
                veio_de[viz] = atual
                custo_g[viz] = novo_g
                # Estima o quanto falta andar somando distância na horizontal e na vertical.
                h = abs(viz[0] - destino[0]) + abs(viz[1] - destino[1])
                heapq.heappush(fila, (novo_g + h, viz))

    return origem


@dataclass
class AgenteIA:
    janela_memoria: int = 30
    suavizacao_laplace: float = 1.0
    limite_atualizacao: float = 0.25
    taxa_exploracao: float = 0.12
    margem_erro: float = 0.08
    passo_projecao: float = 42.0
    raio_ataque: float = 260.0
    limite_estagnacao: int = 25
    tamanho_celula: float = 32.0
    limites_arena: Optional[LimitesArena] = (36.0, 110.0, 988.0, 542.0)
    seed: Optional[int] = None
    grid: Optional[Sequence[Sequence[int]]] = None

    _rng: random.Random = field(init=False, repr=False)
    historico_acoes: deque[str] = field(init=False)
    historico_posicoes: deque[Pos] = field(init=False)
    ultima_acao: Optional[str] = field(default=None, init=False)
    penultima_acao: Optional[str] = field(default=None, init=False)
    ultima_pos_conhecida: Optional[Pos] = field(default=None, init=False)
    ultima_previsao_acao: Optional[str] = field(default=None, init=False)
    ticks_sem_visao: int = field(default=0, init=False)
    ticks_sem_progresso: int = field(default=0, init=False)

    itens_observados: List[str] = field(default_factory=list, init=False)
    frequencias: Dict[str, float] = field(init=False)
    transicoes_1o: Dict[str, Dict[str, float]] = field(init=False)
    transicoes_2o: Dict[Tuple[str, str], Dict[str, float]] = field(init=False)
    acertos: int = field(default=0, init=False)
    avaliacoes: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        # Inicia o gerador aleatório e zera a memória.
        self._rng = random.Random(self.seed)
        self.resetar()

    def _restringir_arena(self, pos: Pos) -> Pos:
        # Prende a posição dentro dos limites da arena.
        if self.limites_arena is None:
            return (float(pos[0]), float(pos[1]))
        esq, topo, dir_, base = self.limites_arena
        x = min(max(float(pos[0]), esq), dir_)
        y = min(max(float(pos[1]), topo), base)
        return (x, y)

    def resetar(self) -> None:
        # Limpa histórico, contadores e matrizes para nova partida.
        self.historico_acoes = deque(maxlen=self.janela_memoria)
        self.historico_posicoes = deque(maxlen=self.janela_memoria)
        self.ultima_acao = None
        self.penultima_acao = None
        self.ultima_pos_conhecida = None
        self.ultima_previsao_acao = None
        self.ticks_sem_visao = 0
        self.ticks_sem_progresso = 0
        self.itens_observados.clear()
        self.acertos = 0
        self.avaliacoes = 0

        self.frequencias = {a: 0.0 for a in ACOES_JOGADOR}
        self.transicoes_1o = {a: {b: 0.0 for b in ACOES_JOGADOR} for a in ACOES_JOGADOR}
        self.transicoes_2o = {}

    def registrar_item(self, item: str) -> None:
        # Salva um item visto/coletado pelo jogador.
        if item:
            self.itens_observados.append(item.strip().lower())

    def observar(self, acao_jogador: str, pos_jogador: Optional[Pos]) -> None:
        # Recebe ação/posição, avalia o palpite anterior e atualiza o aprendizado.
        acao = normalizar_acao(acao_jogador)

        # Confere se o palpite feito no turno passado bateu com o que o jogador fez agora.
        if self.ultima_previsao_acao is not None:
            self.avaliacoes += 1
            acertou = acao == self.ultima_previsao_acao
            if acertou:
                self.acertos += 1
            self._atualizar_feedback(acertou, acao)

        # Se o jogador ficou parado por vários turnos seguidos, reduz o peso para não viciar a memória.
        ultimas = list(self.historico_acoes)[-4:]
        peso = (
            0.25
            if (
                acao == "PARADO"
                and len(ultimas) == 4
                and all(x == "PARADO" for x in ultimas)
            )
            else 1.0
        )
        delta = min(peso, self.limite_atualizacao * 4.0)

        self.frequencias[acao] += delta

        # Anota o que o jogador costuma fazer depois da última ação (e depois da dupla de ações).
        if self.ultima_acao is not None:
            self.transicoes_1o[self.ultima_acao][acao] += delta
            if self.penultima_acao is not None:
                chave = (self.penultima_acao, self.ultima_acao)
                linha_2 = self.transicoes_2o.setdefault(
                    chave, {b: 0.0 for b in ACOES_JOGADOR}
                )
                linha_2[acao] += delta

        self.historico_acoes.append(acao)
        self.penultima_acao = self.ultima_acao
        self.ultima_acao = acao

        # Atualiza onde o jogador foi visto por último ou conta há quantos turnos ele sumiu.
        if pos_jogador is not None:
            self.ultima_pos_conhecida = self._restringir_arena(pos_jogador)
            self.historico_posicoes.append(self.ultima_pos_conhecida)
            self.ticks_sem_visao = 0
        else:
            self.ticks_sem_visao += 1

    def _atualizar_feedback(self, acertou: bool, acao_real: str) -> None:
        # Ajusta o peso da transição de 1ª ordem conforme acerto ou erro.
        if self.ultima_acao is None:
            return
        # Em caso de erro, tira menos do que somaria no acerto para não esquecer padrões bons rápido.
        ajuste = self.limite_atualizacao if acertou else -self.limite_atualizacao * 0.5
        linha = self.transicoes_1o[self.ultima_acao]
        linha[acao_real] = max(0.0, linha[acao_real] + ajuste)

    def distribuicao_probabilidades(self) -> Dict[str, float]:
        # Calcula a chance de cada ação juntando histórico geral e transições.
        alpha = self.suavizacao_laplace
        n = len(ACOES_JOGADOR)

        # Soma um valor base para nenhuma ação começar zerada nem causar divisão por zero.
        total_g = sum(self.frequencias.values())
        p_global = {
            a: (self.frequencias[a] + alpha) / (total_g + alpha * n)
            for a in ACOES_JOGADOR
        }

        # Chance com base apenas na ação imediatamente anterior.
        if self.ultima_acao is not None:
            l1 = self.transicoes_1o[self.ultima_acao]
            t1 = sum(l1.values())
            p_1 = {a: (l1[a] + alpha) / (t1 + alpha * n) for a in ACOES_JOGADOR}
        else:
            p_1 = p_global

        # Chance com base nas duas últimas ações; se nunca viu essa dupla, usa a de 1 ação.
        if self.penultima_acao is not None and self.ultima_acao is not None:
            l2 = self.transicoes_2o.get((self.penultima_acao, self.ultima_acao))
            p_2 = (
                {
                    a: (l2[a] + alpha) / (sum(l2.values()) + alpha * n)
                    for a in ACOES_JOGADOR
                }
                if l2 is not None
                else p_1
            )
        else:
            p_2 = p_1

        # Junta os três palpites dando mais peso ao que acabou de acontecer e normaliza para somar 1.
        combinada = {
            a: 0.50 * p_2[a] + 0.35 * p_1[a] + 0.15 * p_global[a] for a in ACOES_JOGADOR
        }
        soma = sum(combinada.values())
        return {a: v / soma for a, v in combinada.items()}

    def estimar_intencao(self) -> Tuple[str, float, Dict[str, object]]:
        # Estima a próxima ação provável, confiança e estado mental.
        probs = self.distribuicao_probabilidades()
        intencao = max(probs, key=probs.get)
        confianca = probs[intencao]

        # Define um "desejo" simples do jogador conforme itens vistos ou tempo fora de vista.
        if "espada" in self.itens_observados:
            desejo = "enfrentar_ou_avancar"
        elif self.ticks_sem_visao >= 3:
            desejo = "ocultar_ou_fugir"
        else:
            desejo = "explorar_objetivo"

        estado_mental = {
            "crenca_fora_de_vista": self.ticks_sem_visao > 0,
            "desejo": desejo,
            "intencao": intencao,
            "confianca": confianca,
        }
        return intencao, confianca, estado_mental

    def prever_posicao(self, pos_jogador: Optional[Pos]) -> Tuple[Pos, str]:
        # Projeta a próxima posição do jogador com pequeno erro opcional.
        intencao, _, _ = self.estimar_intencao()
        # De vez em quando troca o palpite por uma direção aleatória para não adivinhar tudo.
        if self._rng.random() < self.margem_erro:
            intencao = self._rng.choice(ACOES_JOGADOR[:4])

        origem = pos_jogador if pos_jogador is not None else self.ultima_pos_conhecida
        if origem is None:
            return (0.0, 0.0), intencao

        # Empurra a posição para frente na direção prevista e segura dentro da arena.
        dx, dy = VETORES_MOVIMENTO.get(intencao, (0, 0))
        alvo = (
            float(origem[0] + dx * self.passo_projecao),
            float(origem[1] + dy * self.passo_projecao),
        )
        return self._restringir_arena(alvo), intencao

    def decidir(self, pos_npc: Pos, pos_jogador: Optional[Pos]) -> Dict[str, object]:
        # Escolhe o plano do NPC, direção, alvo e se deve atacar.
        # Destrava a contagem de perda de visão de tempos em tempos para o NPC não ficar preso.
        self.ticks_sem_progresso += 1
        if self.ticks_sem_progresso >= self.limite_estagnacao:
            self.ticks_sem_progresso = 0
            self.ticks_sem_visao = 0

        alvo_previsto, intencao_prevista = self.prever_posicao(pos_jogador)
        self.ultima_previsao_acao = intencao_prevista

        ref_jogador = (
            pos_jogador if pos_jogador is not None else self.ultima_pos_conhecida
        )
        _, confianca, estado_mental = self.estimar_intencao()

        # Sem nenhuma posição conhecida do jogador, o NPC só patrulha parado.
        if ref_jogador is None:
            return {
                "plano": "PATRULHAR",
                "direcao": "PARADO",
                "alvo": self._restringir_arena(pos_npc),
                "deve_atacar": False,
                "alvo_ataque": None,
                "intencao_prevista": intencao_prevista,
                "confianca": 0.0,
                "taxa_acerto": self.taxa_acerto(),
                "estado_mental": estado_mental,
            }

        ref_jogador = self._restringir_arena(ref_jogador)
        pos_npc_segura = self._restringir_arena(pos_npc)

        dist = math.hypot(
            ref_jogador[0] - pos_npc_segura[0], ref_jogador[1] - pos_npc_segura[1]
        )
        tem_espada = "espada" in self.itens_observados

        # Dá uma nota para cada tática (re Recuar ganha mais força quando o jogador tem espada e está perto).
        utilidades = {
            "ATACAR": 1.25 if dist <= self.raio_ataque else 0.1,
            "INTERCEPTAR": 0.65 + 0.75 * confianca,
            "BLOQUEAR": (
                0.70 + 0.55 * confianca if dist <= self.raio_ataque * 1.1 else 0.2
            ),
            "PERSEGUIR": 0.75 if self.ticks_sem_visao == 0 else 0.25,
            "VARRER": 0.95 if self.ticks_sem_visao >= 2 else 0.2,
            "RECUAR": 1.60 if (tem_espada and dist < self.raio_ataque * 0.75) else 0.1,
        }

        # Na maior parte das vezes pega a melhor nota; às vezes testa outro plano para variar.
        if self._rng.random() < self.taxa_exploracao:
            plano = self._rng.choice(list(utilidades.keys()))
        else:
            plano = max(utilidades, key=utilidades.get)

        if plano == "ATACAR":
            alvo = ref_jogador
            direcao = direcao_entre(pos_npc_segura, alvo)
        elif plano == "RECUAR":
            # Manda o NPC para o lado oposto ao jogador para afastar-se.
            alvo = self._restringir_arena(
                (
                    pos_npc_segura[0] + (pos_npc_segura[0] - ref_jogador[0]),
                    pos_npc_segura[1] + (pos_npc_segura[1] - ref_jogador[1]),
                )
            )
            direcao = direcao_entre(pos_npc_segura, alvo)
        elif plano == "VARRER":
            alvo = self._restringir_arena(self.ultima_pos_conhecida or pos_npc_segura)
            direcao = direcao_entre(pos_npc_segura, alvo)
        else:
            alvo = alvo_previsto
            if self.grid is not None:
                # Converte posições em pixels para quadradinhos do mapa e pede só o próximo passo livre.
                celula = max(1.0, float(self.tamanho_celula))
                origem_g = (
                    int(round(pos_npc_segura[0] / celula)),
                    int(round(pos_npc_segura[1] / celula)),
                )
                destino_g = (
                    int(round(alvo[0] / celula)),
                    int(round(alvo[1] / celula)),
                )
                prox = astar_proximo_passo(origem_g, destino_g, self.grid)
                direcao = direcao_entre(
                    pos_npc_segura, (prox[0] * celula, prox[1] * celula)
                )
            else:
                direcao = direcao_entre(pos_npc_segura, alvo)

        deve_atacar = dist <= self.raio_ataque and self.ticks_sem_visao == 0
        alvo_ataque = alvo_previsto if plano == "INTERCEPTAR" else ref_jogador

        return {
            "plano": plano,
            "direcao": direcao,
            "alvo": alvo,
            "deve_atacar": deve_atacar,
            "alvo_ataque": alvo_ataque if deve_atacar else None,
            "intencao_prevista": intencao_prevista,
            "confianca": confianca,
            "taxa_acerto": self.taxa_acerto(),
            "estado_mental": estado_mental,
        }

    def taxa_acerto(self) -> float:
        # Calcula a taxa de acerto das previsões.
        if self.avaliacoes == 0:
            return 0.0
        return self.acertos / self.avaliacoes