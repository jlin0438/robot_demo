# demo

## viper_homecoming_demo
Interbotix ViperX-300 small demo. It can control the arm to pick something up using gesture.

## go2_eday
Unitree Go2 Demo. Currently employs VOSK voice recognition model to parse commands.

### Go2 in Isaac Sim on Windows

On the computer running the voice controller, create the Python environment once from the repo root.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r go2_eday\requirements-windows.txt
```

For local use, run `isaac_sim/start_go2.bat` to open both apps on one PC.

For Tailscale, connect both PCs to the same tailnet and use the updated repo on each.

1. On the desktop, run `isaac_sim/start_sim_only.bat`. When the office scene opens, press **Play**. The listener binds to the desktop's Tailscale IPv4 address on UDP port 5005 and accepts commands from `CoyZenbook`.
2. On the laptop, run `go2_eday/start_controller.bat`. It looks up `DESKTOP-BFV55RM` and starts the voice app. The first run downloads the speech model if needed.
3. Focus the Go2 voice window, hold **Space**, and say “Fido, move forward.” You can also say “move back,” “move left,” “move right,” “turn left,” or “turn right” after “Fido.”

To use different machines, set `GO2_CONTROLLER_IP` on the desktop to the laptop's Tailscale IPv4 address and `GO2_SIM_IP` on the laptop to the desktop's Tailscale IPv4 address. Run `tailscale ip -4` on either machine to see its own address.
