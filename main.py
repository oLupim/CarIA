import os
import sys
import math
import pygame
import neat

# ------------------------------
# CONFIGURAÇÕES DA TELA E CORES
# ------------------------------

LARGURA_TELA = 1244
ALTURA_TELA = 1016
TELA = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
pygame.display.set_caption("Jogo com Rede Neural NEAT")

# Imagem da pista
PISTA = pygame.image.load(os.path.join("imagens", "track3.png"))

# Cor da grama / barreira na pista (usada para colisão e radar)
COR_GRAMA = pygame.Color(2, 105, 31, 255)

# Velocidade base do carro (fator multiplicador)
VELOCIDADE_CARRO = 6

# Distância máxima do radar
DISTANCIA_MAX_RADAR = 200

# Distância mínima para considerar que alcançou um checkpoint (em pixels)
RAIO_CHECKPOINT = 40

# ------------------------------
# CHECKPOINTS (PONTOS NA PISTA)
# NA ORDEM EM QUE DEVEM SER ALCANÇADOS
# ------------------------------


def criar_barra_horizontal(cx, cy, largura=190, altura=5):
    """Cria uma barra horizontal com centro em (cx, cy)."""
    x1 = cx - largura // 2
    y1 = cy - altura // 2
    x2 = cx + largura // 2
    y2 = cy + altura // 2
    return (x1, y1, x2, y2)


def criar_barra_vertical(cx, cy, largura=5, altura=150):
    """Cria uma barra vertical com centro em (cx, cy)."""
    x1 = cx - largura // 2
    y1 = cy - altura // 2
    x2 = cx + largura // 2
    y2 = cy + altura // 2
    return (x1, y1, x2, y2)


CHECKPOINT_BARS = [
    #criar_barra_vertical(560, 830), #1
    criar_barra_horizontal(1020, 700), #2
    #criar_barra_horizontal(575, 580), #3
    criar_barra_horizontal(970, 350), #4
    criar_barra_vertical(530, 210), #5
    criar_barra_horizontal(210, 310), #6
    criar_barra_horizontal(260, 700), #7
    criar_barra_vertical(540, 830),  # ponto final
]



# ------------------------------
# CLASSE CARRO
# ------------------------------

