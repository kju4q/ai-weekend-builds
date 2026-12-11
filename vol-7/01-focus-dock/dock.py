"""Focus Dock: a local vision model watches your screen and holds the notifications
that do not belong to what you are doing right now.

Every N seconds: take a screenshot, shrink it, ask a vision model on this machine
which mode you are in (building, writing or resting), and decide for each new
notification whether it gets through now or waits. When the mode changes, the
ones the new mode allows come out together, as one batch.

    python dock.py --dry-run                       watch the screen, print what it would hold
    python dock.py                                 same, and post real macOS notifications
    python dock.py --eval sample-data              accuracy on the 30 labeled screens
    python dock.py --notify Mail "Your receipt"    drop a notification into the inbox
    python dock.py --selftest                      queue logic with a fake model, no Ollama

Standard library only. The only network call is to Ollama on localhost.
"""

import argparse
import base64
import csv
import json
import os
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
INBOX = OUT / "inbox.jsonl"
HELD = OUT / "held.json"


# ---------------------------------------------------------------- the model

def check_local(host):
    name = urllib.parse.urlparse(host).hostname
    if name not in ("localhost", "127.0.0.1", "::1"):
        sys.exit(f"refusing {host}: the model must run on this machine (localhost only)")


def activity_map(modes):
    """Every activity in modes.json, pointing at its mode. The model names an activity; code picks the mode."""
    return {a: name for name, m in modes.items() for a in m["activities"]}


def build_prompt(modes):
    lines = ["This is a screenshot of someone's computer screen. "
             "Which one of these best describes the main window?"]
    lines += [f"- {a}" for a in activity_map(modes)]
    lines.append("Answer with the item exactly as written, nothing else.")
    return "\n".join(lines)


def to_mode(text, modes):
    """Map the model's answer to (activity, mode). Exact match first, then the longest activity it contains,
    so 'video script' is writing and not the 'video' inside it. (None, None) if nothing matches."""
    acts = activity_map(modes)
    clean = text.lower().strip().strip("`'\".-* ").strip()
    if clean in acts:
        return clean, acts[clean]
    found = sorted((a for a in acts if a in clean), key=len, reverse=True)
    return (found[0], acts[found[0]]) if found else (None, None)


def classify(image_path, modes, model, host):
    """Return (mode, activity, seconds). One call to Ollama at temperature 0. mode is None if the
    answer matched no activity; the loop treats that as 'no change'."""
    body = {
        "model": model,
        "stream": False,
        "keep_alive": "15m",
        "options": {"temperature": 0, "seed": 7, "num_predict": 12},
        "messages": [{"role": "user", "content": build_prompt(modes),
                      "images": [base64.b64encode(Path(image_path).read_bytes()).decode()]}],
    }
    req = urllib.request.Request(host.rstrip("/") + "/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as r:
        reply = json.loads(r.read())
    seconds = time.time() - t0
    text = reply["message"]["content"]
    activity, mode = to_mode(text, modes)
    return mode, activity or f"?{text.strip()[:40]}", seconds


def model_memory(host):
    """What Ollama reports for the loaded model, in GB, and the resident memory of its processes."""
    try:
        with urllib.request.urlopen(host.rstrip("/") + "/api/ps", timeout=5) as r:
            ps = json.loads(r.read()).get("models", [])
    except OSError:
        ps = []
    loaded = sum(m.get("size", 0) for m in ps) / 1e9
    out = subprocess.run(["ps", "-axo", "rss=,comm="], capture_output=True, text=True).stdout
    rss_kb = sum(int(line.split(None, 1)[0]) for line in out.splitlines()
                 if "ollama" in line.lower() and line.strip()[:1].isdigit())
    return round(loaded, 2), round(rss_kb / 1e6, 2)


# ---------------------------------------------------------------- the screen

def shrink(src, dst, size):
    """Longest side to `size` pixels, as JPEG. A Retina screenshot is 4x the pixels the model needs."""
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", str(size),
                    str(src), "--out", str(dst)], check=True, capture_output=True)


def grab_screen(workdir, size):
    raw, small = Path(workdir) / "screen.png", Path(workdir) / "screen.jpg"
    r = subprocess.run(["screencapture", "-x", "-t", "png", str(raw)], capture_output=True, text=True)
    if r.returncode != 0 or not raw.exists():
        sys.exit("screencapture failed: " + (r.stderr.strip() or "no image") + "\n"
                 "Give your terminal Screen Recording permission: System Settings > Privacy & Security > "
                 "Screen & System Audio Recording, then quit and reopen the terminal.")
    shrink(raw, small, size)
    raw.unlink()
    return small


