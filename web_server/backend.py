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

    return avail_robots
    #raise NotImplementedError("get_available_robots() is not implemented yet")
