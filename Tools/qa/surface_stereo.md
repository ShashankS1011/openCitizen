# Comparing Kharis ground relief

Use the matched low-angle AutoQA views 366 and 367 to test how sand moves against itself as the camera moves sideways. The camera travels exactly 12 cm, with a 65° horizontal field of view, eye height near 26 cm and a fixed optical axis. The tool reads two stills. It needs only Python, NumPy, SciPy and Pillow.

## Capture

Run both views in one game process. Use the same world seed, lighting, quality, screen percentage and output resolution for both runs. In the normal AutoQA workflow choose `--stages 366-368` or pass these engine flags to a packaged run with a dedicated shot directory.

```sh
-AutoQA -AutoQASuite=surface_detail -AutoQAPlan=366+367+368 -StreamGraceSeconds=24 -ForceRes -ResX=1920 -ResY=1080
```

View 368 adds a 1.2 m track useful for spotting temporal shimmer, swimming textures or popping rocks. Capture motion with the additional flags `-AutoQAClips=368 -ClipFPS=24 -ClipAt=0 -ClipSeconds=6`. The still pair suffices for measurement.

Confirm both DETAIL log lines say `pass=1`, with zero pose and axis errors, six visible ground samples and shifts of −0.06 and +0.06 m. Near-field objects must be stable between shots. The extra streaming grace helps late background rocks settle. The analysis skips the horizon.

## Measure

Pass the review directory or its raw frame directory. The script looks for `366_kharis_erg_left` and `367_kharis_erg_right` in the same directory and format. It checks for full-frame PNGs first and then JPEG previews. Keep both reviews uncropped, at the same resolution and preferably in the same image format.

```sh
python3 Tools/qa/surface_stereo.py Saved/Review/surfaces04_18d
python3 Tools/qa/surface_stereo.py Saved/Review/surfaces04_18d Saved/Review/NEW > comparison.json
python3 -m unittest Tools.tests.test_surface_stereo
```

## Read the results

The script checks 1,872 image patches for distinctive horizontal matches, rejects ambiguous repeated patterns and fits a plane to the disparity. It converts residual motion into apparent relief perpendicular to the fitted plane. Each range represents forward camera depth in metres. The reported `span_mm` is the 90th percentile minus the 10th percentile in millimetres. The two-review form also reports the change in span for each range.

The original 1920×1080 `surfaces04_18d` previews produced all 1,872 matches, a median correlation of 0.941 and an estimated eye height of 25.76 cm. Its closest two bands had spans of 0.85 mm and 0.81 mm. These are a reference for that scene and recording pipeline. Subpixel interpolation, filtered sampling, compression, exposure changes and temporal reconstruction all affect the result.

Watch the recovered eye height, number of matches, inliers and correlation alongside the spans. A much larger span accompanied by fewer matches can mean a moving prop, shimmer, streaming, or a changed camera. The fit excludes gross mismatches, and the band summaries exclude points more than 40 mm off the plane. The method targets the original low-relief erg. It measures coherent image movement, which can come from geometry or shading. It cannot verify collision depth or prove a particular rendering technique. Inspect the slide and stills before making an aesthetic judgement.
