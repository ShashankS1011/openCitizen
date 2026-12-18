# SpaceGame AWS NVIDIA GPU Workstation & UE5 Nanite/Lumen Plan

**Account:** `792066053822` (`--profile claude`, `us-east-1`)  
**Workstation Name:** `spacegame-gpu-workstation`  
**CLI:** `Tools/cloud_gpu.py` (state at `~/.cache/spacegame_cloud_gpu.json`, SSH key `~/.ssh/<YOUR_KEY>.pem`)  
**Hardened Security Group (Provisioned):** `<YOUR_SG_ID>` (`spacegame-gpu-sg`, VPC `<YOUR_VPC_ID>`, TCP/22 locked to `/32`)  
**Verified Base AMI:** `ami-0ba1ac2e319bff082` — `Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04) 20261120` (NVIDIA driver + CUDA pre-installed)

---

## 1. Current Provisioning & AWS GPU Quota Status

During live AWS Service Quota verification across `us-east-1`, `us-east-2`, `us-west-1`, and `us-west-2`, the account currently has **`0` vCPUs** allocated for all EC2 GPU instance families (`G/VT` and `P`):

| Quota Name | Quota Code | Current Value | Requested Value | AWS Support Case | Status |
|---|---|---:|---:|---|---|
| Running On-Demand G and VT instances | `L-DB2E81BA` | `0 vCPUs` | `16 vCPUs` | `179634153400840` | `CASE_OPENED` |
| All G and VT Spot Instance Requests | `L-3819A6DF` | `0 vCPUs` | `16 vCPUs` | `179634154700106` | `CASE_OPENED` |
| Running On-Demand P instances | `L-417A185B` | `0 vCPUs` | — | — | `0 vCPUs` |
| Running On-Demand Standard (`A,C,D,H,I,M,R,T,Z`) | `L-1216C47A` | `256 vCPUs` | — | — | Active |
| All Standard Spot Instance Requests | `L-34B43A08` | `128 vCPUs` | — | — | Active |

> **Historical approval turnaround on this account:** Previous EC2 vCPU quota increases submitted by `user/claude` (`179458842500572`, `179573037600444`, `179573037600514`) were approved in **1.5–4 hours**.

### One-Command Activation Once AWS Approves Either Case
```bash
# 1. Check whether either G/VT quota has flipped from 0 -> 16 vCPUs:
python3 Tools/cloud_gpu.py quota

# 2. Provision hardened g6.4xlarge, install Blender 5.2.1 LTS + Vulkan + auto-shutdown, and run OptiX benchmark:
python3 Tools/cloud_gpu.py provision
```

---

## 2. Target NVIDIA GPU Instance Selection & Live `us-east-1` Pricing

| Instance Type | vCPU / RAM | GPU (Architecture) | Live Spot (`us-east-1`) | On-Demand (`us-east-1`) | Fit for SpaceGame |
|---|---|---|---:|---:|---|
| **`g6.4xlarge`** *(Primary)* | 16 vCPU / 64 GB | **1× NVIDIA L4** (Ada Lovelace, 24 GB VRAM, 3rd-gen RT cores) | **$0.8990–$1.0619/hr** | **$1.3232/hr** | **Best overall:** 64 GB RAM handles UE5 cooking/compiling + Blender 4K/Nanite scenes; Ada RT cores excel at Cycles OptiX & Lumen HWRT. |
| `g6.2xlarge` *(8 vCPU fallback)* | 8 vCPU / 32 GB | 1× NVIDIA L4 (24 GB VRAM) | $0.7571–$0.8627/hr | $0.9776/hr | Same 24 GB L4 GPU as `g6.4xlarge`; sufficient for Blender OptiX, tighter RAM for UE5 C++ builds. |
| `g5.4xlarge` *(Alt 16 vCPU)* | 16 vCPU / 64 GB | 1× NVIDIA A10G (Ampere, 24 GB VRAM, 2nd-gen RT cores) | $0.8074–$0.9858/hr | $1.6240/hr | Slightly faster raw FP32/bandwidth than L4, older Ampere RT cores, cheaper Spot in `us-east-1d/f`. |
| `g5.2xlarge` *(Alt 8 vCPU)* | 8 vCPU / 32 GB | 1× NVIDIA A10G (24 GB VRAM) | $0.8606–$1.0571/hr | $1.2120/hr | Fallback if G6 capacity is tight. |

**Spot Persistence Strategy:** `cloud_gpu.py provision` defaults to **Persistent Spot** with `InstanceInterruptionBehavior=stop` (so the encrypted 120 GB gp3 root EBS volume, installed Blender 5.2.1, shader caches, and `/home/ubuntu/work` persist across stops and Spot interruptions). If only On-Demand G/VT quota is approved first, `--lifecycle auto` automatically selects On-Demand.

