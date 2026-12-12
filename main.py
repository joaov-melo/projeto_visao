import os
import time

import cv2
import mediapipe as mp

from pipeline import (OLHO_A, OLHO_B, abrir_camera, caixa_em_pixels,
                      ponto_em_pixels, distancia, MediaMovel,
                      pixels_para_cm, Histerese)

N_SUAVIZACAO = 15
DIST_CALIB_CM = 50
PIXELS_CALIB = 121
ENTRA_PERTO_CM = 35
SAI_PERTO_CM = 40

VERDE = (0, 255, 0)
VERMELHO = (0, 0, 255)
BRANCO = (255, 255, 255)
MENSAGEM = "MUITO PERTO! Afaste-se da tela"

cap = abrir_camera(0)
detector = mp.solutions.face_detection.FaceDetection(min_detection_confidence=0.5)
malha = mp.solutions.face_mesh.FaceMesh(max_num_faces=1)
suavizador = MediaMovel(N_SUAVIZACAO)
estado = Histerese(ENTRA_PERTO_CM, SAI_PERTO_CM)

os.makedirs("capturas", exist_ok=True)
contador = 0
fps_suavizado = MediaMovel(15)
t_anterior = time.time()

while True:
    ok, frame = cap.read()
    if not ok:
        break
    agora = time.time()
    fps = fps_suavizado.adicionar(1 / max(agora - t_anterior, 1e-6))
    t_anterior = agora

    altura, largura = frame.shape[:2]
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    caixa = None
    res_det = detector.process(frame_rgb)
    if res_det.detections:
        caixa = caixa_em_pixels(res_det.detections[0], largura, altura)

    res_mesh = malha.process(frame_rgb)
    if res_mesh.multi_face_landmarks:
        pontos = res_mesh.multi_face_landmarks[0].landmark
        pa = ponto_em_pixels(pontos[OLHO_A], largura, altura)
        pb = ponto_em_pixels(pontos[OLHO_B], largura, altura)
        px = suavizador.adicionar(distancia(pa, pb))
        cm = pixels_para_cm(px, DIST_CALIB_CM, PIXELS_CALIB)
        entrou = estado.atualizar(cm)
        cor_pontos = VERMELHO if estado.perto else VERDE
        cv2.circle(frame, pa, 4, cor_pontos, -1)
        cv2.circle(frame, pb, 4, cor_pontos, -1)
        if entrou:
            contador += 1
            nome = time.strftime("capturas/perto_%Y%m%d_%H%M%S.jpg")
            cv2.imwrite(nome, frame)
        cv2.putText(frame, f"px: {px:.1f}  cm: {cm:.0f}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, BRANCO, 2)
    else:
        estado.perto = False
        suavizador.historico.clear()
    cor = VERMELHO if estado.perto else VERDE
    if caixa is not None:
        x, y, w, h = caixa
        cv2.rectangle(frame, (x, y), (x + w, y + h), cor, 2)
    if estado.perto:
        cv2.putText(frame, MENSAGEM, (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, VERMELHO, 2)

    cv2.putText(frame, f"FPS: {fps:.0f}   Vezes perto: {contador}", (20, altura - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, BRANCO, 2)

    cv2.imshow("Projeto Visao", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()