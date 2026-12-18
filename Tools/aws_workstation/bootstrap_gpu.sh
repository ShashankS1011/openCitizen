#!/usr/bin/env bash
# Idempotent bootstrap script for SpaceGame AWS NVIDIA GPU Workstation.
# Target OS: AWS Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04 LTS, x86_64)
#
# Installs & verifies:
#   - High-concurrency sshd (MaxSessions 32, MaxStartups 32:30:64)
#   - NVIDIA driver & GPU verification (nvidia-smi)
#   - Vulkan tools & NVIDIA Vulkan ICD check (UE5 Vulkan SM6 readiness)
#   - Blender 5.2.1 LTS (/opt/blender/blender -> /usr/local/bin/blender)
#   - Python imaging/math stack (numpy, pillow) + rsync + zstd + X11/GL runtime libs
#   - 60-minute idle auto-shutdown systemd timer (stops EC2 instance; $0/hr compute)

set -euo pipefail

BLENDER_VERSION="5.2.1"
BLENDER_SERIES="Blender5.2"
BLENDER_TARBALL="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_URL="https://download.blender.org/release/${BLENDER_SERIES}/${BLENDER_TARBALL}"
IDLE_TIMEOUT_SECONDS="${IDLE_TIMEOUT_SECONDS:-3600}"

echo "=== [1/7] Configuring SSH concurrency (MaxSessions 32) ==="
sudo tee /etc/ssh/sshd_config.d/99-spacegame-concurrency.conf >/dev/null <<'EOF'
# Allow 4-8+ concurrent SpaceGame subagents & multiplexed rsync/ssh jobs
MaxSessions 32
MaxStartups 32:30:64
ClientAliveInterval 30
ClientAliveCountMax 6
EOF
sudo sshd -t
sudo systemctl reload ssh || sudo systemctl restart ssh

echo "=== [2/7] Installing system packages, Vulkan tools & Blender runtime libs ==="
export DEBIAN_FRONTEND=noninteractive
sudo apt-get update -qq
sudo apt-get install -y -qq \
    curl \
    xz-utils \
    rsync \
    zstd \
    jq \
    python3-numpy \
    python3-pil \
    vulkan-tools \
    libvulkan1 \
    libegl1 \
    libgl1 \
    libxrender1 \
    libxi6 \
    libxxf86vm1 \
    libxfixes3 \
    libxkbcommon0 \
    libsm6 \
    libx11-6 \
    libxcursor1 \
    libxinerama1 \
    libxrandr2 \
    libgomp1

echo "=== [3/7] Verifying NVIDIA GPU & Driver ==="
if ! command -v nvidia-smi >/dev/null 2>&1; then
    echo "ERROR: nvidia-smi not found! Ensure you launched an NVIDIA DLAMI or install nvidia-driver-550+." >&2
    exit 1
fi
nvidia-smi
GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -n 1)
GPU_VRAM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader | head -n 1)
DRIVER_VER=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -n 1)
echo "Detected GPU: ${GPU_NAME} (${GPU_VRAM}), Driver: ${DRIVER_VER}"

echo "=== [4/7] Verifying NVIDIA Vulkan ICD (UE5 Vulkan SM6 readiness) ==="
# Ensure NVIDIA Vulkan ICD JSON exists if the driver libraries are present
if [ ! -f /usr/share/vulkan/icd.d/nvidia_icd.json ] && [ ! -f /etc/vulkan/icd.d/nvidia_icd.json ]; then
    echo "Creating /etc/vulkan/icd.d/nvidia_icd.json..."
    sudo mkdir -p /etc/vulkan/icd.d
    sudo tee /etc/vulkan/icd.d/nvidia_icd.json >/dev/null <<'EOF'
{
    "file_format_version" : "1.0.0",
    "ICD": {
        "library_path": "libGLX_nvidia.so.0",
        "api_version" : "1.3.277"
    }
}
EOF
fi
vulkaninfo --summary || echo "WARNING: vulkaninfo returned non-zero (check NVIDIA Vulkan ICD / headless display)."

echo "=== [5/7] Installing Blender ${BLENDER_VERSION} LTS ==="
INSTALLED_VER=""
if [ -x /opt/blender/blender ]; then
    INSTALLED_VER=$(/opt/blender/blender --version 2>/dev/null | head -n 1 | awk '{print $2}' || true)
fi

if [ "${INSTALLED_VER}" = "${BLENDER_VERSION}" ]; then
    echo "Blender ${BLENDER_VERSION} already installed at /opt/blender/blender."