**Idle Cost Protection:** `Tools/aws_workstation/bootstrap_gpu.sh` installs a systemd timer (`spacegame-idle-shutdown.timer`, checking every 5 minutes) that cleanly powers off (`InstanceInitiatedShutdownBehavior=stop`, `$0/hr` compute) after **60 minutes** of inactivity—only when no `blender`, `UnrealEditor`, `python3`, `rsync`, or `dcv` sessions are running AND GPU utilization is `<= 5%`.

---

## 3. Hardening, Concurrency & Blender 5.2.1 OptiX Pipeline

### Security Baseline (Enforced by `Tools/cloud_gpu.py provision`)
- **IMDSv2 Required:** `HttpTokens=required`, `HttpEndpoint=enabled`, `HttpPutResponseHopLimit=2` (prevents SSRF credential theft while allowing container workflows).
- **Encrypted EBS Storage:** `120 GB gp3` (`3000 IOPS`, `250 MB/s`, `Encrypted=true`, `DeleteOnTermination=true`) — plenty of room for 4K PBR texture libraries, high-poly hero assets, and UE5 builds (~`$9.60/mo` even when stopped).
- **Strict `/32` Firewall:** Dedicated `<YOUR_SG_ID>` (`spacegame-gpu-sg`) opens **only TCP/22** to the Mac operator's current `/32` public IP (auto-refreshed on `cloud_gpu.py up`).
- **No Secrets in Git:** Runtime state lives at `~/.cache/spacegame_cloud_gpu.json`; SSH key lives at `~/.ssh/<YOUR_KEY>.pem` (`0600`).

### Multi-Agent Concurrency Safety
- `MaxSessions 32` and `MaxStartups 32:30:64` configured in `/etc/ssh/sshd_config.d/99-spacegame-concurrency.conf`.
- `fcntl.flock` on `/tmp/spacegame_cloud_gpu_sync_tools.lock` serializes `Tools/` uploads across 4–8 parallel subagents.
- `rsync` **never** uses `--delete` on shared directories (`Tools/`, `SourceAssets/generated/`), preventing parallel subagents from clobbering sibling outputs.

### Blender 5.2.1 LTS Cycles OptiX/CUDA Benchmark Harness
- **Installer:** `Tools/aws_workstation/bootstrap_gpu.sh` installs official `blender-5.2.1-linux-x64.tar.xz` to `/opt/blender/blender` (`/usr/local/bin/blender`), `vulkan-tools`, `libvulkan1`, `python3-numpy`, `python3-pil`, `rsync`, `zstd`, and required GL/X11 headless libraries.
- **Benchmark Script:** `Tools/aws_workstation/benchmark_optix.py` constructs a **~129k-triangle** procedural sci-fi PBR test scene (displaced hero reactor core + armored ring + glowing plasma conduit + displaced lunar regolith ground + volumetric-style lighting) and renders `1280×720` at `64` samples using Cycles **`OPTIX`** (with OptiX denoiser; automatic `CUDA` fallback), reporting both cold-kernel and warm-frame times.
- **Expected Performance (NVIDIA L4 Ada Lovelace vs `c7i.4xlarge` CPU):** ~1.5–3.5s warm render for 1280×720 64-sample OptiX vs ~35–75s on 16-vCPU CPU (**15–25× speedup**).
- **Live Status:** Pending AWS Support approval of `L-DB2E81BA` / `L-3819A6DF` (`CASE_OPENED`). Run `python3 Tools/cloud_gpu.py benchmark` immediately after `provision` completes.

---

## 4. Unreal Engine 5.8 (Nanite + Lumen + VSM + PCG) on AWS GPU: Wave 2 Architecture

Our local Mac runs Apple Silicon Metal (`SM5` / limited Lumen HWRT & Nanite parity). To get **true SM6 Nanite, Hardware Ray-Traced Lumen, Virtual Shadow Maps (VSM), and PCG** in the cloud on AWS `g6.4xlarge` (NVIDIA L4, 24 GB VRAM), there are two viable paths:

### Option A: Linux Ubuntu 24.04 Vulkan SM6 (`spacegame-gpu-workstation`, same instance)
- **What works natively:**
  - `bootstrap_gpu.sh` verifies `nvidia-smi` and `vulkaninfo --summary` with the NVIDIA Vulkan 1.3 ICD (`/usr/share/vulkan/icd.d/nvidia_icd.json` or `/etc/vulkan/icd.d/nvidia_icd.json`), exposing `VK_KHR_shader_atomic_int64`, `VK_KHR_ray_tracing_pipeline`, and `VK_KHR_ray_query` required by UE5 Vulkan SM6 (`DefaultGraphicsRHI_Vulkan`, `r.Shaders.RequireSM6=1`, `r.Lumen.HardwareRayTracing=1`).
  - **Headless Automation & Movie Render Queue (MRQ):** `UnrealEditor-Cmd` can cook, run Python asset import/validation scripts, build HLODs/PCG, and render high-res Nanite+Lumen verification frames via offscreen Vulkan (`-RenderOffScreen -vulkan -sm6`) without a physical monitor.
  - **Optional Interactive GUI:** Install **Amazon DCV Server** (free license on AWS EC2) + virtual Xorg config on the NVIDIA L4 (`nvidia-xconfig --allow-empty-initial-configuration`), open TCP/UDP `8443` locked strictly to Mac `/32` (or tunnel via SSH `-L 8443:localhost:8443` with zero new firewall ports!).
