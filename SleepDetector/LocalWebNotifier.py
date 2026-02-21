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
        self.all_updates: list[StatusUpdate] = []
        self.latest_frames: list[tuple] = []  # list of (frame, timestamp) tuples

        self._configure_routes()

    def _configure_routes(self):

        @self.app.route("/")
        def homepage():
            if not self.latest_update:
                return "<h1>No data yet</h1>"

            u = self.latest_update

            # Render latest status as HTML
            latest_status_html = self._status_update_to_html(u)

            # Render event changes
            event_changes_html = ""
            for update in self.all_updates:
                if update.state_changed:
                    event_changes_html += self._status_update_to_html(update)

            # All updates
            all_updates_html = ""
            for update in self.all_updates:
                all_updates_html += self._status_update_to_html(update)

            # Render all frames
            images_html = ""

            if self.latest_frames:
                for frame, timestamp in self.latest_frames:
                    img_b64 = self._frame_to_base64(frame)
                    images_html += f'''
                        <div style="display:inline-block;margin:10px;">
                            <img src="data:image/jpeg;base64,{img_b64}" width="320">
                            <!-- Add timestamp -->
                            <p style="text-align:center;">{timestamp.strftime("%H:%M:%S")}</p>
                        </div>
                    '''

            return f"""
            <html>
            <head>
		<meta name="viewport" content="width=device-width, initial-scale=1.0">
            </head>
            <body>
                <h1>Sleep Monitor</h1>
                <h2>Current Status</h2>
                {latest_status_html}
                <h2>Recent Frames</h2>
                {images_html}
                <h2>Event Changes</h2>
                {event_changes_html}
                <h2>All Updates</h2>
                {all_updates_html}
            </body>
            </html>
            """

    # helper to emit html for a single StatusUpdate
    def _status_update_to_html(self, update: StatusUpdate):
        return f"<p>timestamp: {update.timestamp.isoformat()}, avg_motion: {update.avg_motion:.2f}, quiet_minutes: {update.quiet_minutes}, sleep_detected: {str(update.sleep_detected).lower()}</p>"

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

    def publish(self, latestUpdate: StatusUpdate, allUpdates: list[StatusUpdate] | None = None, frames: list[tuple] | None = None):
        self.latest_update = latestUpdate
        if allUpdates is not None:
            self.all_updates.extend(allUpdates)
        if frames is not None:
            self.latest_frames = frames