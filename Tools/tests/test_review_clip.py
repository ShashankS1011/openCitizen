"""Time and framing regressions for the readback path. No Unreal or encoder required."""
from pathlib import Path
import unittest

from Tools.qa.review_clip import timeline, mix_args, playback_clock, native_timeline
import json
import tempfile
from Tools.qa.auto_qa_runner import review_images, linux_ue_flag, verify_capture


class ClipTest(unittest.TestCase):
    def test_linux_exec_cmds_has_one_level_of_quoting(self):
        import shlex
        commands = "r.RDG.AsyncCompute,r.VolumetricRenderTarget.UpsamplingMode 2"
        flag = '-ExecCmds="' + commands + '"'
        normal = "-ExecCmds=" + commands
        self.assertEqual(linux_ue_flag(flag), normal)
        self.assertEqual(linux_ue_flag(normal), normal)
        self.assertEqual(shlex.split(shlex.quote(linux_ue_flag(flag))), [normal])
        for plain in ('-MeridianNext', '-Option="two parts"', '-ExecCmds=echo "a b"'):
            self.assertEqual(linux_ue_flag(plain), plain)

    def test_native_timestamps_preserve_every_present_including_stalls(self):
        times = (15002, 51360, 80740, 138369, 169340, 568340)
        frames = [Path(f"{i:05d}_{t:09d}.jpg") for i,t in enumerate(times)]
        first, command, info = native_timeline(frames[::-1])
        self.assertEqual(first, times[0])
        self.assertEqual(info["readbacks"], info["frames"])
        self.assertEqual(info["max_gap_ms"], 399.)
        self.assertAlmostEqual(info["duration"], .553338)
        self.assertAlmostEqual(info["frames"]/info["hz"], .553338+1/30)
        self.assertEqual([line[5:] for line in command.splitlines() if line.startswith("file ")],
                         [f.name for f in frames])
        self.assertIn("duration 0.036358", command)
        for bad in ([], [frames[0]]*2, [Path("0_45'.jpg")], [Path("00_001.jpg"), Path("01_002.jpg")]):
            with self.assertRaises(ValueError):
                native_timeline(bad)

    def test_sparse_frames_preserve_elapsed_time(self):
        frames = [Path(f"{i:05d}_{t:09d}.jpg") for i,t in enumerate([34000, 74000, 114000, 594000, 634000])]
        selected, info = timeline(frames[::-1], 25)
        self.assertEqual(len(selected), 16)
        self.assertEqual(info["max_gap_ms"], 480.)
        self.assertEqual(info["duration"], .6)
        self.assertEqual(selected[0],frames[0])
        self.assertEqual(selected[-1],frames[-1])
        self.assertEqual(selected[6],frames[2])
        self.assertEqual(selected[12],frames[3])
        self.assertEqual(set(selected), set(frames))

    def test_one_frame_and_invalid_inputs(self):
        frame = Path("00000_000047500.jpg")
        self.assertEqual(timeline([frame], 30)[0], [frame])
        with self.assertRaises(ValueError):
            timeline([], 24)
        with self.assertRaises(ValueError):
            timeline([frame], 0)

    def test_output_clock_compensates_for_long_take_and_ignores_jitter(self):
        for physical_rate in (48000, 48299, 47716):
            blocks = [[i*1024, 18000+round(i*1.e6*1024/physical_rate)+((i*3)%7)*475]
                      for i in range(4112)]
            blocks[0][1] = 600
            blocks[-1][1] += 12900
            clocks = playback_clock(blocks, 48000, 4112*1024, 600)
            self.assertAlmostEqual(clocks[0], physical_rate, delta=1)
            self.assertAlmostEqual(clocks[1], 19425, delta=1200)
            with tempfile.TemporaryDirectory() as scratch:
                base = Path(scratch)
                with (base/'mix.f32le').open('wb') as dest:
                    dest.truncate(4112*1024*2*4)
                (base/'mix.json').write_text(json.dumps(dict(channels=2,sample_rate=48000,
                    frames=4112*1024,first_us=600,blocks=blocks)))
                info = dict(frames=round(30*4112*1024/physical_rate), hz=30)
                result = ' '.join(mix_args(base, 19425, info))
                self.assertLess(abs(info['sound']['tail_ms']), 19)
                self.assertEqual("asetrate=" in result, physical_rate!=48000)
            blocks[5][1] = 4
            with self.assertRaises(ValueError):
                playback_clock(blocks, 48000, 4112*1024, 600)

    def test_recorded_audio_aligns_and_trims_to_last_frame(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            info = dict(frames=150, hz=30)
            self.assertEqual(mix_args(folder, 0, info), ["-an"])
            (folder/"mix.json").write_text(json.dumps(dict(channels=6, sample_rate=48000,
                                                            frames=240000, first_us=20000)))
            with (folder/"mix.f32le").open("wb") as sound:
                sound.truncate(240000*6*4)
            args = mix_args(folder, 0, info)
            self.assertIn("adelay=960S:all=1,apad,atrim=end_sample=240000", args)
            self.assertEqual(info["sound"]["tail_ms"], 20.)
            args = mix_args(folder, 40000, info)
            self.assertIn("atrim=start_sample=960,asetpts=PTS-STARTPTS,apad,atrim=end_sample=240000", args)
            self.assertEqual(info["sound"]["tail_ms"], -20.)
            with self.assertRaises(ValueError):
                mix_args(folder, 6000000, info)
            (folder/"mix.f32le").write_bytes(b"incomplete")
            with self.assertRaises(ValueError):
                mix_args(folder, 0, info)

    def test_small_reviews_keep_original_files(self):
        import shlex
        from PIL import Image
        import tempfile
        from pathlib import Path
        import subprocess
        with tempfile.TemporaryDirectory() as parent:
            root=Path(parent)/'game capture'
            root.mkdir()
            source=root/'one.png'
            Image.new('RGB',(1920,1080),(38,126,179)).save(source)
            before=source.read_bytes()
            for width in (960,1280,0):
                subprocess.run(shlex.split(review_images(str(root),width=width)),check=True)
                suffix=f'_preview_{width}' if width else '_preview'
                with Image.open(root.with_name(root.name+suffix)/'one.jpg') as preview:
                    self.assertEqual(preview.size,(width or 1920,(width or 1920)*9//16))
                if width:
                    import json
                    dest = root.with_name(root.name+suffix)
                    sizes = json.loads((dest/'source-sizes.json').read_text())
                    self.assertEqual(sizes,{'one.png':[1920,1080]})
                    raw=Path(parent)/str(width)
                    raw.mkdir()
                    (raw/'preview').symlink_to(dest, target_is_directory=True)
                    self.assertFalse(verify_capture(raw,'one.png',width,sizes))
                    self.assertTrue(verify_capture(raw,'one.png',0,sizes))
                    self.assertTrue(verify_capture(raw,'one.png',width,{}))
                    self.assertTrue(verify_capture(raw,'one.png',width,{'one.png':[1280,720]}))
                    self.assertFalse(verify_capture(root,'one.png',width,{}))
            self.assertEqual(before,source.read_bytes())
            with self.assertRaises(ValueError):
                review_images(str(root),width=-1)

    def test_capture_script_preserves_paths(self):
        import shlex
        cmd = shlex.split(review_images("/a path/frames", "/also a path/encoder"))
        self.assertEqual(cmd[0], "IMAGEIO_FFMPEG_EXE=/also a path/encoder")
        self.assertEqual(cmd[-1],"/a path/frames")
        compile(cmd[3], "remote_preview", "exec")


if __name__ == "__main__":
    unittest.main()
