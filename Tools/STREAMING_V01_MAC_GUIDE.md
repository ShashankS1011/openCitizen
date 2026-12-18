# SpaceGame Build v0.1 — Turnkey AWS EC2 (`g4dn.xlarge` Linux Vulkan SM6) to macOS Game Streaming Guide

Stream the packaged **Linux Vulkan SM6** Build v0.1 (`SpaceGame -NoNpcs`) from an AWS EC2 NVIDIA GPU instance (`g4dn.xlarge` Tesla T4 or `g6.*` L4, Ubuntu 24.04) directly to your **macOS laptop** at 1080p60 / 1440p60 with 1:1 raw 3D mouse-look and pay-as-you-go hourly pricing.

---

## 1. Stack Selection & Evaluation of the AWS Cloud Gaming Blog

The AWS Compute Blog article (*"Use Amazon EC2 for cost-efficient cloud gaming with pay-as-you-go pricing"*) recommends pairing **EC2 G4dn/G5 NVIDIA GPU instances** + **persistent EBS volumes** + **stop-when-done / Spot billing** with vendor-neutral streaming software (**Parsec**, **Moonlight**, or **Amazon DCV / NICE DCV**).

For our specific setup — **Ubuntu Linux EC2 host (`g4dn.xlarge` Tesla T4 with NVENC) -> macOS client** playing a **3D FPS + 6-DoF spaceship flight sim** (where raw relative mouse capture, low motion-to-photon latency, and 60 fps frame pacing are mandatory):

| Streaming Stack | Linux Host? | Native macOS Client? | Hardware NVENC (Tesla T4) | 3D FPS / Flight Relative Mouse | End-to-End Latency | Verdict |
| :--- | :---: | :---: | :---: | :--- | :---: | :--- |
| **Sunshine + Moonlight** | **Yes** (Ubuntu 24.04 `.deb`) | **Yes** (Apple Silicon VideoToolbox H.264/HEVC) | **Yes** (Turing NVENC P4, <5 ms encode) | **Flawless 1:1** (`uinput` raw deltas, native pointer lock, zero screen-edge stop) | **~15–25 ms** (us-east-1) | **PRIMARY WINNER** |
| **Amazon DCV** *(formerly NICE DCV)* | **Yes** (Free license on EC2, Ubuntu 24.04 `.deb`) | **Yes** (QUIC UDP + TCP 8443) | **Yes** (NVENC) | **Mixed** — requires manual `Shift+Cmd+F8` toggle; prone to floaty acceleration / SDL2 fullscreen cursor desync | ~30–50 ms | **BACKUP** (great for desktop/UE Editor debugging) |
| **Parsec** | **No** *(Windows host only)* | Yes | N/A | N/A | N/A | **Disqualified** |
| **Steam Remote Play** | Requires Steam client + GUI | Yes | Yes | Good | ~25–40 ms | Unnecessary overhead for standalone UE5 binary |

**Why Sunshine + Moonlight wins for Build v0.1:**
1. **True 1:1 relative mouse-look** for both 1P/3P character aiming and `wyvern_v7` mouse-steered pitch/yaw (Moonlight captures native macOS raw deltas and Sunshine injects them directly via Linux `/dev/uinput`).
2. **Hardware encode + hardware decode**: Tesla T4 Turing NVENC encodes HEVC/H.264 in <5 ms; Apple Silicon Macs decode in hardware at ~2–3 ms with almost zero Mac fan noise or battery drain.
3. **One-click Build v0.1 launcher**: `SpaceGame v0.1 (1080p -NoNpcs)` appears directly as a tile inside Moonlight.

---

## 2. One-Time Mac Client Setup (2 minutes)

Install the native macOS Moonlight client via Homebrew:

```bash
brew install --cask moonlight
```

Open **Moonlight -> Settings (gear icon)** and set:
- **Resolution & FPS**: `1080p` @ `60 FPS` (or `1440p` @ `60 FPS` on fast fiber/Ethernet)
- **Video Bitrate**: `25–35 Mbps` (1080p60) or `40–50 Mbps` (1440p60)
- **Video Codec**: `Prefer HEVC` (Tesla T4 Turing NVENC + Apple Silicon VideoToolbox support HEVC natively — much sharper foliage & space stars than H.264 at the same bitrate!)
- **Video Decoder**: `Automatic` (Hardware VideoToolbox)
- **Capture System Keyboard Shortcuts**: `Only in full-screen` (so `Esc`, `Tab`, `Alt`, etc. pass straight to SpaceGame)
- **Optimize mouse for Remote Desktop instead of games**: **UNCHECKED (OFF!)** — *CRITICAL!* Leaving this checked breaks 3D FPS & spaceship mouse-look; unchecking enables raw relative mouse deltas.
- **Gamepad / Audio**: Stereo audio ON; Bluetooth Xbox/PS5 controllers work out of the box if desired.

