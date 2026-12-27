"""Connect isolated seat commands to the Mean Max legacy referee transport."""
import contextlib
import json
from pathlib import Path
import os
import select
import shlex
import subprocess
import sys
import time

ROOT = Path("/opt/codingame")
MAX_LINE = 16384


def read_command(fd, pending, deadline, count):
    lines = []
    while len(lines) < count:
        end = pending.find(b"\n")
        if end >= 0:
            if end + 1 >= MAX_LINE:
                return "invalid output", []
            try:
                line = pending[:end].removesuffix(b"\r").decode("utf-8") + "\n"
            except UnicodeDecodeError:
                return "invalid output", []
            del pending[:end + 1]
            lines.append(line if line != "###GameExamTimeout\n" else "INVALID\n")
            continue
        if len(pending) >= MAX_LINE - 1:
            return "invalid output", []
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
            return "timeout", []
        data = os.read(fd, MAX_LINE)
        if not data:
            return "invalid output", []
        pending.extend(data)
    return None, lines


def start(stack, command):
    proc = stack.enter_context(subprocess.Popen(command, stdin=subprocess.PIPE,
                                               stdout=subprocess.PIPE, text=True, bufsize=1))
    # Kill before Popen's context manager waits for lingering contestants.
    stack.callback(lambda: proc.poll() is None and proc.kill())
    return proc


def run(path, seed, commands):
    if len(commands) != 3:
        raise ValueError("Mean Max requires three seats")
    replay = dict(scores={}, uinput=[f"seed={seed}"], views=[], summaries=[], inputs=[], outputs=[],
                  timing_failures=[])
    with contextlib.ExitStack() as stack:
        java = [str(ROOT/"java/bin/java"), "-XX:+UseSerialGC", "-Xmx384m",
                f"-Dgameexam.seed={seed}", "-cp", str(ROOT/"classes"), "Referee"]
        referee = start(stack, java)
        bots = [start(stack, shlex.split(bot)) for bot in commands]
        buffers = [bytearray() for _ in bots]
        seen = set()
        referee.stdin.write("###Start 3\n")
        referee.stdin.flush()
        for marker in referee.stdout:
            tag, *fields = marker.strip().split()
            if tag == "###View":
                replay["views"].append([referee.stdout.readline().rstrip("\n") for _ in range(int(fields[0]))])
                continue
            if tag == "###Scores":
                replay["scores"] = {str(i): int(s) for i,s in enumerate(fields)}
                continue
            if tag == "###End":
                break
            if tag != "###Input":
                raise RuntimeError(f"Unexpected Mean Max referee message: {tag}")
            seat = int(fields[0])
            lines = []
            for line in referee.stdout:
                if line.startswith("###Output "):
                    _, destination, expected = line.split()
                    if int(destination) != seat or int(expected) != 3:
                        raise RuntimeError("Invalid Mean Max seat dispatch")
                    break
                lines.append(line)
            else:
                raise RuntimeError("Truncated Mean Max input")
            bot = bots[seat]
            try:
                bot.stdin.writelines(lines)
                bot.stdin.flush()
            except BrokenPipeError:
                reason, response = "invalid output", []
            else:
                started = time.monotonic()
                limit = 1 if seat not in seen else .05
                reason, response = read_command(bot.stdout.fileno(), buffers[seat], started + limit, 3)
                if reason == "timeout":
                    replay["timing_failures"].append({
                        "seat": seat, "dispatch": len(replay["inputs"]),
                        "limit_ms": round(limit * 1000),
                        "elapsed_ms": round((time.monotonic() - started) * 1000, 3),
                    })
            seen.add(seat)
            replay["inputs"].append({"seat": seat, "lines": lines})
            replay["outputs"].append({"seat": seat, "lines": response})
            if reason:
                replay["summaries"].append(f"Seat {seat}: {reason}")
                response = ["###GameExamTimeout\n"] if reason == "timeout" else ["INVALID\n"] * 3
            referee.stdin.writelines(response)
            referee.stdin.flush()
    if len(replay["scores"]) != 3 or not replay["views"]:
        raise RuntimeError("Mean Max ended without native scores and frames")
    path.write_text(json.dumps(replay) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3:])
