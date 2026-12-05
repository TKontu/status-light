# Node-RED flow

Import `flows.json` (Menu > Import). It uses built-in nodes only. Then open the **Home MQTT** broker node, set the address, user and password, and deploy.

| Part | How it works | Edit |
|---|---|---|
| Palette | Turns `device` + `look` into a retained light command | Colours, brightness, effects |
| Night light | Checks the time every minute; sends only on a change | Weekday and weekend times in **Schedule** |
| Manual buttons | Force sleep / wake / off until the next schedule change, or "back to schedule" | |
| Chores | Light is on while any chore is pending | |
| Health | Message when a light is offline for 5 minutes, and when it returns | Connect your notifier to the **ALERT** node's input |

**Chores:** publish `pending` or `done`, **retained**, to `home/chores/<any name>`, for example `home/chores/dishwasher`. The retained messages are the memory, so a Node-RED restart loses nothing.

Times use the clock and time zone of the machine running Node-RED. In Docker, set `TZ`.

`build_flows.py` generates `flows.json`. Once you edit the flow in Node-RED, export from there instead.

**Test:** `npm install && npm test` runs the flow in a real Node-RED against a local test broker: the schedule, manual override, chores (including a restart) and health alerts, 18 checks in all.
