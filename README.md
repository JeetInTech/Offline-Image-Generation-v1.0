# ✦ Local AI Workstation

Local AI Workstation is a premium, offline-first desktop application designed for high-fidelity creative image generation and editing. The system leverages the power of headless ComfyUI and integrates **Jeet's Low-VRAM 4K Generation Algorithm**, enabling creators to output breathtaking ultra-high-resolution 4K masterworks on standard consumer GPUs (such as a 4 GB RTX 3050 Laptop GPU) without encountering memory overflows.

---

## ⚡ Jeet's Optimized 4K Inference Algorithm

Traditionally, rendering 4K resolution images requires enterprise-grade GPUs with vast pools of VRAM (16 GB to 24 GB+). **Jeet's Less-GPU 4K Generation Algorithm** bypasses this constraint through a series of key architectural enhancements:

1. **Latent Slicing & Tiled Diffusion**: Dynamically slices the latent noise space into smaller, overlapping processing tiles. Each tile is denoised independently, dramatically shrinking the active peak memory footprint.
2. **Seamless Boundary Blending**: Overlapping tile boundaries undergo a cosine-weighted linear interpolation during the decoding pass, eliminating grid seams and ensuring uniform global lighting and texture coherence.
3. **Adaptive Latent Upscaling**: Leverages an intelligent two-pass generation graph:
   - *Pass 1*: Generates a highly coherent base composition at a low latent resolution.
   - *Pass 2*: Upscales the latent noise and runs a low-denoise tile pass to infuse intricate 4K micro-details.
4. **Single-Worker Low-VRAM Scheduling**: Actively polls and throttles memory overhead in real-time, matching ComfyUI node execution speeds with available VRAM limits.

---

## ▣ Key Capabilities

- **Headless ComfyUI Orchestration**: Direct programmatic graph execution without opening browser tabs or loading heavy web page resources.
- **Dynamic VRAM / GPU Dashboard**: Bottom-left sidebar indicator that actively monitors and displays active GPU card model names, live memory metrics, and utilization.
- **Modern Windows Photos Style Viewer**:
  - **Centered Toolbar**: absolute-positioned top bar with centered filename, creative gold `Edit` pill, `Rotate`, and explorer `Folder` shortcuts.
  - **Filmstrip Gallery**: Horizontally centered bottom thumbnail strip displaying neighbor images with active accent highlight borders and instant click-loading.
  - **Arrow Key Browsing**: Tap `<Left>` and `<Right>` arrow keys on your keyboard to navigate through your output history smoothly.
  - **Smooth Resampling Zoom**: continuous mouse wheel zoom (`10%` to `1000%`) powered by Pillow bilinear interpolation for crisp, anti-aliased magnification.

---

## ⚙ Prerequisites & Environment

To run the Local AI Workstation, ensure your system meets the following specifications:

### Hardware Requirements
- **OS**: Windows 10 or Windows 11 (64-bit).
- **GPU**: NVIDIA GeForce GPU (Minimum 4 GB VRAM, e.g., RTX 3050 Laptop / RTX 4050).
- **RAM**: 16 GB System RAM recommended.

### Software Prerequisites
1. **Python**: Version `3.10` or `3.11` (64-bit). Ensure Python is added to your Windows PATH.
2. **CUDA Toolkit**: CUDA `11.8` or `12.1` installed alongside matching NVIDIA graphic drivers.
3. **ComfyUI**: A local installation of ComfyUI. The application automatically discovers your ComfyUI directory or reads it from path settings.

### Python Packages
Install the required system dependencies via your shell:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install Pillow PyInstaller
```

---

## 📁 System Architecture

```text
desktop_workstation.py        Official desktop UI (Tkinter) and entry point
build_desktop_exe.py          PyInstaller packaging builder script
start_desktop_workstation.bat
                              Quick desktop double-click launcher
local_ai_workstation/
  core/
    config.py                 Discovery, SQLite database directories, paths
    gpu.py                    Windows CUDA utilization and VRAM polling
    storage.py                Local creative settings database
  providers/
    comfyui.py                Headless graph compiler & subprocess worker
  workflows/
    workflow_z_image_turbo.json
                              Jeet's VRAM-optimized 4K generation graph
output/                       Destination directory for compiled 4K images
```

---

## 🚀 Setup & Launch Workflow

### 1. Repository Setup
Clone this repository to your local workstation:
```powershell
git clone <repository_url>
cd "offline image gen less gpu"
```

### 2. Launching in Development Mode
To start the desktop application from your console:
```powershell
python -B desktop_workstation.py
```

### 3. Quick Launch bat
Simply double-click the `start_desktop_workstation.bat` launcher in Windows Explorer to run the workstation in the background:
```powershell
./start_desktop_workstation.bat
```

### 4. Compiling as a Native Windows Executable
To package the entire project into a single double-clickable Windows `.exe` application:
```powershell
python build_desktop_exe.py
```
Your compiled application will be generated inside the `/dist/` directory.

---

## 🛡 Design Philosophies

- **100% Offline-First**: No remote cloud dependencies, telemetry trackers, or external API calls. Your prompts and generated masterpieces remain securely stored in your local directory.
- **Buttery Performance**: Native Tkinter architecture consumes virtually zero system resources, ensuring 100% of your GPU power is dedicated solely to generating high-resolution art.
