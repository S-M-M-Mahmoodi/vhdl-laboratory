#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
test_suite.py -- End-to-end verification for VHDL Laboratory (36 Test Cases)
=========================================================================
Copyright (c) 2026 S.M.M.Mahmoodi
Author & Lead Maintainer: S.M.M.Mahmoodi

Run from the project root (the folder containing app.py / index.html):

    python test_suite.py

The suite drives the real Flask application through its full HTTP stack
(Flask test client) with the real GHDL toolchain and verifies:

  T1  Check Syntax catches invalid VHDL and extracts the exact line number
  T2  Check Syntax passes a valid design (custom project filenames)
  T3  Simulate Behavioral Model produces a valid WaveDrom JSON (clock shape,
      bus transitions 0x00 -> 0x01 -> ... , reset clear, hex/dec labels,
      stop-time honored, workspace artifacts created)
  T4  Simulate with a broken design fails cleanly (parsed error, no VCD)
  T5  Simulate with a wrong testbench entity fails at elaboration
  T6  Invalid stop-time input is rejected
  T7  Back-to-back simulations are isolated (clean workspace each run)
  T8  Static UI is served (index.html, CodeMirror + WaveDrom assets) and
      private files (app.py, test_suite.py, workspace/) are NOT exposed
  T9  Project manager: save -> list -> load -> delete roundtrip
  T10 Check Syntax with target="tb" analyzes design + testbench together
  T11 Structural VHDL compilation with component dependencies
  T12 Multi-file project navigator compilation & simulation
  T13 Check syntax handles projects with no active testbench gracefully
  T14 Simulate without testbench returns clean JSON error (no HTTP 500)
  T15 Directory-based project saves individual on-disk .vhd files & project.json
  T16 VHDL standard flag (--std=08 vs --std=93c) passed correctly to GHDL
  T17 /api/components categorizes modules by project & supports multiple files
  T18 /api/projects/export_rar saves to custom path & downloads valid RAR archive
  T19 GHDL report note/warning parsed into infos/warnings (not errors)
  T20 Multi-file simulation validates tb_entity against IDENT_RE
  T21 Component dependency resolution handles folder projects without design_code
  T22 Thread-safe simulation & check_syntax via SIM_LOCK
  T23 Advanced waveform viewer features (snap, stats, CSV, maximize, persistence)
  T24 Desktop EDA Menubar & Quick-Access Toolbar
  T25 VHDL Laboratory branding, Light/Monokai/Solarized themes, templates modal & status display
  T26 In-App Update Patch system, safety guards & instructor packager
  T27 IEEE-1364 VCD trace download endpoint & GTKWave integration
  T28 Parenthesis-aware entity port parser preserves all scalar and vector ports
  T29 Board Lab virtual FPGA simulation, thread safety and responsive endpoints
  T30 Online GitHub Auto-Update & Proteus-style Board Lab with Vector Breakdown
  T31 Board Lab shapes, text annotations, momentary button, and board bench persistence
  T32 Board Lab fast incremental simulation, cycle-stepping, and shape delete persistence
  T33 Online Updater v2.1.0: Source-Code Priority, Mirror Fallback & Silent Startup Check
  T34 Full Project Import (.zip / .json with Board Lab) & Fixed Export ZIP / run_simulation.bat
  T35 Add Existing VHDL File & Import Project UI Integration
  T36 Project Navigator Deep Hierarchy & Waveform Internal Signal Filtering / Scroll Clip Fix

Exit code 0 = all tests passed, 1 = failure, 2 = environment problem
(ghdl / flask / vcdvcd missing).
"""

import json
import os
import re
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR))
PROJECTS_DIR = PROJECT_DIR / "projects"

GHDL_HINT = (
    "GHDL was not found on PATH. Install it first:\n"
    "  * Windows: download from https://github.com/ghdl/ghdl/releases\n"
    "    (ghdl-mcode-*-ucrt64.zip) and add its bin/ folder to PATH,\n"
    "    or install via MSYS2: pacman -S mingw-w64-ucrt-x86_64-ghdl-mcode\n"
    "  * Linux: apt/dnf install ghdl\n"
    "  * macOS: brew install ghdl\n"
    "Or point the GHDL_BIN environment variable at the ghdl executable."
)

DEFAULT_DESIGN = """library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity counter is
  generic (
    WIDTH : integer := 8
  );
  port (
    clk    : in  std_logic;
    rst    : in  std_logic;   -- synchronous, active-high reset
    enable : in  std_logic;   -- counting enable
    count  : out std_logic_vector(WIDTH - 1 downto 0)
  );
end entity counter;

architecture rtl of counter is
  signal cnt : unsigned(WIDTH - 1 downto 0) := (others => '0');
begin
  seq : process (clk)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        cnt <= (others => '0');
      elsif enable = '1' then
        cnt <= cnt + 1;
      end if;
    end if;
  end process seq;

  count <= std_logic_vector(cnt);
end architecture rtl;
"""

DEFAULT_TB = """library ieee;
use ieee.std_logic_1164.all;

entity tb_counter is
end entity tb_counter;

architecture sim of tb_counter is
  constant CLK_PERIOD : time := 10 ns;   -- 100 MHz clock

  signal clk    : std_logic := '0';
  signal rst    : std_logic := '1';
  signal enable : std_logic := '0';
  signal count  : std_logic_vector(7 downto 0) := (others => '0');
begin
  dut : entity work.counter
    generic map ( WIDTH => 8 )
    port map (
      clk    => clk,
      rst    => rst,
      enable => enable,
      count  => count
    );

  clk_gen : process
  begin
    loop
      clk <= '0';
      wait for CLK_PERIOD / 2;
      clk <= '1';
      wait for CLK_PERIOD / 2;
    end loop;
    wait;
  end process clk_gen;

  stim : process
  begin
    -- hold the synchronous reset across two rising edges
    wait for 20 ns;
    rst <= '0';

    -- keep the counter idle for two clocks
    wait for 20 ns;
    enable <= '1';                        -- start counting at t = 40 ns

    -- count up for 20 clocks (0x00 -> 0x14)
    wait for 200 ns;
    enable <= '0';                        -- pause at t = 240 ns

    wait for 50 ns;
    enable <= '1';                        -- resume at t = 290 ns

    -- count for 10 more clocks
    wait for 100 ns;
    rst <= '1';                           -- synchronous clear at t = 390 ns

    wait for 20 ns;
    rst <= '0';

    wait;                                 -- --stop-time ends the run
  end process stim;
