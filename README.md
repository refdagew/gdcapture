# GDCapture

GDCapture captures Geometry Dash gameplay and streams it to viewers in a web browser using WebRTC.

**Website:** https://gd-capture.web.app  
**Source code:** https://github.com/refdagew/gdcapture

## How it works

- A Geode mod captures the Geometry Dash frame.
- A lightweight local server receives frames from the game.
- The web app coordinates rooms and establishes a peer-to-peer WebRTC video connection.
- Viewers join with a room code using a modern browser.

The current capture target is 640×360 at up to 60 FPS. Actual frame rate and connection quality depend on the host computer, browser, and network. Audio is not currently streamed.

## Compatibility

The viewer uses the browser's native WebRTC implementation and negotiates a mutually supported video codec. Safari on iPhone and iPad may require a user tap to start one-way video playback. Direct peer-to-peer connections work on many networks; some network configurations require a TURN relay, which is not currently bundled.

## Project

- Geometry Dash: Windows 2.2081
- Geode SDK: 5.11.2
- Build target: Windows x64

GitHub Actions builds the Windows Geode package. Build artifacts are attached to successful workflow runs.

## Local capture server

The host computer runs the local server that receives frames from the Geode mod. Install the Python dependencies and start the server:

```bash
python3 -m pip install -r server/requirements.txt
python3 server/server.py
```

The server listens on localhost. Open the website on the host computer, create a room, and connect the local server. Viewers can join using the room code.
