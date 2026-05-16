"""
Implementation: FlaskVisualizer

Serves a live annotated video stream and JSON status endpoint over HTTP so
the pipeline can be monitored from any browser on the same WiFi network.

Start it before calling pipeline.run(), then pass viz.on_cycle as the
on_cycle callback when constructing TrackingPipeline.

Routes:
    GET /        — HTML monitoring page (self-contained, no CDN)
    GET /stream  — MJPEG video stream  (multipart/x-mixed-replace)
    GET /status  — JSON status snapshot polled by the page's JS

Frame overlays (rendered in order):
    1. Detection boxes       — grey,   thickness=1
    2. Non-target track boxes — yellow, thickness=2  + track_id + sim label
    3. Target track box      — green,  thickness=3  + TARGET label
    4. Recovery state banner — full-width semi-transparent bar at top
    5. Motor command arrow   — bottom-centre, linear=up, angular=left/right
    6. Cycle-time HUD        — bottom-left corner
"""

import logging
import socket
import threading
import time
from typing import List, Optional

import cv2
import numpy as np
from flask import Flask, Response, jsonify

from models import Detection, MotorCommand, Track

# ── Drawing constants ─────────────────────────────────────────────────────────

_BANNER_H        = 36          # pixels, recovery state banner height
_ARROW_ANG_SCALE = 120         # pixels per rad/s of angular command
_ARROW_LIN_SCALE = 80          # pixels per m/s of linear command
_FONT            = cv2.FONT_HERSHEY_SIMPLEX

# BGR colours
_COL_DETECTION = (180, 180, 180)   # grey
_COL_TRACK     = (0, 215, 255)     # yellow
_COL_TARGET    = (0, 220, 0)       # green
_COL_ARROW     = (255, 255, 255)   # white
_COL_HUD       = (200, 200, 200)   # light grey

_BANNER_COLOURS = {
    "TRACKING":       (0, 180, 0),    # green
    "SEARCH_SPIN":    (0, 140, 255),  # orange
    "SEARCH_ADVANCE": (0, 140, 255),
    "BLE_HUNT":       (0, 140, 255),
    "LOST_IDLE":      (0, 0, 200),    # red
}

# ── HTML page (self-contained) ────────────────────────────────────────────────

_HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>ChildGuard Rover</title>
<style>
  body { margin:0; background:#111; color:#eee; font-family:monospace; display:flex; height:100vh; }
  #video-col { flex:1; display:flex; align-items:center; justify-content:center; }
  #video-col img { max-width:100%; max-height:100vh; display:block; }
  #status-col { width:260px; padding:16px; background:#1a1a1a; overflow-y:auto; }
  h2 { margin:0 0 12px; font-size:14px; color:#aaa; text-transform:uppercase; letter-spacing:1px; }
  .row { display:flex; justify-content:space-between; padding:5px 0; border-bottom:1px solid #2a2a2a; font-size:13px; }
  .label { color:#888; }
  .val { color:#eee; font-weight:bold; }
  .state-TRACKING       { color:#4cff4c; }
  .state-SEARCH_SPIN    { color:#ffaa00; }
  .state-SEARCH_ADVANCE { color:#ffaa00; }
  .state-BLE_HUNT       { color:#ffaa00; }
  .state-LOST_IDLE      { color:#ff4444; }
</style>
</head>
<body>
<div id="video-col"><img src="/stream" alt="live feed"></div>
<div id="status-col">
  <h2>ChildGuard Rover</h2>
  <div class="row"><span class="label">State</span><span id="s-state" class="val">—</span></div>
  <div class="row"><span class="label">Target found</span><span id="s-target" class="val">—</span></div>
  <div class="row"><span class="label">Similarity</span><span id="s-sim" class="val">—</span></div>
  <div class="row"><span class="label">H error</span><span id="s-herr" class="val">—</span></div>
  <div class="row"><span class="label">Linear (m/s)</span><span id="s-lin" class="val">—</span></div>
  <div class="row"><span class="label">Angular (r/s)</span><span id="s-ang" class="val">—</span></div>
  <div class="row"><span class="label">Cycle (ms)</span><span id="s-ms" class="val">—</span></div>
  <div class="row"><span class="label">Cycles lost</span><span id="s-lost" class="val">—</span></div>
  <div class="row"><span class="label">Detections</span><span id="s-det" class="val">—</span></div>
  <div class="row"><span class="label">Tracks</span><span id="s-trk" class="val">—</span></div>
  <div class="row"><span class="label">Cycle #</span><span id="s-cyc" class="val">—</span></div>
</div>
<script>
function fmt(v, digits) { return typeof v === 'number' ? v.toFixed(digits) : v; }
function poll() {
  fetch('/status').then(r => r.json()).then(d => {
    const state = d.recovery_state || '—';
    const el = document.getElementById('s-state');
    el.textContent = state;
    el.className = 'val state-' + state;
    document.getElementById('s-target').textContent = d.target_found ? 'YES' : 'no';
    document.getElementById('s-sim').textContent    = fmt(d.target_sim, 3);
    document.getElementById('s-herr').textContent   = fmt(d.last_h_error, 3);
    document.getElementById('s-lin').textContent    = fmt(d.linear, 3);
    document.getElementById('s-ang').textContent    = fmt(d.angular, 3);
    document.getElementById('s-ms').textContent     = fmt(d.cycle_ms, 1);
    document.getElementById('s-lost').textContent   = d.cycles_lost;
    document.getElementById('s-det').textContent    = d.detections;
    document.getElementById('s-trk').textContent    = d.tracks;
    document.getElementById('s-cyc').textContent    = d.cycle;
  }).catch(() => {});
}
setInterval(poll, 500);
poll();
</script>
</body>
</html>"""


# ── Visualizer ────────────────────────────────────────────────────────────────

class FlaskVisualizer:

    def __init__(self, host: str = "0.0.0.0", port: int = 5000):
        self._host   = host
        self._port   = port
        self._lock   = threading.Lock()
        self._jpeg:   Optional[bytes] = None
        self._status: dict = {}
        self._app    = self._build_app()

    def start(self) -> None:
        t = threading.Thread(
            target=self._app.run,
            kwargs=dict(
                host=self._host,
                port=self._port,
                use_reloader=False,
                threaded=True,
            ),
            daemon=True,
        )
        t.start()
        try:
            lan_ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            lan_ip = self._host
        print(f"[GUI] Monitoring page → http://{lan_ip}:{self._port}")

    def on_cycle(
        self,
        frame: np.ndarray,
        detections: List[Detection],
        tracks: List[Track],
        target: Optional[Track],
        cmd: MotorCommand,
        status: dict,
    ) -> None:
        annotated = _render(frame, detections, tracks, target, cmd, status)
        ok, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ok:
            return
        with self._lock:
            self._jpeg = buf.tobytes()
            self._status = {
                "recovery_state": status.get("recovery_state", "—"),
                "target_found":   status.get("target_found", False),
                "target_sim":     round(float(status.get("target_sim", 0.0)), 3),
                "last_h_error":   round(float(status.get("last_h_error", 0.0)), 3),
                "linear":         round(float(cmd.linear), 3),
                "angular":        round(float(cmd.angular), 3),
                "cycle_ms":       status.get("cycle_ms", 0.0),
                "cycles_lost":    status.get("cycles_lost", 0),
                "detections":     status.get("detections", 0),
                "tracks":         status.get("tracks", 0),
                "cycle":          status.get("cycle", 0),
            }

    def _build_app(self) -> Flask:
        app = Flask(__name__)
        logging.getLogger("werkzeug").setLevel(logging.ERROR)

        @app.route("/")
        def index():
            return _HTML_PAGE

        @app.route("/stream")
        def stream():
            def generate():
                while True:
                    with self._lock:
                        frame = self._jpeg
                    if frame is not None:
                        yield (
                            b"--frame\r\n"
                            b"Content-Type: image/jpeg\r\n\r\n"
                            + frame
                            + b"\r\n"
                        )
                    time.sleep(0.1)  # ~10 fps
            return Response(
                generate(),
                mimetype="multipart/x-mixed-replace; boundary=frame",
            )

        @app.route("/status")
        def status_route():
            with self._lock:
                return jsonify(self._status)

        return app


# ── Frame rendering (module-level, no state) ──────────────────────────────────

def _render(
    frame: np.ndarray,
    detections: List[Detection],
    tracks: List[Track],
    target: Optional[Track],
    cmd: MotorCommand,
    status: dict,
) -> np.ndarray:
    out = frame.copy()
    sim_cache: dict = status.get("similarity_cache", {})
    target_id = target.track_id if target is not None else None
    h, w = out.shape[:2]

    # 1. Detection boxes — grey, thin background reference
    for det in detections:
        b = det.box
        cv2.rectangle(
            out,
            (int(b.x), int(b.y)),
            (int(b.x + b.w), int(b.y + b.h)),
            _COL_DETECTION, 1,
        )

    # 2. Non-target track boxes — yellow
    for track in tracks:
        if track.track_id == target_id:
            continue
        b = track.box
        x1, y1 = int(b.x), int(b.y)
        cv2.rectangle(out, (x1, y1), (int(b.x + b.w), int(b.y + b.h)), _COL_TRACK, 2)
        sim = sim_cache.get(track.track_id, 0.0)
        cv2.putText(
            out, f"#{track.track_id}  sim={sim:.2f}",
            (x1, max(y1 - 6, 12)), _FONT, 0.5, _COL_TRACK, 1, cv2.LINE_AA,
        )

    # 3. Target track box — green
    if target is not None:
        b = target.box
        x1, y1 = int(b.x), int(b.y)
        cv2.rectangle(out, (x1, y1), (int(b.x + b.w), int(b.y + b.h)), _COL_TARGET, 3)
        sim = sim_cache.get(target.track_id, 0.0)
        cv2.putText(
            out, f"TARGET #{target.track_id}  sim={sim:.2f}",
            (x1, max(y1 - 6, 12)), _FONT, 0.55, _COL_TARGET, 2, cv2.LINE_AA,
        )

    # 4. Recovery state banner — semi-transparent bar at top
    state_name  = status.get("recovery_state", "TRACKING")
    banner_col  = _BANNER_COLOURS.get(state_name, (0, 140, 255))
    overlay     = out.copy()
    cv2.rectangle(overlay, (0, 0), (w, _BANNER_H), banner_col, -1)
    cv2.addWeighted(overlay, 0.65, out, 0.35, 0, out)
    (tw, th), _ = cv2.getTextSize(state_name, _FONT, 0.75, 2)
    cv2.putText(
        out, state_name,
        ((w - tw) // 2, (_BANNER_H + th) // 2),
        _FONT, 0.75, (255, 255, 255), 2, cv2.LINE_AA,
    )

    # 5. Motor command arrow — bottom-centre
    cx, base_y = w // 2, h - 40
    end_x = int(cx   + cmd.angular * _ARROW_ANG_SCALE)
    end_y = int(base_y - cmd.linear  * _ARROW_LIN_SCALE)
    if (end_x, end_y) != (cx, base_y):
        cv2.arrowedLine(out, (cx, base_y), (end_x, end_y), _COL_ARROW, 3, tipLength=0.3)
    else:
        cv2.circle(out, (cx, base_y), 5, _COL_ARROW, -1)
    cv2.putText(
        out, f"lin={cmd.linear:+.2f}  ang={cmd.angular:+.2f}",
        (cx - 85, h - 10), _FONT, 0.45, _COL_ARROW, 1, cv2.LINE_AA,
    )

    # 6. Cycle-time HUD — bottom-left
    cycle_ms = status.get("cycle_ms", 0.0)
    cv2.putText(
        out, f"cycle={cycle_ms:.1f}ms",
        (8, h - 10), _FONT, 0.45, _COL_HUD, 1, cv2.LINE_AA,
    )

    return out
