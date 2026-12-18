#!/usr/bin/env python3
"""Read staged UE 5.8 ProfileGPU graphics tables from a Linux AutoQA log.

Process the log as a stream. Only accept complete graphics-0 / GPU-0
tables following an explicit request. Compute queues can arrive first
and overlap graphics, so they never contribute to these rankings.
"""
import argparse
from collections import deque
import heapq
import json
import math
from pathlib import Path
import re
import sys

_SCHEMA = "spacegame.autoqa.profile_gpu.v1"
_MAX_LINE = 16384
_MAX_ROWS = 16384
_MAX_CAPTURES = 1024
_MAX_PENDING_LINES = 8192
_MAX_FRAME_DELTA = 8
_MAX_DEPTH = 64
_MAX_EVENT = 768
_END = (r"AutoQA\.MeasureEnd stage=(?P<stage>\d{1,6}) seq=(?P<seq>\d{1,6}) "
        r"frames=(?P<frames>\d{1,10}) elapsed_us=(?P<elapsed_us>\d{1,20})")
_MARKER = re.compile(r"\[auto-qa-gpu\] " + _END +
                     r" game_frame=(?P<game_frame>\d{1,20}) wall_s=(?P<wall_s>\d{1,16}\.\d{1,9}) "
                     r"capture=(?P<capture>requested|periodic-conflict|unavailable|unsupported|marker)")
_GRAPHICS = re.compile(r"GPU Profile for Frame (\d{1,10}) - Graphics pipeline 0 - GPU 0")
_QUEUE = re.compile(r"(?:GPU Profile for Frame \d+ - )?\w+ pipeline \d+ - GPU \d+")
_SPLIT = re.compile("[┃│|]")
_TIME = re.compile(r"(\d{1,10}(?:\.\d{1,6})?)\s*ms")
_FRAME_TIME = re.compile(r"- Frame Time\s*:\s*(\d{1,10}(?:\.\d{1,6})?)ms")
_THRESHOLD = re.compile(r"- r\.ProfileGPU\.ThresholdPercent\s*:\s*(\d+(?:\.\d+)?)%")



def measurement_window(timer_name, start_time):
    """Map an end-marker exported by TimingInsights to unscaled game seconds."""
    match = re.fullmatch(_END, timer_name)
    if not match:
        return None
    meta = {k: int(v) for k, v in match.groupdict().items()}
    end = float(start_time)
    if min(meta.values()) <= 0 or not math.isfinite(end):
        raise ValueError("Invalid AutoQA timing marker")
    return dict(meta, start=end - meta["elapsed_us"] * 1.e-6, end=end)


def limited_lines(path):
    """Skip oversized startup / config lines without allocating them in full."""
    with Path(path).open("rb") as src:
        while line := src.readline(_MAX_LINE + 1):
            if len(line) > _MAX_LINE:
                while line and not line.endswith(b"\n"):
                    line = src.readline(_MAX_LINE + 1)
                yield None
            else:
                yield line.decode("utf-8", "replace").rstrip("\r\n")


class _Table:
    def __init__(self, record, top):
        self.data = record
        self.top = top
        self.labels = False
        self.columns = []
        self.path = []
        self.own = []
        self.total = []
        self.sum_ms = 0.
        self.count = 0

    def _rank(self, heap, value, item):
        if value <= 0.:
            return
        node = (value, -self.count, item)
        if len(heap) < self.top:
            heapq.heappush(heap, node)
        elif node > heap[0]:
            heapq.heapreplace(heap, node)

    def _row(self, line):
        cells = _SPLIT.split(line[1:-1], maxsplit=len(self.columns))
        if len(cells) != len(self.columns) + 1:
            raise ValueError("short_row")
        times = [_TIME.fullmatch(cells[i].strip()) for i, key in enumerate(self.columns) if key == "Time"]
        if len(times) != 2 or not all(times):
            raise ValueError("invalid_time")
        own, total = (float(m.group(1)) for m in times)
        event = cells[-1]
        name = event.strip()
        # GPUProfiler.cpp adds one cell-padding space then three per level.
        depth = (len(event) - len(event.lstrip(" ")) - 1) // 3
        if not name and self.count:
            # Some real RDG events (e.g. under SkyAtmosphere) have a blank
            # label. Space padding makes their depth ambiguous. Keep the
            # timing, mark it unnamed and avoid asserting a guessed path.
            name = "<unnamed>"
            depth = len(self.path) - int(self.path[-1] == name)
            self.data["unnamed_rows"] = self.data.get("unnamed_rows", 0) + 1
        if not name or len(name) > _MAX_EVENT or not 0 <= depth <= min(len(self.path), _MAX_DEPTH):
            raise ValueError("invalid_event")
        if not self.count:
            if name != "<root>" or depth != 0:
                raise ValueError("filtered_root")
            self.data["busy_ms"] = total
        elif depth == 0:
            raise ValueError("multiple_roots")
        if own > total + .001:
            raise ValueError("inconsistent_time")
        self.count += 1
        if self.count > _MAX_ROWS:
            raise ValueError("row_limit")
        self.sum_ms += own
        self.path[depth:] = [name]
        if depth == 0 or re.fullmatch(r"Frame \d+", name):
            return
        path = name if name == "<unnamed>" else " > ".join(self.path[1:])[-1536:]
        item = dict(name=name, path=path, exclusive_ms=own, inclusive_ms=total)
        self._rank(self.own, own, item)
        self._rank(self.total, total, item)

    def consume(self, line):
        """Return True only after the final horizontal rule of a complete table."""
        if m := _FRAME_TIME.fullmatch(line):
            self.data["frame_ms"] = float(m.group(1))
        elif m := _THRESHOLD.fullmatch(line):
            self.data["threshold_percent"] = float(m.group(1))
        elif self.count and (line.startswith("┗") and line.endswith("┛") or
                             line.startswith("+-") and line.endswith("-+") and not line.strip("+-")):
            if "frame_ms" not in self.data:
                raise ValueError("missing_header")
            busy = self.data["busy_ms"]
            frame = self.data["frame_ms"]
            if busy > frame + .01:
                raise ValueError("inconsistent_frame")
            self.data.update(status="ok", row_count=self.count,
                             wait_ms=round(max(0., frame - busy), 3),
                             exclusive_sum_ms=round(self.sum_ms, 3),
                             top_exclusive=[x[2] for x in sorted(self.own, reverse=True)],
                             top_inclusive=[x[2] for x in sorted(self.total, reverse=True)])
            return True
        elif line.startswith(("┃", "|")):
            if not line.endswith(line[0]):
                raise ValueError("truncated_row")
            if not self.labels:
                columns = [v.strip() for v in _SPLIT.split(line[1:-1]) if v.strip()]
                if columns != ["Exclusive", "Inclusive"]:
                    raise ValueError("need_both_timings")
                self.labels = True
            elif not self.columns:
                columns = [v.strip() for v in _SPLIT.split(line[1:-1]) if v.strip()]
                mid = len(columns) // 2
                if (columns[:mid] != columns[mid:] or columns.count("Time") != 2 or
                        columns[-1:] != ["Time"] or len(columns) > 12):
                    raise ValueError("unknown_columns")
                self.columns = columns
            else:
                self._row(line)
        return False

