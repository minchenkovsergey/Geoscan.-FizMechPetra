# UAV Camera Simulation

Ground-truth UAV + camera simulator with a folder-based navigation plugin system.

Navigation plugins live under `simulator/navigation/<name>/nav.py` and expose a
`create(sim, config)` factory. The simulator imports only the selected plugin.

Current plugins:

- `none` / omit `--nav` — use simulator ground truth as the navigation source.
- `diff_baro_mag_nav` — minimal dead-reckoning navigation from differential-baro
  airspeed and magnetometer heading.

## Simulator outline

The simulator has these main parts:

- **Motion engine** — constrained 6DOF UAV motion driven by target speed, height,
  and orientation commands.
- **Control modes** — `manual`, `simulated`, or `task` flight-task guidance.
- **Sensor engine** — simulated accelerometer, gyroscope, barometer,
  magnetometer, and differential-baro airspeed.
- **Camera sampler** — renders camera frames from a ready-made geotiff/VRT
  using the simulated camera pose.
- **Navigation plugins** — optional algorithms under `simulator/navigation/`
  that receive frames/sensors, return `(lat, lon)`, and may provide optional
  geographic map overlays through `geometry()`.
- **Web UI** — map, camera view, plots, controls, navigation selection, saved
  navigation configs, saved flight tasks, and interactive flight-task editing.

Each simulation step produces:

- `gt`: ground truth `[x_m, y_m, z_m, yaw, pitch, roll]`.
- `sensors`: simulated sensor readings.
- `frame`: latest camera frame.
- `frame_truth`: optional inter-frame truth for visual odometry tests.
- `starting_point`: starting position as `{lat, lon, alt}`.
- `wind`: current wind vector.

## Setup

Tested with Python 3.10.

Create a virtual environment and install dependencies:

```bash
cd /home/user/simulator
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` pins the known-working versions. GeoTIFF/VRT reading is done
directly through `rasterio`; no external `tiff_processing` package is required.

## Requirements

- Python 3.10 with the packages from `requirements.txt`.
- A ready-made geotiff for the scene, for example:
  `/home/user/sim_data/google_36.738281_55.543770_18km.vrt`.

## Default camera preset

The default camera model is Sony IMX678:

- 1920x1080 output, rolling shutter, 30 fps default (72 fps maximum);
- native sensor 1/1.8", 2 um pixels, active area 7.712 x 4.352 mm;
- default exposure/motion blur and rolling readout are each `1/(2*fps)`, i.e.
  about `1/60 s` at the default 30 fps;
- FOV kept from the current reference convention `f=35`, `f35=19.4`,
  giving `fov_x ~= 85.7 deg` and `fov_y ~= 55.2 deg` at 16:9.

Use `--camera-f35` to change the default FOV, or `--camera-fov-x` to override it
directly.

## Web UI task editing

In `task` mode the Flight task panel appears below the map. The task buttons are:

- `Add task point` — click the map to append a task point.
- `Edit task points` — drag task points on the map; right-click a point to
  delete it.
- `Delete selected` — delete the currently selected task point.
- `Clear task` — remove all current task points.
- `Apply task` — apply the task JSON below the sliders.
- `Save task` — save the current task JSON to `nav_configs/flight_task.json`.

Task points are geographic `[lat, lon, alt]` triplets. On startup, if no
`--flight-task` or `--flight-task-file` is provided, the saved task is applied
when it exists and all its points are inside the geotiff bounds.

## Navigation map overlays

Navigation plugins can draw additional geographic overlays on the simulator map
by implementing `geometry()`. Overlays use WGS84 coordinates and hex colors such
as `#ff8800`. The web navigation settings expose `overlay_color` as the default
overlay color.

The built-in red `est_trail` is always drawn from the simulator’s latest
navigation estimate. Plugin overlays are additional and should not be used as a
replacement for `est_trail`.

## Run the simulator (web UI)

```bash
cd /home/user/simulator
python -m simulator.main \
  --web --port 8911 \
  --nav diff_baro_mag_nav \
  --geotiff /home/user/sim_data/google_36.738281_55.543770_18km.vrt \
  --camera-width 1920 --camera-height 1080 --camera-fps 30
```

Open the UI at `http://localhost:8911`. Use **Start** to begin the flight.

## Run the simulator (headless)

```bash
cd /home/user/simulator
python -m simulator.main \
  --steps 1500 \
  --nav diff_baro_mag_nav \
  --geotiff /home/user/sim_data/google_36.738281_55.543770_18km.vrt \
  --camera-width 1920 --camera-height 1080 --camera-fps 30 \
  --flight-altitude 300 --target-speed 20 --yaw-rate-deg 10
```

Headless prints a final line including `err mean=.. max=.. mean_pct=..`
(end-to-end estimate-vs-truth error).

## Simple navigation example: `diff_baro_mag_nav`

