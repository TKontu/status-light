#!/usr/bin/env python3
"""Generates flows.json for Node-RED (Menu > Import). Only built-in nodes are used."""
import json
from pathlib import Path

TAB, BROKER = "sl_tab", "sl_broker"
nodes = [
    {"id": TAB, "type": "tab", "label": "Status lights", "disabled": False, "info": "See node-red/README.md"},
    {"id": BROKER, "type": "mqtt-broker", "name": "Home MQTT", "broker": "localhost", "port": "1883",
     "clientid": "", "autoConnect": True, "usetls": False, "protocolVersion": "4", "keepalive": "60",
     "cleansession": True, "birthTopic": "", "closeTopic": "", "willTopic": ""},
]


def add(id, type, x, y, wires=(), **kw):
    nodes.append({"id": id, "type": type, "z": TAB, "x": x, "y": y, "wires": [list(w) for w in wires], **kw})


def inject(id, name, x, y, to, payload="", repeat="", once=False):
    add(id, "inject", x, y, [[to]], name=name, props=[{"p": "payload"}], repeat=repeat, crontab="",
        once=once, onceDelay="2", topic="", payload=payload, payloadType="str")


def func(id, name, x, y, to, code, outputs=1):
    add(id, "function", x, y, to, name=name, func=code.strip(), outputs=outputs, timeout=0, noerr=0,
        initialize="", finalize="", libs=[])


def mqtt_in(id, topic, x, y, to):
    add(id, "mqtt in", x, y, [[to]], name="", topic=topic, qos="1", datatype="utf8", broker=BROKER,
        nl=False, rap=True, rh=0, inputs=0)


def comment(id, name, x, y):
    add(id, "comment", x, y, name=name, info="")


# ---- one place for every look ----
comment("sl_c0", "1. Every light command goes through the palette", 220, 40)
func("sl_palette", "Palette (edit looks here)", 620, 200, [["sl_out"]], """
// in: msg.device, msg.look    out: retained MQTT command
// effect: None = whole ring, one / three / six = only that many LEDs, pulse, 
const LOOKS = {
    off:   { state: "OFF" },
    sleep: { state: "ON", brightness: 70,  color: { r: 255, g: 60,  b: 0  }, effect: "three" },
    wake:  { state: "ON", brightness: 80,  color: { r: 0,   g: 255, b: 40 }, effect: "None" },
    chore: { state: "ON", brightness: 140, color: { r: 0,   g: 80,  b: 255 }, effect: "None" },
};
const look = LOOKS[msg.look];
if (!look) { node.error("Unknown look: " + msg.look, msg); return null; }
node.status({ text: msg.device + ": " + msg.look });
return { topic: `statuslight/${msg.device}/light/ring/command`, payload: look, qos: 1, retain: true };
""".replace("pulse, \n", "pulse\n"))
add("sl_out", "mqtt out", 840, 200, name="to light (retained)", topic="", qos="1", retain="true",
    respTopic="", contentType="", userProps="", correl="", expiry="", broker=BROKER)

# ---- night light ----
comment("sl_c1", "2. Night light: schedule, with manual override", 210, 100)
inject("sl_tick", "every minute", 140, 140, "sl_sched", "tick", repeat="60", once=True)
for i, (p, n) in enumerate([("auto", "back to schedule"), ("sleep", "force sleep"),
                            ("wake", "force wake"), ("off", "force off")]):
    inject(f"sl_m_{p}", n, 140, 180 + 40 * i, "sl_sched", p)