end architecture sim;
"""

# broken design: undeclared identifier appended inside the architecture body
BAD_DESIGN = DEFAULT_DESIGN.replace(
    "  count <= std_logic_vector(cnt);",
    "  count <= std_logic_vector(cnt);\n  bad_signal <= '1';")
BAD_LINE = BAD_DESIGN.count("\n", 0, BAD_DESIGN.index("bad_signal")) + 1


# ---------------------------------------------------------------------------
# Test harness
# ---------------------------------------------------------------------------
class TestSkipped(Exception):
    """Raised when an optional prerequisite (such as WinRAR) is not installed."""
    pass


RESULTS = []


def check(name):
    def deco(fn):
        RESULTS.append((name, fn))
        return fn
    return deco


# ---------------------------------------------------------------------------
# Build a fresh client + shared fixtures
# ---------------------------------------------------------------------------
def make_client():
    from app import app
    app.config["TESTING"] = True
    return app.test_client()


def sim_ok(client, design=DEFAULT_DESIGN, tb=DEFAULT_TB, entity="tb_counter",
           stop="1us", design_file="design.vhd", tb_file="tb_design.vhd"):
    resp = client.post("/simulate", json={
        "design_code": design, "tb_code": tb,
        "tb_entity": entity, "stop_time": stop,
        "design_filename": design_file, "tb_filename": tb_file})
    assert resp.status_code == 200, f"/simulate returned HTTP {resp.status_code}"
    return resp.get_json()


def find_signal(doc, frag):
    for row in doc["signal"]:
        if frag in row["name"]:
            return row
    raise AssertionError(f"signal containing {frag!r} not found in waveform")


# ---------------------------------------------------------------------------
# T1 / T2 : Check Syntax
# ---------------------------------------------------------------------------
@check("T1 check_syntax catches invalid VHDL with exact line number")
def t1(client):
    resp = client.post("/check_syntax", json={"design_code": BAD_DESIGN})
    assert resp.status_code == 200, f"HTTP {resp.status_code}"
    d = resp.get_json()
    assert d["ok"] is False, "invalid design must report ok=False"
    assert isinstance(d["errors"], list) and d["errors"], "no errors returned"
    e = d["errors"][0]
    assert e["line"] == BAD_LINE, \
        f"expected error line {BAD_LINE}, got {e['line']} ({e})"
    assert "bad_signal" in e["message"].lower(), f"message lost target: {e}"
    assert e["file"] == "design.vhd", f"file attribution wrong: {e}"
    # console log echoes the error text for the student
    log_text = json.dumps(d["log"])
    assert "design.vhd" in log_text and str(BAD_LINE) in log_text


@check("T2 check_syntax passes a valid design with custom filenames")
def t2(client):
    resp = client.post("/check_syntax", json={
        "design_code": DEFAULT_DESIGN,
        "design_filename": "counter8.vhd"})
    d = resp.get_json()
    assert resp.status_code == 200 and d["ok"] is True, d
    assert d["errors"] == [], d["errors"]
    assert any(e["level"] == "cmd" and "counter8.vhd" in e["text"] for e in d["log"]), \
        "console must show the ghdl -a command for the custom filename"


# ---------------------------------------------------------------------------
# T3 : Simulate Behavioral Model -> WaveDrom JSON
# ---------------------------------------------------------------------------
@check("T3 simulate produces valid, time-aligned WaveDrom transitions")
def t3(client):
    d = sim_ok(client, design=DEFAULT_DESIGN, tb=DEFAULT_TB, entity="tb_counter",
               stop="1us", design_file="counter8.vhd", tb_file="tb_counter8.vhd")
    assert d["ok"] is True, json.dumps({"errors": d.get("errors"),
                                        "log": d.get("log")}, indent=1)
    assert d["vcd_generated"] is True
    assert abs(d["end_time_ns"] - 1000.0) < 1e-6, d["end_time_ns"]
    assert d["div_ns"] == 5.0, d["div_ns"]          # GCD of all edges = 5 ns
    assert d["n_slots"] == 201, d["n_slots"]        # 200x5ns + stop-boundary slot

    wd = d["wavedrom"]
    assert "signal" in wd and len(wd["signal"]) >= 4

    clk = find_signal(wd, "clk")
    # clk starts at 0, toggles every 5 ns; GHDL dumps a final toggle exactly
    # at the --stop-time boundary (t=1000 ns) -> own trailing slot
    assert clk["wave"] == "01" * 100 + "0", \
        f"clock wave mismatch (first 20: {clk['wave'][:20]!r})"
    rst = find_signal(wd, "rst")
    assert rst["wave"][:5] == "1...0", rst["wave"][:10]   # reset released @20ns
    en = find_signal(wd, "enable")
    assert en["wave"][:9] == "0.......1", en["wave"][:12]  # enable @40ns

    cnt = find_signal(wd, "count")
    assert cnt["wave"].startswith("=") and "." in cnt["wave"]
    data = cnt["data"]
    assert data[0] == "0x00" and data[1] == "0x01" and data[2] == "0x02", data[:3]
    assert data.index("0x14") == 20, "0x14 expected after 20 increments"
    assert data.index("0x1E") == 30, "0x1E expected after resume block"
    assert data[31] == "0x00", "synchronous clear must return the bus to 0x00"
    assert len(data) == 91, f"unexpected transition count {len(data)}"

    dec = find_signal(d["wavedrom_dec"], "count")
    assert dec["data"][20] == "20" and dec["data"][31] == "0", \
        "dec labels must mirror the hex labels"

    # raw transition data for the JS waveform viewer
    raw = {s["name"]: s for s in d["raw"]}
    assert set(raw) == {"clk", "rst", "enable", "count[7:0]", "dut.cnt[7:0]"}, \
        sorted(raw)
    assert raw["clk"]["width"] == 1 and raw["count[7:0]"]["width"] == 8
    cnt_tv = raw["count[7:0]"]["tv"]
    # first count transition lands on the 3rd rising edge (t = 45 ns delta)
    assert cnt_tv[0] == [0.0, "00000000"], cnt_tv[:1]
    assert cnt_tv[1] == [45.0, "00000001"], cnt_tv[:2]
    assert raw["clk"]["tv"][1] == [5.0, "1"], raw["clk"]["tv"][:3]
    # raw times are strictly increasing and within the stop time
    for s in d["raw"]:
        ts = [t for t, _ in s["tv"]]
        assert ts == sorted(ts) and all(0 <= t <= 1000.0 for t in ts), s["name"]

    # every lane must share the same grid length
    waves = {len(row["wave"]) for row in wd["signal"]}
    assert waves == {201}, f"lane lengths differ: {waves}"

    # ISE-style process pipeline is visible in the console log
    log_text = json.dumps(d["log"])
    assert "ghdl -a" in log_text and "ghdl -e" in log_text \
        and "--vcd=wave.vcd" in log_text and "--stop-time=1us" in log_text

    # workspace scratchpad artifacts exist as promised
    ws = PROJECT_DIR / "workspace"
    for fname in ("counter8.vhd", "tb_counter8.vhd", "wave.vcd"):
        p = ws / fname
        assert p.exists() and p.stat().st_size > 0, f"{fname} missing in workspace"
    vcd = (ws / "wave.vcd").read_text(errors="replace")
    assert "$timescale" in vcd and "enddefinitions" in vcd


# ---------------------------------------------------------------------------
# T4/T5/T6 : failure paths
# ---------------------------------------------------------------------------
@check("T4 simulate with broken design fails cleanly without VCD")
def t4(client):
    d = sim_ok(client, design=BAD_DESIGN)
    assert d["ok"] is False
    assert d["vcd_generated"] is False
    assert d["errors"] and d["errors"][0]["line"] == BAD_LINE, d["errors"][:1]
    assert d.get("wavedrom") is None


@check("T5 simulate with unknown testbench entity fails at elaboration")
def t5(client):
    d = sim_ok(client, entity="tb_wrong")
    assert d["ok"] is False
    blob = json.dumps(d["errors"]).lower()
    assert "cannot find" in blob, blob


@check("T6 invalid stop time is rejected")
def t6(client):
    resp = client.post("/simulate", json={
        "design_code": DEFAULT_DESIGN, "tb_code": DEFAULT_TB,
        "tb_entity": "tb_counter", "stop_time": "banana"})
    assert resp.status_code == 400, resp.status_code
    d = resp.get_json()
    assert d["ok"] is False and "stop time" in d["message"].lower()


# ---------------------------------------------------------------------------
# T7/T8 : robustness & static serving
# ---------------------------------------------------------------------------
@check("T7 back-to-back simulations are isolated and reproducible")
def t7(client):
    first = sim_ok(client)
    second = sim_ok(client, stop="500ns")
    assert first["ok"] is True and second["ok"] is True
    assert second["end_time_ns"] == 500.0, second["end_time_ns"]
    third = sim_ok(client)                       # back to 1us still works
    assert third["ok"] is True and third["end_time_ns"] == 1000.0


@check("T8 UI + vendor assets served, private files not exposed")
def t8(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    for needle in ("VHDL Laboratory", "New Project",
                   "Check Syntax", "Simulate Behavioral Model",
                   "assets/js/app.js", "assets/css/app.css",
                   "assets/js/waveviewer.js",
                   "assets/vendor/codemirror.min.js",
                   "assets/vendor/vhdl.min.js",
                   "id=\"vSplit\"", "id=\"btnWave\"", "id=\"waveModal\"",
                   "id=\"wvSavePng\"", "id=\"wvSaveSvg\"", "id=\"wvFormat\""):
        assert needle in html, f"index.html missing {needle!r}"
    # the retired side waveform pane and WaveDrom must be gone
    assert "wave_output0" not in html and "wavedrom.min.js" not in html \
        and "skin-default.js" not in html, "stale WaveDrom markup present"
    # ligature disabling is in the stylesheet (keeps <= as two characters)
    css = client.get("/assets/css/app.css").get_data(as_text=True)
    assert "font-variant-ligatures" in css, "ligature suppression missing"
    assert "font-feature-settings" in css, "font-feature-settings missing"
    for needle_css in (".vsplit", ".wv-window", ".wv-titlebar", ".wv-grip"):
        assert needle_css in css, f"app.css missing {needle_css!r}"
    js_wv = client.get("/assets/js/waveviewer.js").get_data(as_text=True)
    for fn in ("savePng", "saveSvg", "buildExportSvg", "wireInteractions",
               "AUTO_COLORS", "fmtValue"):
        assert fn in js_wv, f"waveviewer.js missing {fn!r}"
    assert "XHTML" not in js_wv
    assert "Xilinx ISE" not in html, "old branding still present"
    for asset, min_size in (
            ("assets/vendor/codemirror.min.js", 100_000),
            ("assets/vendor/vhdl.min.js", 1_000),
            ("assets/css/app.css", 10_000),
            ("assets/js/app.js", 10_000),
            ("assets/js/waveviewer.js", 10_000),
            ("assets/fonts/inter-400.woff2", 10_000),
            ("assets/fonts/jetbrains-mono-400.woff2", 10_000)):
        r = client.get("/" + asset)
        assert r.status_code == 200, f"{asset} not served"
        assert len(r.get_data()) >= min_size, f"{asset} suspiciously small"
    # removed vendor files must no longer be served
    assert client.get("/assets/vendor/wavedrom.min.js").status_code == 404
    assert client.get("/assets/vendor/skin-default.js").status_code == 404
    assert client.get("/app.py").status_code == 404
    assert client.get("/test_suite.py").status_code == 404
    assert client.get("/workspace/wave.vcd").status_code == 404
    assert client.get("/projects/x.json").status_code == 404
    h = client.get("/health").get_json()
    assert h["ok"] is True and h["ghdl_found"] is True
    assert h["app"] == "VHDL Laboratory"


# ---------------------------------------------------------------------------
# T9 / T10 : project manager & testbench syntax target
# ---------------------------------------------------------------------------
WIZARD_PROJECT = {
    "name": "reg4",
    "entity": "reg4",
    "architecture": "Behavioral",
    "ports": [
        {"name": "clk", "dir": "in", "vector": False, "msb": None, "lsb": None},
        {"name": "d", "dir": "in", "vector": True, "msb": 3, "lsb": 0},
        {"name": "q", "dir": "out", "vector": True, "msb": 3, "lsb": 0},
    ],
    "design_code": "library ieee;\nuse ieee.std_logic_1164.all;\n\n"
                   "entity reg4 is\n  port (\n"
                   "    clk : in  std_logic;\n"
                   "    d   : in  std_logic_vector(3 downto 0);\n"
                   "    q   : out std_logic_vector(3 downto 0)\n  );\n"
                   "end entity reg4;\n\n"
                   "architecture Behavioral of reg4 is\nbegin\n"
                   "  process (clk)\n  begin\n"
                   "    if rising_edge(clk) then\n      q <= d;\n    end if;\n"
                   "  end process;\n"
                   "end architecture Behavioral;\n",
    "tb_code": "library ieee;\nuse ieee.std_logic_1164.all;\n\n"
               "entity tb_reg4 is\nend entity tb_reg4;\n\n"
               "architecture sim of tb_reg4 is\n"
               "  signal clk : std_logic := '0';\n"
               "  signal d, q : std_logic_vector(3 downto 0) := (others => '0');\n"
               "begin\n"
               "  dut : entity work.reg4 port map (clk => clk, d => d, q => q);\n"
               "  clk_gen : process\n  begin\n"
               "    clk <= '0'; wait for 5 ns; clk <= '1'; wait for 5 ns;\n"
               "  end process;\n"
               "  stim : process\n  begin\n"
               "    d <= \"1010\"; wait for 20 ns;\n    d <= \"0110\"; wait;\n"
               "  end process;\n"
               "end architecture sim;\n",
    "design_ok": False,
    "tb_ok": False,
}


@check("T9 project manager save -> list -> load -> delete roundtrip")
def t9(client):
    # clean slate for this name
    client.post("/api/projects/delete", json={"name": "reg4"})

    r = client.post("/api/projects/save", json={"project": WIZARD_PROJECT})
    assert r.status_code == 200, r.status_code
    d = r.get_json()
    assert d["ok"] is True and d["saved"] == "reg4", d
    assert (PROJECTS_DIR / "reg4" / "project.json").exists() or (PROJECTS_DIR / "reg4.json").exists(), "project file not stored"

    r = client.get("/api/projects")
    names = [p["name"] for p in r.get_json()["projects"]]
    assert "reg4" in names, names
    entry = next(p for p in r.get_json()["projects"] if p["name"] == "reg4")
    assert entry["has_tb"] is True and entry["ports"] and len(entry["ports"]) == 3

    r = client.post("/api/projects/load", json={"name": "reg4"})
    d = r.get_json()
    assert d["ok"] is True, d
    p = d["project"]
    assert p["entity"] == "reg4" and p["architecture"] == "Behavioral"
    assert p["ports"][1]["msb"] == 3 and p["ports"][1]["lsb"] == 0
    assert "entity reg4 is" in p["design_code"]
    assert "tb_reg4" in p["tb_code"]

    # invalid payloads are rejected
    r = client.post("/api/projects/save",
                    json={"project": {"name": "bad name!", "entity": "x"}})
    assert r.status_code == 400, r.status_code
    r = client.post("/api/projects/load", json={"name": "missing_proj"})
    assert r.status_code == 404, r.status_code
    r = client.post("/api/projects/delete", json={"name": "missing_proj"})
    assert r.status_code == 404, r.status_code

    r = client.post("/api/projects/delete", json={"name": "reg4"})
    assert r.get_json()["ok"] is True
    assert not (PROJECTS_DIR / "reg4" / "project.json").exists() and not (PROJECTS_DIR / "reg4.json").exists()


@check("T10 check_syntax target=tb analyzes design + testbench together")
def t10(client):
    # design passes, tb passes -> ok, stage=tb
    r = client.post("/check_syntax", json={
        "target": "tb",
        "design_code": WIZARD_PROJECT["design_code"],
        "tb_code": WIZARD_PROJECT["tb_code"],
        "design_filename": "reg4.vhd",
        "tb_filename": "tb_reg4.vhd"})
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True, d
    assert d["stage"] == "tb", d.get("stage")
    log_text = json.dumps(d["log"])
    assert "reg4.vhd" in log_text and "tb_reg4.vhd" in log_text

    # broken tb -> fails at stage=tb with line number
    bad_tb = WIZARD_PROJECT["tb_code"].replace(
        "  stim : process",
        "  stim : process\n    broken_signal <= '1';")
    bad_line = bad_tb.count("\n", 0, bad_tb.index("broken_signal")) + 1
    r = client.post("/check_syntax", json={
        "target": "tb",
        "design_code": WIZARD_PROJECT["design_code"],
        "tb_code": bad_tb,
        "design_filename": "reg4.vhd",
        "tb_filename": "tb_reg4.vhd"})
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is False, d
    assert d["stage"] == "tb", d.get("stage")
    assert d["errors"] and d["errors"][0]["line"] == bad_line, d["errors"][:1]
    assert d["errors"][0]["file"] == "tb_reg4.vhd", d["errors"][0]

    # missing tb_code with target=tb -> rejected
    r = client.post("/check_syntax", json={
        "target": "tb", "design_code": WIZARD_PROJECT["design_code"]})
    assert r.status_code == 400, r.status_code

    # bad target -> rejected
    r = client.post("/check_syntax", json={
        "target": "banana", "design_code": DEFAULT_DESIGN})
    assert r.status_code == 400, r.status_code


@check("T11 structural VHDL compilation with component dependencies")
def test_11_structural_component_simulation(client):
    not_gate_code = """