def folder_frames(folder, workdir, size):
    """Replay a folder of images in name order, forever, as if they were the screen."""
    files = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    if not files:
        sys.exit(f"no images in {folder}")
    i = 0
    while True:
        dst = Path(workdir) / "frame.jpg"
        shrink(files[i % len(files)], dst, size)
        yield files[i % len(files)].name, dst
        i += 1


# ---------------------------------------------------------------- the queue

class Dock:
    """Decides, per notification, pass now or hold. Releases on mode change."""

    def __init__(self, modes, confirm=2, held=None):
        self.modes = modes
        self.confirm = confirm
        self.mode = None
        self.streak = []          # recent raw classifications that disagree with self.mode
        self.held = held or []
        self.events = []          # what happened, for the run summary and the selftest

    def allows(self, mode, note):
        allow = self.modes[mode]["allow"]
        return "*" in allow or note["app"] in allow

    def see(self, raw_mode):
        """Feed one classification. Returns the batch released, if the mode changed."""
        if raw_mode is None:      # the model's answer matched no activity: change nothing
            return []
        if self.mode is None:
            self.mode = raw_mode
            self.events.append(("mode", raw_mode))
            return []
        if raw_mode == self.mode:
            self.streak = []
            return []
        self.streak = [m for m in self.streak if m == raw_mode] + [raw_mode]
        if len(self.streak) < self.confirm:
            return []
        old, self.mode, self.streak = self.mode, raw_mode, []
        self.events.append(("mode", raw_mode))
        batch = [n for n in self.held if self.allows(raw_mode, n)]
        self.held = [n for n in self.held if not self.allows(raw_mode, n)]
        if batch:
            self.events.append(("release", len(batch), old, raw_mode))
        return batch

    def arrive(self, note):
        """A new notification. Returns True if it passes now, False if held."""
        if self.mode is None or self.allows(self.mode, note):
            self.events.append(("pass", note["app"]))
            return True
        note = dict(note, held_in=self.mode, held_at=time.strftime("%H:%M:%S"))
        self.held.append(note)
        self.events.append(("hold", note["app"]))
        return False


# ---------------------------------------------------------------- delivery

def mac_notify(title, text):
    script = f"display notification {json.dumps(text)} with title {json.dumps(title)}"
    subprocess.run(["osascript", "-e", script], capture_output=True)


def deliver(note, dry_run):
    print(f"  PASS  {note['app']}: {note['text']}")
    if not dry_run:
        mac_notify(note["app"], note["text"])


def release(batch, old, new, dry_run):
    print(f"  RELEASE {len(batch)} held during {old}, now {new}:")
    for n in batch:
        print(f"    {n['held_at']}  {n['app']}: {n['text']}")
    if not dry_run:
        apps = ", ".join(sorted({n["app"] for n in batch}))
        mac_notify("Focus Dock", f"{len(batch)} held while {old}: {apps}")


def read_inbox(offset):
    """New lines appended to output/inbox.jsonl since `offset`."""
    if not INBOX.exists():
        return [], offset
    with INBOX.open() as f:
        f.seek(offset)
        lines = f.readlines()
        offset = f.tell()
    return [json.loads(l) for l in lines if l.strip()], offset


def push_inbox(app, text):
    OUT.mkdir(exist_ok=True)
    with INBOX.open("a") as f:
        f.write(json.dumps({"app": app, "text": text, "at": time.strftime("%H:%M:%S")}) + "\n")


# ---------------------------------------------------------------- run

