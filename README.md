# SpotLoad

Find a track on Spotify and YouTube, tag the audio with the Spotify metadata and download it.

## Requirements

- Python 3.10 or newer
- [aria2](https://aria2.github.io/): SpotLoad downloads audio with `aria2c`, so it must be installed and on your `PATH`.

| System | Command |
| --- | --- |
| Debian / Ubuntu | `sudo apt install aria2` |
| macOS (Homebrew) | `brew install aria2` |
| Windows (winget) | `winget install aria2.aria2` |

Check that it works:

```bash
aria2c --version
```

The Docker image already includes aria2, so this is only needed when you run the app directly.

## Setup

```bash
pip install -r requirements.txt
export SPOTIFY_CLIENT_ID=...      # see .env.example for every option
export SPOTIFY_CLIENT_SECRET=...
python -m app.api
```

Create the Spotify credentials at https://developer.spotify.com/dashboard. On Windows, use `set` (cmd) or `$env:NAME="value"` (PowerShell) instead of `export`.

Set `FLASK_DEBUG=1` for the debug reloader (local use only).

## Docker

```bash
docker build -t spotload .
docker run -p 10000:10000 --env-file .env spotload
```

## Environment variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `SPOTIFY_CLIENT_ID` | yes | | Spotify app client ID |
| `SPOTIFY_CLIENT_SECRET` | yes | | Spotify app client secret |
| `CONVERTER_URL` | no | built-in worker URL | Audio converter service |
| `CONVERT_TIMEOUT` | no | `30` | Seconds to wait for a conversion |
| `DOWNLOAD_TIMEOUT` | no | `120` | Seconds to wait for aria2c |
| `LOG_LEVEL` | no | `INFO` | Logging level |
| `HOST` / `PORT` | no | `127.0.0.1` / `5000` | Local dev server (`python -m app.api`) |
