# YouTube Playlist Downloader

Aplicativo desktop simples para baixar playlists do YouTube utilizando `yt-dlp`.

## Pré-requisitos

- Python 3.10+
- `ffmpeg` disponível no sistema (necessário para mesclar vídeo e áudio)

Instale as dependências do projeto:

```bash
pip install -r requirements.txt
```

## Como usar

Execute a aplicação com o comando:

```bash
python -m ytdownloader_app
```

Informe o link da playlist do YouTube e escolha a pasta onde os vídeos serão salvos.
O aplicativo baixa cada vídeo em formato MP4 com áudio e substitui espaços no nome do
arquivo por `_`.
