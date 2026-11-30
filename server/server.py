#!/usr/bin/env python3
"""GDCapture local frame receiver, browser WebSocket, and Geode handshake."""
import asyncio
import json
import logging
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Thread

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

HOST = "127.0.0.1"
WS_PORT = 8765
HTTP_PORT = 8766
MAX_FRAME_BYTES = 640 * 360 * 4
MAX_MESSAGE_SIZE = 16 * 1024 * 1024

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
frame_lock = Lock()
latest_frame = b""
latest_width = 0
latest_height = 0
frame_count = 0


class GeodeHandler(BaseHTTPRequestHandler):
    def add_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Frame-Width, X-Frame-Height")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Expose-Headers", "X-Frame-Width, X-Frame-Height, X-Frame-Count")
        self.send_header("Cache-Control", "no-store")

    def do_OPTIONS(self):
        self.send_response(204)
        self.add_cors()
        self.end_headers()

    def do_POST(self):
        global latest_frame, latest_width, latest_height, frame_count
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > MAX_FRAME_BYTES:
            self.send_error(413, "Frame too large")
            return

        body = self.rfile.read(length)
        if self.path == "/geode-loaded":
            logging.info("GEODE MOD CONNECTED: %s", body[:4096].decode("utf-8", "replace"))
            self.send_json(200, {"ok": True, "message": "GDCapture received Geometry Dash mod handshake"})
            return

        if self.path == "/frame":
            try:
                width = int(self.headers.get("X-Frame-Width", "0"))
                height = int(self.headers.get("X-Frame-Height", "0"))
            except ValueError:
                self.send_error(400, "Invalid frame dimensions")
                return
            if not (1 <= width <= 640 and 1 <= height <= 360) or len(body) != width * height * 4:
                self.send_error(400, "Frame dimensions do not match RGBA payload")
                return
            with frame_lock:
                latest_frame = body
                latest_width = width
                latest_height = height
                frame_count += 1
                count = frame_count
            if count == 1 or count % 100 == 0:
                logging.info("Received game frame %d (%dx%d, %d bytes)", count, width, height, len(body))
            self.send_json(200, {"ok": True, "frame": count})
            return

        self.send_error(404)

    def do_GET(self):
        if self.path == "/frame":
            with frame_lock:
                body = latest_frame
                width = latest_width
                height = latest_height
                count = frame_count
            if not body:
                self.send_response(204)
                self.add_cors()
                self.end_headers()
                return
            self.send_response(200)
            self.add_cors()
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Frame-Width", str(width))
            self.send_header("X-Frame-Height", str(height))
            self.send_header("X-Frame-Count", str(count))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/status":
            with frame_lock:
                data = {"frames": frame_count, "width": latest_width, "height": latest_height}
            self.send_json(200, data)
            return
        self.send_error(404)

    def send_json(self, code, data):
        payload = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.add_cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        logging.info("HTTP " + fmt, *args)


async def handle_client(websocket):
    peer = websocket.remote_address
    logging.info("Browser connected: %s", peer)
    await websocket.send(json.dumps({
        "type": "server-ready",
        "message": "GDCapture local server is ready",
        "utc": datetime.now(timezone.utc).isoformat(),
    }))
    try:
        async for message in websocket:
            if isinstance(message, bytes):
                logging.info("Received binary WebSocket payload: %d bytes", len(message))
                await websocket.send(message)
            else:
                logging.info("Received text: %s", message[:300])
                await websocket.send(json.dumps({"type": "echo", "message": message[:300]}))
    except ConnectionClosed:
        pass
    finally:
        logging.info("Browser disconnected: %s", peer)


async def main():
    http_server = ThreadingHTTPServer((HOST, HTTP_PORT), GeodeHandler)
    Thread(target=http_server.serve_forever, daemon=True).start()
    logging.info("Geode HTTP endpoint: http://%s:%d/geode-loaded", HOST, HTTP_PORT)
    logging.info("Frame receiver: http://%s:%d/frame", HOST, HTTP_PORT)
    logging.info("Browser WebSocket: ws://%s:%d", HOST, WS_PORT)
    try:
        async with serve(handle_client, HOST, WS_PORT, max_size=MAX_MESSAGE_SIZE,
                         ping_interval=20, ping_timeout=20):
            await asyncio.Future()
    finally:
        http_server.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("GDCapture server stopped.")
