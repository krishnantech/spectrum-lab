from flask import Flask, jsonify
from StatusUpdate import StatusUpdate
from Notifier import Notifier
import threading
import base64
import cv2

class LocalWebNotifier(Notifier):
    def __init__(self, host="0.0.0.0", port=5000):
        self.host = host
        self.port = port
        self.app = Flask(__name__)
        self.latest_update: StatusUpdate | None = None

        self._configure_routes()

    def _configure_routes(self):

        @self.app.route("/")
        def homepage():
            if not self.latest_update:
                return "<h1>No data yet</h1>"

            u = self.latest_update

            # Render JSON status block
            json_block = f"""
            <pre>
                {{
                "timestamp": "{u.timestamp.isoformat()}",
                "avg_motion": {u.avg_motion:.2f},
                "quiet_minutes": {u.quiet_minutes},
                "sleep_detected": {str(u.sleep_detected).lower()}
                }}
            </pre>
            """

            # Render all frames
            images_html = ""

            if u.frames:
                for frame in u.frames:
                    img_b64 = self._frame_to_base64(frame)
                    images_html += f'''
                        <div style="display:inline-block;margin:10px;">
                            <img src="data:image/jpeg;base64,{img_b64}" width="320">
                        </div>
                    '''

            return f"""
            <html>
            <head>
                <meta http-equiv="refresh" content="10">
            </head>
            <body>
                <h1>Sleep Monitor</h1>
                {json_block}
                <h2>Recent Frames</h2>
                {images_html}
            </body>
            </html>
            """

        @self.app.route("/json")
        def json_status():
            if not self.latest_update:
                return jsonify({"status": "no data"})

            u = self.latest_update
            return jsonify({
                "timestamp": u.timestamp.isoformat(),
                "avg_motion": u.avg_motion,
                "quiet_minutes": u.quiet_minutes,
                "sleep_detected": u.sleep_detected
            })

    def _frame_to_base64(self, frame):
        _, buffer = cv2.imencode(".jpg", frame)
        return base64.b64encode(buffer).decode("utf-8")

    def start(self):
        threading.Thread(
            target=lambda: self.app.run(
                host=self.host,
                port=self.port,
                debug=False,
                use_reloader=False
            ),
            daemon=True
        ).start()

    def publish(self, update: StatusUpdate):
        self.latest_update = update