else
    TMP_DIR=$(mktemp -d)
    trap 'rm -rf "${TMP_DIR}"' EXIT
    echo "Downloading Blender ${BLENDER_VERSION}..."
    DOWNLOADED=0
    for CANDIDATE_URL in \
        "https://mirrors.ocf.berkeley.edu/blender/release/${BLENDER_SERIES}/${BLENDER_TARBALL}" \
        "https://ftp.nluug.nl/pub/graphics/blender/release/${BLENDER_SERIES}/${BLENDER_TARBALL}" \
        "${BLENDER_URL}"; do
        echo "  trying ${CANDIDATE_URL}..."
        if curl -fL -A "Mozilla/5.0 (X11; Linux x86_64)" --retry 2 --retry-delay 2 -o "${TMP_DIR}/${BLENDER_TARBALL}" "${CANDIDATE_URL}"; then
            DOWNLOADED=1
            break
        fi
    done
    if [ "${DOWNLOADED}" -ne 1 ]; then
        echo "ERROR: Failed to download Blender ${BLENDER_VERSION} from all mirrors." >&2
        exit 1
    fi
    echo "Extracting Blender ${BLENDER_VERSION}..."
    tar -xf "${TMP_DIR}/${BLENDER_TARBALL}" -C "${TMP_DIR}"
    sudo rm -rf /opt/blender
    sudo mv "${TMP_DIR}/blender-${BLENDER_VERSION}-linux-x64" /opt/blender
    sudo ln -sf /opt/blender/blender /usr/local/bin/blender
fi
blender --version | head -n 2

echo "=== [6/7] Installing 60-minute idle auto-shutdown systemd timer ==="
sudo tee /usr/local/sbin/spacegame-idle-shutdown.sh >/dev/null <<EOF
#!/usr/bin/env bash
set -euo pipefail

IDLE_LIMIT=${IDLE_TIMEOUT_SECONDS}
TS_FILE="/tmp/last_job_ts"

# Initialize timestamp file on fresh boot so we get a full grace window
if [ ! -f "\${TS_FILE}" ]; then
    touch "\${TS_FILE}"
    exit 0
fi

# Never shut down if any active render/build/sync/UE5 process is running
if pgrep -x blender >/dev/null 2>&1 || \
   pgrep -f UnrealEditor >/dev/null 2>&1 || \
   pgrep -u ubuntu -x python3 >/dev/null 2>&1 || \
   pgrep -x rsync >/dev/null 2>&1; then
    touch "\${TS_FILE}"
    exit 0
fi

# Never shut down if an active Amazon DCV interactive session exists
if command -v dcv >/dev/null 2>&1; then
    if [ "\$(dcv list-sessions 2>/dev/null | wc -l)" -gt 0 ]; then
        touch "\${TS_FILE}"
        exit 0
    fi
fi

# Never shut down if GPU utilization is above 5%
if command -v nvidia-smi >/dev/null 2>&1; then
    GPU_UTIL=\$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits 2>/dev/null | awk '{if (\$1+0 > max) max=\$1+0} END {print max+0}')
    if [ "\${GPU_UTIL}" -gt 5 ]; then
        touch "\${TS_FILE}"
        exit 0
    fi
fi

NOW=\$(date +%s)
LAST=\$(stat -c %Y "\${TS_FILE}")
AGE=\$((NOW - LAST))

if [ "\${AGE}" -ge "\${IDLE_LIMIT}" ]; then
    logger -t spacegame-idle-shutdown "Idle for \${AGE}s (>= \${IDLE_LIMIT}s); powering off EC2 instance cleanly."
    systemctl poweroff
fi
EOF
sudo chmod 0755 /usr/local/sbin/spacegame-idle-shutdown.sh

sudo tee /etc/systemd/system/spacegame-idle-shutdown.service >/dev/null <<'EOF'
[Unit]
Description=SpaceGame GPU Workstation Idle Auto-Shutdown Check

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/spacegame-idle-shutdown.sh
EOF

sudo tee /etc/systemd/system/spacegame-idle-shutdown.timer >/dev/null <<'EOF'
[Unit]
Description=Run SpaceGame GPU idle auto-shutdown check every 5 minutes

[Timer]
OnBootSec=10min
OnUnitActiveSec=5min
Unit=spacegame-idle-shutdown.service

[Install]
WantedBy=timers.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now spacegame-idle-shutdown.timer
touch /tmp/last_job_ts

echo "=== [7/7] Preparing workspace /home/ubuntu/work ==="
mkdir -p /home/ubuntu/work
chown -R ubuntu:ubuntu /home/ubuntu/work

echo "=== BOOTSTRAP COMPLETE ==="
echo "GPU      : ${GPU_NAME} (${GPU_VRAM})"
echo "Driver   : ${DRIVER_VER}"
echo "Blender  : $(blender --version | head -n 1)"
echo "Timer    : $(systemctl is-active spacegame-idle-shutdown.timer)"
