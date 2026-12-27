# L.A.P · Learning Adaptive Personality

A voice assistant for a Hyprland desktop. Ask L.A.P to move between workspaces, find an existing window, adjust brightness or explain selected text. The desktop HUD shows a small conversation orb and the current microphone state.

**Platform** · Arch Linux, Hyprland with Lua configuration, HyDE, Wayland, PipeWire and systemd user services. Developed on a ThinkPad T495. Other hardware and desktop environments may need adjustments.

## Try a conversation

Click **READY** on the desktop, wait for the microphone, say **Hey Lap** and pause for the listening chime.

| Say | What happens |
| --- | --- |
| Chrome | L.A.P asks which workspace to use |
| Seven | Opens or focuses Chrome on workspace 7 |
| Screenshot key | Looks up the active Hyprland shortcut |
| Light 40 and sound 25 | Adjusts brightness and volume |
| Explain this | Starts a region selector for English OCR |
| பேட்டரி எவ்வளவு | Reports the battery level in Tamil |
| Thanks | Ends the conversation |

See the [voice command guide](src/commands.txt) for routines, media controls, reminders and more. Tamil support includes a small command vocabulary and a separate speaking voice.

## Privacy and safety

Wake detection and speaker matching run locally. With Groq configured, command audio and general questions go to Groq. Follow-up audio can be sent before speaker verification. Use the local configuration if you want to keep speech on the laptop.

After the first verified command, anyone within microphone range can issue ordinary follow-ups until the conversation ends or goes idle for 60 seconds. Speaker matching can make mistakes. Closing an app requires verification and sends a close request immediately. Power down and reboot require confirmation. Locking is immediate. Review the [desktop actions](src/devices.py) before enabling the service.

## Set up a development copy

The repository contains the source, desktop scripts, service definitions and tests. Supply the models separately. The runtime still uses the original internal directory and service names, `jarvis` and `jarvis-wake.service`.

1. Install Python 3.12, uv, system Python with PyGObject, GTK 3, GTK Layer Shell and Pycairo. The desktop tools use Hyprland, WirePlumber, PipeWire Pulse, pactl, wl-clipboard, brightnessctl, playerctl, BlueZ, NetworkManager, grim, slurp and HyDE helpers. FFmpeg is used in audio tests. OCR requires Tesseract. Local chat uses Ollama with `qwen2.5:0.5b`.
2. From the repository root, create the environment and generate the sound effects.

   ```sh
   uv venv --python 3.12 src/env
   uv pip install --python src/env/bin/python -r requirements.txt
   src/env/bin/python src/wake_chime.py
   ```

3. Place these assets under `src/`. Check the original providers' terms before downloading or redistributing them.

   | Path | Asset |
   | --- | --- |
   | `voice-upgrade/vosk-model-small-en-in-0.4/` | Vosk Indian English model |
   | `voice-upgrade/vad.onnx` | Silero voice activity detector for sherpa-onnx |
   | `voice-upgrade/speaker.onnx` | 3D-Speaker CAMPPlus English VoxCeleb 16 kHz, 512 dimensions, sherpa-onnx format |
   | `voice-upgrade/whisper/` | Multilingual Faster-Whisper CTranslate2 directory with tokenizer and vocabulary |
   | `en_US-lessac-medium.onnx` and `.onnx.json` | Piper English voice and matching config |
   | `tamil/rasa.onnx` and `tamil/rasa.onnx.json` | Piper Tamil Rasa female medium voice and matching config |
   | `eng.traineddata` | Tesseract English data |

4. In a running Hyprland session, check the CLI and run the local test suite. The tests use the installed launcher list and some expect specific apps and keybindings.

   ```sh
   src/env/bin/python src/assistant.py --commands
   bash src/test_local_suite.sh
   ```

5. For a fresh desktop installation, link the source and helpers into the expected paths. Check for existing files first. These commands stop on a conflict. Keep the checkout in place.

   ```sh
   (
     set -eu
     mkdir -p ~/.local/share ~/.local/bin ~/.config/systemd/user
     ln -sT "$PWD/src" ~/.local/share/jarvis
     for f in desktop/*; do
       [ -f "$f" ] && ln -sT "$PWD/$f" "$HOME/.local/bin/${f##*/}"
     done
     for f in systemd/*; do
       ln -sT "$PWD/$f" "$HOME/.config/systemd/user/${f##*/}"
     done
     systemctl --user daemon-reload
   )
   ```

6. Enroll with `~/.local/bin/lap --enroll` in a quiet room. Run `~/.local/bin/desktop-hud` and click **READY** to start the listener. To start the listener directly, run `systemctl --user start jarvis-wake.service`. Stop it with `systemctl --user stop jarvis-wake.service`. Optional cloud configuration uses `lap --online setup`.

7. Review [the optional Hyprland fragment](hypr/lap.lua) before merging it into your Lua configuration. It starts the HUD and desktop menu, animates new workspaces and registers three- and four-finger gestures. Check for conflicts with your existing gestures first.

## Development

- [Voice loop](src/wake.py) · wake phrases, speaker checks and follow-ups
- [Command routing](src/sequence.py) · local commands and multi-step validation
- [Window controls](src/window_control.py) · minimize, restore and close
- [Desktop UI](desktop/) · HUD, orb, recovery panel, bubbles and radial menu
- [Session supervisor](src/wake_session.py) · microphone lifecycle and lock state

The project excludes credentials, enrolled voiceprints, recordings, personal databases, launcher inventories, model weights and virtual environments. No license has been selected for this repository.