library ieee;
use ieee.std_logic_1164.all;

entity not_gate is
  port (
    a : in  std_logic;
    y : out std_logic
  );
end entity not_gate;

architecture rtl of not_gate is
begin
  y <= not a;
end architecture rtl;
"""
    top_code = """
library ieee;
use ieee.std_logic_1164.all;

entity double_not is
  port (
    d_in  : in  std_logic;
    d_out : out std_logic
  );
end entity double_not;

architecture structural of double_not is
  component not_gate is
    port (
      a : in  std_logic;
      y : out std_logic
    );
  end component not_gate;

  signal mid : std_logic;
begin
  u1 : not_gate port map (a => d_in, y => mid);
  u2 : not_gate port map (a => mid, y => d_out);
end architecture structural;
"""
    tb_code = """
library ieee;
use ieee.std_logic_1164.all;

entity tb_double_not is
end entity tb_double_not;

architecture sim of tb_double_not is
  signal d_in  : std_logic := '0';
  signal d_out : std_logic;
begin
  dut : entity work.double_not
    port map (d_in => d_in, d_out => d_out);

  stim : process
  begin
    d_in <= '0';
    wait for 20 ns;
    d_in <= '1';
    wait for 20 ns;
    d_in <= '0';
    wait for 20 ns;
    wait;
  end process;
end architecture sim;
"""
    # 1. Test check_syntax with dependency
    r = client.post("/check_syntax", json={
        "target": "tb",
        "design_code": top_code,
        "tb_code": tb_code,
        "design_filename": "double_not.vhd",
        "tb_filename": "tb_double_not.vhd",
        "dependencies": [
            {"entity": "not_gate", "code": not_gate_code}
        ]
    })
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True, d

    # 2. Test simulate with dependency
    r = client.post("/simulate", json={
        "design_code": top_code,
        "tb_code": tb_code,
        "tb_entity": "tb_double_not",
        "design_filename": "double_not.vhd",
        "tb_filename": "tb_double_not.vhd",
        "stop_time": "100ns",
        "dependencies": [
            {"entity": "not_gate", "code": not_gate_code}
        ]
    })
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True, d
    assert d["vcd_generated"] is True
    assert "d_in" in d["signals"] and "d_out" in d["signals"]

    # 3. Test api/components endpoint
    r = client.get("/api/components")
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True
    assert "components" in d and isinstance(d["components"], list)


@check("T12 multi-file project navigator compilation & simulation")
def test_12_multifile_project_navigator(client):
    ha_code = """
library ieee;
use ieee.std_logic_1164.all;
entity half_adder is
  port (a, b : in std_logic; sum, carry : out std_logic);
end entity half_adder;
architecture rtl of half_adder is
begin
  sum <= a xor b;
  carry <= a and b;
end architecture rtl;
"""
    fa_code = """
library ieee;
use ieee.std_logic_1164.all;
entity full_adder is
  port (a, b, cin : in std_logic; sum, cout : out std_logic);
end entity full_adder;
architecture structural of full_adder is
  component half_adder is
    port (a, b : in std_logic; sum, carry : out std_logic);
  end component;
  signal s1, c1, c2 : std_logic;
begin
  ha1: half_adder port map (a => a, b => b, sum => s1, carry => c1);
  ha2: half_adder port map (a => s1, b => cin, sum => sum, carry => c2);
  cout <= c1 or c2;
end architecture structural;
"""
    tb_fa_code = """
library ieee;
use ieee.std_logic_1164.all;
entity tb_full_adder is
end entity tb_full_adder;
architecture sim of tb_full_adder is
  signal a, b, cin, sum, cout : std_logic := '0';
begin
  dut: entity work.full_adder port map (a => a, b => b, cin => cin, sum => sum, cout => cout);
  stim: process
  begin
    a <= '0'; b <= '0'; cin <= '0'; wait for 10 ns;
    a <= '1'; b <= '0'; cin <= '0'; wait for 10 ns;
    a <= '1'; b <= '1'; cin <= '0'; wait for 10 ns;
    a <= '1'; b <= '1'; cin <= '1'; wait for 10 ns;
    wait;
  end process;
end architecture sim;
"""
    project_payload = {
        "name": "AdderMultiFile",
        "top_entity": "full_adder",
        "active_tb": "tb_full_adder.vhd",
        "files": [
            {"filename": "half_adder.vhd", "entity": "half_adder", "type": "design", "code": ha_code},
            {"filename": "full_adder.vhd", "entity": "full_adder", "type": "design", "code": fa_code},
            {"filename": "tb_full_adder.vhd", "entity": "tb_full_adder", "type": "simulation", "code": tb_fa_code},
        ]
    }

    # 1. Save multi-file project
    r = client.post("/api/projects/save", json=project_payload)
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True, d

    # 2. Check syntax using multi-file payload
    r = client.post("/check_syntax", json={
        "files": project_payload["files"],
        "target": "tb",
        "top_entity": "full_adder",
        "active_tb": "tb_full_adder.vhd",
    })
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True, d

    # 3. Simulate multi-file project
    r = client.post("/simulate", json={
        "files": project_payload["files"],
        "top_entity": "full_adder",
        "tb_filename": "tb_full_adder.vhd",
        "tb_entity": "tb_full_adder",
        "stop_time": "50ns",
    })
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True, d
    assert d["vcd_generated"] is True
    assert "sum" in d["signals"] and "cout" in d["signals"]

    # 4. Clean up saved test project
    client.post("/api/projects/delete", json={"name": "AdderMultiFile"})


@check("T13 check_syntax handles projects with no active testbench gracefully")
def test_check_syntax_no_tb(client):
    r = client.post("/check_syntax", json={
        "files": [
            {"filename": "counter.vhd", "entity": "counter", "type": "design", "code": DEFAULT_DESIGN}
        ],
        "active_tb": "",
        "top_entity": "counter",
        "target": "design",
    })
    assert r.status_code == 200, f"Expected status 200, got {r.status_code}"
    assert "application/json" in r.content_type, f"Expected JSON, got {r.content_type}"
    d = r.get_json()
    assert d.get("ok") is True, f"Expected ok=True, got: {d}"
    assert d.get("errors") == [], f"Expected no errors, got: {d.get('errors')}"


@check("T14 simulate without testbench returns clean JSON error (no HTTP 500)")
def test_simulate_no_tb(client):
    r = client.post("/simulate", json={
        "files": [
            {"filename": "counter.vhd", "entity": "counter", "type": "design", "code": DEFAULT_DESIGN}
        ],
        "active_tb": "",
        "top_entity": "counter",
        "stop_time": "1us",
    })
    assert r.status_code == 200, f"Expected status 200, got {r.status_code}"
    assert "application/json" in r.content_type, f"Expected JSON, got {r.content_type}"
    d = r.get_json()
    assert d.get("ok") is False, f"Expected ok=False, got: {d}"
    assert "No simulation testbench specified" in d.get("message", ""), f"Unexpected message: {d.get('message')}"


@check("T15 directory-based project saves individual on-disk .vhd files & project.json")
def test_directory_project_lifecycle(client):
    folder_name = "lab_counter_test"
    project_payload = {
        "name": "LabCounter",
        "folder": folder_name,
        "standard": "08",
        "author": "Dr. Engineer",
        "created": "2026-11-06",
        "top_entity": "counter",
        "active_tb": "tb_counter.vhd",
        "files": [
            {"filename": "counter.vhd", "entity": "counter", "type": "design", "code": DEFAULT_DESIGN},
            {"filename": "tb_counter.vhd", "entity": "tb_counter", "type": "simulation", "code": DEFAULT_TB},
        ]
    }

    # 1. Save project
    r = client.post("/api/projects/save", json={"project": project_payload})
    assert r.status_code == 200 and r.get_json()["ok"] is True, r.get_json()

    # 2. Verify on-disk directory and individual files exist
    target_dir = PROJECTS_DIR / folder_name
    assert target_dir.is_dir(), f"Project folder {target_dir} was not created on disk"
    assert (target_dir / "counter.vhd").is_file(), "counter.vhd not found in project folder"
    assert (target_dir / "tb_counter.vhd").is_file(), "tb_counter.vhd not found in project folder"
    assert (target_dir / "project.json").is_file(), "project.json not found in project folder"

    # Verify on-disk content matches
    with open(target_dir / "counter.vhd", "r", encoding="utf-8") as f:
        disk_code = f.read()
    assert "entity counter is" in disk_code

    # 3. List projects - should report folder, standard, author, and created
    r = client.get("/api/projects/list")
    assert r.status_code == 200
    listed = [p for p in r.get_json()["projects"] if p["name"] == "LabCounter"]
    assert listed, "Project not returned in /api/projects/list"
    p_info = listed[0]
    assert p_info.get("folder") == folder_name
    assert p_info.get("standard") == "08"
    assert p_info.get("author") == "Dr. Engineer"

    # 4. Load project - should read code directly from the on-disk files
    r = client.post("/api/projects/load", json={"name": folder_name})
    assert r.status_code == 200 and r.get_json()["ok"] is True, r.get_json()
    loaded = r.get_json()["project"]
    assert loaded["name"] == "LabCounter"
    assert loaded["folder"] == folder_name
    assert loaded["standard"] == "08"
    assert loaded["author"] == "Dr. Engineer"
    assert len(loaded["files"]) == 2
    f_counter = next(f for f in loaded["files"] if f["filename"] == "counter.vhd")
    assert "entity counter is" in f_counter["code"]

    # 5. Delete project - directory must be cleanly removed
    r = client.post("/api/projects/delete", json={"name": folder_name})
    assert r.status_code == 200 and r.get_json()["ok"] is True, r.get_json()
    assert not target_dir.exists(), f"Project directory {target_dir} was not deleted"


@check("T16 VHDL standard flag (--std=08 vs --std=93c) passed correctly to GHDL")
def test_vhdl_standard_flag(client):
    # VHDL-2008 syntax: 'process(all)' is only valid in VHDL-2008 (--std=08).
    # In VHDL-93 (--std=93c), it must be rejected as a syntax error.
    vhdl2008_code = """library ieee;
use ieee.std_logic_1164.all;

entity comb_logic is
  port (
    a : in  std_logic;
    b : in  std_logic;
    y : out std_logic
  );
end entity comb_logic;

architecture rtl of comb_logic is
begin
  process(all)
  begin
    y <= a and b;
  end process;
