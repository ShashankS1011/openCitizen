"""The quick plan still checks real outcomes and refuses overlapping files."""
import argparse
from contextlib import redirect_stderr
import io
import subprocess
import unittest
from unittest.mock import patch

from Tools.qa import auto_qa_runner as run


class StagePlanTests(unittest.TestCase):
    def test_explicit_order(self):
        self.assertEqual(run.stage_plan("266, 267, 210-211, 35"),(266,267,210,211,35))
        self.assertEqual(run.stage_plan("035-37"),(35,36,37))

    def test_reject_overlapping_negative_and_missing(self):
        for plan in ("-2","3,3","4-7,7","35,","8-6","0","4 5","1-2000","9+8",""):
            with self.subTest(plan=plan),self.assertRaises(argparse.ArgumentTypeError):
                run.stage_plan(plan)

    def test_mutual_exclusion_before_upload(self):
        with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
            run.main(["--stage","212","--stages","210,211"])

    def test_launch_one_game(self):
        with patch.object(run,"run_remote_auto_qa",side_effect=InterruptedError) as execute:
            with self.assertRaises(InterruptedError):
                run.main(["--out-dir",".","--skip-sync","--skip-build","--stages","266-267,35"])
        execute.assert_called_once()
        self.assertEqual(execute.call_args.args[6],0)
        self.assertEqual(execute.call_args.args[10],("-AutoQAPlan=266+267+35",))

    def launch_command(self, display, sound, flags=()):
        with patch.object(run,"run_ssh_stream",return_value=0) as remote:
            run.run_remote_auto_qa("host","user","key","/work","/build","cliff_survey",400,"pilot",30,
                                  with_sound=sound,display=display,extra_args=flags)
        command=remote.call_args.args[3]
        subprocess.run(["bash","-n","-c",command],check=True)
        return command

    def test_display_profile(self):
        command=self.launch_command(True,True)
        for item in ("DISPLAY=:0", "SDL_VIDEODRIVER=x11", "-FullScreen", "-SaveName=qa_pilot",
                     "-UserDir=/work/Saved/AutoQA_pilot_profile", "PULSE_SINK=", "ss -tn state established"):
            self.assertIn(item,command)
        for flag in ("-NoSound","-Windowed","-RenderOffScreen","dummy"):
            self.assertNotIn(flag,command)
        self.assertIn("-NoSound",self.launch_command(True,False))
        self.assertNotIn("pactl",self.launch_command(True,False))
        self.assertLess(command.index("Streaming client active"), command.index("pactl"))
        for flag in ("-WINDOWED","-UserDir=player","-savename=campaign","-RenderOffScreen"):
            with self.assertRaises(ValueError):
                self.launch_command(True,False,(flag,))

    def test_offscreen_default(self):
        command=self.launch_command(False,False)
        for item in ("-RenderOffScreen","-NoSound","-Windowed","SDL_VIDEODRIVER=dummy"):
            self.assertIn(item,command)
        self.assertNotIn("-FullScreen",command)
        self.assertNotIn("PULSE_SINK=",command)

    def test_display_bus_recovers_after_pulse_restart(self):
        fake = r"""
        pactl() {
            case "$*" in
                "list short sinks") printf '0\tOldSpaceGameSink\n'; [ "$ready" != yes ] || printf '1\tSpaceGameSink\n';;
                "list short sources") [ "$monitor" = yes ] && printf '0\tSpaceGameSink.monitor\n';;
                "load-module module-null-sink sink_name=SpaceGameSink "*)
                    echo load >&2
                    [ "$ready" = missing ] || return 2
                    ready=yes;;
                *) return 3;;
            esac
        }
        """
        for bus,monitor,rc,expected in (("yes","yes",0,""),("missing","yes",0,"load"),
                                       ("broken","yes",49,"load"),("yes","no",49,"")):
            cmd = fake+f"ready={bus}; monitor={monitor}; "+run.DISPLAY_AUDIO+" && echo game"
            result = subprocess.run(["bash","-c",cmd],capture_output=True,text=True)
            self.assertEqual((result.returncode,result.stderr.strip()),(rc,expected))
            self.assertEqual(result.stdout.strip(),"game" if rc==0 else "")


if __name__=="__main__":
    unittest.main()
