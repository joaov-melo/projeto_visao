import cv2
import mediapipe as mp

from pipeline import (OLHO_A, OLHO_B, abrir_camera, caixa_em_pixels,
                      ponto_em_pixels, distancia)

VERDE = (0, 255, 0)
BRANCO = (255, 255, 255)

cap = abrir_camera(0)
detector = mp.solutions.face_detection.FaceDetection(min_detection_confidence=0.5)
malha = mp.solutions.face_mesh.FaceMesh(max_num_faces=1)

while True:
    ok, frame = cap.read()
    if not ok:
        break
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
        cv2.circle(frame, pa, 4, VERDE, -1)
        cv2.circle(frame, pb, 4, VERDE, -1)
        px = distancia(pa, pb)
        cv2.putText(frame, f"px: {px:.1f}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, BRANCO, 2)

    if caixa is not None:
        x, y, w, h = caixa
        cv2.rectangle(frame, (x, y), (x + w, y + h), VERDE, 2)

    cv2.imshow("Projeto Visao", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()