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

LostContext:
    When the target transitions from visible to lost, the pipeline captures
    the target's last known horizontal position in the frame and passes it
    to the recovery state machine as a LostContext. This allows SEARCH_SPIN
    to rotate toward the correct side and SEARCH_ADVANCE to steer toward
    the direction the target was heading, rather than driving blind.

Auto-enrollment:
    If no target is enrolled and exactly one person is detected, the
    pipeline auto-enrolls them. In production the caregiver triggers
    enrollment explicitly via enroll_target(track, frame).
"""

import time
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

from interfaces import (
    ImageSource, Detector, Tracker, ReIDModel,
    MotorController, BeaconReader,
)
from models import Track, MotorCommand
from core.recovery import RecoveryStateMachine, RecoveryState, LostContext


@dataclass
class PipelineConfig:
    # Cycle rate
    target_fps: float = 10.0

    # Do real work (detect/track/reid/motor/recovery) every N ticks. On skipped
    # ticks the source is still drained to keep live streams time-current, but
    # nothing else runs. Effective work rate = target_fps / cycle_stride.
    # lost_grace_cycles and reid throttles are measured in WORK cycles, so their
    # wall-clock meaning scales by cycle_stride.
    cycle_stride: int = 1

    # How many consecutive work cycles without a confirmed target before
    # notifying the recovery state machine. At 10fps work rate, 15 = 1.5s.
    lost_grace_cycles: int = 15

    # Print a status line every N work cycles (0 = never)
    log_every_n_cycles: int = 10

    # Print per-stage timing (detect / track / reid) every cycle
    profile: bool = False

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
        on_cycle: Optional[Callable] = None,
    ):
        self._source     = source
        self._detector   = detector
        self._tracker    = tracker
        self._reid       = reid
        self._controller = controller
        self._beacon     = beacon
        self._cfg        = config or PipelineConfig()
        self._on_cycle   = on_cycle
        self._recovery   = RecoveryStateMachine()

        self._cycle       = 0
        self._cycles_lost = 0
        self._reid_runs   = 0          # counts actual Re-ID executions for profiling
        self._target_id: Optional[int] = None

        # Similarity cache: track_id -> last non-zero similarity score.
        # Prevents stale 0.0 from Re-ID throttling causing false lost events.
        self._similarity_cache: dict[int, float] = {}

        # Last known horizontal error of the target, updated every cycle
        # the target is visible. Captured into LostContext at moment of loss.
        self._last_horizontal_error: float = 0.0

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
        self._last_horizontal_error = 0.0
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

        # Wall-clock timer starts at the first source.read() — excludes
        # source/model loading and beacon startup.
        run_start: Optional[float] = None
        work_cycles = 0
        try:
            while True:
                cycle_start = time.monotonic()
                if run_start is None:
                    run_start = cycle_start
                status = self._cycle_once()
                if not status.get("skipped"):
                    work_cycles += 1
                elapsed = time.monotonic() - cycle_start
                sleep_for = target_interval - elapsed
                if sleep_for > 0:
                    time.sleep(sleep_for)
        except (KeyboardInterrupt, StopIteration):
            pass
        finally:
            if run_start is not None:
                total = time.monotonic() - run_start
                tick_fps = self._cycle / total if total > 0 else 0.0
                work_fps = work_cycles / total if total > 0 else 0.0
                if self._cfg.cycle_stride > 1:
                    print(f"\n[PIPELINE] Stopped after {total:.1f}s — "
                          f"{self._cycle} ticks ({work_cycles} work cycles) "
                          f"@ {tick_fps:.2f} tick fps / {work_fps:.2f} work fps")
                else:
                    print(f"\n[PIPELINE] Stopped after {total:.1f}s — "
                          f"{self._cycle} cycles @ {tick_fps:.2f} fps")
            else:
                print("\n[PIPELINE] Stopped before first frame.")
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
        t0 = time.monotonic()
        self._cycle += 1

        # ── 1. Capture ────────────────────────────────────────────────────────
        # Always read so live sources (webcam, RTSP) stay drained to wall clock.
        frame = self._source.read()

        # Whole-cycle skip: drain only, no detect/track/reid/motor/recovery.
        if self._cycle % self._cfg.cycle_stride != 0:
            return {"cycle": self._cycle, "skipped": True}

        # ── 2. Detect ─────────────────────────────────────────────────────────
        detections = self._detector.detect(frame)
        t1 = time.monotonic()

        # ── 3. Track ──────────────────────────────────────────────────────────
        tracks = self._tracker.update(detections, frame)
        t2 = time.monotonic()

        # ── 4. Re-ID ──────────────────────────────────────────────────────────
        # process() returns one ReIDResult per track.
        # Update cache with any non-zero scores; keep previous score otherwise.
        reid_ran = False
        if tracks and self._reid.is_enrolled:
            reid_results = self._reid.process(frame, tracks)
            for result in reid_results:
                if result.similarity > 0.0:
                    self._similarity_cache[result.track_id] = result.similarity
                    reid_ran = True
        t3 = time.monotonic()
        if self._cfg.profile:
            if reid_ran:
                self._reid_runs += 1
            if self._cycle % 50 == 0 or reid_ran:
                reid_note = f"{1000*(t3-t2):.0f}ms" if reid_ran else "skip"
                print(f"[PERF] cycle={self._cycle}  detect={1000*(t1-t0):.0f}ms  track={1000*(t2-t1):.0f}ms  reid={reid_note}")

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

        # ── 7. Update last known horizontal error ─────────────────────────────
        # Keep this fresh every cycle the target is visible so that at the
        # exact moment of loss we have the most recent positional snapshot.
        if target is not None:
            self._last_horizontal_error = self._horizontal_error(target, frame)

        # ── 8. Update recovery state machine ──────────────────────────────────
        beacon_reading = self._beacon.read()

        if target is not None:
            self._cycles_lost = 0
            self._recovery.notify_target_found()
        else:
            self._cycles_lost += 1
            if self._cycles_lost == self._cfg.lost_grace_cycles:
                # Capture context at the exact moment grace period expires
                ctx = LostContext(
                    horizontal_error=self._last_horizontal_error,
                )
                self._recovery.notify_target_lost(ctx)

        recovery_output = self._recovery.update(beacon_reading)

        # ── 9. Send motor command ─────────────────────────────────────────────
        cmd = MotorCommand.stop()
        if not self._controller.is_override_active:
            if self._recovery.state == RecoveryState.TRACKING and target is not None:
                cmd = self._tracking_command(target, frame)
            else:
                cmd = recovery_output.command
            self._controller.send(cmd)

        # ── 10. Alerts ────────────────────────────────────────────────────────
        if recovery_output.alert_caregiver:
            self._on_alert(recovery_output.message)

        # ── 11. Status dict ───────────────────────────────────────────────────
        status = {
            "cycle":            self._cycle,
            "detections":       len(detections),
            "tracks":           len(tracks),
            "target_found":     target is not None,
            "target_id":        target.track_id if target is not None else None,
            "target_sim":       self._similarity_cache.get(
                                    target.track_id, 0.0
                                ) if target is not None else 0.0,
            "last_h_error":     self._last_horizontal_error,
            "recovery_state":   self._recovery.state.name,
            "cycles_lost":      self._cycles_lost,
            "cycle_ms":         round((time.monotonic() - t0) * 1000, 1),
            "similarity_cache": dict(self._similarity_cache),
        }

        n = self._cfg.log_every_n_cycles
        if n > 0 and self._cycle % n == 0:
            self._log(status, recovery_output.message)

        if self._on_cycle is not None:
            self._on_cycle(frame, detections, tracks, target, cmd, status)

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
        best_sim = self._reid.similarity_threshold

        for track in tracks:
            sim = self._similarity_cache.get(track.track_id, 0.0)
            if sim >= best_sim:
                best_sim   = sim
                best_track = track

        return best_track

    def _horizontal_error(self, target: Track, frame: np.ndarray) -> float:
        """
        Normalised horizontal offset of target centre from frame centre.
            -1.0 = target at far left edge
             0.0 = target centred
            +1.0 = target at far right edge
        """
        frame_cx = frame.shape[1] / 2.0
        return (target.box.cx - frame_cx) / frame_cx

    def _tracking_command(self, target: Track, frame: np.ndarray) -> MotorCommand:
        """
        Proportional controller: steer to keep the target centred horizontally.
        Replace with a PID controller when real motors are attached.
        """
        error   = self._horizontal_error(target, frame)
        angular = -self._cfg.kp_angular * error
        linear  =  self._cfg.kp_linear  * (1.0 - abs(error))

        return MotorCommand(
            linear=round(max(0.0, linear), 3),
            angular=round(angular, 3),
        )

    def _on_alert(self, message: str) -> None:
        """
        Called when the recovery state machine requests a caregiver alert.
        Replace with a push notification callback in production.
        """
        print(f"[ALERT] {message}")

    def _log(self, status: dict, recovery_msg: str) -> None:
        found = "✓" if status["target_found"] else "✗"
        sim   = f"{status['target_sim']:.2f}" if status["target_found"] else " — "
        herr  = f"{status['last_h_error']:+.2f}"
        print(
            f"[{status['cycle']:>6}]  "
            f"det={status['detections']}  "
            f"trk={status['tracks']}  "
            f"target={found} sim={sim}  "
            f"herr={herr}  "
            f"state={status['recovery_state']:<14}"
            + (f"  {recovery_msg}" if recovery_msg else "")
        )
