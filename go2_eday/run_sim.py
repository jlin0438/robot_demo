"""Launch the Go2 voice UI with its UDP sender targeting Isaac Sim."""

import argparse
from ipaddress import IPv4Address


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", type=IPv4Address, default="127.0.0.1", help="Simulation PC IPv4 address")
    args = parser.parse_args()

    import main

    main.JETSON_IP = str(args.host)
    main.JETSON_PORT = 5005
    main.CAMERA_ENABLED = False
    main.control_mode = "VOICE"
    print(f"[SIM] Sending voice commands to {main.JETSON_IP}:{main.JETSON_PORT}")
    main.main()
