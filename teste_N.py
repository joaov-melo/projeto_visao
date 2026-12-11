import time
import statistics
import cv2
import mediapipe as mp

from pipeline import OLHO_A, OLHO_B, abrir_camera, ponto_em_pixels, distancia, MediaMovel

BRANCO = (255, 255, 255)
SEGUNDOS = 5
VALORES_N = [5, 15, 30]

cap = abrir_camera(0)
malha = mp.solutions.face_mesh.FaceMesh(max_num_faces=1)
medias = {n: MediaMovel(n) for n in VALORES_N}
registros = {"cru": [], **{n: [] for n in VALORES_N}}

gravando = False
inicio = None
n_frames = 0

while True:
    ok, frame = cap.read()
    if not ok:
        break
    altura, largura = frame.shape[:2]
    res_mesh = malha.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    if res_mesh.multi_face_landmarks:
        pontos = res_mesh.multi_face_landmarks[0].landmark
        cru = distancia(ponto_em_pixels(pontos[OLHO_A], largura, altura),
                        ponto_em_pixels(pontos[OLHO_B], largura, altura))
        suaves = {n: medias[n].adicionar(cru) for n in VALORES_N}
        if gravando:
            registros["cru"].append(cru)
            for n in VALORES_N:
                registros[n].append(suaves[n])
            n_frames += 1

    if gravando:
        restante = SEGUNDOS - (time.time() - inicio)
        cv2.putText(frame, f"FIQUE PARADO: {restante:.1f} s", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, BRANCO, 2)
        if restante <= 0:
            break
    else:
        cv2.putText(frame, "Sente parado e aperte ESPACO", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, BRANCO, 2)

    cv2.imshow("Teste do N", frame)
    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord(" ") and not gravando:
        gravando, inicio = True, time.time()
    if tecla == ord("q"):
        break

duracao = time.time() - inicio if inicio else 0
cap.release()
cv2.destroyAllWindows()

if n_frames < 10:
    print("Poucos frames com rosto. Rode de novo, olhando para a camera.")
else:
    fps = n_frames / duracao
    print(f"\nFrames gravados: {n_frames} em {duracao:.1f} s  ->  FPS ~ {fps:.1f}\n")
    print(f"{'serie':>6} | {'variacao (max-min) px':>22} | {'desvio padrao px':>16} | {'atraso aprox':>12}")
    for chave in ["cru"] + VALORES_N:
        v = registros[chave]
        # descarta o primeiro segundo, enquanto as medias ainda enchem
        v = v[int(fps):] or v
        faixa = max(v) - min(v)
        desvio = statistics.pstdev(v)
        atraso = "-" if chave == "cru" else f"{(chave - 1) / 2 / fps:.2f} s"
        nome = "cru" if chave == "cru" else f"N={chave}"
        print(f"{nome:>6} | {faixa:>22.2f} | {desvio:>16.2f} | {atraso:>12}")