import cv2

from pipeline import abrir_camera

cap = abrir_camera(0)

while True:
    ok, frame = cap.read()
    if not ok:
        break

    cv2.imshow("Projeto Visao", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()