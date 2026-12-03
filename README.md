# SpotLoad

Find a track on Spotify and YouTube, tag the audio with the Spotify metadata and download it.

## Setup

```bash
pip install -r requirements.txt   # aria2c must also be installed
export SPOTIFY_CLIENT_ID=...      # see .env.example for every option
export SPOTIFY_CLIENT_SECRET=...
python -m app.api
```

Set `FLASK_DEBUG=1` for the debug reloader (local use only).

## Docker

```bash
docker build -t spotload .
docker run -p 10000:10000 --env-file .env spotload
```
