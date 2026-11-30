# GDCapture

GDCapture is an open-source Geometry Dash capture and browser-streaming project.

**Watch / join:** https://gd-capture.web.app  
**Source code:** https://github.com/refdagew/gdcapture

A Geode mod captures Geometry Dash gameplay and sends frames to a lightweight local server. The web app uses Firebase for room signaling and WebRTC for direct, low-latency video delivery to viewers.

## Features

- Browser-based rooms with shareable join codes
- Peer-to-peer WebRTC video
- Browser-native codec negotiation for broad viewer compatibility
- STUN discovery through Cloudflare and Google
- Inline video playback with a manual playback fallback for browsers such as iOS Safari
- In-page maximized viewer
- Windows x64 Geode mod build through GitHub Actions

## Compatibility and network notes

The viewer uses the browser's native WebRTC implementation and negotiates a codec supported by both peers. Recent Chrome, Edge, Firefox, and Safari versions are the intended viewer targets. Some mobile browsers require a tap before video playback can begin.

Connections attempt direct peer-to-peer networking using multiple STUN providers. STUN helps peers discover reachable network addresses; it does not relay video. Some restrictive networks, carrier networks, or NAT configurations require a TURN relay. This project does not currently include a TURN service, so a direct connection cannot be guaranteed on every network.

Actual frame rate depends on the host, capture pipeline, browser, and network. The current capture target is 640×360 at up to 60 FPS. Audio is not currently streamed.

## Host setup

The streaming host runs Geometry Dash on Windows with the GDCapture Geode mod, plus the local frame receiver on the computer hosting the browser session.

Install the Python dependency and start the local server:

```bash
python3 -m pip install -r server/requirements.txt
python3 server/server.py
```

Open the website on the host computer, create a room, connect the local server, and share the room code with viewers.

## Project details

- Geometry Dash: Windows 2.2081
- Geode SDK: 5.11.2
- Build target: Windows x64

GitHub Actions builds the Windows Geode package. Build artifacts are available from successful workflow runs.
