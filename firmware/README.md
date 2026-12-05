# Firmware (ESPHome)

| File | What |
|---|---|
| `common.yaml` | Everything the lights share |
| `nightlight.yaml` | Night light, plus a fallback schedule for when the broker is unreachable |
| `chores.yaml` | Chore light. Copy it and change `name` for more lights |
| `secrets.yaml.example` | Copy to `secrets.yaml` and fill in |

```
pip install esphome==2026.11.2
cd firmware
cp secrets.yaml.example secrets.yaml      # then edit it
esphome run nightlight.yaml               # first time: micro-USB, later: over WiFi
```

If flashing over USB doesn't start, hold BOOT while it connects.

Both configs compile with ESPHome 2026.11.2. They use options that older versions lack: `channel_colors` and `power_estimation`.

**Schedule:** the night light's fallback times are set in `nightlight.yaml` (`sleep_from`, `wake_from`, `off_from`, in minutes after midnight). Keep them in step with the Node-RED schedule.

## Test without Node-RED

```
mosquitto_sub -v -t 'statuslight/#'
mosquitto_pub -r -t statuslight/nightlight/light/ring/command \
  -m '{"state":"ON","brightness":70,"color":{"r":255,"g":60,"b":0},"effect":"three"}'
```

## Good to know

- **Effects:** `None` (whole ring), `one`, `three`, `six` (only that many LEDs), `pulse`. Always send `effect`, otherwise the previous one keeps running.
- **Very faint light:** use fewer LEDs, not a very low brightness. With the whole ring at brightness 20, green rounds to zero and amber turns red.
- `transition` is ignored together with an effect. That's how ESPHome works.
- **Current limit:** the ring dims itself if it would draw more than 500 mA by ESPHome's estimate.
- **No network:** the light keeps its last state and doesn't reboot. After 10 minutes without the broker, the night light follows its own schedule. This needs the clock to have been set from the internet since power-on.
