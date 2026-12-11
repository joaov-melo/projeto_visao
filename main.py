import cv2
import mediapipe as mp

from pipeline import abrir_camera, caixa_em_pixels

VERDE = (0, 255, 0)

cap = abrir_camera(0)
detector = mp.solutions.face_detection.FaceDetection(min_detection_confidence=0.5)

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

    if caixa is not None:
        x, y, w, h = caixa
        cv2.rectangle(frame, (x, y), (x + w, y + h), VERDE, 2)

    cv2.imshow("Projeto Visao", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()