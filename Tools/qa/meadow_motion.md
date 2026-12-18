# Comparing Arden grass during flight

Use `meadow_motion.py` to measure a #392 descent or compare two runs of the same route. It works offline on CPU. It reads the original clip and camera log and writes only CSV and JSON reports.

## Capture and run

Select `grass_flight` with `-AutoQAPlan=392 -AutoQAClips=392 -ClipAt=0 -ClipSeconds=36 -ClipFPS=24 -TraceFieldCover` and your normal terrain test options. The moving camera requires a live grass mode, for example `-ArdenGrassLOD=1`. Keep resolution, light, weather and recording settings consistent. The route stops moving at 29 seconds, leaving a stationary control at the end.

A review directory should contain `auto_qa.log` with one `[meadow-film]` line per requested sample, plus either `raw/sequence/392/*.jpg` or `raw/clips/392.mp4` with its matching `392.json`. Use the default native timing in `review_clip.py`. Fixed-rate encodes can duplicate or skip frames and cannot safely be paired with the camera log. Prefer the raw sequence for studying fine flicker. Use the same medium on both sides of a comparison.

The tool uses Python 3 with NumPy, SciPy and Pillow. MP4 input also needs a local ffmpeg executable in PATH, `IMAGEIO_FFMPEG_EXE` or the imageio-ffmpeg package. The default invocation builds a temporary C++20 probe from the current PlanetCore source with `$CXX` or `c++`. It needs the local Arden terrain stamp manifest and biome data. Use `--probe` to reuse a matching binary.

```sh
python3 -B Tools/qa/meadow_motion.py Saved/Review/glide04_27 \
    --compare Saved/Review/glide04_28 --output Intermediate/MeadowComparison
python3 -B -m unittest Tools.tests.test_meadow_motion
```

Omit `--compare` for one run. A native MP4 or sequence directory can be passed directly. Use `--log` and `--compare-log` for logs stored elsewhere. The default grid samples every 8 pixels at native resolution. An even `--step` dividing both dimensions permits work at another resolution. Use a fresh output folder for each experiment.

## Reading the results

* `reference.json` and `candidate.json` give medians, 95th percentiles, measurement support, timing gaps and likely moments to inspect. Check the largest clock drift against the frame interval. The CSV beside each JSON contains individual frame numbers, times and the estimated image coordinates of the strongest local change.
* `comparison.json` summarizes both runs on the same camera track. `paired.csv` uses quarter-second windows in simulation time. Each needs at least two well-supported measurements per side. The reported delta is the median of the within-window candidate minus reference differences. A faster run therefore contributes no more windows than a slower one on the same course.
* `*.bands.csv` groups changes in the same ground samples by slant range. `*.profile.csv` estimates the change in light and texture as those points move toward or away from the observer. `contrast20` compares that range to 20 metres either side. Positive values suggest a bright strip. Negative values suggest a dark one. `ranges.csv` compares bins with sufficient support in both runs. Support can differ.
* `*.pages.csv` aligns page publication costs to nearby camera samples. A matching engine tick takes priority over a nearby wall clock time. Presentation may occur later. Compare the surrounding frames before attributing a jump to page loading.

The tool reprojects both adjacent images into each central frame using camera pose and a reconstruction of terrain depth. It rejects occlusions and large uncertain parallax, then estimates illumination change from exposed ground where possible. Rows marked `method=all` rely on the visible ground as a whole, which can mask a global material change. Compare raw and compensated values. `motion_mid` should usually fall below `raw_mid` during motion if the tracking is accurate.

For the fine and middle bands the tool uses a quintic B-spline on the native image and its 2× downsample. This reduces spurious flicker from fractional pixel motion. Detail below the camera resolution can still alias. Wind and blade motion can also contribute.

Compare `hf_flicker`, `mid_flicker` and `broad_flicker` alongside local texture contrast (`energy`) and normalized high-frequency flicker (`hf_norm`). A lower signal can reflect lost detail. `patch99` measures strong local changes relative to the surrounding area. The brightness units are approximate display luma levels on a 0–255 scale. Changing illumination, occlusion by objects, compression and temporal reconstruction can all contribute. The probe rebuilds terrain from the current tree, so recorded streamed meshes and exact blade positions can differ. Use the measurements to find frames for inspection.
