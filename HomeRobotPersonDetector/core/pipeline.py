"""
Core: TrackingPipeline

The central per-cycle loop. Wires together all six interfaces:

    ImageSource -> Detector -> Tracker -> ReIDModel
                -> RecoveryStateMachine -> MotorController
    BeaconReader feeds into RecoveryStateMachine

All dependencies are injected — the pipeline never imports a concrete
implementation. Swap any component by passing a different implementation
at construction time.

Cycle rate:
    Defaults to 10 cycles/second (target_fps=10), which is sufficient for
    tracking a walking child and leaves ample CPU headroom on RPi5 4GB for
    video streaming and the OS. Increase only if tracking failures are
    observed that more frequent detection would fix.

Similarity cache:
    OSNetReIDModel throttles Re-ID internally (every N frames per track).
    On frames where Re-ID is skipped, process() returns similarity=0.0.
    The pipeline caches the last real similarity score per track_id so
    the most recent valid score is always used for target selection,
    rather than a stale 0.0 causing a spurious target-lost event.

Auto-enrollment:
    If no target is enrolled and exactly one person is detected, the
    pipeline auto-enrolls them. In production the caregiver triggers
    enrollment explicitly via enroll_target(track, frame).
"""

import time
from dataclasses import dataclass
from typing import Optional

import numpy as np

from interfaces import (
    ImageSource, Detector, Tracker, ReIDModel,
    MotorController, BeaconReader,
)
from models import Track, MotorCommand
from core.recovery import RecoveryStateMachine, RecoveryState


@dataclass
class PipelineConfig:
    # Cycle rate
    target_fps: float = 10.0

    # How many consecutive cycles without a confirmed target before
    # notifying the recovery state machine. At 10fps, 15 cycles = 1.5s.
    lost_grace_cycles: int = 15

    # Print a status line every N cycles (0 = never)
    log_every_n_cycles: int = 10

    # Proportional gain for the tracking PID (angular)
    kp_angular: float = 0.5
    # Proportional gain for forward speed (slow down when turning hard)
    kp_linear: float = 0.2