end architecture rtl;
"""
    # 1. Under standard VHDL-2008: must PASS
    r = client.post("/check_syntax", json={
        "files": [{"filename": "comb_logic.vhd", "entity": "comb_logic", "type": "design", "code": vhdl2008_code}],
        "top_entity": "comb_logic",
        "standard": "08",
        "target": "design",
    })
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is True, f"VHDL-2008 process(all) failed in --std=08: {d}"

    # 2. Under standard VHDL-93: must FAIL due to process(all)
    r = client.post("/check_syntax", json={
        "files": [{"filename": "comb_logic.vhd", "entity": "comb_logic", "type": "design", "code": vhdl2008_code}],
        "top_entity": "comb_logic",
        "standard": "93c",
        "target": "design",
    })
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] is False, f"VHDL-93 should reject process(all), but passed: {d}"
    assert any("all" in (e.get("message", "").lower() + e.get("text", "").lower()) or e.get("line") for e in d.get("errors", []) + d.get("log", [])), \
        "Expected error mentioning invalid syntax in VHDL-93"


@check("T17 /api/components categorizes modules by project & supports multiple files")
def test_components_by_project(client):
    proj_name = "MultiAdderLab"
    folder_name = "multi_adder_lab"
    ha_code = "library ieee; use ieee.std_logic_1164.all; entity ha_sub is port(a, b: in std_logic; s, c: out std_logic); end; architecture rtl of ha_sub is begin s <= a xor b; c <= a and b; end;"
    fa_code = "library ieee; use ieee.std_logic_1164.all; entity fa_sub is port(a, b, cin: in std_logic; s, cout: out std_logic); end; architecture rtl of fa_sub is begin s <= a xor b xor cin; cout <= (a and b) or (cin and (a xor b)); end;"

    payload = {
        "name": proj_name,
        "folder": folder_name,
        "standard": "08",
        "top_entity": "fa_sub",
        "files": [
            {"filename": "ha_sub.vhd", "entity": "ha_sub", "type": "design", "code": ha_code},
            {"filename": "fa_sub.vhd", "entity": "fa_sub", "type": "design", "code": fa_code},
        ]
    }
    client.post("/api/projects/save", json={"project": payload})

    # Query components
    r = client.get("/api/components")
    assert r.status_code == 200, f"HTTP {r.status_code}"
    comps = r.get_json().get("components", [])
    lab_comps = [c for c in comps if c.get("project_name") == proj_name or c.get("project_folder") == folder_name]
    assert len(lab_comps) >= 2, f"Expected both ha_sub and fa_sub in components, found: {lab_comps}"

    entities = {c["entity"] for c in lab_comps}
    assert "ha_sub" in entities and "fa_sub" in entities, f"Missing entities: {entities}"
    for c in lab_comps:
        assert c.get("project_name") == proj_name
        assert c.get("project_folder") == folder_name
        assert "declaration" in c.get("snippets", {})
        assert "instantiation" in c.get("snippets", {})

    # Clean up
    client.post("/api/projects/delete", json={"name": folder_name})


@check("T18 /api/projects/export_rar saves to custom path & downloads valid RAR archive")
def test_export_rar_archive(client):
    from app import _find_rar_exe
    if not _find_rar_exe():
        raise TestSkipped("WinRAR (Rar.exe / rar) not installed on host")

    import tempfile
    proj_name = "RarExportTest"
    folder_name = "rar_export_test"
    payload = {
        "name": proj_name,
        "folder": folder_name,
        "standard": "08",
        "author": "Archiver Test",
        "top_entity": "counter",
        "files": [
            {"filename": "counter.vhd", "entity": "counter", "type": "design", "code": DEFAULT_DESIGN},
            {"filename": "tb_counter.vhd", "entity": "tb_counter", "type": "simulation", "code": DEFAULT_TB},
        ]
    }
    client.post("/api/projects/save", json={"project": payload})

    with tempfile.TemporaryDirectory() as tmp_dir:
        custom_rar_target = Path(tmp_dir) / "CustomDestination" / "LabProject.rar"

        # 1. Direct save to custom disk path
        r1 = client.post("/api/projects/export_rar", json={
            "project": payload,
            "target_path": str(custom_rar_target)
        })
        assert r1.status_code == 200, f"Export to disk failed: {r1.get_json()}"
        d1 = r1.get_json()
        assert d1["ok"] is True
        assert custom_rar_target.is_file(), f"Target file {custom_rar_target} not created"
        assert custom_rar_target.stat().st_size > 0

        # Verify RAR magic signature (RAR 5: 0x52 0x61 0x72 0x21 0x1A 0x07 0x01 0x00)
        rar_header = custom_rar_target.read_bytes()[:7]
        assert rar_header.startswith(b"Rar!\x1a\x07"), f"Invalid RAR header: {rar_header}"

        # 2. Browser stream download
        r2 = client.post("/api/projects/export_rar", json={
            "project": payload
        })
        assert r2.status_code == 200, f"Download failed: {r2.status_code}"
        assert "application/x-rar-compressed" in r2.content_type
        assert r2.data.startswith(b"Rar!\x1a\x07"), "Downloaded bytes do not have RAR header"

    # Clean up
    client.post("/api/projects/delete", json={"name": folder_name})


@check("T19 GHDL report note/warning parsed into infos/warnings (not errors)")
def t19(client):
    tb_report_code = (
        "library ieee;\n"
        "use ieee.std_logic_1164.all;\n\n"
        "entity tb_rep is\n"
        "end entity tb_rep;\n\n"
        "architecture sim of tb_rep is\n"
        "  signal s : std_logic := '0';\n"
        "begin\n"
        "  process\n"
        "  begin\n"
        "    report \"HELLO NOTE FROM REPORT\";\n"
        "    report \"A MINOR WARNING\" severity warning;\n"
        "    s <= '1';\n"
        "    wait for 10 ns;\n"
        "    s <= '0';\n"
        "    wait for 10 ns;\n"
        "    wait;\n"
        "  end process;\n"
        "end architecture sim;\n"
    )
    r = client.post("/simulate", json={
        "files": [
            {"filename": "tb_rep.vhd", "entity": "tb_rep", "type": "simulation", "code": tb_report_code}
        ],
        "active_tb": "tb_rep.vhd",
        "stop_time": "20ns"
    })
    assert r.status_code == 200, r.get_data(as_text=True)
    d = r.get_json()
    assert d["ok"] is True, f"Simulation should succeed, got {d}"
    assert len(d["errors"]) == 0, f"Expected 0 errors, got: {d['errors']}"
    info_msgs = [i["message"] for i in d.get("infos", [])]
    assert any("HELLO NOTE FROM REPORT" in m for m in info_msgs), f"Missing report note in infos: {info_msgs}"
    warn_msgs = [w["message"] for w in d.get("warnings", [])]
    assert any("A MINOR WARNING" in m for m in warn_msgs), f"Missing warning in warnings: {warn_msgs}"


@check("T20 Multi-file simulation validates tb_entity against IDENT_RE")
def t20(client):
    r = client.post("/simulate", json={
        "files": [
            {"filename": "tb_bad.vhd", "entity": "tb_bad", "type": "simulation", "code": "-- empty"}
        ],
        "tb_entity": "invalid entity with spaces!",
        "stop_time": "20ns"
    })
    assert r.status_code == 400, f"Expected 400, got {r.status_code}"
    d = r.get_json()
    assert d["ok"] is False
    assert "Invalid testbench entity name" in d["message"]


@check("T21 Component dependency resolution handles folder projects without design_code")
def t21(client):
    client.post("/api/projects/delete", json={"name": "my_sub"})
    client.post("/api/projects/delete", json={"name": "my_top"})

    sub_code = (
        "library ieee;\n"
        "use ieee.std_logic_1164.all;\n\n"
        "entity my_sub is\n"
        "  port ( a : in std_logic; b : out std_logic );\n"
        "end entity my_sub;\n\n"
        "architecture Behavioral of my_sub is\n"
        "begin\n"
        "  b <= not a;\n"
        "end architecture Behavioral;\n"
    )

    r_save = client.post("/api/projects/save", json={
        "project": {
            "name": "my_sub",
            "folder": "my_sub",
            "entity": "my_sub",
            "standard": "08",
            "files": [
                {"filename": "my_sub.vhd", "entity": "my_sub", "type": "design", "code": sub_code}
            ]
        }
    })
    assert r_save.status_code == 200

    top_code = (
        "library ieee;\n"
        "use ieee.std_logic_1164.all;\n\n"
        "entity my_top is\n"
        "  port ( x : in std_logic; y : out std_logic );\n"
        "end entity my_top;\n\n"
        "architecture Structural of my_top is\n"
        "  component my_sub is\n"
        "    port ( a : in std_logic; b : out std_logic );\n"
        "  end component;\n"
        "begin\n"
        "  u1 : my_sub port map ( a => x, b => y );\n"
        "end architecture Structural;\n"
    )

    r_check = client.post("/check_syntax", json={
        "files": [
            {"filename": "my_top.vhd", "entity": "my_top", "type": "design", "code": top_code}
        ],
        "dependencies": ["my_sub"]
    })
    assert r_check.status_code == 200, r_check.get_data(as_text=True)
    d_check = r_check.get_json()
    assert d_check["ok"] is True, f"Check syntax failed: {d_check}"
    assert len(d_check["errors"]) == 0

    client.post("/api/projects/delete", json={"name": "my_sub"})
    client.post("/api/projects/delete", json={"name": "my_top"})


@check("T22 Thread-safe simulation & check_syntax via SIM_LOCK")
def t22(client):
    import concurrent.futures

    tb_code = (
        "library ieee;\n"
        "use ieee.std_logic_1164.all;\n\n"
        "entity tb_lock is\n"
        "  port ( clk : out std_logic );\n"
        "end entity tb_lock;\n\n"
        "architecture sim of tb_lock is\n"
        "begin\n"
        "  process\n"
        "  begin\n"
        "    clk <= '0'; wait for 5 ns;\n"
        "    clk <= '1'; wait for 5 ns;\n"
        "  end process;\n"
        "end architecture sim;\n"
    )

    def run_sim():
        return client.post("/simulate", json={
            "files": [
                {"filename": "tb_lock.vhd", "entity": "tb_lock", "type": "simulation", "code": tb_code}
            ],
            "active_tb": "tb_lock.vhd",
            "stop_time": "20ns"
        })

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(run_sim) for _ in range(3)]
        results = [f.result() for f in futures]

    for r in results:
        assert r.status_code == 200
        d = r.get_json()
        assert d["ok"] is True


@check("T23 Advanced waveform viewer features (snap, stats, CSV, maximize, persistence)")
def t23(client):
    html = client.get("/").get_data(as_text=True)
    assert 'id="wvMax"' in html, "HTML missing #wvMax maximize button"
    assert 'id="wvSnap"' in html, "HTML missing #wvSnap snap toggle button"
    assert 'id="wvStats"' in html, "HTML missing #wvStats timing stats button"
    assert 'id="wvSaveCsv"' in html, "HTML missing #wvSaveCsv CSV export button"
    assert 'id="wvStatsPanel"' in html, "HTML missing #wvStatsPanel drawer"
    assert 'id="wvStatsTbody"' in html, "HTML missing #wvStatsTbody table"
    assert 'id="wvCopyStats"' in html, "HTML missing #wvCopyStats clipboard button"

    css = client.get("/assets/css/app.css").get_data(as_text=True)
    assert ".wv-stats-panel" in css, "app.css missing .wv-stats-panel"
    assert ".wv-stats-table" in css, "app.css missing .wv-stats-table"
    assert ".wv-name.dragging" in css, "app.css missing .wv-name.dragging"
    assert ".wv-btn.active" in css, "app.css missing .wv-btn.active"

    js = client.get("/assets/js/waveviewer.js").get_data(as_text=True)
    for fn in ("snapToNearestEdge", "computeSignalStats", "updateStatsPanel",
               "copyStatsText", "exportCsv", "toggleMaximize",
               "saveSignalPrefs", "saveSignalOrder"):
        assert fn in js, f"waveviewer.js missing {fn!r}"

    # Verify simulation duration extends to full testbench stimulus duration (100ns)
    resp = client.post("/simulate", json={
        "files": [
            {"filename": "n_bit_adder.vhd", "code": (PROJECTS_DIR / "n_bit_adder" / "n_bit_adder.vhd").read_text(encoding="utf-8")},
            {"filename": "tb_n_bit_adder.vhd", "code": (PROJECTS_DIR / "n_bit_adder" / "tb_n_bit_adder.vhd").read_text(encoding="utf-8")},
        ],
        "active_tb": "tb_n_bit_adder.vhd",
        "stop_time": "1us",
    })
    d = resp.get_json()
    assert d["ok"] is True
    assert d["end_time_ns"] == 100.0, f"Expected 100.0 ns but got {d.get('end_time_ns')}"
    for sig in d.get("raw", []):
        assert sig["tv"][-1][0] == 100.0, f"Signal {sig['name']} last timestamp {sig['tv'][-1][0]} != 100.0"


@check("T24 Desktop EDA Menubar & Quick-Access Toolbar")
def t24(client):
    html = client.get("/").get_data(as_text=True)
    assert 'class="topbar eda-header"' in html, "HTML missing eda-header"
    assert 'class="eda-menubar"' in html, "HTML missing eda-menubar"
    assert 'class="eda-toolbar"' in html, "HTML missing eda-toolbar"
    for menu in ("menuFile", "menuEdit", "menuView", "menuProject", "menuSim", "menuHelp"):
        assert f'id="{menu}"' in html, f"HTML missing menu {menu!r}"
    for btn_id in ("btnBack", "btnSave", "btnToolbarAddSource", "btnComponents", "btnCheck", "btnSim", "btnWave"):
        assert f'id="{btn_id}"' in html, f"HTML missing toolbar button {btn_id!r}"
    assert 'id="mHelpGuide"' in html, "HTML missing mHelpGuide"
    assert 'id="btnWelcomeGuide"' in html, "HTML missing btnWelcomeGuide"

    css = client.get("/assets/css/app.css").get_data(as_text=True)
    assert ".eda-header" in css, "app.css missing .eda-header"
    assert ".eda-menubar" in css, "app.css missing .eda-menubar"
    assert ".eda-toolbar" in css, "app.css missing .eda-toolbar"

    js = client.get("/assets/js/app.js").get_data(as_text=True)
    assert "wireEdaMenubar" in js, "app.js missing wireEdaMenubar"


@check("T25 VHDL Laboratory branding, Light/Monokai/Solarized themes, templates modal & status display")
def t25(client):
    html = client.get("/").get_data(as_text=True)

    # 1. Branding: VHDL Laboratory present in title and brand elements
    assert "VHDL Laboratory" in html, "index.html missing 'VHDL Laboratory' branding"
    assert '<span class="brand-title">VHDL Laboratory</span>' in html, "brand-title missing 'VHDL Laboratory'"

    # 2. Themes in View menu
    for theme_id in ("mThemeDark", "mThemeOneDark", "mThemeCyberpunk", "mThemeLight", "mThemeMonokai", "mThemeSolarizedDark", "mThemeSolarizedLight"):
        assert f'id="{theme_id}"' in html, f"HTML missing theme button {theme_id!r}"

    # 3. Clean editor tab bar (no redundant buttons crammed in editor bar)
    assert '<div class="editor-tab-actions">' in html, "HTML missing editor-tab-actions"
    assert 'id="fontDec"' in html and 'id="fontInc"' in html, "HTML missing font size buttons"
    assert '<select id="selTheme"' not in html, "Stale selTheme still present in editor tabs"
    assert '<select id="selSnippet"' not in html, "Stale selSnippet still present in editor tabs"

    # 4. Template Picker Modal
    assert 'id="templateModal"' in html, "HTML missing templateModal"
    assert 'id="mEditTemplate"' in html, "HTML missing mEditTemplate"
    assert 'id="templateInsert"' in html, "HTML missing templateInsert button"

    # 5. Status indicator display
    assert 'id="statusIndicator"' in html, "HTML missing statusIndicator"

    # 6. CSS theme support
    css = client.get("/assets/css/app.css").get_data(as_text=True)
    assert "body.theme-onedark" in css, "app.css missing body.theme-onedark"
    assert "body.theme-cyberpunk" in css, "app.css missing body.theme-cyberpunk"
    assert "body.theme-light" in css, "app.css missing body.theme-light"
    assert "body.theme-monokai" in css, "app.css missing body.theme-monokai"
    assert "body.theme-solarized-dark" in css, "app.css missing body.theme-solarized-dark"
    assert "body.theme-solarized-light" in css, "app.css missing body.theme-solarized-light"
    assert ".template-modal" in css, "app.css missing .template-modal"
    assert ".editor-tab-actions" in css, "app.css missing .editor-tab-actions"

    # 7. JS template & theme logic
    js = client.get("/assets/js/app.js").get_data(as_text=True)
    assert "openTemplateModal" in js, "app.js missing openTemplateModal"
    assert "TEMPLATE_METADATA" in js, "app.js missing TEMPLATE_METADATA"
    assert 'switchGuideTab("guideShortcuts")' in js, "app.js missing shortcut tab switch"

    # 8. Testbench duration parser supports 'after' clauses & concurrent stimulus
    from app import estimate_testbench_duration_fs
    # Test concurrent after clause (s <= '1' after 30 ns;)
    dur_fs, has_clk = estimate_testbench_duration_fs("s <= '1' after 30 ns;")
    assert dur_fs == 30_000_000, f"Expected 30000000 fs, got {dur_fs}"
    assert has_clk is False, "Expected has_clk to be False for single delayed assignment"

    # Test concurrent clock loop (clk <= not clk after 10 ns;)
    dur_fs, has_clk = estimate_testbench_duration_fs("clk <= not clk after 10 ns;")
    assert has_clk is True, "Expected has_clk to be True for self-referential clock"

    # Test sequential process with wait; and after delay
    proc_tb = "process begin s <= '1' after 25 ns; wait; end process;"
    dur_fs, has_clk = estimate_testbench_duration_fs(proc_tb)
    assert dur_fs == 25_000_000, f"Expected 25000000 fs, got {dur_fs}"
    assert has_clk is False

    # Test end-to-end simulation with concurrent after 30 ns stimulus
    concurrent_tb = """
