from datetime import datetime
import dash
from dash import html, dcc, callback_context
from dash.dependencies import Input, Output, State, ALL
from dash import no_update
import json
import backend

'''

This is the frontend module for the web server used for communications between the user and the ED-101 robot.

Created by: Jacob Breen
Last Updated by: Jacob Breen
Date of last update: Nov. 9, 2025

'''

# ---------- Placeholder: implement this ----------


# -- App setup
app = dash.Dash(__name__, suppress_callback_exceptions=True)
server = app.server  # expose for deployments


# Helper: render the main (home) page
def render_home():
    return html.Div(
        style={
            "fontFamily": "Inter, system-ui, Arial",
            "maxWidth": "960px",
            "margin": "24px auto",
            "padding": "12px",
        },
        children=[
            html.H1("Welcome to the ED-101 Robot Dashboard", style={"marginBottom": "12px"}),
            html.H2("Available ED-101 Robots", style={"marginBottom": "4px"}),
            html.Div(
                id="status-row",
                style={"display": "flex", "justifyContent": "space-between", "alignItems": "center"},
                children=[
                    html.Div(id="last-updated", children="Last updated: never"),
                    html.Button("Refresh now", id="refresh-button", n_clicks=0, style={"padding": "6px 12px", "cursor": "pointer"}),
                ],
            ),
            html.Div(id="message", style={"marginTop": "8px", "color": "#b00"}),
            dcc.Interval(id="interval-10s", interval=10_000, n_intervals=0),  # 10000ms = 10s
            html.Div(id="robots-container", style={"marginTop": "20px", "display": "flex", "flexWrap": "wrap", "gap": "10px"}),
            # html.Div(
            #     style={"marginTop": "18px", "color": "#666", "fontSize": "13px"},
            #     children="Note: discovery function is a placeholder — implement get_available_robots() in app.py",
            # ),
        ],
    )


# -- Layout uses a Location component and a page container so we can route to a robot control page
app.layout = html.Div([dcc.Location(id="url", refresh=True), html.Div(id="page-content")])

def render_robot_buttons(robots):
    """
    Takes a list of robot dicts and returns a list of Dash button elements.
    """
    if not robots:
        return [html.Div("No robots found", style={"color": "#666"})]

    buttons = []
    for robot in robots:
        name = robot.get("name", "Unknown Robot")
        ip = robot.get("ip", "?")
        status = robot.get("status", "unknown")

        btn = html.Button(
            children=[
                html.Div(name, style={"fontWeight": "bold", "fontSize": "16px"}),
                html.Div(status, style={"fontSize": "14px", "color": "#ffa500" if status == "idle" else "#f88" if status == "busy" else "#eee"}),
                html.Div(ip, style={"fontSize": "13px", "color": "#ccc"}),
            ],
            id={"type": "robot-btn", "index": robot.get("id", name)},
            title=f"IP: {ip}",
            style={
                "padding": "10px 16px",
                "backgroundColor": "#999" if status == "busy" else "#007bff",
                "color": "white",
                "border": "none",
                "borderRadius": "6px",
                "cursor": "pointer",
            },
        )
        buttons.append(btn)
    return buttons


def render_robot_control(robot_id: str):
    """
    Simple control page for a robot. In a real app this would include controls and telemetry.
    """
    return html.Div(
        style={"maxWidth": "960px", "margin": "24px auto", "padding": "12px"},
        children=[
            html.A("← Back to robots", href="/", style={"display": "inline-block", 
                                                        # Should now be blue and underscored when already previously clicked
                                                        "color": "#007bff",
                                                        "textDecoration": "none",
                                                        "marginBottom": "12px", 
                                                        "padding": "8px 10px",
                                                        # Border should be grey
                                                        "border": "1px solid #ccc",
                                                        "borderRadius": "6px",
                                                        "cursor": "pointer",
                                                        # White background
                                                        "backgroundColor": "white"}),
            html.H2(f"Control for robot {robot_id.split('_')[-1]}", style={"marginTop": "12px"}),
            # html.Div("Robot control UI placeholder - implement controls here."),
            # Text box for program name
            dcc.Input(
                id="program-name",
                type="text",
                placeholder="Enter program name",
                style={"marginTop": "12px", "width": "25%"},
            ),
            # Text area for program
            dcc.Textarea(
                id="program-code",
                placeholder="Enter program code here...",
                style={"width": "100%", "height": "200px", "marginTop": "12px"},
            ),
            html.Button(
                "Send Command",
                id="send-command-button",
                n_clicks=0,
                style={"marginLeft": "10px", "padding": "6px 12px", "cursor": "pointer", "borderRadius": "6px",},
            ),
            # area to show send/ack messages
            html.Div(id="control-message", style={"marginTop": "8px", "color": "#070"}),
            # Display the current robot status using the backend.py get_robot_status function
            html.H3("Robot Status", style={"marginTop": "20px"}),
            # Status display area
            html.Div(id="robot-status", style={"marginTop": "20px", "fontFamily": "monospace"}),
            dcc.Interval(
                id="status-interval",
                interval=5_000,  # 5000ms = 5s
                n_intervals=0,
            ),
        ],

    )