class TrackingPipeline:

    def __init__(
        self,
        source: ImageSource,
        detector: Detector,
        tracker: Tracker,
        reid: ReIDModel,
        controller: MotorController,
        beacon: BeaconReader,
        config: Optional[PipelineConfig] = None,
    ):
        self._source     = source
        self._detector   = detector
        self._tracker    = tracker
        self._reid       = reid
        self._controller = controller
        self._beacon     = beacon
        self._cfg        = config or PipelineConfig()
        self._recovery   = RecoveryStateMachine()

        self._cycle         = 0
        self._cycles_lost   = 0
        self._target_id: Optional[int] = None

        # Similarity cache: track_id -> last non-zero similarity score.
        # Prevents stale 0.0 from Re-ID throttling causing false lost events.
        self._similarity_cache: dict[int, float] = {}

    # ── Public API ────────────────────────────────────────────────────────────

    def enroll_target(self, track: Track, frame: np.ndarray) -> None:
        """
        Enroll a specific track as the target identity.
        Call this when the caregiver taps the child in the video feed.
        Can be called at any time during a running session to re-enroll.
        """
        self._reid.enroll(frame, track)
        self._target_id = track.track_id
        self._recovery.reset()
        self._similarity_cache.clear()
        print(f"[PIPELINE] Target enrolled — track_id={track.track_id}")

    def run(self) -> None:
        """
        Start the main loop. Blocks until the image source is exhausted,
        KeyboardInterrupt is raised, or a RuntimeError occurs.
        """
        self._beacon.start()
        target_interval = 1.0 / self._cfg.target_fps
        print(f"[PIPELINE] Starting at {self._cfg.target_fps} fps. "
              f"Press Ctrl+C to stop.")

        try:
            while True:
                cycle_start = time.monotonic()
                self._cycle_once()
                elapsed = time.monotonic() - cycle_start
                sleep_for = target_interval - elapsed
                if sleep_for > 0:
                    time.sleep(sleep_for)
        except (KeyboardInterrupt, StopIteration):
            print("\n[PIPELINE] Stopped.")
        finally:
            self._controller.stop()
            self._beacon.stop()
            self._source.release()

    def step_once(self) -> dict:
        """
        Advance the pipeline by exactly one cycle and return a status dict.
        Useful for unit tests and interactive debugging without running the
        full blocking loop.
        """
        return self._cycle_once()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _cycle_once(self) -> dict:
        self._cycle += 1

        # ── 1. Capture ────────────────────────────────────────────────────────
        frame = self._source.read()

        # ── 2. Detect ─────────────────────────────────────────────────────────
        detections = self._detector.detect(frame)

        # ── 3. Track ──────────────────────────────────────────────────────────
        tracks = self._tracker.update(detections, frame)

        # ── 4. Re-ID ──────────────────────────────────────────────────────────
        # process() returns one ReIDResult per track.
        # Update cache with any non-zero scores; keep previous score otherwise.
        if tracks and self._reid.is_enrolled:
            reid_results = self._reid.process(frame, tracks)
            for result in reid_results:
                if result.similarity > 0.0:
                    self._similarity_cache[result.track_id] = result.similarity

        # Drop cache entries for tracks that are no longer active
        active_ids = {t.track_id for t in tracks}
        stale = [tid for tid in self._similarity_cache if tid not in active_ids]
        for tid in stale:
            del self._similarity_cache[tid]

        # ── 5. Auto-enroll if needed ──────────────────────────────────────────
        if not self._reid.is_enrolled and len(tracks) == 1:
            self.enroll_target(tracks[0], frame)

        # ── 6. Select target track ────────────────────────────────────────────
        target = self._select_target(tracks)

        # ── 7. Update recovery state machine ──────────────────────────────────
        beacon_reading = self._beacon.read()

        if target is not None:
            self._cycles_lost = 0
            self._recovery.notify_target_found()
        else:
            self._cycles_lost += 1
            if self._cycles_lost == self._cfg.lost_grace_cycles:
                self._recovery.notify_target_lost()

        recovery_output = self._recovery.update(beacon_reading)

        # ── 8. Send motor command ─────────────────────────────────────────────
        if not self._controller.is_override_active:
            if self._recovery.state == RecoveryState.TRACKING and target is not None:
                cmd = self._tracking_command(target, frame)
            else:
                cmd = recovery_output.command
            self._controller.send(cmd)

        # ── 9. Alerts ─────────────────────────────────────────────────────────
        if recovery_output.alert_caregiver:
            self._on_alert(recovery_output.message)

        # ── 10. Logging ───────────────────────────────────────────────────────
        status = {
            "cycle":          self._cycle,
            "detections":     len(detections),
            "tracks":         len(tracks),
            "target_found":   target is not None,
            "target_id":      target.track_id if target is not None else None,
            "target_sim":     self._similarity_cache.get(
                                  target.track_id, 0.0
                              ) if target is not None else 0.0,
            "recovery_state": self._recovery.state.name,
            "cycles_lost":    self._cycles_lost,
        }

        n = self._cfg.log_every_n_cycles
        if n > 0 and self._cycle % n == 0:
            self._log(status, recovery_output.message)

        return status

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _select_target(self, tracks: list[Track]) -> Optional[Track]:
        """
        Return the track most likely to be the enrolled child, using cached
        similarity scores. Returns None if no track clears the threshold.
        """
        if not self._reid.is_enrolled or not tracks:
            return None

        best_track: Optional[Track] = None
        best_sim = self._reid.similarity_threshold  # minimum to qualify

        for track in tracks:
            sim = self._similarity_cache.get(track.track_id, 0.0)
            if sim >= best_sim:
                best_sim   = sim
                best_track = track

        return best_track

    def _tracking_command(self, target: Track, frame: np.ndarray) -> MotorCommand:
        """
        Proportional controller: steer to keep the target centred horizontally.
        Replace with a PID controller when real motors are attached and you
        can measure actual angular velocity for the derivative term.

        error is normalised to [-1.0, +1.0]:
            -1.0 = target is at the far left edge
            +1.0 = target is at the far right edge
             0.0 = target is centred
        """
        frame_cx = frame.shape[1] / 2.0
        error    = (target.box.cx - frame_cx) / frame_cx

        angular = -self._cfg.kp_angular * error
        linear  =  self._cfg.kp_linear  * (1.0 - abs(error))

        return MotorCommand(
            linear=round(max(0.0, linear), 3),
            angular=round(angular, 3),
        )

    def _on_alert(self, message: str) -> None:
        """
        Called when the recovery state machine wants to notify the caregiver.
        Override or replace with a push notification callback in production.
        """
        print(f"[ALERT] {message}")

    def _log(self, status: dict, recovery_msg: str) -> None:
        found = "✓" if status["target_found"] else "✗"
        sim   = f"{status['target_sim']:.2f}" if status["target_found"] else " —  "
        print(
            f"[{status['cycle']:>6}]  "
            f"det={status['detections']}  "
            f"trk={status['tracks']}  "
            f"target={found} sim={sim}  "
            f"state={status['recovery_state']:<14}"
            + (f"  {recovery_msg}" if recovery_msg else "")
        )