def parse_lines(lines, top=20):
    """Accept an iterable of log lines. Keep two bounded rankings per capture."""
    if not 1 <= top <= 100:
        raise ValueError("--top must be between 1 and 100")
    captures = []
    pending = deque()
    table = None
    unmatched = overlong = malformed = 0
    for number, raw in enumerate(lines, 1):
        if raw is None or len(raw) > _MAX_LINE:
            overlong += 1
            if table is not None:
                table.data["status"] = "line_limit"
                table = None
            continue
        while pending and number - pending[0]["request_line"] > _MAX_PENDING_LINES:
            pending.popleft()["status"] = "request_expired"
        line = raw.strip()
        if not line:
            continue
        if "[auto-qa-gpu]" in line:
            marker = _MARKER.fullmatch(line[line.index("[auto-qa-gpu]"):])
            if not marker:
                malformed += 1
                continue
            if len(captures) >= _MAX_CAPTURES:
                raise ValueError("Capture limit exceeded. Provide one AutoQA run per file.")
            fields = marker.groupdict()
            state = fields.pop("capture")
            wall = float(fields.pop("wall_s"))
            record = {k: int(v) for k, v in fields.items()}
            record.update(capture=state, status=state, wall_s=wall, request_line=number)
            captures.append(record)
            if state == "requested":
                pending.append(record)
            continue
        # Reject unrelated log categories, but support a previously stripped LogRHI stream.
        if "LogRHI:" in line:
            line = line.partition("LogRHI:")[2].strip()
            if line.startswith("Display:"):
                line = line[len("Display:"):].strip()
        elif line.startswith("[") or line.startswith("Log"):
            continue
        if m := _GRAPHICS.fullmatch(line):
            if table:
                table.data["status"] = "truncated_table"
                table = None
            # UE reports a 32-bit RHI frame number, independently of the
            # delayed log prefix. In a packaged run it is near GFrameCounter.
            # Never silently attribute a missing request to the next stage.
            frame = int(m.group(1))
            def offset(record):
                return ((frame - record["game_frame"] + 2**31) % 2**32) - 2**31
            while pending and offset(pending[0]) > _MAX_FRAME_DELTA:
                pending.popleft()["status"] = "frame_mismatch"
            if not pending or offset(pending[0]) < -_MAX_FRAME_DELTA:
                unmatched += 1
                continue
            record = pending.popleft()
            record.update(profile_frame=frame, frame_delta=offset(record), table_line=number)
            table = _Table(record, top)
        elif table:
            if _QUEUE.fullmatch(line):
                table.data["status"] = "truncated_table"
                table = None
                continue
            try:
                if table.consume(line):
                    table = None
            except ValueError as exc:
                table.data["status"] = str(exc)
                table = None
    if table:
        table.data["status"] = "truncated_table"
    for record in pending:
        record["status"] = "missing_table"
    return dict(schema=_SCHEMA, captures=captures, unmatched_profiles=unmatched,
                oversize_lines=overlong, malformed_markers=malformed)


def parse_log(path, top=20):
    return parse_lines(limited_lines(path), top=top)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("log", type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--top", type=int, default=20)
    args = cli.parse_args(argv)
    try:
        if args.output and args.output.resolve() == args.log.resolve():
            cli.error("The output path must differ from the input log.")
        result = parse_log(args.log, top=args.top)
        text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    captures = result["captures"]
    if (not captures or result["malformed_markers"] or result["unmatched_profiles"] or
            any(c["status"] not in ("ok", "marker") for c in captures)):
        print("Missing, ambiguous or incomplete GPU capture. Inspect the JSON status fields.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
