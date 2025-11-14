from datetime import datetime
import dash
from dash import html, dcc, callback_context
from dash.dependencies import Input, Output, State
from flask import app

def get_available_robots():
    """
    TODO: Implement robot discovery here.

    Expected return value: a list of dicts, each dict representing a robot, e.g.:
        [
            {"id": "r1", "name": "Robot Alpha", "ip": "192.168.1.10", "status": "idle"},
            {"id": "r2", "name": "Robot Beta",  "ip": "192.168.1.11", "status": "busy"},
            ...
        ]

    Keep keys: "id", "name", "ip", "status" (the UI expects those keys).
    """
    avail_robots = []
    for i in range(3):
        avail_robots.append({"id": f"robot_{i}", "name": f"Robot {i}", "ip": f"192.168.1.{10 + i}", "status": "idle"})
    i += 1
    avail_robots.append({"id": f"robot_{i}", "name": f"Robot {i}", "ip": f"192.168.1.{10 + i}", "status": "busy"})
    return avail_robots
    #raise NotImplementedError("get_available_robots() is not implemented yet")
def send_to_robot(robot_id, robot_ip,command):
    """
    Sends a command to the specified robot.

    Expected command format:
    {
        "action": "move",
        "params": {
            "direction": "forward",
            "speed": 1.0
        }
    }
    """
    # TODO: Implement actual communication with the robot
    return {"status": "success", "message": f"Command sent to {robot_id}"}

def get_robot_status(robot_id):
    """
    Retrieves the current status of the specified robot.

    Expected return value:
    {
        "id": robot_id,
        "status": "idle" | "busy" | "error",
        "display": {"text": "..."}, 
        "battery": 85,  # percentage
        "bump_sensor": 0, # on or off
        "knunchuck": {"c": 0, "z": 0, "joystick_x": 128, "joystick_y": 130}, 
        "motor_1": {"position": 10, "temperature": 45}
        "motor_2": {"position": 12, "temperature": 47},
        "cliff_sensor": {"distance": 0.5},
        "camera": {"time": "...", "size_x": ..., "size_y": ..., "data": "..."},
        "distance_sensor": {"distance": 1.2},
    }
    """ 
    return {
        "id": robot_id,
        "status": "idle",
        "display": {"text": "Hello"},
        "battery": 90,
        "bump_sensor": 0,
        "knunchuck": {"c": 0, "z": 0, "joystick_x": 128, "joystick_y": 128},
        "motor_1": {"position": 0, "temperature": 40},
        "motor_2": {"position": 0, "temperature": 40},
        "cliff_sensor": {"distance": 1.0},
        "camera": {"time": datetime.now().strftime('%m-%d-%Y %H:%M:%S'), "size_x": 320, "size_y": 240, "data": "..."},
        "distance_sensor": {"distance": 1.5},
    }