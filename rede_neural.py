import random
import math


def relu(x: float) -> float:
    return x if x > 0 else 0.0


def sigmoid(x: float) -> float:
    # usado na saída, para ter valores entre 0 e 1
    try:
        return 1.0 / (1.0 + math.exp(-x))
    except OverflowError:
        return 0.0 if x < 0 else 1.0


class RedeNeural:
    """
    Rede Neural totalmente conectada, com topologia fixa.
    Ex: tamanhos_camadas = [5, 6, 2]  -> 5 entradas, 6 neurônios ocultos, 2 saídas.
    """

    def __init__(self, tamanhos_camadas):
        self.tamanhos = list(tamanhos_camadas)

        # pesos[layer][i][j] -> peso da conexão do neurônio j da camada anterior para neurônio i da camada atual
        self.pesos = []
        self.biases = []

        for i in range(1, len(self.tamanhos)):
            entrada = self.tamanhos[i - 1]
            saida = self.tamanhos[i]

            # matriz (saida x entrada)
            camada_pesos = [[random.uniform(-1.0, 1.0) for _ in range(entrada)] for _ in range(saida)]
            camada_biases = [random.uniform(-1.0, 1.0) for _ in range(saida)]

            self.pesos.append(camada_pesos)
            self.biases.append(camada_biases)

    def copiar(self):
        """Retorna uma cópia profunda da rede."""
        nova = RedeNeural(self.tamanhos)
        nova.pesos = [[list(linha) for linha in camada] for camada in self.pesos]
        nova.biases = [list(camada) for camada in self.biases]
        return nova

    def ativar(self, entradas):
        """
        Faz a passagem feedforward.
        `entradas` deve ser uma lista do tamanho tamanhos[0].
        Retorna uma lista com as saídas da última camada.
        """
        ativacoes = list(entradas)

        for idx_camada in range(len(self.pesos)):
            nova_ativacao = []
            pesos_camada = self.pesos[idx_camada]
            bias_camada = self.biases[idx_camada]

            for i in range(len(pesos_camada)):  # para cada neurônio da camada atual
                soma = bias_camada[i]
                for j in range(len(pesos_camada[i])):  # neurônios da camada anterior
                    soma += pesos_camada[i][j] * ativacoes[j]

                # função de ativação:
                if idx_camada < len(self.pesos) - 1:
                    # camadas ocultas
                    nova_ativacao.append(relu(soma))
                else:
                    # camada de saída
                    nova_ativacao.append(sigmoid(soma))

            ativacoes = nova_ativacao

        return ativacoes

    def mutar(self, taxa_mutacao=0.1, intensidade=0.5):
        """
        Muda um pouco os pesos e biases aleatoriamente.
        taxa_mutacao: probabilidade de cada peso/bias ser perturbado
        intensidade: quanto pode mudar (desvio máximo)
        """
        for camada in range(len(self.pesos)):
            # mutar pesos
            for i in range(len(self.pesos[camada])):
                for j in range(len(self.pesos[camada][i])):
                    if random.random() < taxa_mutacao:
                        self.pesos[camada][i][j] += random.uniform(-intensidade, intensidade)

            # mutar biases
            for i in range(len(self.biases[camada])):
                if random.random() < taxa_mutacao:
                    self.biases[camada][i] += random.uniform(-intensidade, intensidade)

    @staticmethod
    def cruzar(pai, mae):
        """
        Gera um filho combinando pesos/bias do pai e da mãe.
        """
        filho = pai.copiar()
        for camada in range(len(filho.pesos)):
            for i in range(len(filho.pesos[camada])):
                for j in range(len(filho.pesos[camada][i])):
                    if random.random() < 0.5:
                        filho.pesos[camada][i][j] = mae.pesos[camada][i][j]
            for i in range(len(filho.biases[camada])):
                if random.random() < 0.5:
                    filho.biases[camada][i] = mae.biases[camada][i]
        return filho