def run(args, modes):
    check_local(args.host)
    OUT.mkdir(exist_ok=True)
    held = json.loads(HELD.read_text()) if HELD.exists() else []
    dock = Dock(modes, confirm=args.confirm, held=held)
    feed = [json.loads(l) for l in Path(args.feed).read_text().splitlines() if l.strip()] if args.feed else []
    offset = INBOX.stat().st_size if INBOX.exists() else 0   # only notifications from now on
    workdir = tempfile.mkdtemp(prefix="focus-dock-")
    frames = folder_frames(args.source, workdir, args.size) if args.source else None
    log = (OUT / "run.jsonl").open("w")
    seconds, ram_samples, start = [], [], time.time()
    where = f"replaying {args.source}" if args.source else "watching the screen"
    print(f"focus dock: {where} every {args.every}s with {args.model}"
          f"{', dry run (nothing is posted)' if args.dry_run else ''}. Ctrl-C to stop.")
    try:
        while True:
            tick = time.time()
            elapsed = tick - start
            if args.minutes and elapsed >= args.minutes * 60:
                break
            if frames:
                label, image = next(frames)
            else:
                label, image = "screen", grab_screen(workdir, args.size)
            if args.keep:
                (OUT / "shots").mkdir(exist_ok=True)
                shutil.copy(image, OUT / "shots" / f"{len(seconds):04d}.jpg")
            raw, activity, secs = classify(image, modes, args.model, args.host)
            seconds.append(secs)
            old = dock.mode
            batch = dock.see(raw)
            shown = dock.mode if raw == dock.mode else f"{dock.mode} (saw {raw})"
            print(f"[{time.strftime('%H:%M:%S')}] {shown:<26} {activity:<26} {secs:4.1f}s  held {len(dock.held)}"
                  f"{'  ' + label if frames else ''}")
            if batch:
                release(batch, old, dock.mode, args.dry_run)
            # notifications: the sample feed by elapsed time, plus anything pushed with --notify
            due = [n for n in feed if n["after"] <= elapsed]
            feed = [n for n in feed if n["after"] > elapsed]
            new, offset = read_inbox(offset)
            for note in due + new:
                if dock.arrive(note):
                    deliver(note, args.dry_run)
                else:
                    print(f"  HOLD  {note['app']}: {note['text']}  (not for {dock.mode})")
            HELD.write_text(json.dumps(dock.held, indent=1))
            loaded, rss = model_memory(args.host)
            ram_samples.append((loaded, rss))
            log.write(json.dumps({"t": round(elapsed, 1), "frame": label, "activity": activity, "raw": raw,
                                  "mode": dock.mode,
                                  "seconds": round(secs, 2), "held": len(dock.held),
                                  "model_gb": loaded, "ollama_rss_gb": rss}) + "\n")
            log.flush()
            time.sleep(max(0.0, args.every - (time.time() - tick)))
    except KeyboardInterrupt:
        print()
    finally:
        log.close()
        shutil.rmtree(workdir, ignore_errors=True)
    summary(dock, seconds, ram_samples, time.time() - start)


def summary(dock, seconds, ram_samples, wall):
    if not seconds:
        return
    ev = dock.events
    count = lambda kind: sum(1 for e in ev if e[0] == kind)
    s = {
        "minutes": round(wall / 60, 1),
        "screenshots": len(seconds),
        "mode_changes": count("mode") - 1,
        "passed": count("pass"),
        "held": count("hold"),
        "released_batches": count("release"),
        "released": sum(e[1] for e in ev if e[0] == "release"),
        "still_held": len(dock.held),
        "first_call_s": round(seconds[0], 1),
        "median_s": round(statistics.median(seconds[1:] or seconds), 2),
        "max_s": round(max(seconds[1:] or seconds), 2),
        "model_loaded_gb": max(r[0] for r in ram_samples),
        "ollama_rss_peak_gb": max(r[1] for r in ram_samples),
        "dock_rss_peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1),
    }
    (OUT / "summary.json").write_text(json.dumps(s, indent=1))
    print("\nsummary")
    for k, v in s.items():
        print(f"  {k:<20} {v}")


# ---------------------------------------------------------------- eval