# Router: render pages based on pathname
@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def display_page(pathname):
    if not pathname or pathname == "/":
        return render_home()

    # match /robot/<id>
    if pathname.startswith("/robot/"):
        robot_id = pathname.split("/", 2)[2]
        return render_robot_control(robot_id)

    return html.Div([html.H2("404 - page not found"), html.A("Back", href="/")])


# Callback: refresh robot list (same behavior as before, moved to work with render_home())
@app.callback(
    Output("robots-container", "children"),
    Output("last-updated", "children"),
    Input("interval-10s", "n_intervals"),
    Input("refresh-button", "n_clicks"),
    prevent_initial_call=False,
)
def refresh_robot_buttons(n_intervals, n_clicks):
    """
    Updates robot buttons every 10s or when the Refresh button is pressed.
    """
    try:
        robots = backend.get_available_robots()
    except NotImplementedError:
        return (
            [html.Div("Discovery function not implemented.")],
            f"Last updated: {datetime.now().strftime('%m-%d-%Y %H:%M:%S')}",
        )
    except Exception as e:
        return (
            [html.Div(f"Error: {e}", style={"color": "red"})],
            f"Last updated: {datetime.now().strftime('%m-%d-%Y %H:%M:%S')}",
        )

    return (
        render_robot_buttons(robots),
        f"Last updated: {datetime.now().strftime('%m-%d-%Y %H:%M:%S')}",
    )


# Callback: update robot status on the control page
@app.callback(
    Output("robot-status", "children"),
    Input("status-interval", "n_intervals"),
    Input("url", "pathname"),
)
def update_robot_status(n_intervals, pathname):
    """
    Periodically update the robot status panel on the robot control page.
    """
    if not pathname or not pathname.startswith("/robot/"):
        return ""

    robot_id = pathname.split("/", 2)[2]
    try:
        status = backend.get_robot_status(robot_id)
    except Exception as e:
        return html.Div(f"Error fetching status: {e}", style={"color": "red"})

    # Render a compact status summary
    parts = []
    parts.append(html.Div(f"ID: {status.get('id')}", style={"fontWeight": "bold"}))
    parts.append(html.Div(f"State: {status.get('status')}", style={"marginTop": "6px"}))
    if "battery" in status:
        parts.append(html.Div(f"Battery: {status.get('battery')}%", style={"marginTop": "6px"}))
    if "display" in status and isinstance(status.get("display"), dict):
        parts.append(html.Div(f"Display: {status['display'].get('text')}", style={"marginTop": "6px"}))
    if "bump_sensor" in status:
        parts.append(html.Div(f"Bump Sensor: {'ON' if status.get('bump_sensor') else 'OFF'}", style={"marginTop": "6px"}))
    if "cliff_sensor" in status:
        cliff = status["cliff_sensor"]
        parts.append(html.Div(f"Cliff Sensor: {cliff.get('distance')} m", style={"marginTop": "6px"}))
    if "motor_1" in status:
        motor_1 = status["motor_1"]
        parts.append(html.Div(f"Motor 1 - Pos: {motor_1.get('position')}, Temp: {motor_1.get('temperature')}°C", style={"marginTop": "6px"}))
    if "motor_2" in status:
        motor_2 = status["motor_2"]
        parts.append(html.Div(f"Motor 2 - Pos: {motor_2.get('position')}, Temp: {motor_2.get('temperature')}°C", style={"marginTop": "6px"}))
    if "distance_sensor" in status:
        dist = status["distance_sensor"].get("distance")
        parts.append(html.Div(f"Distance Sensor: {dist} m", style={"display": "block", "marginTop": "6px"}))
    if "knunchuck" in status:
        knunchuck = status["knunchuck"]
        parts.append(
            html.Div(
                f"Knunchuck - C: {knunchuck.get('c')}, Z: {knunchuck.get('z')}, Joystick: ({knunchuck.get('joystick_x')}, {knunchuck.get('joystick_y')})",
                style={"marginTop": "6px", "marginBottom": "6px"},
            )
        )
        # add knunchuck data as a graph with the current joystick position as a point
        parts.append(
            html.Div(
                dcc.Graph(
                    style={"width": "100%", "height": "100%"},
                    config={"responsive": True},
                    figure={
                        "data": [
                            {
                                "x": [knunchuck.get("joystick_x")],
                                "y": [knunchuck.get("joystick_y")],
                                "type": "scatter",
                                "mode": "markers",
                                "marker": {"size": 12},
                            }
                        ],
                        "layout": {
                            "title": "Knunchuck Joystick Position",
                            "xaxis": {"title": "X Axis"},
                            "yaxis": {"title": "Y Axis"},
                        },
                    },
                ),
                style={"width": "25vw", "height": "25vw", "float": "left", "boxSizing": "border-box", "marginRight": "12px", "marginBottom": "12px"},
            )
            )
    if "camera" in status:
        camera = status["camera"]
        parts.append(html.Div(f"Camera - Time: {camera.get('time')}, Size: {camera.get('size_x')}x{camera.get('size_y')}", style={"marginTop": "6px", "display": "flex", "clear": "both"}))
        # Display image data as an image if available
        if camera.get("data"):
            img_data = camera.get("data")
            parts.append(html.Img(src=f"data:image/png;base64,{img_data}", style={"marginTop": "12px", "maxWidth": "300px", "display": "block", "clear": "both"}))
    return html.Div(parts)


