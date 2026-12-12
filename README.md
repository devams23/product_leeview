<div align="center">
  <img src="logo.svg" alt="LeeView" width="88" />
  <h1>LeeView</h1>
  <p><b>A voice mock interview on any LeetCode problem.</b></p>
</div>

Open a LeetCode problem, click **Start interview**, and talk. An AI interviewer asks you to clarify the problem, explain your approach, write the code and walk through it, just like a real interview. When you finish you get a scored debrief, and every session is saved on your dashboard.

LeeView runs on your own computer, with your own API keys. There is no account and no sign-in, and your interviews stay in a database on your machine.

## Quick start

You need [Docker](https://docs.docker.com/get-docker/) and Chrome.

**1. Start LeeView**

```bash
docker run -d --name leeview -p 127.0.0.1:8000:8000 -v leeview-data:/data --restart unless-stopped ghcr.io/devams23/leeview
```

**2. Add your keys.** Open [http://localhost:8000](http://localhost:8000), go to **Settings**, and add a [Deepgram](https://console.deepgram.com) key (it powers the voice) and at least one model key (see [Providers](#providers)).

**3. Install the extension.** Download [leeview-extension.zip](https://github.com/devams23/product_leeview/releases/latest/download/leeview-extension.zip) (the dashboard links it too) and unzip it. Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked**, and pick the `leeview-extension` folder.

Now open any LeetCode problem and click **Start interview**. The first time, Chrome asks for the microphone, and it may ask whether leetcode.com may reach devices on your local network. Allow both: that is how the extension talks to LeeView on `localhost:8000`.

To update, run `docker pull ghcr.io/devams23/leeview`, then `docker rm -f leeview` and run step 1 again. Your data lives in the `leeview-data` volume and is kept.

> [!WARNING]
> **Keep the port on your own machine.** The command above publishes it on `127.0.0.1` only. LeeView has no sign-in in this mode, so anyone who can reach port 8000 can use your saved keys and read your interviews. Do not change it to `-p 8000:8000` on a shared network, and do not put it on the internet.

### Using a different address

If LeeView runs on another port, for example `-p 127.0.0.1:9000:8000`, click the LeeView icon in Chrome, open **Advanced: server address**, and enter `http://localhost:9000`.

Plain `http://` only works for `localhost` and `127.0.0.1`. LeetCode is an `https://` page, so Chrome blocks its calls to any other plain-http address. Another machine needs an `https://` address in front of LeeView, and that host name added to `ALLOWED_HOSTS` (see [app/backend/.env.example](app/backend/.env.example)). Chrome asks once for permission to reach a new address.

## Providers

| Provider | What it is for | What you enter in Settings |
| --- | --- | --- |
| [Deepgram](https://console.deepgram.com) | Speech-to-text and the interviewer's voice. **Required.** | API key |
| OpenAI-compatible | Any server that speaks the OpenAI chat API: OpenAI, Groq, Together, Ollama, LM Studio and more | Base URL, model id and key |
| [OpenRouter](https://openrouter.ai/settings/keys) | Hundreds of hosted models with one key | API key |
| [NVIDIA NIM](https://build.nvidia.com) | NVIDIA's hosted models | API key |

You need at least one model provider. If you add more than one, the others are fallbacks: when a turn fails on one, it is retried on the next.

Pick a fast instruct model rather than a reasoning model: the interviewer speaks every reply, so time to answer matters more than deep thinking. Small free models are usually too weak to judge code.

To use **Ollama or LM Studio on the same computer**, use `http://host.docker.internal:11434/v1` (Ollama) or `http://host.docker.internal:1234/v1` (LM Studio) as the base URL, not `localhost`: inside the container, `localhost` is the container itself. On Linux, add `--add-host=host.docker.internal:host-gateway` to the `docker run` command.

Keys are encrypted before they are stored (Fernet, with a secret generated into the data volume), are only ever shown masked, and are never sent back to the browser. The extension opens the microphone stream with a Deepgram token that lasts 60 seconds, so the key itself never leaves the server.

## How it works

```mermaid
flowchart LR
    subgraph Chrome
        EXT["Extension panel<br/>on LeetCode"]
        DASH["Dashboard<br/>localhost:8000"]
    end

    subgraph Docker["LeeView container, port 8000"]
        WS["Interview socket<br/>state machine"]
        KEYS["Key store<br/>encrypted"]
        TOKEN["/api/stt/token"]
        DB[("SQLite<br/>/data volume")]
    end

    STT["Deepgram<br/>speech-to-text"]
    LLM["Your model provider"]
    TTS["Deepgram<br/>voice"]

    DASH -- "save keys" --> KEYS
    EXT -- "1. ask for a mic token" --> TOKEN
    TOKEN -- "60s token from your key" --> EXT
    EXT -- "2. your voice" --> STT
    STT -- "transcript" --> EXT
    EXT -- "3. what you said + your code" --> WS
    WS -- "prompt" --> LLM
    WS -- "reply text" --> TTS
    TTS -- "audio" --> WS
    WS -- "4. voice + captions" --> EXT
    WS -- "transcript, code, debrief" --> DB
    KEYS --- DB
```

One container serves everything on port 8000: the dashboard at `/`, the API under `/api`, and the extension zip at `/extension.zip`.

1. **Speak.** The extension streams your mic straight to Deepgram using a short-lived token the server mints from your key.
2. **The interviewer answers.** Each turn sends your words and the current editor code over one WebSocket. The server moves the interview through its stages, asks the model, and streams the spoken reply back as audio.
3. **Debrief.** At the end the model scores approach, communication, correctness, code quality and time. The dashboard shows it next to the transcript and your code.

**Dropped connections resume.** If the socket drops (Wi-Fi blip, laptop sleep, container restart), the extension reconnects and the interview picks up where it stopped. A dropped interview is kept for 45 seconds.

## Contributing

```bash
git clone https://github.com/devams23/product_leeview.git
cd product_leeview
docker compose up --build      # builds the image from source, serves http://localhost:8000
```

The extension build from source is in `app/extension/dist` after `npm ci && npm run build` in `app/extension`. Load that folder unpacked.

For live reload, run the parts separately:

```bash
# Backend: http://localhost:8000
cd app/backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
DATA_DIR=./data uvicorn main:app --app-dir src --reload --port 8000

# Dashboard: http://localhost:5173, proxies /api to the backend
cd app/dashboard && npm ci && npm run dev

# Extension: rebuild, then click reload on chrome://extensions
cd app/extension && npm ci && npm run build
```

Every backend setting is optional and documented in [app/backend/.env.example](app/backend/.env.example). `LLM_PROVIDER=mock` gives canned replies, for UI work without any keys.

| Path | What it is |
| --- | --- |
| `app/extension` | Chrome extension (Manifest V3, React, Vite): the interview panel on LeetCode |
| `app/dashboard` | Dashboard (React, Vite, Tailwind): history, analytics, settings. Also builds the public landing page |
| `app/backend` | FastAPI: interview socket, state machine, model and voice providers, key store, SQLite storage |
| `supabase/` | Schema for the experimental hosted mode, see [docs/self-hosting-supabase.md](docs/self-hosting-supabase.md) |

### Tests

None of the tests call a real model or voice API. Provider HTTP is scripted, so a full interview runs offline, covering provider fallback, resume after a drop, and key handling.

```bash
cd app/backend && pytest -q
cd app/extension && npm test
```

## Licence

[MIT](LICENSE).

LeeView is an independent project. It is not affiliated with, endorsed by or sponsored by LeetCode.
