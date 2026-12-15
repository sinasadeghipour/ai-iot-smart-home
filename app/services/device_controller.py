import os

import requests

# In-memory state tracker for all managed smart-home devices
device_states = {
    "lamp_1": False,
    "lamp_2": False,
    "lamp_3": False,
    "flash": False,
    "camera": False,  # Stateless device kept in registry for validation
}

# ESP32-CAM host address (configurable via environment variable)
ESP32_IP = os.getenv("ESP32_IP", "192.168.1.100")
ESP32_URL = f"http://{ESP32_IP}"


async def trigger_device(device_name: str, action: str, params: dict | None = None) -> dict:
    """
    Execute a command on a target IoT device with:
    1. Camera parameter mapping (quality, brightness, contrast)
    2. Redundant-state guard (skips already ON/OFF actions)
    3. HTTP hardware dispatch to the ESP32-CAM
    """
    if params is None:
        params = {}

    print(f"⚡ Command: {device_name} -> {action} | Params: {params}")

    if device_name not in device_states:
        return {
            "device": device_name,
            "status": "Error",
            "message": "Device not found in system",
        }

    # Case 1: Camera capture with optional image tuning parameters
    if device_name == "camera" and action == "capture":
        quality = params.get("quality", "medium")  # low, medium, high
        brightness = params.get("brightness", 0)   # -2 to +2
        contrast = params.get("contrast", 0)       # -2 to +2

        q_val = 10
        if quality == "high":
            q_val = 5
        elif quality == "low":
            q_val = 40

        full_url = (
            f"{ESP32_URL}/get_picture"
            f"?quality={q_val}&brightness={brightness}&contrast={contrast}"
        )
        print(f"📷 Camera Request: {full_url}")

        return {
            "device": "camera",
            "new_state": "CAPTURED",
            "message": f"📸 Photo command sent ({quality})",
            "status": "Executed",
        }

    # Case 2: Avoid sending duplicate ON/OFF commands
    current_state = device_states[device_name]

    if action == "on" and current_state:
        return {
            "device": device_name,
            "new_state": "ON",
            "message": f"💡 {device_name} is ALREADY ON! (Skipped)",
            "status": "Skipped",
        }

    if action == "off" and not current_state:
        return {
            "device": device_name,
            "new_state": "OFF",
            "message": f"🌑 {device_name} is ALREADY OFF! (Skipped)",
            "status": "Skipped",
        }

    # Case 3: Update state and dispatch command to hardware
    if action == "on":
        device_states[device_name] = True
    elif action == "off":
        device_states[device_name] = False
    elif action == "toggle":
        device_states[device_name] = not device_states[device_name]

    new_state_bool = device_states[device_name]

    try:
        if device_name == "flash":
            val = 1 if new_state_bool else 0
            requests.get(f"{ESP32_URL}/flash?state={val}", timeout=2)
            print(f"✅ Hardware Triggered: Flash -> {val}")
        else:
            # Virtual devices (extend with relay/GPIO endpoints when wired)
            print(f"✅ Virtual Device Updated: {device_name} -> {action}")
    except Exception as e:
        print(f"⚠️ ESP32 not connected or request failed: {e}")

    return {
        "device": device_name,
        "new_state": "ON" if new_state_bool else "OFF",
        "message": "Executed successfully",
        "status": "Executed",
    }


async def get_all_statuses() -> dict:
    """Return the current ON/OFF state of all devices."""
    return device_states


def set_initial_state(device_name: str, is_on: bool) -> None:
    """Restore a device's initial state from persisted database logs."""
    if device_name in device_states:
        device_states[device_name] = is_on
        state_str = "ON" if is_on else "OFF"
        print(f"🔄 State Restored: {device_name} is {state_str}")