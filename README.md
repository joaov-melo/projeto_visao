# Projeto Visão Computacional — distância até a tela

Pipeline de visão computacional que, pela webcam e ao vivo, detecta o rosto, marca os cantos externos dos olhos (MediaPipe Face Mesh), mede a distância entre eles e a converte em centímetros até a câmera, avisando quando a pessoa chega perto demais da tela (caixa vermelha e mensagem).

No Windows, depois de clonar o repositório: crie o ambiente com `uv venv --python 3.11`, ative com `.venv\Scripts\activate`, instale com `uv pip install -r requirements.txt` e rode `python main.py` (feche com `q`).

Para rodar dentro do Docker com a webcam ao vivo, veja a seção abaixo. Reflexão sobre o projeto: [REFLEXAO.md](REFLEXAO.md).

---

## Detalhes para rodar com Docker

O container roda o mesmo `main.py`, ao vivo, com a webcam e a janela. No Windows a câmera não chega direto a um container, então ela faz este caminho:

```
webcam (Windows) --usbipd-win--> WSL2 (/dev/video0) --docker --device--> container
janela do container --WSLg--> Windows
```

### Pré-requisitos (Windows + WSL; para Linux nativo, veja "Rodando em Linux nativo")

- Windows 11 com WSL2 e Ubuntu.
- [usbipd-win](https://github.com/dorssel/usbipd-win) no Windows: `winget install --interactive --exact dorssel.usbipd-win`.
- Docker Engine instalado **dentro do Ubuntu do WSL** (não o Docker Desktop):
  ```bash
  sudo apt install -y docker.io
  sudo usermod -aG docker $USER
  sudo usermod -aG video $USER
  ```
  Feche e reabra o terminal do WSL e confira com `groups` (devem aparecer `docker` e `video`). O grupo `docker` permite usar o Docker sem `sudo`; o `video` só é necessário para testar a câmera com Python direto no WSL, fora do container. Se o `docker` disser "Cannot connect to the Docker daemon", rode `sudo service docker start`.

### 1. Levar a câmera ao WSL

No PowerShell **como administrador**:

```powershell
usbipd list                          # descubra o BUSID da webcam
usbipd bind --busid <BUSID>          # só na primeira vez
usbipd attach --wsl --busid <BUSID>  # a cada reinício do computador
```

No notebook usado no desenvolvimento, o BUSID da webcam é `1-6`. No WSL, confira com `ls /dev/video*` (deve aparecer `/dev/video0`).

Enquanto a câmera está no WSL, o Windows não consegue usá-la. Para devolver: `usbipd detach --busid <BUSID>`.

### 2. Build

No terminal do WSL, na pasta do projeto (o WSL enxerga o disco do Windows em `/mnt/c`):

```bash
cd /mnt/c/Users/SEU_USUARIO/Documents/projeto-visao
docker build -t projeto-visao .
```

### 3. Rodar

```bash
mkdir -p capturas
docker run --rm --device /dev/video0 \
  -e DISPLAY -e WAYLAND_DISPLAY -e XDG_RUNTIME_DIR \
  -v /tmp/.X11-unix:/tmp/.X11-unix -v /mnt/wslg:/mnt/wslg \
  -v "$(pwd)/capturas:/app/capturas" \
  projeto-visao
```

| Parte | Função |
| --- | --- |
| `--rm` | Apaga o container quando ele termina |
| `--device /dev/video0` | Entrega a câmera ao container |
| `-e DISPLAY -e WAYLAND_DISPLAY -e XDG_RUNTIME_DIR` | Diz ao OpenCV onde fica o sistema de janelas |
| `-v /tmp/.X11-unix:...` e `-v /mnt/wslg:...` | Compartilha os canais do WSLg para a janela aparecer no Windows |
| `-v "$(pwd)/capturas:/app/capturas"` | Volume: as fotos da captura automática ficam salvas fora do container |

Nenhuma porta é exposta (`-p`): o projeto não é uma API, é um pipeline ao vivo com janela.

### Rodando em Linux nativo

Os passos acima são para Windows + WSL. Num Linux nativo, a câmera e a janela já estão no mesmo sistema que o Docker: não precisa de usbipd nem de WSLg, e o código e o Dockerfile são os mesmos.

```bash
docker build -t projeto-visao .
xhost +local:docker            # autoriza o container a abrir janelas na tela
mkdir -p capturas
docker run --rm --device /dev/video0 \
  -e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
  -v "$(pwd)/capturas:/app/capturas" \
  projeto-visao
xhost -local:docker            # retira a autorização
```

- Não use o comando do WSL aqui: `/mnt/wslg`, `WAYLAND_DISPLAY` e `XDG_RUNTIME_DIR` só existem no WSL.
- Sem o `xhost +local:docker`, a janela não abre (erro de conexão com o display). Se o comando `xhost` não existir, instale o pacote `x11-xserver-utils` (Ubuntu/Debian).
- Se a webcam não for `/dev/video0` (notebooks com câmera infravermelha às vezes usam `/dev/video2`), veja as opções com `ls /dev/video*` e troque no `--device`.
- Se o usuário não estiver no grupo `docker`, use `sudo docker ...`.

### Por que `CAP_V4L2` + `MJPG` no Linux

Pelo usbipd, o formato padrão da câmera (sem compressão) não passa: a leitura dá `select() timeout`. Pedindo `MJPG` em 640x480, os frames chegam normalmente. A função `abrir_camera` em `pipeline.py` faz isso em qualquer Linux (no Linux nativo não é obrigatório, mas também funciona); no Windows usa o backend padrão. A resolução 640x480 é usada nos dois sistemas porque a calibração depende dela.

### O que aparece na tela

- **Caixa do rosto** (Face Detection): verde longe, vermelha perto.
- **Dois pontos** nos cantos externos dos olhos (landmarks 33 e 263 do Face Mesh).
- **px / cm**: distância entre os pontos em pixels (média móvel dos últimos 15 frames) e a estimativa em centímetros.
- **"MUITO PERTO! Afaste-se da tela"**: aparece abaixo de 35 cm e só some acima de 40 cm (histerese, para não piscar no limite). Também some quando o rosto sai da imagem.
- **FPS** e **Vezes perto**: quadros por segundo e quantas vezes a pessoa entrou no estado "perto" na sessão. A cada entrada, uma foto é salva em `capturas/`.

### Calibração e parâmetros

A conversão usa o modelo de câmera pinhole: o tamanho na imagem é inversamente proporcional à distância, `cm = DIST_CALIB_CM * PIXELS_CALIB / px`. Os valores estão no topo do `main.py`:

| Constante | Valor | Origem |
| --- | --- | --- |
| `N_SUAVIZACAO` | 15 | Teste parado: atraso ~0,23 s a ~29 FPS |
| `DIST_CALIB_CM` | 50 | Distância de referência |
| `PIXELS_CALIB` | 121 | Média de medições a 50, 60 e 80 cm |
| `ENTRA_PERTO_CM` / `SAI_PERTO_CM` | 35 / 40 | Histerese |

Para recalibrar (outra pessoa ou outra câmera): com o rosto a 50 cm da webcam, medidos com régua dos olhos até a lente, leia o `px` na tela e coloque o valor em `PIXELS_CALIB`.

### Limitações

- A calibração vale para um rosto, uma câmera e a resolução 640x480.
- Virar a cabeça de lado encolhe a distância entre os olhos na imagem, e o programa acha que a pessoa se afastou.
- Só um rosto é medido por vez.
- O `usbipd attach` precisa ser refeito a cada reinício do computador.
