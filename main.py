from pypresence import Presence
from pypresence.types import ActivityType, StatusDisplayType
import time
import json5
import json
import ssl
import paho.mqtt.client as mqtt
import random
from typing import Literal

client_id = "1587158326599356548"

config = json5.load(open("config.jsonc","r",encoding="utf-8"))

RPC = Presence(client_id)
RPC.connect()

def get_random_emoticon(mood:Literal["happy","sad","mid"]|list[Literal["happy","sad","mid"]]):
    global config
    if type(mood) is list:
        mood = random.choice(mood)

    mood_cons = {
        "happy": [":3",":D","OwO","UwU"],
        "sad": ["pwp","TwT"],
        "mid": ["._."]
    }
    mood_smileys = {
        "happy": [":)"],
        "sad": [":("],
        "mid": [":|"]
    }

    if config.get("privacy") and (config["privacy"].get("do_emoticons",False) or config["privacy"].get("do_smileys",True)):
        selection_pool = {}
        for k in mood_cons.keys():
            v = []
            if config["privacy"].get("do_emoticons",False):
                v += mood_cons.get(k,[])
            if config["privacy"].get("do_smileys",True):
                v += mood_smileys.get(k,[])
            selection_pool[k] = v
        return random.choice(selection_pool[mood])
    else:
        return ""

TARGET_KEYS = {
    "subtask_name",
    "gcode_state",
    "mc_percent",
    "mc_remaining_time",
    "layer_num",
    "total_layer_num",
    "gcode_start_time",
}

job = {key: None for key in TARGET_KEYS}
previous_state = None
last_print = None
last_update = None
last_json = None
rpc_cleared = False

def get_update_timeout():
    timeout = config["update_timeout"]
    return timeout if type(timeout) is int else int(eval(timeout))

def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        client.subscribe(f"device/{config['SN']}/report")
        client.publish(
            f"device/{config['SN']}/request",
            json.dumps({"pushing": {"sequence_id": "0", "command": "pushall"}})
        )

def on_message(client, userdata, msg):
    global previous_state
    global now
    global last_print
    global last_update
    global last_json
    global rpc_cleared
    global config

    payload = json.loads(msg.payload.decode("utf-8"))
    print_data = payload.get("print", {})

    updates = {k: print_data[k] for k in TARGET_KEYS if k in print_data}

    if updates:
        config["update_timeout"] = json5.load(open("config.jsonc","r",encoding="utf-8")).get("update_timeout",config["update_timeout"])

        job.update(updates)

        print(f"[{int(time.time())}]{"" if last_print is None else f' ({int(time.time()) - last_print}s)'}: \n{json.dumps(job, indent=2)}")
        last_print=int(time.time())

        gcode_now = None
        if (gst:=job.get("gcode_start_time")) is not None and str(gst).isdigit() and int(gst)>0:
            now = int(gst)
            gcode_now = int(gst)
        elif previous_state is not None and job.get("gcode_state") != previous_state and job.get("gcode_state") == "RUNNING":
            now = int(time.time())
            previous_state = job.get("gcode_state")
        elif previous_state == None:
            now = int(time.time())
            previous_state = job.get("gcode_state")

        match job.get("gcode_state"):
            case "RUNNING"|"PAUSE"|"FINISH":
                match job.get("gcode_state"):
                    case "RUNNING":
                        RPC_name = f"printing {get_random_emoticon('happy')}"
                    case "PAUSE":
                        RPC_name = f"not printing {get_random_emoticon('sad')}"
                    case "FINISH":
                        RPC_name = f"printer finished {get_random_emoticon('happy')}"
                
                if last_json != job:
                    RPC.update(
                        activity_type=ActivityType.WATCHING,
                        details=job.get("subtask_name") if config.get("privacy") and (config["privacy"].get("reveal_taskname",False)) else "Printing...",
                        state=f"{job.get('mc_percent')}% ({job.get('layer_num')}/{job.get('total_layer_num')})" if config.get("privacy") and (config["privacy"].get("reveal_layercount",True)) else f"{job.get('mc_percent')}%",
                        name=RPC_name,
                        start=gcode_now if gcode_now else now,
                        end=gcode_now + (job.get("mc_remaining_time") * 60) if gcode_now else int(time.time()) + (job.get("mc_remaining_time") * 60),
                    )
                    rpc_cleared = False
            case "IDLE":
                RPC_name = f"idle {get_random_emoticon(['mid','sad'])}"

                if last_json != job:
                    RPC.update(
                        activity_type=ActivityType.WATCHING,
                        details=f"printer is idle {get_random_emoticon('sad')}",
                        state=None,
                        name=RPC_name,
                        start=now,
                        end=None,
                    )
                    rpc_cleared = False

        if last_json != job:
            last_json = job.copy()
            if job.get("gcode_state") in ("RUNNING", "PAUSE", "FINISH", "IDLE"):
                last_update = time.monotonic()
        elif last_update is not None and not rpc_cleared:
            timeout = get_update_timeout()
            elapsed = time.monotonic() - last_update
            if elapsed >= timeout:
                RPC.clear()
                rpc_cleared = True
                print(f"[{int(time.time())}] RPC cleared!")
            else:
                print(
                    f"[{int(time.time())}]{'' if last_print is None else f' ({int(time.time()) - last_print}s)'}: "
                    f"time remaining until timeout: {int(timeout - elapsed)}s"
                )


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set("bblp", config["Access_Code"])
client.tls_set(cert_reqs=ssl.CERT_NONE)
client.tls_insecure_set(True)

client.on_connect = on_connect
client.on_message = on_message

client.connect(config["printer_IP"], 8883, 60)
client.loop_forever()