class Carro(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()

        # Imagem do carro
        self.imagem_original = pygame.image.load(os.path.join("imagens", "car.png"))
        self.image = self.imagem_original
        self.rect = self.image.get_rect(center=(490, 820))

        # Vetor de velocidade (inicialmente apontando para a direita)
        self.vetor_velocidade = pygame.math.Vector2(0.8, 0)

        # Controle de rotação
        self.angulo = 0
        self.velocidade_rotacao = 5
        self.direcao = 0  # -1 esquerda, 0 reto, 1 direita

        # Estado
        self.vivo = True

        # Sensores (radares)
        self.radares = []

        # Controle de checkpoints
        self.checkpoint_atual = 0
        self.concluiu_volta = False

    # ------------------------------
    # LÓGICA DE CHECKPOINT
    # ------------------------------

    def verificar_checkpoint_barra(self):
        if self.concluiu_volta:
            return

        if self.checkpoint_atual >= len(CHECKPOINT_BARS):
            return

        x1, y1, x2, y2 = CHECKPOINT_BARS[self.checkpoint_atual]
        cx, cy = self.rect.center

        # Teste simples “o centro do carro está dentro da barra?”
        if x1 <= cx <= x2 and y1 <= cy <= y2:
            self.checkpoint_atual += 1
            
            if self.checkpoint_atual >= len(CHECKPOINT_BARS):
                self.concluiu_volta = True
                self.vivo = False
                print("Carro concluiu a volta!")


    # ------------------------------
    # CICLO DE ATUALIZAÇÃO DO CARRO
    # ------------------------------

    def update(self):
        self.radares.clear()
        self.dirigir()
        self.girar()

        # Disparar radares em 5 ângulos diferentes
        for angulo_radar in (-60, -30, 0, 30, 60):
            self.radar(angulo_radar)

        self.colisao()
        self.verificar_checkpoint_barra()
        self.obter_dados()  # apenas retorna os dados (usados pelo NEAT)

    # ------------------------------
    # MOVIMENTO E ROTAÇÃO
    # ------------------------------

    def dirigir(self):
        """Move o carro para frente, na direção do vetor de velocidade."""
        self.rect.center += self.vetor_velocidade * VELOCIDADE_CARRO

    def girar(self):
        """Gira o carro com base na direção decidida pela rede neural."""
        if self.direcao == 1:
            self.angulo -= self.velocidade_rotacao
            self.vetor_velocidade.rotate_ip(self.velocidade_rotacao)
        elif self.direcao == -1:
            self.angulo += self.velocidade_rotacao
            self.vetor_velocidade.rotate_ip(-self.velocidade_rotacao)

        # Rota a image e mantém o centro
        self.image = pygame.transform.rotozoom(self.imagem_original, self.angulo, 0.1)
        self.rect = self.image.get_rect(center=self.rect.center)

    # ------------------------------
    # COLISÃO
    # ------------------------------

    def colisao(self):
        """Verifica colisão do carro com a grama/barreira usando dois pontos à frente."""

        comprimento = 40
        ponto_direita = [
            int(self.rect.center[0] + math.cos(math.radians(self.angulo + 18)) * comprimento),
            int(self.rect.center[1] - math.sin(math.radians(self.angulo + 18)) * comprimento),
        ]
        ponto_esquerda = [
            int(self.rect.center[0] + math.cos(math.radians(self.angulo - 18)) * comprimento),
            int(self.rect.center[1] - math.sin(math.radians(self.angulo - 18)) * comprimento),
        ]

        def dentro_da_tela(ponto):
            return 0 <= ponto[0] < LARGURA_TELA and 0 <= ponto[1] < ALTURA_TELA

        bateu = False

        if dentro_da_tela(ponto_direita):
            if TELA.get_at(ponto_direita) == COR_GRAMA:
                bateu = True

        if dentro_da_tela(ponto_esquerda):
            if TELA.get_at(ponto_esquerda) == COR_GRAMA:
                bateu = True

        if bateu or not (dentro_da_tela(ponto_direita) and dentro_da_tela(ponto_esquerda)):
            self.vivo = False

        # Desenho visual dos pontos de colisão (debug)
        for (x1, y1, x2, y2) in CHECKPOINT_BARS:
            pygame.draw.rect(TELA, (255, 0, 0), (x1, y1, x2 - x1, y2 - y1), 2)


    # ------------------------------
    # RADAR (SENSORES)
    # ------------------------------

    def radar(self, angulo_radar):
        """Dispara um raio (linha) na direção específica e mede a distância até a grama/barreira."""

        comprimento = 0
        x = int(self.rect.center[0])
        y = int(self.rect.center[1])

        while comprimento < DISTANCIA_MAX_RADAR:
            comprimento += 1

            x = int(self.rect.center[0] + math.cos(math.radians(self.angulo + angulo_radar)) * comprimento)
            y = int(self.rect.center[1] - math.sin(math.radians(self.angulo + angulo_radar)) * comprimento)

            # Se sair da tela, encerra o radar
            if x < 0 or x >= LARGURA_TELA or y < 0 or y >= ALTURA_TELA:
                break

            # Se bater na grama/barreira, encerra o radar
            if TELA.get_at((x, y)) == COR_GRAMA:
                break

        # Desenha o radar
        #pygame.draw.line(TELA, (255, 255, 255), self.rect.center, (x, y), 1)
        #pygame.draw.circle(TELA, (0, 255, 0), (x, y), 3)

        distancia = int(
            math.sqrt(
                (self.rect.center[0] - x) ** 2 +
                (self.rect.center[1] - y) ** 2
            )
        )

        self.radares.append([angulo_radar, distancia])

    # ------------------------------
    # DADOS DE ENTRADA PARA A REDE NEURAL
    # ------------------------------

    def obter_dados(self):
        """Retorna um vetor com as distâncias medidas pelos radares."""
        entradas = [0, 0, 0, 0, 0]
        for i, radar in enumerate(self.radares):
            entradas[i] = int(radar[1])
        return entradas


# ------------------------------
# FUNÇÕES AUXILIARES
# ------------------------------

def remover_indice(indice):
    """Remove carro, genoma e rede neural do mesmo índice."""
    carros.pop(indice)
    genomas.pop(indice)
    redes.pop(indice)


# ------------------------------
# AVALIAÇÃO DOS GENOMAS (NEAT)
# ------------------------------

def avaliar_genomas(lista_genomas, config):
    
    global carros, genomas, redes

    carros = []
    genomas = []
    redes = []
    progresso_checkpoints = []



    # Cria um carro e uma rede para cada genoma
    for genome_id, genoma in lista_genomas:
        grupo_carro = pygame.sprite.GroupSingle(Carro())
        carros.append(grupo_carro)
        genomas.append(genoma)

        rede = neat.nn.FeedForwardNetwork.create(genoma, config)
        redes.append(rede)

        genoma.fitness = 0.0
        progresso_checkpoints.append(0)


    rodando = True
    while rodando:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        TELA.blit(PISTA, (0, 0))

        # Se não restar nenhum carro, encerra a avaliação
        if len(carros) == 0:
            break

        # Atualiza fitness e remove carros mortos ou que concluíram a volta
        indice = 0
        while indice < len(carros):
            grupo_carro = carros[indice]
            carro = grupo_carro.sprite
            genoma = genomas[indice]

            # Pequena recompensa por continuar vivo
            genoma.fitness += 1

            # SE O CARRO PASSOU UM NOVO CHECKPOINT
            if carro.checkpoint_atual > progresso_checkpoints[indice]:
                novos = carro.checkpoint_atual - progresso_checkpoints[indice]

                # Recompensa por checkpoint alcançado
                genoma.fitness += novos * 3

                progresso_checkpoints[indice] = carro.checkpoint_atual

                # Se completou todos, bônus final
                if carro.checkpoint_atual >= len(CHECKPOINT_BARS):
                    genoma.fitness += 3000
                    remover_indice(indice)
                    continue


            if not carro.vivo:
                remover_indice(indice)
                continue

            indice += 1

        # Decisão da direção com base na rede neural
        for i, grupo_carro in enumerate(carros):
            carro = grupo_carro.sprite
            saidas = redes[i].activate(carro.obter_dados())

            # saidas[0] controla virar para a direita
            # saidas[1] controla virar para a esquerda
            if saidas[0] > 0.7:
                carro.direcao = 1
            elif saidas[1] > 0.7:
                carro.direcao = -1
            else:
                carro.direcao = 0

        # Atualiza e desenha todos os carros
        for grupo_carro in carros:
            grupo_carro.draw(TELA)
            grupo_carro.update()

        pygame.display.update()


# ------------------------------
# EXECUÇÃO DO NEAT
# ------------------------------

def executar(config_path):
    config = neat.config.Config(
        neat.DefaultGenome,
        neat.DefaultReproduction,
        neat.DefaultSpeciesSet,
        neat.DefaultStagnation,
        config_path
    )

    populacao = neat.Population(config)

    # Exibe informações no terminal
    populacao.add_reporter(neat.StdOutReporter(True))
    estatisticas = neat.StatisticsReporter()
    populacao.add_reporter(estatisticas)

    # Roda por 50 gerações
    populacao.run(avaliar_genomas, 50)


# ------------------------------
# PONTO DE ENTRADA
# ------------------------------

if __name__ == "__main__":
    diretorio_local = os.path.dirname(__file__)
    caminho_config = os.path.join(diretorio_local, "config.txt")
    executar(caminho_config)
