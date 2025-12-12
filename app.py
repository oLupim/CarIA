import os
import sys
import math
import random
import pygame
from rede_neural import RedeNeural



pygame.init()

LARGURA_TELA = 1244
ALTURA_TELA = 1016

TAMANHO_POPULACAO = 30
GERACOES = 50
PASSOS_MAXIMOS = 3000

TELA = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
pygame.display.set_caption("Jogo com Rede Neural própria")

CLOCK = pygame.time.Clock()

PISTA = pygame.image.load(os.path.join("imagens", "track.png"))

COR_GRAMA = pygame.Color(2, 105, 31, 255)

VELOCIDADE_CARRO = 6

DISTANCIA_MAX_RADAR = 200



def criar_barra_horizontal(cx, cy, largura=190, altura=5):
    x1 = cx - largura // 2
    y1 = cy - altura // 2
    x2 = cx + largura // 2
    y2 = cy + altura // 2
    return (x1, y1, x2, y2)


def criar_barra_vertical(cx, cy, largura=5, altura=150):
    x1 = cx - largura // 2
    y1 = cy - altura // 2
    x2 = cx + largura // 2
    y2 = cy + altura // 2
    return (x1, y1, x2, y2)


CHECKPOINT_BARS = [
    criar_barra_horizontal(1020, 700),        # 1
    criar_barra_horizontal(970, 350),         # 2
    criar_barra_vertical(530, 210),           # 3
    criar_barra_horizontal(210, 310),         # 4
    criar_barra_horizontal(260, 700),         # 5
    criar_barra_vertical(540, 830),           # 6 - ponto final
]


