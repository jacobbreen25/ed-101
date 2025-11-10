from datetime import datetime
import dash
from dash import html, dcc, callback_context
from dash.dependencies import Input, Output, State
import backend

'''

This is the frontend module for the web server used for communications between the user and the ED-101 robot.

Created by: Jacob Breen
Last Updated by: Jacob Breen
Date of last update: Nov. 9, 2025

'''

# ---------- Placeholder: implement this ----------


# -- App setup
app = dash.Dash(__name__)
server = app.server  # expose for deployments

# -- Layout
app.layout = html.Div(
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
        html.Div(
            style={"marginTop": "18px", "color": "#666", "fontSize": "13px"},
            children="Note: discovery function is a placeholder — implement get_available_robots() in app.py",
        ),
    ],
)

@app.callback(
    Output("robots-container", "children"),
    Output("last-updated", "children"),
    Output("message", "children"),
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
            f"Last updated: {datetime.now().strftime('%y-%m-%d %H:%M:%S')}",
            "Please implement get_available_robots() in app.py.",
        )
    except Exception as e:
        return (
            [html.Div(f"Error: {e}", style={"color": "red"})],
            f"Last updated: {datetime.now().strftime('%y-%m-%d %H:%M:%S')}",
            f"Error during discovery: {e}",
        )

    return (
        render_robot_buttons(robots),
        f"Last updated: {datetime.now().strftime('%y-%m-%d %H:%M:%S')}",
        f"{len(robots)} robot(s) found" if robots else "No robots found",
    )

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


# -- Run
if __name__ == "__main__":
    app.run_server(debug=True, port=8050)