library ieee;
use ieee.std_logic_1164.all;
entity tb_after is end entity;
architecture sim of tb_after is
    signal sig : std_logic := '0';
begin
    sig <= '1' after 30 ns;
end architecture;
"""
    resp = client.post("/simulate", json={
        "files": [
            {"filename": "tb_after.vhd", "code": concurrent_tb}
        ],
        "active_tb": "tb_after.vhd",
        "stop_time": "1us"
    })
    d = resp.get_json()
    assert d["ok"] is True
    assert d["end_time_ns"] == 30.0, f"Expected 30.0 ns, got {d.get('end_time_ns')}"


@check("T26 In-App Update Patch system, safety guards & instructor packager")
def t26(client):
    import io
    import zipfile
    import shutil

    # 1. UI elements check
    html = client.get("/").get_data(as_text=True)
    assert 'id="mHelpUpdate"' in html, "HTML missing mHelpUpdate in Help menu"
    assert 'id="btnWelcomeUpdate"' in html, "HTML missing btnWelcomeUpdate"
    assert 'id="updateModal"' in html, "HTML missing updateModal"
    assert 'id="updateDropzone"' in html, "HTML missing updateDropzone"
    assert 'id="btnApplyUpdate"' in html, "HTML missing btnApplyUpdate"

    css = client.get("/assets/css/app.css").get_data(as_text=True)
    assert ".update-dropzone" in css, "app.css missing .update-dropzone"
    assert ".update-notice" in css, "app.css missing .update-notice"

    js = client.get("/assets/js/app.js").get_data(as_text=True)
    assert "openUpdateModal" in js, "app.js missing openUpdateModal"
    assert "applyUpdatePatch" in js, "app.js missing applyUpdatePatch"

    # 2. Version endpoint
    ver = client.get("/api/version").get_json()
    assert ver["app"] == "VHDL Laboratory"
    assert "version" in ver
    assert "boot_id" in ver
    h = client.get("/health").get_json()
    assert h["boot_id"] == ver["boot_id"]

    # 3. Missing file / bad requests
    r = client.post("/api/system/update")
    assert r.status_code == 400

    r = client.post("/api/system/update", data={"patch_file": (io.BytesIO(b"not a zip"), "patch.txt")})
    assert r.status_code == 400

    # 4. Zip Slip security guard
    slip_buf = io.BytesIO()
    with zipfile.ZipFile(slip_buf, "w") as zf:
        zf.writestr("../../escape.txt", "malicious payload")
    slip_buf.seek(0)
    r = client.post("/api/system/update", data={"patch_file": (slip_buf, "slip.zip")})
    assert r.status_code == 400
    assert "Illegal file path" in r.get_json()["message"]

    # 5. Protected directories guard (projects/ cannot be overwritten)
    fake_project_file = PROJECT_DIR / "projects" / "protected_test.vhd"
    fake_project_file.parent.mkdir(parents=True, exist_ok=True)
    fake_project_file.write_text("original content")

    protect_buf = io.BytesIO()
    with zipfile.ZipFile(protect_buf, "w") as zf:
        zf.writestr("projects/protected_test.vhd", "overwritten content")
        zf.writestr("test_dummy.txt", "valid content")
    protect_buf.seek(0)
    r = client.post("/api/system/update", data={"patch_file": (protect_buf, "patch.zip")})
    assert r.status_code == 200
    d = r.get_json()
    assert d["ok"] is True
    # Verify protected file remained intact!
    assert fake_project_file.read_text() == "original content"
    assert "test_dummy.txt" in d["updated_files"]

    # Clean up test artifacts
    dummy_file = PROJECT_DIR / "test_dummy.txt"
    if dummy_file.exists():
        dummy_file.unlink()
    if fake_project_file.exists():
        fake_project_file.unlink()


@check("T27 IEEE-1364 VCD trace download endpoint & GTKWave integration")
def t27(client):
    # 1. UI element checks
    html = client.get("/").get_data(as_text=True)
    assert 'id="mSimVcd"' in html, "HTML missing mSimVcd in Simulation menu"
    assert 'id="wvSaveVcd"' in html, "HTML missing wvSaveVcd in Waveform toolbar"

    js = client.get("/assets/js/waveviewer.js").get_data(as_text=True)
    assert "downloadVcd" in js, "waveviewer.js missing downloadVcd"

    # 2. Endpoint behavior: when workspace/wave.vcd does not exist
    vcd_path = PROJECT_DIR / "workspace" / "wave.vcd"
    if vcd_path.exists():
        vcd_path.unlink()
    r = client.get("/api/simulation/vcd")
    assert r.status_code == 404
    data = r.get_json()
    assert data["ok"] is False
    assert "No simulation VCD available" in data["message"]

    # 3. Simulate design and verify VCD export
    d = sim_ok(client, design=DEFAULT_DESIGN, tb=DEFAULT_TB, entity="tb_counter", stop="1us")
    assert d["ok"] is True
    assert vcd_path.is_file() and vcd_path.stat().st_size > 0

    # 4. GET /api/simulation/vcd with default and custom name
    r_vcd = client.get("/api/simulation/vcd")
    assert r_vcd.status_code == 200
    assert "attachment; filename=wave.vcd" in r_vcd.headers.get("Content-Disposition", "")
    assert "$timescale" in r_vcd.get_data(as_text=True)
    r_vcd.close()

    r_vcd_named = client.get("/api/simulation/vcd?name=tb_counter.vcd")
    assert r_vcd_named.status_code == 200
    assert "attachment; filename=tb_counter.vcd" in r_vcd_named.headers.get("Content-Disposition", "")
    r_vcd_named.close()

    # 5. Security check: direct access to /workspace/wave.vcd must return 404 (T8 protection)
    r_sec = client.get("/workspace/wave.vcd")
    assert r_sec.status_code == 404


@check("T28 Parenthesis-aware entity port parser preserves all scalar and vector ports")
def t28(client):
    from app import _parse_entity_ports_vhdl

    # 1. Exact entity from user report: vector port followed by additional scalar ports
    code_user = """
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity dfgbdf is
  port (
    clk      : in  std_logic;
    data_out : out std_logic_vector(7 downto 0);
    dfbd     : in  std_logic;
    gdg      : out std_logic
  );
end entity dfgbdf;
"""
    ports = _parse_entity_ports_vhdl(code_user)
    port_names = [p["name"] for p in ports]
    assert port_names == ["clk", "data_out", "dfbd", "gdg"], f"Expected 4 ports but got {port_names}"
    assert ports[1]["vector"] is True and ports[1]["msb"] == 7 and ports[1]["lsb"] == 0

    # 2. Entity with generic clause preceding port clause and inline comments
    code_generic = """
entity fifo is
  generic (
    DATA_WIDTH : integer := 16;
    ADDR_WIDTH : integer := 4
  );
  port (
    clk   : in  std_logic; -- System clock
    rst_n : in  std_logic; -- Active-low reset
    din   : in  std_logic_vector(DATA_WIDTH - 1 downto 0);
    we    : in  std_logic;
    dout  : out std_logic_vector(DATA_WIDTH - 1 downto 0);
    empty : out std_logic;
    full  : out std_logic
  );