# Callback: handle clicks on robot buttons
@app.callback(
    Output("url", "pathname"),
    Output("message", "children"),
    Input({"type": "robot-btn", "index": ALL}, "n_clicks"),
    State({"type": "robot-btn", "index": ALL}, "id"),
    prevent_initial_call=True,
)
def on_robot_button_click(n_clicks_list, ids):
    """
    When a robot button is clicked, verify its status and navigate to the control page if idle.
    """
    # find which button was clicked
    if not any(n_clicks_list):
        return no_update, no_update

    clicked_idx = next((i for i, v in enumerate(n_clicks_list) if v), None)
    if clicked_idx is None:
        return no_update, no_update

    robot_id = ids[clicked_idx]["index"]

    # Re-fetch robots to check status
    try:
        robots = backend.get_available_robots()
    except Exception as e:
        return no_update, f"Error checking robot status: {e}"

    robot = next((r for r in robots if r.get("id") == robot_id), None)
    if not robot:
        return no_update, "Selected robot not found"

    status = robot.get("status", "unknown")
    if status == "idle":
        return f"/robot/{robot_id}", ""

    return no_update, f"{robot.get('name', robot_id)} is {status}"


# Callback: send program/command to robot
@app.callback(
    Output("control-message", "children"),
    Input("send-command-button", "n_clicks"),
    State("program-name", "value"),
    State("program-code", "value"),
    State("url", "pathname"),
    prevent_initial_call=True,
)
def send_command(n_clicks, program_name, program_code, pathname):
    if not pathname or not pathname.startswith("/robot/"):
        return "No robot selected"

    robot_id = pathname.split("/", 2)[2]
    # build a simple command payload
    # find robot ip from discovery list so we send the command to the correct address
    robot_ip = None
    try:
        robots = backend.get_available_robots()
        robot = next((r for r in robots if r.get("id") == robot_id), None)
        if robot:
            robot_ip = robot.get("ip")
    except Exception:
        robot = None

    command = {
        "action": "run_program",
        "name": program_name or "",
        "code": program_code or "",
    }

    try:
        resp = backend.send_to_robot(robot_id, robot_ip, command)
    except Exception as e:
        return html.Div(f"Error sending command: {e}", style={"color": "red"})

    # Show success/failure message
    status = resp.get("status") if isinstance(resp, dict) else None
    message = resp.get("message") if isinstance(resp, dict) else str(resp)
    color = "#070" if status == "success" else "#b00"
    # include the IP in the confirmation message when available
    if robot_ip:
        message = f"{message} (ip={robot_ip})"
    return html.Div(message, style={"color": color})


# -- Run
if __name__ == "__main__":
    app.run_server(debug=True, port=8050)