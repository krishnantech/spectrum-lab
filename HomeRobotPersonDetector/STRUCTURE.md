# ChildGuard Rover — Python Project Structure

childguard/
├── interfaces/
│   ├── __init__.py
│   ├── image_source.py       # ABC: ImageSource
│   ├── detector.py           # ABC: Detector, Detection dataclass
│   ├── tracker.py            # ABC: Tracker, Track dataclass
│   ├── reid_model.py         # ABC: ReIDModel
│   ├── controller.py         # ABC: MotorController, MotorCommand dataclass
│   └── beacon_reader.py      # ABC: BeaconReader, BeaconReading dataclass
│
├── implementations/
│   ├── __init__.py
│   ├── webcam_source.py      # WebcamSource(ImageSource)
│   ├── picamera_source.py    # PiCameraSource(ImageSource) — Pi CSI, libcamera
│   ├── video_file_source.py  # VideoFileSource(ImageSource)
│   ├── yolov8_detector.py    # YoloV8Detector(Detector)
│   ├── bytetrack_tracker.py  # ByteTrackTracker(Tracker)
│   ├── osnet_reid.py         # OSNetReID(ReIDModel)
│   ├── print_controller.py   # PrintController(MotorController) — logs only
│   ├── mock_beacon.py        # MockBeaconReader(BeaconReader)
│   ├── mock_detector.py      # MockDetector(Detector) — synthetic boxes
|   ├── mock_tracker.py       # MockTracker - synthetic tracks
|   └── mock_reid.py          # MockReId
│
├── core/
│   ├── __init__.py
│   ├── pipeline.py           # TrackingPipeline — main loop
│   └── recovery.py           # RecoveryStateMachine
│
├── models.py                 # types used by the implementation
├── main.py                   # Entry point — wires implementations together
└── requirements.txt
