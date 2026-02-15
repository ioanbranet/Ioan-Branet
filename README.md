# IOS-XR BGP ORR Automation (Jinja2 + Robot Framework)

This repository contains a simple automation workflow to:

1. Render IOS-XR BGP configuration with ORR groups using **Jinja2**
2. Deploy the rendered config to an IOS-XR device
3. Run **post-checks** using **Robot Framework**

## Project layout

```text
.
|-- templates/
|   `-- iosxr_bgp_orr.j2
|-- vars/
|   `-- iosxr_bgp_orr.yml
|-- scripts/
|   `-- render_iosxr_bgp_orr.py
|-- robot/
|   |-- libraries/
|   |   `-- iosxr_bgp_orr_keywords.py
|   `-- tests/
|       `-- iosxr_bgp_orr.robot
|-- mock_outputs/
|   |-- show_bgp_ipv4_unicast_summary.txt
|   `-- show_running_config_router_bgp.txt
`-- requirements.txt
```

## Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Render IOS-XR BGP ORR config (Jinja2)

```bash
python3 scripts/render_iosxr_bgp_orr.py \
  --vars vars/iosxr_bgp_orr.yml \
  --template templates/iosxr_bgp_orr.j2 \
  --output output/iosxr_bgp_orr.cfg \
  --print-config
```

## Run Robot automation (deploy + post-check)

By default, the Robot suite runs in `DRY_RUN=True` mode and uses mock show-command outputs for post-checks.

```bash
robot robot/tests/iosxr_bgp_orr.robot
```

### Live device execution

For a real IOS-XR device:

1. Update `vars/iosxr_bgp_orr.yml` with real device/IP/BGP values.
2. Run Robot with a runtime override:
   - `python3 -m robot -v DRY_RUN:False robot/tests/iosxr_bgp_orr.robot`
3. Ensure SSH connectivity is available.
4. If using password auth, install `sshpass` or prefer SSH keys.

## What gets validated in post-checks

- The expected BGP neighbor appears and is not in a failed state (Idle/Active/Connect/OpenSent/OpenConfirm).
- The expected ORR group exists in `show running-config router bgp` output.
