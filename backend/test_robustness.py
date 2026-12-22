"""Robustness tests for POST /action (Member C).
Gemini is replaced by fake answers. Run:  python test_robustness.py
"""
import threading
import time
from unittest.mock import patch
from fastapi.testclient import TestClient
import main

passed = 0
failed = 0


def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print("PASS:", name)
    else:
        failed += 1
        print("FAIL:", name)


# ---- Test 1: a broken explanation must not give HTTP 500 ----
def broken_explanation(*args, **kwargs):
    raise RuntimeError("Gemini is busy")


client = TestClient(main.app)
client.post("/reset")
fake_result = {"valid": True, "action": "MOVE_FORWARD",
               "parameters": {"distance": 1}, "explanation": ""}
with patch.object(main, "process_action", lambda *a, **k: fake_result), \
     patch.object(main, "generate_simulation_explanation", broken_explanation), \
     patch.object(main, "predict_environment_changes", lambda *a, **k: "ok"):
    response = client.post("/action", json={"instruction": "move"})
check("Broken explanation: HTTP status is 200 (not 500)", response.status_code == 200)
check("Broken explanation: the action is still done",
      response.json()["success"] is True and response.json()["state"]["y"] == -1)
check("Broken explanation: the error is shown as text",
      "Explanation failed" in response.json()["explanation"])

# ---- Test 2: two requests at the same time ----
client.post("/reset")
seen = []   # what the AI sees: (y, number of old actions)


def slow_ai(instruction, action_history, current_state=None):
    seen.append((current_state["y"], len(action_history)))
    time.sleep(0.3)   # Gemini is slow
    return {"valid": True, "action": "MOVE_FORWARD",
            "parameters": {"distance": 1}, "explanation": ""}


def send_request():
    TestClient(main.app).post("/action", json={"instruction": "move"})


with patch.object(main, "process_action", slow_ai), \
     patch.object(main, "generate_simulation_explanation", lambda *a, **k: "ok"), \
     patch.object(main, "predict_environment_changes", lambda *a, **k: "ok"):
    first = threading.Thread(target=send_request)
    second = threading.Thread(target=send_request)
    first.start()
    second.start()
    first.join()
    second.join()

check("Two requests: the second AI call sees the updated state",
      sorted(seen) == [(-1, 1), (0, 0)])
check("Two requests: final state is y = -2", client.get("/state").json()["y"] == -2)
check("Two requests: history has 2 actions", len(client.get("/history").json()) == 2)

print()
print(f"Result: {passed} passed, {failed} failed")