---

## 3. One-Time EC2 Host Setup (Ubuntu 24.04 on `g4dn.xlarge` or `g6.*`)

Copy and run our turnkey setup script (`Tools/stream_v01_setup.sh`) on the Ubuntu EC2 GPU instance:

```bash
# From your Mac:
scp -i ~/.ssh/<YOUR_KEY>.pem Tools/stream_v01_setup.sh ubuntu@<EC2-IP>:~/

# On the EC2 instance (add --with-tailscale for zero-open-port WireGuard streaming):
ssh -i ~/.ssh/<YOUR_KEY>.pem ubuntu@<EC2-IP> "bash ~/stream_v01_setup.sh --with-tailscale"
```

What `stream_v01_setup.sh` configures automatically:
- Headless `/etc/X11/xorg.conf` bound to your GPU's exact PCI `BusID` with `AllowEmptyInitialConfiguration` + `Virtual 2560 1440`
- Systemd services (`spacegame-xorg.service` + user `spacegame-session.service`) that auto-start Xorg `:0`, Openbox WM, a virtual PulseAudio null sink (`SpaceGameSink`), and Sunshine NVENC every time the EC2 instance boots
- `/dev/uinput` permissions (`60-sunshine-uinput.rules` + `cap_sys_admin+p`) for 1:1 FPS/flight mouse
- `/usr/local/bin/launch-spacegame-v01.sh` + Moonlight tiles in `~/.config/sunshine/apps.json` pointing to `/mnt/ue58/Builds/SpaceGame_v0.1_Linux/Linux/`

### One-Time Sunshine Pairing (SSH-Tunneled — Never Expose Port `47990`!)

1. Open an SSH local port forward from your Mac to Sunshine's Web UI:
   ```bash
   ssh -N -L 47990:127.0.0.1:47990 -i ~/.ssh/<YOUR_KEY>.pem ubuntu@<EC2-IP>
   ```
2. Open **`https://127.0.0.1:47990`** in Safari/Chrome on your Mac (accept the local self-signed cert) and create your Sunshine admin username & password.
3. Open **Moonlight** on your Mac -> click **Add Host (`+`)** -> enter your EC2 host's **Tailscale IP** (Option 1) or **EC2 Public IP** (Option 2).
4. Click the host icon in Moonlight -> note the **4-digit PIN** -> paste it into Sunshine's **PIN** tab at `https://127.0.0.1:47990/pin`.
5. Close the SSH tunnel (`Ctrl+C`). Pairing persists across EC2 stop/start cycles!

---

## 4. Networking & AWS Security Group (`<YOUR_SG_ID>`) Options

Choose **ONE** of the two transport paths below:

### Option 1 (Recommended): Tailscale Zero-Open-Port WireGuard Mesh
- **Security Group changes required**: **NONE!** Keep `<YOUR_SG_ID>` locked down to SSH `TCP/22` from `<YOUR_IP>/32` only.
- **Setup**:
  1. On Mac: `brew install --cask tailscale` and sign in.
  2. On EC2 (already installed if you passed `--with-tailscale`): `sudo tailscale up` and sign in.
  3. Point Moonlight at the EC2 instance's static `100.x.y.z` Tailscale IP (never changes even when the EC2 public IP changes after Stop/Start!).
- **Latency**: Tailscale establishes a direct encrypted WireGuard UDP peer-to-peer connection (~1–2 ms overhead over raw UDP) with zero exposed gaming ports.

### Option 2: Direct EC2 Security Group Ports (Restricted Strictly to `<MY_IP>/32`)
If you prefer direct UDP without Tailscale, add ingress rules on `<YOUR_SG_ID>` restricted **strictly to your current Mac public IP (`<MY_IP>/32`, NEVER `0.0.0.0/0`)**:

| Protocol | Port Range | Purpose |
| :--- | :--- | :--- |
| **TCP** | `47984`, `47989`, `48010` | Moonlight control, HTTPS pairing API, RTSP session |
| **UDP** | `47998–48000`, `48002`, `48010` | Encrypted NVENC video stream, Opus audio stream, raw mouse/keyboard/gamepad input |

*(Keep TCP `47990` Sunshine Web UI **CLOSED** in the Security Group — always access it over SSH tunnel `ssh -L 47990:127.0.0.1:47990`.)*

---

## 5. Daily Pay-As-You-Go Workflow ("Boot -> Play -> Stop")

