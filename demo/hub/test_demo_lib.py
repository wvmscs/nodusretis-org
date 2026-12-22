# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the demo's start checks and session timing, without Docker and without a lab:
    python3 -m unittest discover -s demo/hub -p 'test_*.py'
Each start check must refuse with a message that names what is missing.
"""
import datetime
import json
import os
import subprocess
import tempfile
import unittest

import demo_lib

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class FakeDocker:
    """The two calls of the Docker Engine API the hub makes at its start."""

    def __init__(self, images=(), mem_total=16 * 2**30):
        self.images = set(images)
        self.mem_total = mem_total

    def inspect_image(self, image):
        if image not in self.images:
            raise RuntimeError("404 Client Error: No such image")
        return {"Id": "sha256:0"}

    def info(self):
        return {"MemTotal": self.mem_total}


class StartChecks(unittest.TestCase):
    def assertRefused(self, words, fn, *args):
        with self.assertRaises(demo_lib.StartRefused) as cm:
            fn(*args)
        message = str(cm.exception)
        self.assertIn("the hub does not start", message)
        for w in words:
            self.assertIn(w, message)

    def test_texts_shipped_are_complete(self):
        demo_lib.check_texts(os.path.join(DEMO, "texts"))

    def test_texts_shipped_when_folder_empty(self):
        # An update from a version without texts: no folder of the administrator's.
        with tempfile.TemporaryDirectory() as d:
            shipped = os.path.join(DEMO, "texts")
            demo_lib.check_texts(d, shipped)
            self.assertEqual(demo_lib.texts_file(d, "fr", shipped), os.path.join(shipped, "fr.txt"))
            write(os.path.join(d, "fr.txt"), "".join(f"{n} = x\n" for n in demo_lib.TEXT_NAMES))
            self.assertEqual(demo_lib.texts_file(d, "fr", shipped), os.path.join(d, "fr.txt"))

    def test_texts_own_file_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "en.txt"), "warning = x\n")
            self.assertRefused(["en.txt", "end_title"], demo_lib.check_texts, d, os.path.join(DEMO, "texts"))

    def test_texts_file_missing(self):
        with tempfile.TemporaryDirectory() as d:
            full = "".join(f"{n} = x\n" for n in demo_lib.TEXT_NAMES)
            write(os.path.join(d, "fr.txt"), full)
            self.assertRefused(["en.txt", "is missing"], demo_lib.check_texts, d)

    def test_texts_name_missing(self):
        with tempfile.TemporaryDirectory() as d:
            full = "".join(f"{n} = x\n" for n in demo_lib.TEXT_NAMES)
            write(os.path.join(d, "fr.txt"), full)
            write(os.path.join(d, "en.txt"), full.replace("full_text = x\n", ""))
            self.assertRefused(["en.txt", "full_text"], demo_lib.check_texts, d)

    def test_texts_empty_value(self):
        with tempfile.TemporaryDirectory() as d:
            full = "".join(f"{n} = x\n" for n in demo_lib.TEXT_NAMES)
            write(os.path.join(d, "fr.txt"), full.replace("warning = x", "warning ="))
            write(os.path.join(d, "en.txt"), full)
            self.assertRefused(["fr.txt", "warning"], demo_lib.check_texts, d)

    def test_full_page_shipped(self):
        demo_lib.check_template([os.path.join(HERE, "templates")], "429.html")

    def test_full_page_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertRefused(["429.html"], demo_lib.check_template, [d], "429.html")

    def test_culler_version(self):
        versions = {"jupyterhub-idle-culler": "2.1.0"}
        self.assertRefused(
            ["jupyterhub-idle-culler", "2.1.0", "2.0.0"],
            demo_lib.check_package,
            "jupyterhub-idle-culler",
            "2.0.0",
            versions.__getitem__,
        )

    def test_culler_absent(self):
        self.assertRefused(
            ["jupyterhub-idle-culler", "not installed"],
            demo_lib.check_package,
            "jupyterhub-idle-culler",
            "2.0.0",
            {}.__getitem__,
        )

    def test_image_present(self):
        demo_lib.check_image(FakeDocker(images=["demo:1"]), "demo:1")

    def test_image_missing(self):
        self.assertRefused(
            ["demo:1", "docker compose pull"], demo_lib.check_image, FakeDocker(), "demo:1"
        )

    def test_memory_enough(self):
        demo_lib.check_memory(FakeDocker(mem_total=16 * 2**30), 50, "256M")

    def test_memory_too_little(self):
        self.assertRefused(
            ["DEMO_MAX_INSTANCES (50)", "256M", "12800 MiB", "8192 MiB"],
            demo_lib.check_memory,
            FakeDocker(mem_total=8 * 2**30),
            50,
            "256M",
        )

    def test_memory_size_not_understood(self):
        self.assertRefused(["lots"], demo_lib.check_memory, FakeDocker(), 1, "lots")

    def test_sizes(self):
        self.assertEqual(demo_lib.size_bytes("256M"), 256 * 2**20)
        self.assertEqual(demo_lib.size_bytes("1g"), 2**30)
        self.assertEqual(demo_lib.size_bytes("1048576"), 2**20)


class Session(unittest.TestCase):
    def test_language(self):
        self.assertEqual(demo_lib.language("fr-FR,fr;q=0.9,en;q=0.8"), "fr")
        self.assertEqual(demo_lib.language("en-GB,fr;q=0.5"), "en")
        self.assertEqual(demo_lib.language("de"), "en")
        self.assertEqual(demo_lib.language(None), "en")

    def test_seconds_left(self):
        now = datetime.datetime(2026, 12, 6, 20, 5, 0, tzinfo=datetime.timezone.utc)
        self.assertEqual(demo_lib.seconds_left("2026-12-06T20:01:00.000000Z", 300, now), 60)
        self.assertEqual(demo_lib.seconds_left("2026-12-06T19:00:00Z", 300, now), 0)

    def test_targets_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "instances.json")
            demo_lib.write_targets(path, {"jupyter-a:9100": "00ff"})
            with open(path, encoding="utf-8") as f:
                self.assertEqual(
                    json.load(f), [{"targets": ["jupyter-a:9100"], "labels": {"session": "00ff"}}]
                )
            demo_lib.write_targets(path, {})
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f), [])
            self.assertEqual(os.listdir(d), ["instances.json"])

    def test_session_label(self):
        label = demo_lib.session_label()
        self.assertRegex(label, r"^[0-9a-f]{16}$")


class CaddyStart(unittest.TestCase):
    def start(self, directory):
        # A stand-in for caddy: the test checks only what comes before it.
        bin_dir = os.path.join(directory, "bin")
        os.makedirs(bin_dir, exist_ok=True)
        write(os.path.join(bin_dir, "caddy"), "#!/bin/sh\necho caddy started\n")
        os.chmod(os.path.join(bin_dir, "caddy"), 0o755)
        env = dict(os.environ, DEMO_LEGAL_DIR=directory, PATH=bin_dir + ":" + os.environ["PATH"])
        return subprocess.run(
            ["sh", os.path.join(DEMO, "caddy-start.sh")], env=env, capture_output=True, text=True
        )

    def test_refuses_without_legal_notice(self):
        with tempfile.TemporaryDirectory() as d:
            for content in (None, ""):
                for name in ("legal.txt", "legal.html"):
                    path = os.path.join(d, name)
                    if content is not None:
                        write(path, content)
                run = self.start(d)
                self.assertEqual(run.returncode, 1)
                self.assertIn("caddy does not start", run.stderr)
                self.assertIn("legal.html", run.stderr)

    def test_accepts_a_web_page(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "legal.html"), "<p>notice</p>")
            run = self.start(d)
            self.assertEqual(run.returncode, 0)
            self.assertIn("caddy started", run.stdout)


if __name__ == "__main__":
    unittest.main()


class Health(unittest.TestCase):
    """Texts changed while the demo runs: the health check reports them."""

    def test_texts_changed_while_running(self):
        import health

        with tempfile.TemporaryDirectory() as d:
            full = "".join(f"{n} = x\n" for n in demo_lib.TEXT_NAMES)
            write(os.path.join(d, "fr.txt"), full)
            write(os.path.join(d, "en.txt"), full)
            self.assertIsNone(health.texts_problem(d))
            write(os.path.join(d, "en.txt"), full.replace("end_text = x\n", ""))
            problem = health.texts_problem(d)
            self.assertIn("en.txt", problem)
            self.assertIn("end_text", problem)
            self.assertNotIn("does not start", problem)
