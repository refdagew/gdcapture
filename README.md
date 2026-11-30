# GDCapture

A Geometry Dash capture and streaming project.

## Current target

- Geometry Dash: Windows 2.2081
- Geode SDK: 5.11.2
- Build target: Windows x64 (Win64)

## Build

GitHub Actions builds the Windows Geode package on pushes to `main`, pull requests, and manual workflow dispatches.

Download the `GDCapture-Win64` artifact from the workflow run.

## Firebase web app

The initial web UI lives in `web/index.html`. Firebase configuration is initialized in that file using the project config supplied for GDCapture.

Before using the page:

1. In Firebase Console, enable **Authentication → Sign-in method → Anonymous**.
2. Create the Cloud Firestore database.
3. Deploy the rules in `firestore.rules`.
4. Deploy Hosting from the repository root with the Firebase CLI: `firebase deploy --only firestore:rules,hosting`.

The root `firebase.json` configures Hosting to serve the `web/` directory and points Firestore at `firestore.rules`. `firebase-rules.json` is a copy of that JSON configuration for reference; Firestore security rules themselves are the plain-text `firestore.rules` file.

## Local WebSocket server (macOS)

From the repository root, run:

```bash
python3 -m pip install -r server/requirements.txt
python3 server/server.py
```

The server listens only on `127.0.0.1`: browser WebSocket on port `8765`, and a local HTTP handshake endpoint for the Geode mod on port `8766`. Open the hosted GDCapture page on the same Mac, click **Connect local server**, and look for **WebSocket round-trip successful**. Start Geometry Dash with the updated Geode mod installed; the server terminal should print `GEODE MOD CONNECTED`. Stop the server with Ctrl+C.

This now receives live RGBA frames from the Geode mod at up to 5 FPS, downscaled to a maximum of 640×360. The hosted page polls the local server and displays a preview on the same Mac. Frames are currently uncompressed and stay on the local machine.

## Current development status

The current mod hooks `CCDirector::drawScene`, reads the OpenGL framebuffer, downsizes it, and posts raw RGBA frames to the local Mac server. The web page displays those frames as a local preview. Firebase room creation/joining and the WebSocket connectivity test remain available.

**Not implemented yet:** audio capture, frame compression, WebRTC negotiation, and streaming to remote viewers. The current preview is local to the Mac running Geometry Dash.