### Step 1 — Boot EC2 & Launch
```bash
# Start your EC2 instance (wait ~30s for spacegame-xorg + Sunshine systemd units to come up)
aws --profile claude --region us-east-1 ec2 start-instances --instance-ids <INSTANCE_ID>
```
Open **Moonlight** on your Mac -> click **`SpaceGame-AWS-GPU`** -> click **`SpaceGame v0.1 (1080p -NoNpcs)`**.
- **Toggle fullscreen/exit capture on Mac**: `Ctrl + Option + Shift + Z` (releases mouse to macOS) or `Ctrl + Option + Shift + Q` (disconnects stream).

### Step 2 — Stop EC2 When Done (Zero Compute Billing!)
```bash
aws --profile claude --region us-east-1 ec2 stop-instances --instance-ids <INSTANCE_ID>
```
*(Tip: keep an idle auto-stop cron on the EC2 host or check `aws ec2 describe-instances` before bed so you never leave a GPU running overnight.)*

### Pay-As-You-Go Cost Breakdown (`us-east-1`, `g4dn.xlarge`: 4 vCPU, 16 GB RAM, 16 GB Tesla T4)

| Cost Component | On-Demand | Spot (Persistent + Stop) | Notes |
| :--- | :--- | :--- | :--- |
| **EC2 Compute (while playing)** | **$0.526 / hr** | **~$0.15 – $0.22 / hr** *(~60–70% off)* | Per-second billing; `$0.00/hr` while Stopped! |
| **10 hours / week (~43 hrs/mo)** | ~$22.60 / mo | **~$7.50 – $9.50 / mo** | Compare to $1,500+ desktop GPU PC |
| **Stopped EBS gp3 Storage** | ~$0.08 / GB-month | ~$0.08 / GB-month | e.g., 120 GB gp3 = **~$9.60 / mo** while stopped |
| **AWS Data Egress (25 Mbps)** | ~$0.09 / GB *(after 100 GB/mo free tier)* | ~$0.09 / GB *(after 100 GB/mo free tier)* | 25 Mbps ≈ 11.25 GB/hr (~9 hrs/mo covered by AWS 100 GB free egress tier) |

---

## 6. Troubleshooting (Headless Tesla T4 Vulkan SM6 + 3D Mouse)

1. **Mouse hits an invisible screen edge / stops turning in 1P/3P or cockpit**:
   - In Moonlight macOS Settings, ensure **"Optimize mouse for Remote Desktop instead of games"** is **UNCHECKED**.
   - Press `Ctrl + Option + Shift + Z` twice to re-lock pointer capture, then left-click once inside the SpaceGame viewport (`DefaultInput.ini` uses `CapturePermanently_IncludingInitialMouseDown` + `LockOnCapture`).
   - Verify `/dev/uinput` is writable by `ubuntu`: `ls -l /dev/uinput` should show `group=input` (`0660`) and `groups ubuntu` includes `input`.
2. **Xorg fails to start with `"no screens found"` on Tesla T4**:
   - Inspect `/var/log/Xorg.0.log`: `grep -E "\(EE\)|Screen|PCI" /var/log/Xorg.0.log`.
   - Confirm `BusID` in `/etc/X11/xorg.conf` matches `nvidia-xconfig --query-gpu-info` (note: Xorg uses **decimal**, e.g. `00:1E.0` hex -> `PCI:0:30:0` decimal).
   - If using **NVIDIA GRID / vGPU drivers** instead of standard Ubuntu datacenter drivers, add `Option "ConnectedMonitor" "DFP-0"` under `Section "Device"` in `/etc/X11/xorg.conf` and restart `sudo systemctl restart spacegame-xorg.service`.
3. **Black screen or Vulkan initialization failure**:
   - Verify Vulkan sees the NVIDIA GPU on `:0`: `DISPLAY=:0 vulkaninfo --summary | grep -E "deviceName|driverName"`.
   - Confirm `launch-spacegame-v01.sh` finds `/etc/vulkan/icd.d/nvidia_icd.json` (or `/usr/share/vulkan/icd.d/nvidia_icd.json`) and passes `-vulkan -sm6`.
4. **No game audio in Moonlight**:
   - Confirm `SpaceGameSink` exists and is default: `pactl info | grep "Default Sink"` should report `SpaceGameSink`, and `~/.config/sunshine/sunshine.conf` has `audio_sink = SpaceGameSink.monitor`.
5. **Switching to Backup Option (Amazon DCV)**:
   - If you ever need an enterprise single-port (`TCP+UDP 8443`) fallback for UE5 Editor inspection, install official Ubuntu 24.04 `nice-dcv-server` + `nice-xdcv` from AWS (`https://download.nice-dcv.com/`), download the native macOS **Amazon DCV Client**, connect to `<EC2-IP>:8443`, and toggle **Relative Mouse Mode** via `Shift + Cmd + F8` inside the game.