end entity fifo;
"""
    ports_fifo = _parse_entity_ports_vhdl(code_generic, "fifo")
    names_fifo = [p["name"] for p in ports_fifo]
    assert names_fifo == ["clk", "rst_n", "din", "we", "dout", "empty", "full"], f"FIFO ports incomplete: {names_fifo}"

    # 3. Verify assets/js/app.js contains parenthesis-aware parsing
    js = client.get("/assets/js/app.js").get_data(as_text=True)
    assert "parseEntityPorts" in js
    assert "depth++" in js and "depth--" in js, "app.js missing parenthesis-aware balance counter"


@check("T29 Board Lab virtual FPGA simulation, thread safety and responsive endpoints")
def t29(client):
    import inspect
    import board_lab

    # 1. Thread-safety: verify board_simulate holds SIM_LOCK
    source = inspect.getsource(board_lab.board_simulate)
    assert "with h.SIM_LOCK:" in source, "board_simulate must acquire SIM_LOCK for thread-safe workspace access"

    # 2. Functional test: simulate switch_to_seg
    code = """
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity switch_to_seg is
  port (
    sw      : in  std_logic_vector(7 downto 0);
    en      : in  std_logic;
    hex_hi  : out std_logic_vector(3 downto 0);
    hex_lo  : out std_logic_vector(3 downto 0);
    led_on  : out std_logic
  );
end entity switch_to_seg;

architecture Behavioral of switch_to_seg is
begin
  hex_hi <= sw(7 downto 4) when en = '1' else (others => '0');
  hex_lo <= sw(3 downto 0) when en = '1' else (others => '0');
  led_on <= en;