def evaluate(args, modes):
    check_local(args.host)
    folder = Path(args.eval)
    rows = list(csv.DictReader((folder / "labels.csv").open()))
    workdir = tempfile.mkdtemp(prefix="focus-dock-")
    names = list(modes)
    confusion = {a: {b: 0 for b in names + ["none"]} for a in names}
    results, seconds = [], []
    print(f"classifying {len(rows)} labeled screens with {args.model}\n")
    for row in rows:
        small = Path(workdir) / "eval.jpg"
        shrink(folder / "screens" / row["file"], small, args.size)
        got, activity, secs = classify(small, modes, args.model, args.host)
        seconds.append(secs)
        confusion[row["label"]][got or "none"] += 1
        ok = got == row["label"]
        results.append({"file": row["file"], "label": row["label"], "got": got, "activity": activity,
                        "seconds": round(secs, 2)})
        print(f"  {'ok  ' if ok else 'MISS'}  {row['file']:<28} label {row['label']:<9} "
              f"got {str(got):<9} {activity:<26} {secs:4.2f}s")
    shutil.rmtree(workdir, ignore_errors=True)
    right = sum(r["label"] == r["got"] for r in results)
    loaded, rss = model_memory(args.host)
    warm = seconds[1:] or seconds
    print(f"\naccuracy {right}/{len(results)} = {right / len(results):.0%}")
    print("confusion (rows: label, columns: model said)")
    print("  " + " " * 10 + "".join(f"{n:>10}" for n in names + ["none"]))
    for a in names:
        print(f"  {a:<10}" + "".join(f"{confusion[a][b]:>10}" for b in names + ["none"]))
    print(f"seconds per classification: first {seconds[0]:.1f} (includes loading the model if it was not "
          f"loaded), then median {statistics.median(warm):.2f}, max {max(warm):.2f}")
    print(f"memory: Ollama reports the model at {loaded} GB; Ollama processes resident {rss} GB")
    OUT.mkdir(exist_ok=True)
    (OUT / "eval.json").write_text(json.dumps({
        "model": args.model, "size": args.size, "accuracy": right / len(results), "right": right,
        "total": len(results), "confusion": confusion, "first_s": round(seconds[0], 2),
        "median_s": round(statistics.median(warm), 2), "max_s": round(max(warm), 2),
        "model_loaded_gb": loaded, "ollama_rss_gb": rss, "results": results}, indent=1))


# ---------------------------------------------------------------- selftest

def selftest(modes):
    d = Dock(modes, confirm=2)
    note = lambda app: {"app": app, "text": "x"}
    d.see("building")
    assert d.arrive(note("Calendar")), "Calendar is allowed while building"
    assert not d.arrive(note("Messages")), "Messages waits while building"
    assert not d.arrive(note("Mail")), "Mail waits while building"
    assert d.see("resting") == [], "one disagreeing frame is not a mode change"
    assert d.see("building") == [] and d.mode == "building", "a blip resets"
    assert d.see("writing") == [] and d.see("writing") == [], "writing allows neither Messages nor Mail"
    assert d.mode == "writing" and len(d.held) == 2
    d.see("resting")
    batch = d.see("resting")
    assert d.mode == "resting" and len(batch) == 2 and d.held == [], "resting releases everything in one batch"
    assert d.arrive(note("Pictogram")), "resting lets everything through"
    assert d.see(None) == [] and d.mode == "resting", "an answer that matched nothing changes nothing"
    assert to_mode("video script", modes) == ("video script", "writing"), "exact match wins"
    assert to_mode("A video.", modes) == ("video", "resting")
    assert to_mode("Looks like a game of chess", modes) == ("game", "resting"), "an activity inside a sentence"
    assert to_mode("no idea", modes) == (None, None)
    print("selftest ok")


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description="Hold notifications that do not match what is on screen.")
    p.add_argument("--dry-run", action="store_true", help="print PASS/HOLD/RELEASE, never post a notification")
    p.add_argument("--every", type=float, default=30, help="seconds between screenshots (default 30)")
    p.add_argument("--minutes", type=float, default=0, help="stop after this many minutes (default: run until Ctrl-C)")
    p.add_argument("--confirm", type=int, default=2, help="frames in a row before the mode changes (default 2)")
    p.add_argument("--model", default="qwen2.5vl", help="Ollama vision model (default qwen2.5vl)")
    p.add_argument("--host", default="http://localhost:11434", help="Ollama address, must be local")
    p.add_argument("--size", type=int, default=1024, help="longest side in pixels sent to the model (default 1024)")
    p.add_argument("--modes", default=str(HERE / "modes.json"))
    p.add_argument("--feed", help="a .jsonl of notifications to arrive at set times, e.g. sample-data/notifications.jsonl")
    p.add_argument("--source", help="replay a folder of images instead of the screen")
    p.add_argument("--keep", action="store_true", help="keep every shrunk screenshot in output/shots/")
    p.add_argument("--eval", metavar="DIR", help="classify DIR/screens against DIR/labels.csv and print accuracy")
    p.add_argument("--notify", nargs=2, metavar=("APP", "TEXT"), help="drop a notification into the inbox")
    p.add_argument("--selftest", action="store_true", help="check the queue logic with no model")
    args = p.parse_args()
    modes = json.loads(Path(args.modes).read_text())
    if args.selftest:
        selftest(modes)
    elif args.notify:
        push_inbox(*args.notify)
        print(f"queued {args.notify[0]}: {args.notify[1]}")
    elif args.eval:
        evaluate(args, modes)
    else:
        run(args, modes)


if __name__ == "__main__":
    main()