func("sl_sched", "Schedule (edit times here)", 380, 200, [["sl_palette"]], """
// Times are the Node-RED machine's local time. Keep in step with firmware/nightlight.yaml.
const WEEKDAY = { sleep: "19:30", wake: "07:00", off: "08:00" };
const WEEKEND = { sleep: "19:30", wake: "07:00", off: "08:00" };

const min = s => { const [h, m] = s.split(":").map(Number); return h * 60 + m; };
const now = msg.now ? new Date(msg.now) : new Date();   // msg.now is for testing
const t = [0, 6].includes(now.getDay()) ? WEEKEND : WEEKDAY;
const m = now.getHours() * 60 + now.getMinutes();
const planned = (m >= min(t.sleep) || m < min(t.wake)) ? "sleep" : (m < min(t.off) ? "wake" : "off");

// A manual choice lasts until the schedule next changes, or "auto".
let manual = context.get("manual") || null;
if (["sleep", "wake", "off"].includes(msg.payload)) manual = { look: msg.payload, during: planned };
if (msg.payload === "auto" || (manual && manual.during !== planned)) manual = null;
context.set("manual", manual);

const look = manual ? manual.look : planned;
node.status({ text: look + (manual ? " (manual)" : "") });
if (look === context.get("last")) return null;
context.set("last", look);
return { device: "nightlight", look };
""")

# ---- chores ----
comment("sl_c2", "3. Chores: publish pending / done, retained, to home/chores/<chore>", 270, 360)
mqtt_in("sl_chore_in", "home/chores/+", 130, 400, "sl_chores")
func("sl_chores", "Any chore pending?", 370, 400, [["sl_palette"]], """
// The retained chore topics are the memory: after a restart the broker sends them all again.
const chore = msg.topic.split("/").pop();
const pending = context.get("pending") || {};
const p = String(msg.payload).trim().toLowerCase();
if (["pending", "on", "1", "true"].includes(p)) pending[chore] = true;
else if (["done", "off", "0", "false", ""].includes(p)) delete pending[chore];
else { node.warn(`Chore ${chore}: expected pending or done, got "${p}"`); return null; }
context.set("pending", pending);
const names = Object.keys(pending);
node.status({ text: names.length ? "pending: " + names.join(", ") : "all done" });
// Wait for the burst of retained messages after a restart to finish before deciding.
clearTimeout(context.get("settle"));
context.set("settle", setTimeout(() => {
    const look = Object.keys(context.get("pending")).length ? "chore" : "off";
    if (look === context.get("last")) return;
    context.set("last", look);
    node.send({ device: "chores", look });
}, 500));
return null;
""")
inject("sl_t_p", "test: dishwasher pending", 160, 440, "sl_t_out", "pending")
inject("sl_t_d", "test: dishwasher done", 150, 480, "sl_t_out", "done")
add("sl_t_out", "mqtt out", 400, 460, name="home/chores/dishwasher", topic="home/chores/dishwasher", qos="1",
    retain="true", respTopic="", contentType="", userProps="", correl="", expiry="", broker=BROKER)

# ---- health ----
comment("sl_c3", "4. Health: one message when a light is offline for 5 minutes, one when it is back", 310, 540)
mqtt_in("sl_status_in", "statuslight/+/status", 150, 580, "sl_health")
func("sl_health", "Offline > 5 min?", 370, 580, [["sl_alert"]], """
const LIMIT = msg.limitMs || 5 * 60 * 1000;             // msg.limitMs is for testing
const dev = msg.topic.split("/")[1];
const timers = context.get("timers") || {};
const alerted = context.get("alerted") || {};
if (msg.payload === "offline") {
    if (!timers[dev] && !alerted[dev]) timers[dev] = setTimeout(() => {
        delete timers[dev];
        alerted[dev] = true;
        node.status({ fill: "red", shape: "dot", text: dev + " offline" });
        node.send({ topic: dev, payload: `Status light "${dev}" is offline` });
    }, LIMIT);
} else {
    clearTimeout(timers[dev]);
    delete timers[dev];
    if (alerted[dev]) node.send({ topic: dev, payload: `Status light "${dev}" is back online` });
    delete alerted[dev];
    node.status({ fill: "green", shape: "dot", text: dev + " online" });
}
context.set("timers", timers);
context.set("alerted", alerted);
return null;
""")
add("sl_alert", "debug", 620, 580, name="ALERT (connect your notifier here)", active=True, tosidebar=True,
    console=True, tostatus=False, complete="payload", targetType="msg", statusVal="", statusType="auto")

Path(__file__).with_name("flows.json").write_text(json.dumps(nodes, indent=2) + "\n")
print(len(nodes), "nodes")