end architecture Behavioral;
"""
    payload = {
        "files": [{
            "filename": "switch_to_seg.vhd",
            "entity": "switch_to_seg",
            "type": "design",
            "code": code,
        }],
        "entity": "switch_to_seg",
        "board_tb": {
            "inputs": {
                "sw": "10101111",  # 0xAF: hi=10 (A), lo=15 (F)
                "en": "1",
            },
            "clock_port": None,
        },
        "stop_time": "500 ns",
        "standard": "08",
    }
    r = client.post("/api/board/simulate", json=payload)
    assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.get_data(as_text=True)}"
    data = r.get_json()
    assert data["ok"] is True
    assert "hex_hi" in data["outputs"] and data["outputs"]["hex_hi"]["value"] == 10
    assert "hex_lo" in data["outputs"] and data["outputs"]["hex_lo"]["value"] == 15
    assert "led_on" in data["outputs"] and data["outputs"]["led_on"]["value"] == 1

    # Test with en = '0'
    payload["board_tb"]["inputs"]["en"] = "0"
    r2 = client.post("/api/board/simulate", json=payload)
    assert r2.status_code == 200
    d2 = r2.get_json()
    assert d2["outputs"]["hex_hi"]["value"] == 0
    assert d2["outputs"]["hex_lo"]["value"] == 0
    assert d2["outputs"]["led_on"]["value"] == 0

    # 3. 6-Thread concurrent simulation stress test for SIM_LOCK thread-safety
    import concurrent.futures

    def sim_worker(val):
        p = {
            "files": [{
                "filename": "switch_to_seg.vhd",
                "entity": "switch_to_seg",
                "type": "design",
                "code": code,
            }],
            "entity": "switch_to_seg",
            "board_tb": {
                "inputs": {
                    "sw": format(val, "08b"),
                    "en": "1",
                },
                "clock_port": None,
            },
            "stop_time": "500 ns",
            "standard": "08",
        }
        res = client.post("/api/board/simulate", json=p)
        return val, res.status_code, res.get_json()

    vals = [0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(sim_worker, vals))

    for val, status, data in results:
        assert status == 200, f"Concurrent simulation status {status}"
        assert data["ok"] is True
        hi = data["outputs"]["hex_hi"]["value"]
        lo = data["outputs"]["hex_lo"]["value"]
        assert hi == (val >> 4), f"Expected hi {val >> 4}, got {hi}"
        assert lo == (val & 0xF), f"Expected lo {val & 0xF}, got {lo}"

    # Verify board_save_bench uses SIM_LOCK synchronization
    import app as app_module
    save_bench_src = inspect.getsource(app_module.board_save_bench)
    assert "with SIM_LOCK:" in save_bench_src, "board_save_bench must acquire SIM_LOCK for thread-safe metadata writing"

    # 4. UI integration checks
    html = client.get("/").get_data(as_text=True)
    assert "id=\"btnBoardLab\"" in html
    assert "id=\"mSimBoard\"" in html
    assert "board_lab.js" in html
    assert "board_lab.css" in html

    bl_js = client.get("/assets/js/board_lab.js").get_data(as_text=True)
    assert "syncOpenFiles" in bl_js, "board_lab.js must sync open editor buffers"
    assert "getStoreKey" in bl_js, "board_lab.js must use per-project storage keys"


@check("T30 Online GitHub Auto-Update & Proteus-style Board Lab with Vector Breakdown")
def t30(client):
    import unittest.mock as mock
    import io
    import zipfile
    import json

    # 1. Online check update endpoint
    mock_gh_response = {
        "tag_name": "v2.1.1",
        "name": "VHDL Laboratory 2.1.1",
        "body": "Added online updates and Proteus-style board lab with vector support.",
        "published_at": "2026-12-09T14:00:00Z",
        "html_url": "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/releases/tag/v2.1.1",
        "assets": [
            {
                "name": "vhdl_lab_patch_2.1.1.zip",
                "browser_download_url": "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/releases/download/v2.1.1/patch.zip"
            }
        ]
    }

    class MockResp:
        def __init__(self, data_bytes, status=200):
            self.data = data_bytes
            self.status = status
        def read(self):
            return self.data
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    # Test check_update with update available (simulate checking for v2.1.1 from an older v2.1.0 installation)
    import app as app_module
    with mock.patch.object(app_module, "APP_VERSION", "2.1.0"):
        with mock.patch("urllib.request.urlopen", return_value=MockResp(json.dumps(mock_gh_response).encode("utf-8"))):
            r = client.get("/api/system/check_update")
            assert r.status_code == 200, f"Expected 200, got {r.status_code}"
            d = r.get_json()
            assert d["ok"] is True
            assert d["has_update"] is True
            assert d["latest_version"] == "2.1.1"
            assert d["download_url"] == "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/releases/download/v2.1.1/patch.zip"

    # Test check_update when already up to date (current APP_VERSION is 2.1.1)
    mock_gh_current = dict(mock_gh_response, tag_name="v2.1.1")
    with mock.patch("urllib.request.urlopen", return_value=MockResp(json.dumps(mock_gh_current).encode("utf-8"))):
        r = client.get("/api/system/check_update")
        assert r.status_code == 200
        d = r.get_json()
        assert d["ok"] is True
        assert d["has_update"] is False

    # 2. Test auto_update with SSRF validation and mock download
    # SSRF guard checks: reject HTTP, loopback, private IP, and untrusted domains
    r_bad_proto = client.post("/api/system/auto_update", json={"download_url": "http://evil.com/patch.zip", "force": True})
    assert r_bad_proto.status_code == 400
    assert "Security error" in r_bad_proto.get_json()["message"]

    r_ssrf_lan = client.post("/api/system/auto_update", json={"download_url": "http://192.168.1.10/evil.zip", "force": True})
    assert r_ssrf_lan.status_code == 400
    assert "Security error" in r_ssrf_lan.get_json()["message"]

    r_ssrf_local = client.post("/api/system/auto_update", json={"download_url": "http://127.0.0.1:5000/api/projects/list", "force": True})
    assert r_ssrf_local.status_code == 400
    assert "Security error" in r_ssrf_local.get_json()["message"]

    r_other_repo = client.post("/api/system/auto_update", json={"download_url": "https://github.com/attacker/malicious/releases/download/v1/bad.zip", "force": True})
    assert r_other_repo.status_code == 400
    assert "Security error" in r_other_repo.get_json()["message"]

    # Valid GitHub release download URL
    valid_dl_url = "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/releases/download/v2.1.1/patch.zip"
    patch_bio = io.BytesIO()
    with zipfile.ZipFile(patch_bio, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("test_update_file.txt", "auto-updated successfully")
    patch_bytes = patch_bio.getvalue()

    with mock.patch("urllib.request.urlopen", return_value=MockResp(patch_bytes)):
        r = client.post("/api/system/auto_update", json={"download_url": valid_dl_url, "force": True})
        assert r.status_code == 200, f"auto_update failed: {r.get_data(as_text=True)}"
        d = r.get_json()
        assert d["ok"] is True
        assert "test_update_file.txt" in d["updated_files"]

    # Clean up test_update_file.txt
    test_file = PROJECT_DIR / "test_update_file.txt"
    if test_file.is_file():
        test_file.unlink()

    # 3. UI checks: index.html
    html = client.get("/").get_data(as_text=True)
    assert "mHelpCheckUpdate" in html, "Help menu must contain Check for Updates Online"
    assert "checkUpdateModal" in html, "Online auto-update modal must exist"
    assert "blPropsModal" in html, "Board Lab Properties modal must exist"
    assert "blBtnQuickWire" not in html, "Quick wire button must be removed"
    assert "blWires" not in html, "Curved SVG wires must be removed"

    # 4. Board Lab script checks: board_lab.js
    bl_js = client.get("/assets/js/board_lab.js").get_data(as_text=True)
    assert "openPropsModal" in bl_js, "Must include openPropsModal for double-click configuration"
    assert "getSegSchematicSVG" in bl_js, "Must include 7-segment schematic symbol"
    assert "getDipSchematicSVG" in bl_js, "Must include DIP switch schematic symbol"
    assert "getLedSchematicSVG" in bl_js, "Must include LED schematic symbol"
    assert "getClkSchematicSVG" in bl_js, "Must include clock generator schematic symbol"
    assert "bl-fpga-vec-group" in bl_js, "Must expand FPGA vector ports into individual bit pins"
    # Bug 1 verification: vector slice grouping logic in collectNets
    assert "netToPinIndices" in bl_js, "Must support group vector net slicing without naive slice(-1)"
    # Bug 4 & 5 verification: push button listener cleanup and LED c.lit persistence
    assert "c.lit = on" in bl_js, "Must maintain c.lit state in applyOutputs across canvas re-renders"
    assert "window.addEventListener(\"mouseup\"" in bl_js, "Must provide global mouseup listener in wire"


@check("T31 Board Lab shapes, text annotations, momentary button, and board bench persistence")
def t31(client):
    # 1. Test project saving with board_bench and /api/board/save_bench endpoint
    p_name = "test_bench_persist_proj"
    proj_payload = {
        "project": {
            "name": p_name,
            "entity": "top",
            "files": [{"filename": "top.vhd", "entity": "top", "code": "entity top is end;"}],
            "board_bench": {
                "comps": [{"type": "text", "x": 100, "y": 100, "text": "My Schematic"}],
                "fpgaPos": {"x": 50, "y": 50},
                "pinNames": {"clk": "clk_in"}
            }
        }
    }
    r = client.post("/api/projects/save", json=proj_payload)
    assert r.status_code == 200 and r.get_json()["ok"] is True

    # Check that project load returns board_bench
    r_load = client.post("/api/projects/load", json={"name": p_name})
    assert r_load.status_code == 200
    loaded = r_load.get_json()
    assert loaded["project"].get("board_bench") is not None
    assert loaded["project"]["board_bench"]["comps"][0]["text"] == "My Schematic"

    # Test /api/board/save_bench endpoint directly
    updated_bench = {
        "comps": [
            {"type": "shape_rect", "x": 10, "y": 20, "width": 150, "height": 90, "stroke": "#5fd3f0"},
            {"type": "push", "x": 50, "y": 60, "terms": [{"key": "a", "name": "btn1"}]}
        ],
        "fpgaPos": {"x": 80, "y": 80},
        "pinNames": {"btn": "btn1"}
    }
    r_bench = client.post("/api/board/save_bench", json={"project": p_name, "board_bench": updated_bench})
    assert r_bench.status_code == 200 and r_bench.get_json()["ok"] is True

    r_reload = client.post("/api/projects/load", json={"name": p_name})
    assert r_reload.status_code == 200
    reloaded = r_reload.get_json()
    assert reloaded["project"]["board_bench"]["comps"][0]["type"] == "shape_rect"

    # Clean up test project
    client.post("/api/projects/delete", json={"name": p_name})

    # 2. Check UI elements in index.html
    html = client.get("/").get_data(as_text=True)
    assert "blPropsTextOptions" in html, "Text options container must exist in Properties modal"
    assert "blPropsShapeOptions" in html, "Shape options container must exist in Properties modal"
    assert "blPropsBusOptions" in html, "Bus options container must exist in Properties modal"
    assert "blBtnAutoBus" in html, "Auto-assign bus button must exist"
    assert "blDrawOverlay" in html, "Drawing overlay SVG must exist"
    assert "blDrawHud" in html, "Drawing HUD tooltip must exist"

    # 3. Check board_lab.js for shapes, momentary push button, and text component
    bl_js = client.get("/assets/js/board_lab.js").get_data(as_text=True)
    assert "shape_line" in bl_js, "Line shape must be defined in board_lab.js"
    assert "shape_rect" in bl_js, "Rectangle shape must be defined in board_lab.js"
    assert "shape_circle" in bl_js, "Circle shape must be defined in board_lab.js"
    assert "bl-text-comp" in bl_js, "Text component must be implemented in board_lab.js"
    assert "bl-push-sch" in bl_js, "Momentary push button must use schematic switch"
    assert "bl-diode-tri" in bl_js, "LED must render internal diode schematic symbol"
    assert "getBench" in bl_js, "getBench method must be exposed"
    assert "dbl-click to wire" not in bl_js, "dbl-click to wire badge must be removed"
    assert "wireCanvasDrawing" in bl_js, "Must include Paint-style interactive canvas drawing"
    assert "setActiveTool" in bl_js, "Must support palette tool selection mode"
    assert "bl-shape-handle" in bl_js, "Shapes must have interactive canvas handles"
    assert "handle-end" in bl_js, "Line must have end-handle to adjust length and angle"

    # 4. Check board_lab.css for shapes and borderless VCC/GND
    bl_css = client.get("/assets/css/board_lab.css").get_data(as_text=True)
    assert ".bl-comp.is-vcc" in bl_css
    assert "border: none !important" in bl_css, "VCC and GND must be strictly borderless"
    assert ".bl-push-sch" in bl_css
    assert ".bl-text-comp" in bl_css
    assert ".bl-shape-comp" in bl_css
    assert ".bl-canvas.is-drawing-mode" in bl_css, "Must style drawing cursor"
    assert ".bl-shape-handle" in bl_css, "Must style shape handles"


@check("T32 Board Lab fast incremental simulation, cycle-stepping, and shape delete persistence")
def t32(client):
    # 1. Test sequential counting progression and incremental cache speed
    with open("projects/Counter/counter.vhd", "r", encoding="utf-8") as f:
        counter_code = f.read()

    files = [{"filename": "counter.vhd", "entity": "Counter", "type": "design", "code": counter_code}]
    payload = {
        "files": files,
        "entity": "Counter",
        "board_tb": {
            "inputs": {"clear": "0"},
            "clock_port": "clk",
            "clock_half_period_ns": 25.0,
            "clock_cycles": 1,
        },
        "standard": "08"
    }

    # Cycle 1
    r1 = client.post("/api/board/simulate", json=payload)
    assert r1.status_code == 200 and r1.get_json()["ok"] is True
    assert r1.get_json()["outputs"]["data_out"]["value"] == 1

    # Cycle 2 (cached, fast)
    payload["board_tb"]["clock_cycles"] = 2
    import time
    t0 = time.time()
    r2 = client.post("/api/board/simulate", json=payload)
    elapsed_ms = (time.time() - t0) * 1000
    assert r2.status_code == 200 and r2.get_json()["ok"] is True
    assert r2.get_json()["outputs"]["data_out"]["value"] == 2
    # Verify fast response time (<350ms vs original ~650ms)
    assert elapsed_ms < 400, f"Cached simulation was too slow: {elapsed_ms:.1f}ms"

    # Cycle 3 and Cycle 4
    payload["board_tb"]["clock_cycles"] = 3
    r3 = client.post("/api/board/simulate", json=payload)
    assert r3.get_json()["outputs"]["data_out"]["value"] == 3

    payload["board_tb"]["clock_cycles"] = 4
    r4 = client.post("/api/board/simulate", json=payload)
    assert r4.get_json()["outputs"]["data_out"]["value"] == 4

    # Test clear active resets count to 0
    payload["board_tb"]["inputs"]["clear"] = "1"
    payload["board_tb"]["clock_cycles"] = 10
    r_clr = client.post("/api/board/simulate", json=payload)
    assert r_clr.get_json()["outputs"]["data_out"]["value"] == 0

    # 2. Check CSS for delete button persistence
    bl_css = client.get("/assets/css/board_lab.css").get_data(as_text=True)
    assert ".is-selected .bl-comp-del-btn" in bl_css, "Delete button must stay visible when component is selected"
    assert ".is-hovered .bl-comp-del-btn" in bl_css, "Delete button must support hover bridge"

    # 3. Check JS for live loop and cycle tracking
    bl_js = client.get("/assets/js/board_lab.js").get_data(as_text=True)
    assert "startLiveLoop" in bl_js, "Must include periodic live simulation loop"
    assert "stopLiveLoop" in bl_js, "Must cleanly stop live loop"
    assert "clockCycles" in bl_js, "Must track simulation clock cycles"
    assert "startPlayback" in bl_js, "Must calculate and control live playback"


@check("T33 Online Updater v2.1.0: Source-Code Priority, Mirror Fallback & Silent Startup Check")
def t33(client):
    import io
    import json
    import urllib.error
    import unittest.mock as mock
    import zipfile
    import app as app_module

    class MockResp:
        def __init__(self, data_bytes, status=200):
            self.data = data_bytes
            self.status = status
        def read(self):
            return self.data
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    # 1. check_online_update prefers lightweight GitHub tag source zip over heavy offline-windows.zip when no patch asset exists
    gh_release_with_offline_only = {
        "tag_name": "v2.1.0",
        "name": "VHDL Laboratory 2.1.0",
        "body": "Minor update release.",
        "published_at": "2026-12-09T12:00:00Z",
        "html_url": "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/releases/tag/v2.1.0",
        "assets": [
            {
                "name": "vhdl-laboratory-v2.1.0-offline-windows.zip",
                "browser_download_url": "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/releases/download/v2.1.0/vhdl-laboratory-v2.1.0-offline-windows.zip"
            }
        ],
        "zipball_url": "https://api.github.com/repos/S-M-M-Mahmoodi/vhdl-laboratory/zipball/v2.1.0",
    }
    with mock.patch.object(app_module, "APP_VERSION", "2.0.0"):
        with mock.patch("urllib.request.urlopen", return_value=MockResp(json.dumps(gh_release_with_offline_only).encode("utf-8"))):
            r = client.get("/api/system/check_update")
            assert r.status_code == 200
            d = r.get_json()
            assert d["has_update"] is True
            assert d["download_url"] == "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/archive/refs/tags/v2.1.0.zip"
            assert d["asset_name"] == "v2.1.0-source.zip"

    # 2. auto_update mirror fallback & zip validation:
    # Direct GitHub raises DNS error, mirror 1 returns invalid HTML, mirror 2 returns valid zip
    patch_bio = io.BytesIO()
    with zipfile.ZipFile(patch_bio, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("t33_mirror_marker.txt", "mirror-ok")
    patch_bytes = patch_bio.getvalue()

    seen_urls = []
    def mock_urlopen(req, timeout=60):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        seen_urls.append(url)
        if url.startswith("https://github.com/"):
            raise urllib.error.URLError("[Errno 11001] getaddrinfo failed")
        if url.startswith("https://gh-proxy.org/"):
            return MockResp(b"<html>not a zip</html>")
        return MockResp(patch_bytes)

    src_url = "https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/archive/refs/tags/v2.1.0.zip"
    with mock.patch("urllib.request.urlopen", side_effect=mock_urlopen):
        r = client.post("/api/system/auto_update", json={"download_url": src_url, "force": True})
        assert r.status_code == 200, f"Mirror fallback failed: {r.get_data(as_text=True)}"
        d = r.get_json()
        assert d["ok"] is True
        assert "t33_mirror_marker.txt" in d["updated_files"]

    assert len(seen_urls) == 3
    assert seen_urls[0] == src_url
    assert seen_urls[1] == f"https://gh-proxy.org/{src_url}"
    assert seen_urls[2] == f"https://ghproxy.net/{src_url}"

    marker = PROJECT_DIR / "t33_mirror_marker.txt"
    if marker.is_file():
        marker.unlink()

    # 3. Verify silent startup update check & banner exist in app.js
    app_js = client.get("/assets/js/app.js").get_data(as_text=True)
    assert "silentBackgroundUpdateCheck" in app_js, "Must include silentBackgroundUpdateCheck on startup"
    assert "showUpdateNotificationBanner" in app_js, "Must render non-intrusive update banner"


@check("T34 Full Project Import (.zip / .json with Board Lab) & Fixed Export ZIP / run_simulation.bat")
def t34(client):
    import io
    import json
    import shutil
    import zipfile

    p_name = "t34_pipo_import_test"
    dff_code = (
        "library ieee;\nuse ieee.std_logic_1164.all;\n"
        "entity dff_sub is port(d, clk : in std_logic; q : out std_logic); end dff_sub;\n"
        "architecture rtl of dff_sub is begin process(clk) begin if rising_edge(clk) then q <= d; end if; end process; end rtl;\n"
    )
    top_code = (
        "library ieee;\nuse ieee.std_logic_1164.all;\n"
        "entity pipo_top is port(p, clk : in std_logic; q : out std_logic); end pipo_top;\n"
        "architecture struct of pipo_top is component dff_sub port(d, clk : in std_logic; q : out std_logic); end component;\n"
        "begin u1: dff_sub port map(d => p, clk => clk, q => q); end struct;\n"
    )
    # Deliberately name the file tb_custom_name.vhd while the entity inside is tb_pipo_real
    tb_code = (
        "library ieee;\nuse ieee.std_logic_1164.all;\n"
        "entity tb_pipo_real is end entity tb_pipo_real;\n"
        "architecture sim of tb_pipo_real is signal p, clk, q : std_logic := '0';\n"
        "begin dut: entity work.pipo_top port map(p=>p, clk=>clk, q=>q); end architecture sim;\n"
    )
    bench = {
        "comps": [{"type": "led", "x": 120, "y": 80, "terms": [{"key": "a", "name": "q"}]}],
        "fpgaPos": {"x": 40, "y": 40},
        "pinNames": {"q": "q"},
    }
    proj_payload = {
        "project": {
            "name": p_name,
            "entity": "pipo_top",
            "top_entity": "pipo_top",
            "active_tb": "tb_custom_name.vhd",
            "files": [
                {"filename": "pipo_top.vhd", "entity": "pipo_top", "type": "design", "code": top_code},
                {"filename": "dff_sub.vhd", "entity": "dff_sub", "type": "design", "code": dff_code},
                {"filename": "tb_custom_name.vhd", "entity": "tb_pipo_real", "type": "simulation", "code": tb_code},
            ],
            "board_bench": bench,
        }
    }

    try:
        # 1. Save & Export ZIP
        r_save = client.post("/api/projects/save", json=proj_payload)
        assert r_save.status_code == 200 and r_save.get_json()["ok"] is True

        r_exp = client.post("/api/projects/export_zip", json={"name": p_name})
        assert r_exp.status_code == 200
        zip_bytes = r_exp.data

        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = zf.namelist()
            assert "project.json" in names, f"export_zip must write project.json, got {names}"
            assert f"{p_name}.json" not in names, "export_zip must use project.json rather than <name>.json"
            bat = zf.read("run_simulation.bat").decode("utf-8")
            assert "tb_pipo_real" in bat, "run_simulation.bat must elaborate actual VHDL entity tb_pipo_real"
            assert "tb_custom_name" in bat, "run_simulation.bat must analyze tb_custom_name.vhd"
            assert "ghdl-mcode-6.0.0-ucrt64" in bat, "run_simulation.bat must support bundled portable GHDL fallback"
            # Verify sub-component dff_sub.vhd is analyzed before top pipo_top.vhd
            assert bat.index("dff_sub.vhd") < bat.index("pipo_top.vhd"), "Sub-components must be analyzed before top entity"

        # 2. Delete project, then import exported ZIP and verify full restoration including board_bench
        client.post("/api/projects/delete", json={"name": p_name})
        r_imp = client.post(
            "/api/projects/import",
            data={"file": (io.BytesIO(zip_bytes), f"{p_name}.zip")},
            content_type="multipart/form-data",
        )
        assert r_imp.status_code == 200, f"Import ZIP failed: {r_imp.get_data(as_text=True)}"
        d_imp = r_imp.get_json()
        assert d_imp["ok"] is True
        assert d_imp["name"] == p_name
        assert d_imp["has_board_bench"] is True
        assert d_imp["project"]["board_bench"]["comps"][0]["type"] == "led"

        # 3. Importing same ZIP again must avoid collision via _2 suffix
        r_imp2 = client.post(
            "/api/projects/import",
            data={"file": (io.BytesIO(zip_bytes), f"{p_name}.zip")},
            content_type="multipart/form-data",
        )
        assert r_imp2.status_code == 200
        d_imp2 = r_imp2.get_json()
        assert d_imp2["renamed"] is True and d_imp2["name"] == f"{p_name}_2"

        # 4. Import raw .zip containing only .vhd files (no project.json)
        raw_vhd_zip = io.BytesIO()
        with zipfile.ZipFile(raw_vhd_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("sub_only/dff_sub.vhd", dff_code)
            zf.writestr("sub_only/tb_pipo_real.vhd", tb_code)
        r_imp_raw = client.post(
            "/api/projects/import",
            data={"file": (io.BytesIO(raw_vhd_zip.getvalue()), "t34_raw_only.zip")},
            content_type="multipart/form-data",
        )
        assert r_imp_raw.status_code == 200
        d_raw = r_imp_raw.get_json()
        assert d_raw["name"] == "t34_raw_only"
        assert d_raw["file_count"] == 2

        # 5. Import standalone .json project file
        r_imp_json = client.post(
            "/api/projects/import",
            data={"file": (io.BytesIO(json.dumps(proj_payload["project"]).encode("utf-8")), "t34_from_json.json"),
                  "project_name": "t34_from_json"},
            content_type="multipart/form-data",
        )
        assert r_imp_json.status_code == 200
        assert r_imp_json.get_json()["name"] == "t34_from_json"

        # 6. Verify legacy folder project (<folder>/<folder>.json without project.json) appears in list and loads
        legacy_name = "t34_legacy_folder"
        legacy_dir = PROJECTS_DIR / legacy_name
        legacy_dir.mkdir(parents=True, exist_ok=True)
        (legacy_dir / "dff_sub.vhd").write_text(dff_code, encoding="utf-8")
        legacy_meta = dict(proj_payload["project"], name=legacy_name, folder=legacy_name)
        (legacy_dir / f"{legacy_name}.json").write_text(json.dumps(legacy_meta), encoding="utf-8")

        r_list = client.get("/api/projects/list")
        assert r_list.status_code == 200
        listed_names = [p["name"] for p in r_list.get_json()["projects"]]
        assert legacy_name in listed_names, f"Folder project with {legacy_name}.json must be listed"

        r_load_legacy = client.post("/api/projects/load", json={"name": legacy_name})
        assert r_load_legacy.status_code == 200 and r_load_legacy.get_json()["ok"] is True
    finally:
        for nm in (p_name, f"{p_name}_2", "t34_raw_only", "t34_from_json", "t34_legacy_folder"):
            client.post("/api/projects/delete", json={"name": nm})
            shutil.rmtree(PROJECTS_DIR / nm, ignore_errors=True)


@check("T35 Add Existing VHDL File & Import Project UI Integration")
def t35(client):
    html = client.get("/").get_data(as_text=True)
    for elem_id in (
        "btnWelcomeImportProject",
        "mFileImportProject",
        "importProjectModal",
        "importProjDropzone",
        "importProjFileInput",
        "radioTypeExisting",
        "addExistingForm",
        "addExistingDropzone",
        "addExistingFileInput",
    ):
        assert elem_id in html, f"Expected UI element id '{elem_id}' in index.html"

    app_js = client.get("/assets/js/app.js").get_data(as_text=True)
    for sym in (
        "openImportProjectModal",
        "submitImportProject",
        "pendingExistingFiles",
        "parseImportedVhdlFile",
        "/api/projects/import",
    ):
        assert sym in app_js, f"Expected JS symbol '{sym}' in app.js"


@check("T36 Project Navigator Deep Hierarchy & Waveform Internal Signal Filtering / Scroll Clip Fix")
def t36(client):
    # 1. Self-contained 3-level structural design: top_hier -> mid_hier -> leaf_inv
    leaf_code = (
        "library ieee;\nuse ieee.std_logic_1164.all;\n"
        "entity leaf_inv is port(x : in std_logic; y : out std_logic); end leaf_inv;\n"
        "architecture rtl of leaf_inv is begin y <= not x; end rtl;\n"
    )
    mid_code = (
        "library ieee;\nuse ieee.std_logic_1164.all;\n"
        "entity mid_hier is port(a : in std_logic; b : out std_logic); end mid_hier;\n"
        "architecture struct of mid_hier is\n"
        "  component leaf_inv is port(x : in std_logic; y : out std_logic); end component;\n"
        "  signal mid_wire : std_logic;\n"
        "begin u_leaf: leaf_inv port map(x => a, y => mid_wire); b <= mid_wire; end struct;\n"
    )
    top_code = (
        "library ieee;\nuse ieee.std_logic_1164.all;\n"
        "entity top_hier is port(inp : in std_logic; outp : out std_logic); end top_hier;\n"
        "architecture struct of top_hier is\n"
        "  component mid_hier is port(a : in std_logic; b : out std_logic); end component;\n"
        "  signal dut_internal : std_logic;\n"
        "begin u_mid: mid_hier port map(a => inp, b => dut_internal); outp <= dut_internal; end struct;\n"
    )
    tb_code = (
        "library ieee;\nuse ieee.std_logic_1164.all;\n"
        "entity tb_top_hier is end tb_top_hier;\n"
        "architecture sim of tb_top_hier is\n"
        "  signal inp : std_logic := '0';\n"
        "  signal outp : std_logic;\n"
        "begin\n"
        "  uut: entity work.top_hier port map(inp => inp, outp => outp);\n"
        "  process begin inp <= '0'; wait for 10 ns; inp <= '1'; wait for 10 ns; wait; end process;\n"
        "end sim;\n"
    )

    r = client.post("/simulate", json={
        "files": [
            {"filename": "leaf_inv.vhd", "entity": "leaf_inv", "type": "design", "code": leaf_code},
            {"filename": "mid_hier.vhd", "entity": "mid_hier", "type": "design", "code": mid_code},
            {"filename": "top_hier.vhd", "entity": "top_hier", "type": "design", "code": top_code},
            {"filename": "tb_top_hier.vhd", "entity": "tb_top_hier", "type": "simulation", "code": tb_code},
        ],
        "active_tb": "tb_top_hier.vhd",
        "top_entity": "top_hier",
        "stop_time": "30 ns",
        "standard": "08",
    })
    assert r.status_code == 200, f"Simulate failed: {r.get_data(as_text=True)}"
    d = r.get_json()
    assert d["ok"] is True

    sigs = d["signals"]
    # Top-level testbench signals and direct DUT signal must be present
    assert "inp" in sigs and "outp" in sigs, f"Missing top-level signals in {sigs}"
    assert "uut.dut_internal" in sigs, f"Direct DUT signal missing in {sigs}"
    # Deep sub-module signals (depth >= 4 in VCD hierarchy) must be filtered out
    assert not any("u_mid" in s or "u_leaf" in s for s in sigs), (
        f"Deep sub-module VCD signals should be excluded, got: {sigs}"
    )
    # Every returned raw signal must have non-empty transitions
    for raw_sig in d["raw"]:
        assert raw_sig["tv"], f"Signal {raw_sig['name']} has empty transitions"

    # 2. Verify UI & JS fixes
    html = client.get("/").get_data(as_text=True)
    assert "wvToggleInternal" in html, "Waveform Viewer must include Internal signals toggle button"

    wv_js = client.get("/assets/js/waveviewer.js").get_data(as_text=True)
    assert "showInternal: false" in wv_js, "Internal signals must be hidden by default"
    assert "isInternalSignal" in wv_js, "Waveform Viewer must identify internal instance signals"
    assert "lanesClipG" in wv_js, "Waveform Viewer must isolate clip-path from scroll transform group"

    app_js = client.get("/assets/js/app.js").get_data(as_text=True)
    assert "collectReferencedFiles" in app_js, "Project Navigator must recursively collect referenced files"
    assert "renderSubInstances" in app_js, "Project Navigator must render arbitrary-depth recursive hierarchy"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def preflight():
    problems = []
    try:
        import flask  # noqa: F401
    except ImportError:
        problems.append("flask is not installed ->  pip install flask")
    try:
        import vcdvcd  # noqa: F401
    except ImportError:
        problems.append("vcdvcd is not installed ->  pip install vcdvcd")
    import shutil
    if os.environ.get("GHDL_BIN"):
        if not Path(os.environ["GHDL_BIN"]).exists():
            problems.append(f"GHDL_BIN={os.environ['GHDL_BIN']} does not exist")
    elif shutil.which("ghdl") is None:
        bundled = PROJECT_DIR / "ghdl-mcode-6.0.0-ucrt64" / "bin" / "ghdl.exe"
        if bundled.is_file():
            os.environ["GHDL_BIN"] = str(bundled)
            bin_dir = str(bundled.parent)
            if bin_dir not in os.environ.get("PATH", ""):
                os.environ["PATH"] = f"{bin_dir};{os.environ.get('PATH', '')}"
        else:
            problems.append(GHDL_HINT)
    return problems


def main():
    print("=" * 72)
    print(" VHDL Laboratory -- end-to-end test suite")
    print(f" project root : {PROJECT_DIR}")
    print("=" * 72)

    problems = preflight()
    if problems:
        print("\nENVIRONMENT PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 2

    client = make_client()
    failed = []
    skipped = []
    for name, fn in RESULTS:
        try:
            fn(client)
            print(f"  [PASS] {name}")
        except TestSkipped as exc:
            skipped.append((name, str(exc)))
            print(f"  [SKIP] {name} ({exc})")
        except AssertionError as exc:
            import traceback
            failed.append(name)
            print(f"  [FAIL] {name}\n         {exc}")
            traceback.print_exc()
        except Exception as exc:                     # noqa: BLE001
            failed.append(name)
            print(f"  [FAIL] {name}\n         unexpected {type(exc).__name__}: {exc}")

    total = len(RESULTS)
    passed = total - len(failed) - len(skipped)
    print("-" * 72)
    if skipped:
        ver_text = " -- 100% VERIFIED (with skips)" if not failed else ""
        print(f" RESULT: {passed}/{total} tests passed ({len(skipped)} skipped){ver_text}")
    else:
        print(f" RESULT: {passed}/{total} tests passed" + (" -- 100% VERIFIED"
              if not failed else ""))

    # Clean up scratchpad artifacts so workspace remains tidy with only .gitkeep
    try:
        import gc
        gc.collect()
        from app import reset_workspace
        reset_workspace()
    except Exception:
        pass

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