class Carro(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()

        self.imagem_original = pygame.image.load(os.path.join("imagens", "car.png"))
        self.image = self.imagem_original
        self.rect = self.image.get_rect(center=(490, 820))

        self.vetor_velocidade = pygame.math.Vector2(0.8, 0)

        self.angulo = 0
        self.velocidade_rotacao = 5
        self.direcao = 0 

        self.vivo = True

        self.radares = []

        self.checkpoint_atual = 0
        self.concluiu_volta = False


    def verificar_checkpoint_barra(self):
        if self.concluiu_volta:
            return

        if self.checkpoint_atual >= len(CHECKPOINT_BARS):
            return

        x1, y1, x2, y2 = CHECKPOINT_BARS[self.checkpoint_atual]
        cx, cy = self.rect.center

        if x1 <= cx <= x2 and y1 <= cy <= y2:
            self.checkpoint_atual += 1

            if self.checkpoint_atual >= len(CHECKPOINT_BARS):
                self.concluiu_volta = True
                self.vivo = False
                print("Carro concluiu a volta!")



    def update(self):
        if not self.vivo:
            return

        self.radares.clear()
        self.dirigir()
        self.girar()

        for angulo_radar in (-60, -30, 0, 30, 60):
            self.radar(angulo_radar)

        self.colisao()
        self.verificar_checkpoint_barra()
        self.obter_dados()


    def dirigir(self):
        self.rect.center += self.vetor_velocidade * VELOCIDADE_CARRO

    def girar(self):
        if self.direcao == 1:
            self.angulo -= self.velocidade_rotacao
            self.vetor_velocidade.rotate_ip(self.velocidade_rotacao)
        elif self.direcao == -1:
            self.angulo += self.velocidade_rotacao
            self.vetor_velocidade.rotate_ip(-self.velocidade_rotacao)

        self.image = pygame.transform.rotozoom(self.imagem_original, self.angulo, 0.1)
        self.rect = self.image.get_rect(center=self.rect.center)



    def colisao(self):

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

        for (x1, y1, x2, y2) in CHECKPOINT_BARS:
            pygame.draw.rect(TELA, (255, 0, 0), (x1, y1, x2 - x1, y2 - y1), 2)


    # (SENSORES)

    def radar(self, angulo_radar):
        comprimento = 0
        x = int(self.rect.center[0])
        y = int(self.rect.center[1])

        while comprimento < DISTANCIA_MAX_RADAR:
            comprimento += 1

            x = int(self.rect.center[0] + math.cos(math.radians(self.angulo + angulo_radar)) * comprimento)
            y = int(self.rect.center[1] - math.sin(math.radians(self.angulo + angulo_radar)) * comprimento)

            if x < 0 or x >= LARGURA_TELA or y < 0 or y >= ALTURA_TELA:
                break

            if TELA.get_at((x, y)) == COR_GRAMA:
                break

        # pygame.draw.line(TELA, (255, 255, 255), self.rect.center, (x, y), 1)
        # pygame.draw.circle(TELA, (0, 255, 0), (x, y), 3)

        distancia = int(
            math.sqrt(
                (self.rect.center[0] - x) ** 2 +
                (self.rect.center[1] - y) ** 2
            )
        )

        self.radares.append([angulo_radar, distancia])



    def obter_dados(self):
        entradas = [0, 0, 0, 0, 0]
        for i, radar in enumerate(self.radares):
            entradas[i] = int(radar[1])
        return entradas


def simular_geracao(redes):
    num = len(redes)

    # Um carro para cada rede
    carros = [pygame.sprite.GroupSingle(Carro()) for _ in range(num)]

    # Estado por indivíduo
    fitness = [0.0 for _ in range(num)]
    progresso_checkpoints = [0 for _ in range(num)]
    ativos = [True for _ in range(num)]

    passos = 0

    while passos < PASSOS_MAXIMOS:
        passos += 1

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        TELA.blit(PISTA, (0, 0))

        if not any(ativos):
            break

        for i, grupo_carro in enumerate(carros):
            if not ativos[i]:
                continue

            carro = grupo_carro.sprite

            if not carro.vivo:
                fitness[i] -= 5
                ativos[i] = False
                continue

            fitness[i] += 1

            # Recompensa por checkpoints
            if carro.checkpoint_atual > progresso_checkpoints[i]:
                novos = carro.checkpoint_atual - progresso_checkpoints[i]
                fitness[i] += novos * 100
                progresso_checkpoints[i] = carro.checkpoint_atual

                # Se passou por todos checkpoints, terminou a volta
                if carro.checkpoint_atual >= len(CHECKPOINT_BARS):
                    fitness[i] += 2000
                    carro.vivo = False
                    ativos[i] = False

        for i, grupo_carro in enumerate(carros):
            if not ativos[i]:
                continue

            carro = grupo_carro.sprite
            entradas = carro.obter_dados()
            saidas = redes[i].ativar(entradas)

            if saidas[0] > 0.7:
                carro.direcao = 1
            elif saidas[1] > 0.7:
                carro.direcao = -1
            else:
                carro.direcao = 0

        for grupo_carro in carros:
            grupo_carro.draw(TELA)
            grupo_carro.update()

        pygame.display.update()
        CLOCK.tick(60)

    return fitness




def evoluir(redes, fitness, taxa_elite=0.2, taxa_mutacao=0.1):

    pares = list(zip(redes, fitness))
    pares.sort(key=lambda x: x[1], reverse=True)

    qtd_elite = max(1, int(len(redes) * taxa_elite))
    elite = [par[0].copiar() for par in pares[:qtd_elite]]

    nova_redes = elite.copy()

    while len(nova_redes) < len(redes):
        pai = random.choice(elite)
        mae = random.choice(elite)

        filho = RedeNeural.cruzar(pai, mae)
        filho.mutar(taxa_mutacao, intensidade=0.5)

        nova_redes.append(filho)

    return nova_redes



def main():
    redes = [RedeNeural([5, 6, 2]) for _ in range(TAMANHO_POPULACAO)]

    for geracao in range(GERACOES):
        print(f"==== Geração {geracao} ====")
        fitness = simular_geracao(redes)

        melhor = max(fitness)
        media = sum(fitness) / len(fitness)
        print(f"Melhor fitness: {melhor:.2f} | Média: {media:.2f}")

        redes = evoluir(redes, fitness)

    print("Treinamento finalizado.")
    pygame.quit()


if __name__ == "__main__":
    main()
