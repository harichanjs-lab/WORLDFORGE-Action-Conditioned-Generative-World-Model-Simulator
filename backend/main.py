import re
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

START_STATE = {"x": 0, "y": 0, "direction": "north", "holding": None}
state = START_STATE.copy()   # where the robot is now
history = []                 # old actions

DIRECTIONS = ["north", "east", "south", "west"]
MOVES = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}

class ActionRequest(BaseModel):
    instruction: str

# Temporary "AI". Member 2's process_action() will replace it.
def dummy_ai(text):
    text = text.lower()
    number = re.search(r"\d+", text)
    distance = int(number.group()) if number else 1
    if "forward" in text:
        return {"valid": True, "action": "MOVE_FORWARD", "parameters": {"distance": distance}}
    if "back" in text:
        return {"valid": True, "action": "MOVE_BACKWARD", "parameters": {"distance": distance}}
    if "left" in text:
        return {"valid": True, "action": "TURN_LEFT", "parameters": {}}
    if "right" in text:
        return {"valid": True, "action": "TURN_RIGHT", "parameters": {}}
    if "pick" in text:
        return {"valid": True, "action": "PICK_OBJECT", "parameters": {"object": "box"}}
    if "stop" in text:
        return {"valid": True, "action": "STOP", "parameters": {}}
    return {"valid": False, "action": None, "parameters": {}}

# Temporary simulation. Member 1's code will replace it.
def simulate(action, parameters):
    if action in ["MOVE_FORWARD", "MOVE_BACKWARD"]:
        steps = parameters.get("distance", 1)
        if action == "MOVE_BACKWARD":
            steps = -steps
        move_x, move_y = MOVES[state["direction"]]
        state["x"] += move_x * steps
        state["y"] += move_y * steps
    elif action in ["TURN_LEFT", "TURN_RIGHT"]:
        turn = -1 if action == "TURN_LEFT" else 1
        position = DIRECTIONS.index(state["direction"])
        state["direction"] = DIRECTIONS[(position + turn) % 4]
    elif action == "PICK_OBJECT":
        state["holding"] = parameters.get("object", "object")

@app.get("/")
def home():
    return {"message": "WorldForge backend is running"}

@app.post("/action")
def do_action(request: ActionRequest):
    result = dummy_ai(request.instruction)
    if not result["valid"]:
        return {"success": False, "message": "I did not understand the instruction."}
    simulate(result["action"], result["parameters"])
    history.append({"instruction": request.instruction,
                    "action": result["action"],
                    "parameters": result["parameters"]})
    return {"success": True, "action": result["action"],
            "parameters": result["parameters"], "state": state}

@app.get("/state")
def get_state():
    return state

@app.get("/history")
def get_history():
    return history

@app.post("/reset")
def reset():
    state.update(START_STATE)
    history.clear()
    return {"success": True, "state": state}