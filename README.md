# VHDL Laboratory (v2.1.1) — Offline VHDL Simulator & EDA Environment
> **Author & Software Architect:** S.M.M.Mahmoodi  
> **Copyright:** &copy; 2026 S.M.M.Mahmoodi  
> **License:** MIT License  
> **Version:** `2.1.1`

[![Version](https://img.shields.io/badge/version-2.1.1-blue.svg)](https://github.com/S-M-M-Mahmoodi/vhdl-laboratory/releases/tag/v2.1.1)
[![IEEE VHDL](https://img.shields.io/badge/IEEE%20VHDL-2008%20|%2093%20|%202002%20|%202019%20|%2087-success.svg)](https://github.com/S-M-M-Mahmoodi/vhdl-laboratory)
[![Test Suite](https://img.shields.io/badge/tests-36%2F36%20passed%20(100%25)-brightgreen.svg)](https://github.com/S-M-M-Mahmoodi/vhdl-laboratory)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A desktop-grade, offline web-based Electronic Design Automation (EDA) suite and behavioral simulator for digital logic design, computer architecture, and hardware description language (HDL) education. Fully compliant with all major IEEE VHDL standards (**VHDL-2008**, **VHDL-93**, **VHDL-2002**, **VHDL-2019**, and **VHDL-1987**), replicating the core design workflows of industry-standard tools like Xilinx Vivado, Xilinx ISE Project Navigator, and ModelSim.

Powered by the open-source **GHDL** compiler (bundled in offline release packages or installed via system PATH), interactive **CodeMirror** multi-tab editor, a professional **Project Navigator (Design & Simulation Sources)** tree, a high-precision vector **Waveform Viewer**, and the all-new **Board Lab** virtual FPGA prototyping workbench.

---

## 🚀 What's New in Version 2.1.1

1. **Arbitrary-Depth Project Navigator Hierarchy**:
   - True recursive component hierarchy rendering (`renderSubInstances`) supports 3+ level structural designs cleanly with expand/collapse chevrons at every level.
   - Recursive module reference discovery (`collectReferencedFiles`) ensures collapsing the top-level module never falsely moves child modules into **Unreferenced Design Modules**.
2. **Cleaner Simulation Waveforms & `Internal` Signals Toggle**:
   - Automatically filters out deep nested sub-module VCD signals (depth ≥ 4) and empty traces.
   - Hides internal DUT/UUT instance signals (`dut.*`, `uut.*`) by default so only top-level testbench signals appear initially, with a 1-click **`Internal: OFF / ON`** toggle button in the Waveform Viewer toolbar.
3. **Waveform Viewer Vertical Scroll Fix**:
   - Fixed SVG `clip-path` + `transform` coordinate clipping so scrolled-down waveform lanes always render cleanly.

---

## 🛠️ Version 2.1.0

1. **Full Project Import (`.zip` / `.rar` / `.json`)**:
   - Import complete exported project packages directly from the Welcome Screen or **File → Import Project...** dialog, automatically restoring all `.vhd` sources, testbenches, and **Board Lab** breadboard circuits (`board_bench`).
2. **Add Existing VHDL File(s) in `Add Source File`**:
   - Alongside creating new Design Modules and Simulation Testbenches, the **Add Source File (`+` / `Alt+N`)** modal now provides an **Existing VHDL File** tab with drag-and-drop, automatic entity/port parsing, role selection, and live code preview.
3. **Silent Background Update Check on Launch**:
   - Non-blocking background check (`silentBackgroundUpdateCheck`) quietly notifies online users via an unobtrusive banner when a new release is available, with zero delay or errors when offline.
4. **Lightweight Source-Code Online Updates (~400 KB)**:
   - Online auto-updater prioritizes lightweight patch/source-code archives (~400 KB) instead of re-downloading the full 24 MB offline Windows distribution.
5. **Automatic Mirror Fallback & Export Fixes**:
   - Seamless fallback to `gh-proxy.org` / `ghproxy.net` mirrors if direct GitHub downloads fail due to DNS/network restrictions.
   - Standardized `export_zip` metadata to `project.json` (and improved folder discovery for `<name>.json` folders) and fixed `run_simulation.bat` to analyze sub-components first, elaborate the true testbench VHDL entity, and locate bundled portable GHDL automatically.

---

## 🛠️ Version 2.0.0 (Major Release)

Version 2.0.0 represents a transformative architectural milestone, expanding VHDL Laboratory from code editing and waveform simulation into a **complete virtual electronic design and hardware testing environment**:

1. **Board Lab — Proteus-Style Virtual FPGA Workbench (`F8`)**:
   - **Interactive Hardware Breadboard**: Freely place, drag, rotate, and wire digital components on an expansive dot-grid schematic canvas.
   - **Rich Electronic Component Palette**:
     - **DIP Switch Banks** (1, 2, 4, 8-bit) with visual logic state labels (`1`/`0`).
     - **Momentary Push Buttons**: Realistic press-and-hold tactile actions (active-high or active-low).
     - **Bi-Color LEDs** (Green and Red) with diode schematics, cathode/anode leads, and bright hardware illumination.
     - **Large 7-Segment Displays**: Segment-by-segment (`a`–`g`, `dp`) and unified bus driving.
     - **7447 BCD Decoder IC**: 4-bit BCD to active-low segment outputs with live hexadecimal preview.
     - **Hexadecimal LCD Readouts**: Multi-bit bus displays with automatic hexadecimal formatting.
     - **Configurable Clock Generators**: Real-time signal generators with selectable frequencies (Hz, kHz, MHz).
     - **Power Terminals**: `VCC` (+5V / logic '1') and `GND` (0V / logic '0') power rails.
   - **Dynamic FPGA Entity Chip**: Automatically parses entity ports (vectors and scalars) with full bit-level expansion (`data_out(3 downto 0) -> (3), (2), (1), (0)`).
   - **Proteus Net-Label Architecture**: Wire any pin simply by matching net labels. Full support for sliced vector nets and bus grouping.
   - **Schematic Drawing & Annotation Tools**: Draw lines (with length/angle handles), rectangles, circles, and rich text labels with hollow hit-testing.
   - **Marquee Multi-Selection & Pan/Zoom**: Rubber-band box selection to group, move, or delete components simultaneously, with smooth mouse-wheel pan and zoom.

2. **Solution A Live Playback Engine & Batch Synchronization**:
   - **Sub-Millisecond Playback**: Real GHDL batch simulation coupled with a high-precision local timeline playback engine.
   - **Periodic Loop Detection**: Automatically detects circuit periodicity (`period_start`, `period`) to loop periodic designs seamlessly without re-running simulation.
   - **Self-Correcting Timing Loop**: Drift-free scheduling that dynamically cancels timer jitter and handles browser background tab throttling.

3. **High-Efficiency Runtime & Resource Optimizations**:
   - **Trailing Interaction Debounce (180ms)**: Eliminates CPU simulation spikes during rapid switch toggling or button presses.
   - **Smart Periodic Frame Slicing**: Trims periodic simulation frames down to the exact loop period, slashing payload size by **98% (from 204KB to ~2KB)**.
   - **Duplicate Batch Suppression**: Skips redundant GHDL compilation when input states have not changed.
   - **High-Frequency Frame Capping**: Caps visual playback at a smooth 30 FPS for high-frequency clocks to prevent GPU fatigue.
   - **Transparent Gzip Compression**: Standardized on-the-fly server-side compression for API endpoints.
   - **GPU Compositor Layer Isolation**: Isolate component updates with `contain: layout` and `transform: translateZ(0)` to prevent whole-canvas repainting.

4. **Reference Projects & Bench Persistence**:
   - **Full Bench Auto-Save**: Auto-saves bench layouts, net mappings, switch positions, and annotations to both `localStorage` and on-disk `project.json`.
   - **Integrated Reference Projects**: Includes pre-wired 4-bit synchronous binary counter (`Counter`) and 7447 BCD-to-7-segment decoder (`switch_to_seg`).

---

## Workspace Architecture

```text
vhdl-laboratory/
  LICENSE                   <-- MIT License & Copyright Notice (S.M.M.Mahmoodi)
  README.md                 <-- Comprehensive technical documentation & user guide
  run_webapp.bat            <-- One-click Windows launcher (double-click to start)
  run_webapp.sh             <-- One-click Linux & macOS launcher (./run_webapp.sh)
  app.py                    <-- Flask EDA backend (GHDL controller, multi-file compilation, VCD parser)
  board_lab.py              <-- Virtual FPGA board simulation engine, net mapper & batch timeline parser
  index.html                <-- Responsive IDE interface with Project Navigator, Waveforms & Board Lab
  test_suite.py             <-- End-to-end automated test suite (36 verified test cases)
  assets\
    css\app.css             <-- Dark theme stylesheets (VS Code Dark+, Vivado Dark, Monokai Pro)
    css\board_lab.css       <-- High-performance hardware breadboard & component stylesheets
    js\app.js               <-- Application logic, Project Navigator controller, dynamic multi-tab manager
    js\board_lab.js         <-- Board Lab canvas controller, Proteus wiring engine, batch playback scheduler
    js\waveviewer.js        <-- Vector waveform timing engine (dual cursors, value inspector, SVG/PNG export)
    fonts\                  <-- Offline typography (Inter, JetBrains Mono)
    vendor\                 <-- Offline CodeMirror core & VHDL syntax highlighters
  projects\                 <-- Local project storage database (JSON schemas & on-disk VHDL files)
    Counter\                <-- Reference 4-bit binary counter project with live board setup
    n_bit_adder\            <-- Parametric structural adder with component hierarchy
    switch_to_seg\          <-- Complete 7447 BCD-to-7-segment decoder project
  workspace\                <-- Isolated scratchpad for GHDL compilation and VCD generation
  ghdl-mcode-6.0.0-ucrt64\  <-- Bundled native GHDL toolchain in distribution zip (or install via PATH)
```

---

## Core Capabilities & Engineering Features

### 1. Professional Project Navigator (EDA Sources Tree & Hierarchy)
Like modern FPGA/ASIC EDA suites (Vivado / ISE), the left sidebar provides hierarchical project control:
- **Hierarchical Design Sources Tree**: Organizes hardware architecture blocks into an expandable component tree:
  - **`[TOP]` Module Root**: Visually designates the active top-level design module for synthesis and analysis with an expand/collapse toggle.
  - **Sub-Component Hierarchy**: Modules instantiated inside the top-level architecture (e.g. `ha1: half_adder`, `ha2: half_adder`) are dynamically parsed and displayed hierarchically underneath their parent module (`├── inst_name : entity_name (file.vhd)`).
  - Clicking any sub-module node in the hierarchy immediately opens its source file in the editor buffer.
  - Right-clicking any module node provides instant context menu actions.
  - Unreferenced design sources are grouped and displayed cleanly below the main hierarchy.
- **Simulation Sources Group**: Organizes testbench verification benches (e.g. `tb_half_adder.vhd`, `tb_ripple_adder_4bit.vhd`).
  - **`[ACTIVE TB]` Badge**: Visually identifies the target testbench currently selected for elaboration and waveform capture.
- **Right-Click Context Menu**:
  - 🎯 **Set as Top-Level Module**: Mark selected module as top entity.
  - 🧪 **Set as Active Testbench**: Select this testbench for simulation.
  - ⚡ **Simulate This Testbench**: Immediately elaborate and execute simulation for this testbench.
  - ➕ **Generate Testbench for Module...**: Auto-generate an ISE-style testbench skeleton targeting the selected module as DUT with clock generator and stimulus process.
  - 📋 **Copy Component Declaration**: Auto-generate `component <name> is port (...); end component;` directly to the clipboard.
  - ⚡ **Copy Port Map Instantiation**: Auto-generate instance template `U_<name> : <name> port map (...);` directly to the clipboard.
  - ✏️ **Rename File...**: Rename files with optional automatic in-code entity identifier synchronization.
  - 🗑️ **Delete File**: Remove source files from the project safely.
- **Target Testbench Selector**: Dropdown in the top navigation bar (`Target TB: [▼]`) allowing instant switching between multiple verification benches.

### 2. Multi-Tab Code Editor
- **Independent Document Buffers**: Each file retains its own `CodeMirror.Doc` instance, preserving cursor position, scroll state, undo/redo history, and error gutters when switching tabs.
- **Dynamic Tab Strip**: Click any file in the Project Navigator to open it in a tab. Includes unsaved modified indicators (`●`) and tab close (`×`) controls.
- **Multi-File Structural Modeling**: Easily build hierarchical systems:
  $$\text{Half Adder} \longrightarrow \text{Full Adder} \longrightarrow \text{4-Bit Ripple Adder} \longrightarrow \text{Testbenches}$$
- **VHDL Formatter (Shift+Alt+F)**: Cleans and standardizes code indentation and keyword alignment.
- **Built-In Snippets**: Synchronous process (`rising_edge(clk)`), asynchronous reset, combinational process, two-process FSM, clock generator, and stimulus templates.
- **Editor Themes**: VS Code Dark+ (default), One Dark Pro, Cyberpunk Neon (Dark), Monokai Pro, Solarized Dark, Light (Clean), and Solarized Light.
- **Zen Mode**: Distraction-free full-screen coding mode toggled with `Esc` or the Zen button.

### 3. Advanced Vector Waveform Viewer
- **Strictly Positive Timeline**: Time axis strictly begins at $t \ge 0\text{ ns}$. Negative time navigation and scrolling artifacts are prevented.
- **Decoupled SVG & PNG Export**: The signal names column (`NAME_W = 180`) is visually separated with its own background and separator line. Waveform traces never overlap signal names. PNG exports render at 2x Retina resolution with transparent backgrounds.
- **Accurate Contention & Unknown State ('X'/'U'/'W') Rendering**: Whenever a signal experiences bus contention, driver conflict, or uninitialized states (`'X'`, `'U'`, `'W'`), the waveform viewer renders a prominent shaded red hazard box (`#ff4d4f`), red rails, and centered 'X' markers. The real-time value inspector badge immediately highlights in alert red (`.bad-val`).
- **Real-Time Value Inspector**: When measurement cursors are active, live bus values are displayed directly inside the left signal labels column in the selected radix.
- **Clock Edge Navigation Buttons (`|◀` and `▶|`)**: Snap measurement cursors directly to previous or next signal transitions for precise setup/hold and propagation delay calculations.
- **Dual Measurement Cursors**:
  - **Cursor A**: Left-click on any trace.
  - **Cursor B**: Right-click or `Shift + Left-Click`.
  - Calculates time delta ($\Delta t = |t_B - t_A|$) and equivalent operating frequency ($f = 1/\Delta t$).
- **Visual Zebra Striping**: Alternating row backgrounds ensure effortless tracking across wide displays and high signal counts.
- **Per-Signal Radix Formatting**: Switch bus representation between Hexadecimal, Decimal, and Binary on the fly.
- **IEEE-1364 VCD Export & GTKWave Bridge**: One-click download of raw simulation VCD traces (`tb_entity.vcd`) directly from the Waveform Viewer toolbar or menubar (`Simulation -> Download Waveform (.vcd)...`). Enables students to inspect simulations in GTKWave (industry-standard EDA tool) or attach full traces to laboratory reports.

### 4. 100% Offline Standalone Operation
- Zero external internet access or CDN dependencies during simulation and IDE operation.
- Once initial dependencies are installed (`pip install -r requirements.txt`), all editor assets, vector fonts (Inter & JetBrains Mono), simulation engines, and waveform renderers operate completely air-gapped without network connectivity.
- Portable: Runs directly from any folder or USB drive across Windows, Linux, and macOS.

### 5. Board Lab — Proteus-Style Virtual FPGA Bench
- **Free-Place Canvas (Proteus workflow)**: Drag as many components as you like from the left palette onto a dark dot-grid canvas — 1/2/4/8-way DIP switch banks, momentary push buttons, green/red LEDs, large 7-segment display digits, 7447 BCD-to-7-segment decoder ICs, hex LCD readouts, clock generators (1–100 MHz), and VCC/GND power terminals. Move by dragging, delete with ✕ or `Del`.
- **Entity Ports as FPGA Pins**: The active entity renders as an FPGA chip whose pins are *editable terminals* — scalar and vector ports (`sw(7 downto 0)`) are parsed and rendered with full bit-level pin expansion.
- **Proteus Net-Label Architecture**: Every terminal has an editable net label; terminals sharing the **same net label are electrically connected** (standard Proteus net-labeling paradigm). Grouped vector nets and individual scalar bit pins connect cleanly and reliably. `VCC` and `GND` terminals tie input nets to logic '1' and '0'.
- **7447 BCD Decoder IC**: Standalone BCD-to-7-segment decoder chip component with 4-bit BCD input terminals (`A`, `B`, `C`, `D`) and active-low segment output terminals (`a` through `g`), allowing direct modular wiring to 7-segment digits.
- **Drawing Tools & Annotations**: Paint-style interactive drawing of lines (with angle and length drag handles), rectangles, circles, and rich text labels directly onto the schematic canvas with hollow hit-testing for interior component selection.
- **Marquee Multi-Selection & Canvas Pan/Zoom**: Click-and-drag rubberband selection box on empty canvas areas to select, group, and move multiple components simultaneously. Full mouse wheel pan and zoom controls for expansive schematic designs.
- **Real GHDL Simulation, Not Animation**: **Run** generates an exact board testbench around the entity (constant drivers for wired inputs, free-running clock for the clock port, `generic map` with generic-aware widths), compiles and elaborates it with GHDL, simulates clock cycles with `--vcd` and lights LEDs, segments and pin indicators with actual real hardware logic values.
- **Interactive Live Mode & Cycle-Stepping**: Switches and buttons stay clickable while simulating; in **Live mode** clock cycles step automatically and switch flips update the state instantly with fast cached incremental runs.
- **Persistent Bench**: The complete bench configuration — components, positions, terminal net names, switch states, drawn shapes, annotations, and canvas pan/zoom coordinates — auto-saves to `localStorage` on every interaction and is fully restored when reopening the lab.
- **Transparent Board Log**: The exact `ghdl -a / -e / -r` command sequence for each board run is shown in the collapsible log panel.
- Open with the **Board Lab** toolbar button or **F8**; close with **Esc**.


---

## Prerequisites & Installation

1. **Python 3.8+**:
   ```bash
   pip install -r requirements.txt
   ```

2. **GHDL Compiler** (Open-source IEEE VHDL simulator):
   - **Windows**: Download `ghdl-mcode-*-ucrt64.zip` from [GHDL Official Releases](https://github.com/ghdl/ghdl/releases) and extract it into the project directory as `ghdl-mcode-6.0.0-ucrt64\`, or add `ghdl.exe` to your system `PATH`.
   - **Linux (Debian/Ubuntu)**: `sudo apt install ghdl`
   - **macOS**: `brew install ghdl`

---

## Quickstart Guide

1. Double-click the launcher script:
   ```cmd
   run_webapp.bat
   ```
2. The launcher will automatically:
   - Detect and add `ghdl-mcode-6.0.0-ucrt64\bin` to the session `PATH`.
   - Start the local Python Flask web server.
   - Launch your default web browser at `http://127.0.0.1:5000`.

---

## Keyboard Shortcuts

| Shortcut | Action | Description |
| :--- | :--- | :--- |
| <kbd>Alt</kbd> + <kbd>1</kbd> | **Toggle Navigator** | Expand or collapse the Project Navigator sidebar |
| <kbd>Ctrl</kbd> + <kbd>Enter</kbd> or <kbd>F5</kbd> | **Simulate** | Elaborate active testbench, run simulation, and open Waveform Viewer |
| <kbd>Ctrl</kbd> + <kbd>B</kbd> or <kbd>F7</kbd> | **Check Syntax** | Analyze all project design and simulation sources with GHDL |
| <kbd>F8</kbd> | **Board Lab** | Open / close the virtual FPGA board (simulate entity on switches, LEDs, 7-segment) |
| <kbd>Ctrl</kbd> + <kbd>S</kbd> | **Save Project** | Save all open files and project configuration to disk |
| <kbd>Shift</kbd> + <kbd>Alt</kbd> + <kbd>F</kbd> | **Format Code** | Auto-indent and format the active VHDL source buffer |
| <kbd>Ctrl</kbd> + <kbd>/</kbd> | **Toggle Comment** | Comment or uncomment selected lines (`--`) |
| <kbd>Esc</kbd> | **Exit / Close** | Exit Zen Mode or close open modals and dialogs |
| <kbd>Ctrl</kbd> + <kbd>Wheel</kbd> | **Zoom Font** | Dynamically adjust editor font size |
| <kbd>Mouse Wheel</kbd> | **Wave Zoom** | Zoom timing waveforms centered at cursor position |

---

## Dedicated Project Folders, Component Manager & RAR Export

- **Isolated Project Directories**: Every project is saved in its own directory under `projects/<folder>/` with real on-disk `.vhd` files and `project.json`.
- **Project-Grouped Component Manager**: The Component Manager categorizes reusable sub-blocks by project. Linking a component copies its `.vhd` source code directly into the current project folder and adds it to the design hierarchy.
- **Export to WinRAR (.rar) Archive**: Export the entire project as a `.rar` archive containing all `.vhd` files, `project.json`, `run_simulation.bat`, and `README.txt`. Save directly to any custom path on disk (e.g. `D:\Labs\` or Desktop) or download via browser.
- **VHDL Language Standards**: Select between VHDL-2008 (`--std=08`), VHDL-93 (`--std=93c`), VHDL-2002 (`--std=02`), VHDL-2019 (`--std=19`), or VHDL-1987 (`--std=87`).
- **Author & Date Metadata**: Specify custom designer names and track creation/update dates in templates and cards.

---

## In-App Update Patch System

When new updates (bug fixes, features, or course templates) are provided, lightweight update patches (`.zip`) can be installed directly through the interface without re-downloading the entire compiler package:

- Open **Help -> Install Update Patch (.zip)...** (or click the update badge on the Welcome Screen).
- Select or drag and drop the official update `.zip` patch.
- Click **Apply Update & Reload** — files are updated in-place with pre-update backups saved to `_backup_updates/`.
- **100% Student Safe**: Personal projects in `projects/` are strictly protected and never touched or overwritten.

---

## Automated Verification & Test Suite

An end-to-end regression test suite verifies all compiler integrations, multi-file structural workflows, and export pipelines:

```cmd
python test_suite.py
```

### Verified Test Results:
```text
========================================================================
 VHDL Laboratory -- end-to-end test suite
 project root : /path/to/vhdl-laboratory
========================================================================
  [PASS] T1 check_syntax catches invalid VHDL with exact line number
  [PASS] T2 check_syntax passes a valid design with custom filenames
  [PASS] T3 simulate produces valid, time-aligned WaveDrom transitions
  [PASS] T4 simulate with broken design fails cleanly without VCD
  [PASS] T5 simulate with unknown testbench entity fails at elaboration
  [PASS] T6 invalid stop time is rejected
  [PASS] T7 back-to-back simulations are isolated and reproducible
  [PASS] T8 UI + vendor assets served, private files not exposed
  [PASS] T9 project manager save -> list -> load -> delete roundtrip
  [PASS] T10 check_syntax target=tb analyzes design + testbench together
  [PASS] T11 structural VHDL compilation with component dependencies
  [PASS] T12 multi-file project navigator compilation & simulation
  [PASS] T13 check_syntax handles projects with no active testbench gracefully
  [PASS] T14 simulate without testbench returns clean JSON error (no HTTP 500)
  [PASS] T15 directory-based project saves individual on-disk .vhd files & project.json
  [PASS] T16 VHDL standard flag (--std=08 vs --std=93c) passed correctly to GHDL
  [PASS] T17 /api/components categorizes modules by project & supports multiple files
  [PASS] T18 /api/projects/export_rar saves to custom path & downloads valid RAR archive
  [PASS] T19 GHDL report note/warning parsed into infos/warnings (not errors)
  [PASS] T20 Multi-file simulation validates tb_entity against IDENT_RE
  [PASS] T21 Component dependency resolution handles folder projects without design_code
  [PASS] T22 Thread-safe simulation & check_syntax via SIM_LOCK
  [PASS] T23 Advanced waveform viewer features (snap, stats, CSV, maximize, persistence)
  [PASS] T24 Desktop EDA Menubar & Quick-Access Toolbar
  [PASS] T25 VHDL Laboratory branding, Light/Monokai/Solarized themes, templates modal & status display
  [PASS] T26 In-App Update Patch system, safety guards & instructor packager
  [PASS] T27 IEEE-1364 VCD trace download endpoint & GTKWave integration
  [PASS] T28 Parenthesis-aware entity port parser preserves all scalar and vector ports
  [PASS] T29 Board Lab virtual FPGA simulation, thread safety and responsive endpoints
  [PASS] T30 Online GitHub Auto-Update & Proteus-style Board Lab with Vector Breakdown
  [PASS] T31 Board Lab shapes, text annotations, momentary button, and board bench persistence
  [PASS] T32 Board Lab fast incremental simulation, cycle-stepping, and shape delete persistence
------------------------------------------------------------------------
 RESULT: 32/32 tests passed -- 100% VERIFIED
```

> **Note on Test Portability:** Test `T18` verifies RAR archive creation and export. On host systems where WinRAR (`Rar.exe` or `rar`) is not installed (such as Linux/macOS environments), `T18` is gracefully skipped (`[SKIP]`) without breaking the test run.

---

## License & Attribution

This project is licensed under the **MIT License**:

```text
Copyright (c) 2026 S.M.M.Mahmoodi

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

For licenses and attributions of third-party open-source components (CodeMirror, Inter Font, JetBrains Mono Font, and GHDL), see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
