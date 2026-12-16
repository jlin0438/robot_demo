"""Launch the Go2 voice UI with its UDP sender targeting local Isaac Sim."""

import main


if __name__ == "__main__":
    main.JETSON_IP = "127.0.0.1"
    main.JETSON_PORT = 5005
    main.CAMERA_ENABLED = False
    main.control_mode = "VOICE"
    print(f"[SIM] Sending voice commands to {main.JETSON_IP}:{main.JETSON_PORT}")
    main.main()
