import math
import platform
from collections import deque

import cv2

OLHO_A = 33   # canto externo de um dos olhos
OLHO_B = 263   # canto externo do outro olho


def abrir_camera(indice=0):
    if platform.system() == "Linux":
        cap = cv2.VideoCapture(indice, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    else:
        cap = cv2.VideoCapture(indice)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


def caixa_em_pixels(deteccao, largura, altura):
    c = deteccao.location_data.relative_bounding_box   
    return (int(c.xmin * largura), int(c.ymin * altura),
            int(c.width * largura), int(c.height * altura))


def ponto_em_pixels(landmark, largura, altura):
    return (int(landmark.x * largura), int(landmark.y * altura))


def distancia(p1, p2):
    return math.dist(p1, p2)


class MediaMovel:
    def __init__(self, n):
        self.historico = deque(maxlen=n)

    def adicionar(self, valor):
        self.historico.append(valor)
        return sum(self.historico) / len(self.historico)


def pixels_para_cm(pixels, dist_calib_cm, pixels_calib):
    return dist_calib_cm * pixels_calib / pixels


class Histerese:
    def __init__(self, entra, sai):
        self.entra = entra   
        self.sai = sai       
        self.perto = False

    def atualizar(self, cm):
        """Devolve True só no frame em que entrou no estado perto."""
        if not self.perto and cm < self.entra:
            self.perto = True
            return True
        if self.perto and cm > self.sai:
            self.perto = False
        return False