- **Trade-offs / Risks:**
  - Epic distributes Linux UE5 editor binaries via Epic Games Linux archive (or GitHub source build ~45–60 min on 16 vCPUs + ~180 GB disk, so expand EBS to **300 GB gp3** before installing UE5).
  - Occasional Linux Vulkan SM6 shader/driver quirks compared to Windows DX12 (e.g., certain Nanite tessellation / MegaLights edge cases lag Windows DX12 parity).

### Option B: Windows Server 2022/2025 `g6.4xlarge` DX12 SM6 + Amazon DCV *(Recommended for Interactive UE5.8)*
- **Why this is the cleanest UE5.8 path:**
  - Launch the official **AWS Marketplace NVIDIA RTX Virtual Workstation (WinServer 2022) / Amazon DCV** AMI on `g6.4xlarge` (includes **NVIDIA GRID/RTX vWS driver** + pre-configured **Amazon DCV** + full DirectX 12 Ultimate SM6.6).
  - **Zero RHI parity risk:** Native **DX12 SM6**, full **Nanite (including Nanite Foliage/Tessellation)**, **Lumen Hardware Ray Tracing**, **Virtual Shadow Maps (VSM)**, **PCG**, and **Epic Games Launcher / Fab** out of the box (no 1-hour Linux source compile).
  - **4K 60fps Remote Viewport:** Connect from Mac using the native macOS **Amazon DCV Client** over **SSH-tunneled port 8443** (or SG TCP/UDP 8443 restricted to Mac `/32`) for near-local viewport responsiveness.
  - **Cost:** `g6.4xlarge` Windows On-Demand is ~$2.06/hr (~$1.32 Linux + ~$0.74 Windows license), or ~$1.45/hr Spot; with the same 60-minute idle auto-shutdown (Windows Task Scheduler + `nvidia-smi` / DCV session check), 2 hours/day costs ~$4/day.
- **Storage Recommendation:** `300 GB gp3` encrypted EBS (`500 MB/s` throughput, `4000 IOPS`) to comfortably hold UE 5.8 (~70 GB), SpaceGame project + DDC (~80 GB), and 4K PBR / Quixel libraries.

### Recommended Phased Rollout for Wave 2
1. **Immediate (as soon as `L-DB2E81BA` / `L-3819A6DF` approves):** Run `python3 Tools/cloud_gpu.py provision` to bring up our **Ubuntu 24.04 `g6.4xlarge` Linux GPU Workstation** (`spacegame-gpu-workstation`) for **10–25× faster Blender 5.2.1 Cycles OptiX** asset production & turntable renders, and verify `vulkaninfo --summary` confirms NVIDIA Vulkan 1.3 SM6 extensions (`VK_KHR_shader_atomic_int64`, `VK_KHR_ray_query`).
2. **Wave 2A (Automated UE5 Headless Verification):** Add a 250 GB gp3 data volume (`/mnt/ue5`) to `spacegame-gpu-workstation` for headless UE5 Linux Vulkan SM6 `UnrealEditor-Cmd` cooking, PCG generation, and automated Nanite/Lumen screenshot regression renders triggered from `Tools/cloud_gpu.py`.
3. **Wave 2B (Interactive UE5.8 DX12 Viewport):** Once we want interactive level lighting, Sequencer, and live Nanite/Lumen look-dev on Mac, spin up a companion **Windows Server `g6.4xlarge` DX12 SM6 + Amazon DCV** instance (requires 32 vCPU quota if run simultaneously with the Linux box, or stop the Linux box first to stay within 16 vCPUs).

---

## 5. Immediate Fallback While Waiting for AWS GPU Quota Approval

Until AWS Support approves `179634153400840` or `179634154700106`:
1. **Existing CPU Blender Worker (`Tools/cloud_blender.py`):** `i-068d0fa512144cf6a` (`c7i.4xlarge`, 16 vCPU, 32 GB RAM, Blender 5.2.1 pre-installed) is already provisioned and ready (`python3 Tools/cloud_blender.py up`).
2. **Optional High-Core CPU Burst (within existing 128 vCPU Standard Spot quota):** `c7a.24xlarge` (96 physical AMD EPYC Genoa AVX-512 cores, 192 GB RAM) is currently **`$1.2243/hr` Spot** in `us-east-1f` (~6× faster than `c7i.4xlarge` for Cycles CPU + OpenImageDenoise if needed before GPU quota clears).
