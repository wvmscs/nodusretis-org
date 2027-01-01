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

    def test_hub_metrics_token(self):
        with tempfile.TemporaryDirectory() as d:
            state = os.path.join(d, "metrics-token")
            shared = os.path.join(d, "hub-token")
            # Made at the first start, kept in the state, given to the agent.
            made = demo_lib.hub_metrics_token("", state, shared)
            self.assertRegex(made, r"^[0-9a-f]{64}$")
            self.assertEqual(os.stat(state).st_mode & 0o777, 0o600)
            self.assertEqual(os.stat(shared).st_mode & 0o777, 0o644)
            with open(shared, encoding="utf-8") as f:
                self.assertEqual(f.read().strip(), made)
            # A restart keeps it.
            self.assertEqual(demo_lib.hub_metrics_token("", state, shared), made)
            # The administrator's token wins, and the agent gets it.
            self.assertEqual(demo_lib.hub_metrics_token("given", state, shared), "given")
            with open(shared, encoding="utf-8") as f:
                self.assertEqual(f.read().strip(), "given")
            self.assertEqual(sorted(os.listdir(d)), ["hub-token", "metrics-token"])

    def test_session_label(self):
        label = demo_lib.session_label()
        self.assertRegex(label, r"^[0-9a-f]{16}$")


class EndTimes(unittest.TestCase):
    def test_defaults_accepted(self):
        self.assertEqual(demo_lib.end_times("120", "90"), (120, 90))

    def test_refused(self):
        for end, leave, word in (
            ("150", "90", "DEMO_END_SECONDS"),
            ("20", "0", "DEMO_END_SECONDS"),
            ("120", "101", "DEMO_LEAVE_SECONDS"),
            ("120", "-1", "DEMO_LEAVE_SECONDS"),
            ("2m", "90", "whole seconds"),
        ):
            with self.assertRaises(demo_lib.StartRefused) as refused:
                demo_lib.end_times(end, leave)
            self.assertIn(word, str(refused.exception))


# A stand-in for b2: it writes each order in ORDERS, answers the inventory with
# B2_FAKE_* (JSON), `run` waits until `panic` (or TERM), `server leave` fails for the
# server named in B2_FAKE_LAST_ADMIN.
FAKE_B2 = r"""#!/usr/bin/env bash
[[ "$1" == --json ]] && shift
echo "$*" >>"$ORDERS"
case "$1 ${2:-}" in
  "run "*) echo $$ >"$ORDERS.node"; trap 'exit 0' TERM
    while [[ ! -e "$ORDERS.wiped" ]]; do sleep 0.1; done; exit 3 ;;
  "status "*) [[ -e "$ORDERS.node" ]]; exit $? ;;
  "server list") echo "${B2_FAKE_SERVERS:-[]}" ;;
  "server leave") [[ "$3" != "${B2_FAKE_LAST_ADMIN:-}" ]]; exit $? ;;
  "channels "*) echo "${B2_FAKE_CHANNELS:-[]}" ;;
  "contacts "*) echo "${B2_FAKE_CONTACTS:-[]}" ;;
  "conversations "*) echo "${B2_FAKE_CONVERSATIONS:-[]}" ;;
  "panic "*) [[ -n "${ORDERS_NO_WIPE:-}" ]] || touch "$ORDERS.wiped" ;;
  "web "*) trap 'exit 0' TERM; sleep 600 & wait ;;
esac
exit 0
"""
# A stand-in for jhsingle-native-proxy: it runs the command with a port, and on TERM it
# exits at once, as simpervisor 0.4 does (without waiting for the command).
FAKE_PROXY = r"""#!/usr/bin/env bash
cmd="${@: -2:1}"
"$cmd" 8888 &
trap 'exit 0' TERM
wait
"""