`diff_baro_mag_nav` is the built-in simple navigation example. It is intentionally
minimal:

- it uses the differential-baro `airspeed` sensor;
- it uses the body-frame `mag` sensor to estimate heading naively;
- it integrates position in local ENU meters;
- it returns `(lat, lon)` to the simulator.

Example with a flight task:

```bash
cd /home/user/simulator
python -m simulator.main \
  --web --port 8911 \
  --mode task \
  --flight-task-file /tmp/opencode/flight_task_test.json \
  --nav diff_baro_mag_nav \
  --geotiff /home/user/sim_data/fm_center_10km.vrt \
  --target-gsd 0.29 \
  --camera-width 1920 --camera-height 1080 --camera-fps 30 \
  --flight-altitude 309 --target-height 309 --target-speed 20 \
  --nav-config '{
    "heading_sign": -1,
    "heading_offset_deg": 0,
    "heading_tau": 0.5
  }'
```

Useful `diff_baro_mag_nav` config keys:

- `initial_from_gt` — initialize plugin position from simulator GT when available.
- `initial_from_sim_start` — initialize from the simulator start position.
- `start_x_m`, `start_y_m` — explicit local ENU start position.
- `heading_sign` — sign used when converting magnetometer heading; default `-1`
  matches the simulator body-frame convention.
- `heading_offset_deg` — constant heading offset.
- `heading_tau` — heading smoothing time constant.
- `wind_east_mps`, `wind_north_mps` — optional wind bias used by the plugin.
- `overlay_color` — hex color for plugin map overlays, e.g. `#ff8800`.
- `draw_overlay` — draw the plugin estimate point and heading line; default `true`.
- `overlay_heading_m` — heading line length in meters; default `50`.
- `draw_trail` — optional plugin-drawn estimate trail overlay; default `false`
  because the simulator already draws the built-in `est_trail`.
- `overlay_trail_len` — maximum number of trail points if `draw_trail` is enabled.

This plugin is intentionally naive: it does not compensate hard-iron offsets,
magnetic declination, roll/pitch tilt, or full attitude.

## Key CLI options

- `--web --port N` — serve the web UI (default port 8911). Without `--web`, runs
  `--steps` headless steps.
- `--web-frame-every N` — render one camera frame every N web simulation steps;
  default `1`.
- `--web-frame-skip` — allow adaptive camera-frame skipping if the machine cannot
  keep up. Disabled by default.
- `--seed SEED` — simulation RNG seed for sensors, wind, controls, and sampler.
- `--nav NAME` — navigation plugin. `--list-nav` lists available plugins.
- `--nav-config '<json>'` — plugin config.
- `--nav-no-gt`, `--nav-no-truth` — hide ground truth and frame truth from the
  selected navigation plugin.
- `--geotiff PATH` — scene geotiff/VRT.
- `--camera-width/--camera-height/--camera-fov-x`, `--camera-f`, `--camera-f35`,
  `--camera-fps`, `--camera-noise`, `--blur`, `--shutter`, `--rolling` — camera
  model.
- `--flight-altitude` — cruise/flight altitude (m). `--target-speed`,
  `--target-height`, `--target-yaw-deg`, `--yaw-rate-deg` — flight profile.
- `--mode task`, `--task-once`, `--flight-task '<json>'`, `--flight-task-file PATH` — flight-task
  guidance. Task points are `[lat, lon, alt]` triplets, or objects with
  `lat`, `lon`, `altitude`. In the web UI, task mode shows the Flight task panel
  below the map; task points can be added, dragged, and deleted on the map.
  `Save task` stores the current task in `nav_configs/flight_task.json`; on
  startup, a saved task is auto-applied when no CLI task is provided and all
  task points are inside the geotiff bounds. `--task-once` stops the headless
  run and pauses the web sim loop when the task completes instead of
  auto-resetting.
- Sensor error model UI also has `GT output` and `GT auto-disable after N s`
  controls. `GT output` gates whether ground truth is provided to navigation
  plugins; `0` disables auto-disable.
- `--sensor-accel-noise`, `--sensor-gyro-noise`, `--sensor-baro-noise`,
  `--sensor-airspeed-noise`, `--sensor-mag-noise`, `--sensor-mag-bias-deg`,
  `--sensor-mag-declination-deg`, `--sensor-mag-dip-deg`,
  `--sensor-mag-offset-deg`, `--baro-elevation-map` — sensor noise model.
- `--video PATH` — write an mp4 of the rendered frames.
- `--record PATH` — write `PATH.csv` telemetry/nav-input records and `PATH.mp4`
  video unless `--video` overrides the video path.
- `--start-pause SECONDS` — start the simulator but hold the UAV stationary for
  this many simulation seconds before normal control starts.

## Navigation plugin guide

See `README_navigation.md` for the minimal plugin contract and examples.