class InstanceEnd(unittest.TestCase):
    """demo/instance/run.sh and start.sh with stand-ins for b2 and the proxy: at the end
    of a visit, the node releases what it holds, then is wiped; the release is not cut."""

    def run_end(self, extra_env, term_after=2.0, lifetime="600", end="30"):
        import signal
        import time

        d = tempfile.mkdtemp()
        self.addCleanup(subprocess.run, ["rm", "-rf", d])
        bin_dir = os.path.join(d, "bin")
        os.makedirs(bin_dir)
        for name, text in (("b2", FAKE_B2), ("jhsingle-native-proxy", FAKE_PROXY)):
            write(os.path.join(bin_dir, name), text)
            os.chmod(os.path.join(bin_dir, name), 0o755)
        orders = os.path.join(d, "orders")
        env = dict(
            os.environ,
            PATH=bin_dir + ":" + os.environ["PATH"],
            ORDERS=orders,
            NODE_PID_FILE=os.path.join(d, "node.pid"),
            B2_HOME=os.path.join(d, "b2"),
            DEMO_HOST="demo.example",
            DEMO_LIFETIME_SECONDS=lifetime,
            DEMO_START=os.path.join(DEMO, "instance", "start.sh"),
            DEMO_END_SECONDS=end,
            DEMO_LEAVE_SECONDS="1",
            B2_CHANNELS="#general,nodusretis://server?id=s1&k=x",
            **extra_env,
        )
        started = time.monotonic()
        proc = subprocess.Popen(
            ["bash", os.path.join(DEMO, "instance", "run.sh")],
            env=env,
            stderr=subprocess.PIPE,
            text=True,
        )
        if term_after is not None:
            time.sleep(term_after)
            proc.send_signal(signal.SIGTERM)
        _, err = proc.communicate(timeout=60)
        with open(orders, encoding="utf-8") as f:
            lines = f.read().splitlines()
        return proc.returncode, lines, err, time.monotonic() - started

    def test_release_then_wipe_on_docker_stop(self):
        code, orders, err, _ = self.run_end(
            {
                "B2_FAKE_SERVERS": '[{"id": "s1", "me": "k1", "channels": ['
                '{"conversation": "srv:s1/a"},'
                ' {"conversation": "srv:s1/b", "announce": true},'
                ' {"conversation": "srv:s1/c", "reserved": true, "members": ["k2"]},'
                ' {"conversation": "srv:s1/d", "reserved": true, "members": ["k1"]}]},'
                ' {"id": "mine"}]',
                "B2_FAKE_LAST_ADMIN": "mine",
                "B2_FAKE_CHANNELS": '[{"name": "#general"}, {"name": "#geo:u0"}, {"name": "srv:s1/c"}]',
                "B2_FAKE_CONTACTS": '[{"fingerprint": "aa", "favourite": true},'
                ' {"fingerprint": "bb", "favourite": false}]',
                "B2_FAKE_CONVERSATIONS": '[{"type": "private", "id": "cc"},'
                ' {"type": "channel", "id": "#general"}]',
            }
        )
        self.assertEqual(code, 0, err)
        released = orders[orders.index("conversations") + 1 :]
        self.assertEqual(
            released,
            [
                "send #general a quitté la session",
                "send srv:s1/a a quitté la session",
                "send srv:s1/d a quitté la session",
                "server leave s1",
                "server leave mine",
                "server delete mine",
                "leave #general",
                "leave #geo:u0",
                "abandon --all",
                "favourite aa --off",
                "refuse cc",
                "panic --confirm EFFACER",
            ],
        )
        self.assertIn("server join nodusretis://server?id=s1&k=x", orders)
        self.assertIn("inventory: 2 server(s), 2 channel(s), 1 favourite(s)", err)
        self.assertIn("node wiped", err)

    def test_end_of_lifetime(self):
        code, orders, err, _ = self.run_end({}, term_after=None, lifetime="3")
        self.assertEqual(code, 0, err)
        self.assertEqual(orders[-2:], ["abandon --all", "panic --confirm EFFACER"])

    def test_node_that_does_not_stop_is_stopped_at_the_limit(self):
        # A node that does not stop after its panic: run.sh stops it at DEMO_END_SECONDS
        # - 5 s after the TERM, and the container ends before Docker kills it.
        code, orders, err, took = self.run_end({"ORDERS_NO_WIPE": "1"}, end="10")
        self.assertEqual(code, 0, err)
        self.assertIn("panic --confirm EFFACER", orders)
        self.assertIn("node still running at the limit: stopped", err)
        self.assertLess(took, 2 + 10 + 3)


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


class Targets(unittest.TestCase):
    def test_read_back_what_was_written(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "instances.json")
            self.assertEqual(demo_lib.read_targets(path), {})
            demo_lib.write_targets(path, {"jupyter-a1:9100": "s1"})
            self.assertEqual(demo_lib.read_targets(path), {"jupyter-a1:9100": "s1"})
            with open(path, "w", encoding="utf-8") as f:
                f.write("not json")
            self.assertEqual(demo_lib.read_targets(path), {})

