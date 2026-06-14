from digitalio import DigitalInOut, Direction, Pull

ROBOT_ID = "ROBOT_10"

WIFI_SSID = ""
WIFI_PASSWORD = ""
SERVER_IP = ""

# AIRLIFT (WIFI)
PIN_WIFI_SCK = board.GP2
PIN_WIFI_MISO = board.GP3
PIN_WIFI_MOSI = board.GP0
PIN_WIFI_CS = DigitalInOut(board.GP1)
PIN_WIFI_BUSY = DigitalInOut(board.GP4)
PIN_WIFI_RST = DigitalInOut(board.GP5)
# NUNCHUCK/CAMERA
PIN_NUM_CAM_1 = board.GP28
PIN_NUM_CAM_2 = board.GP7
# SCREEN
PIN_SCREEN_1 = board.GP16
PIN_SCREEN_2 = board.GP17
# LDR sensors
PIN_LDR_LEFT = board.A6
PIN_LDR_RIGHT = board.A26

PIN_OFFSET = board.A2

# Bumper switch
PIN_BUMPER_SW = board.GP15

# Ping
PIN_TRIGGER = board.GP6
PIN_ECHO = board.GP26

# Motor control
PWM_AIN1 = board.GP8
PWM_AIN2 = board.GP9

PWM_BIN1 = board.GP11
PWM_BIN2 = board.GP10

# Define pin connected to piezo buzzer
PIN_PIEZO = board.GP22

# Motor speeds
DEFAULT_SPEED = 0.4
TURN_SPEED = 0.15

FACE_SPEED = 0.5
FACE_TURN_SPEED = 0.3

STEER_SPEED = 0.5
STEER_TURN_SPEED = 0.2

# Nunchuck
_nc = None
_nc_buttons = None

CENTER_ZONE = 20
_face_threshold = 500

STEER_FWD = 0
STEER_LEFT = 1
STEER_RIGHT = 2
STEER_STOP = 3
STEER_NONE = 4

# Light
_min_light_threshold = 30
_steer_light_diff = 10
_steer_dir = STEER_NONE

_last_command = ""
_command_lookup = {(0.0, 0.0): 'HL',
                   (0.0, 1.0): 'FW',
                   (-1.0, 1.0): 'FL',
                   (1.0, 1.0): 'FR',
                   (0.0, -1.0): 'RV',
                   (-1.0, -1.0): 'RL',
                   (1.0, -1.0): 'RR',
                   (-1.0, 0.0): 'SL',
                   (1.0, 0.0): 'SR'}

BOT_MODE_IDLE = 0
BOT_MODE_WIFI = 1
BOT_MODE_REMOTE = 2
BOT_MODE_WANDER = 3
BOT_MODE_LIGHT = 4
BOT_MODE_TRACK_FACE = 5
BOT_MODE_RECORD = 6
BOT_MODE_PLAYBACK = 7
BOT_MODE_END = 8


_mode_icons = ['?', '*', 'C', 'W', 'L', 'F', 'R', 'P']

COLOR_OFF = (0, 0, 0)
COLOR_ACTIVE = (0, 32, 0)
COLOR_ERROR = (32, 0, 0)

_mode = BOT_MODE_IDLE
_active = False
_timestamp = time.monotonic()
_program = []

_TICKS_PERIOD = const(1 << 29)
_TICKS_MAX = const(_TICKS_PERIOD-1)
_TICKS_HALFPERIOD = const(_TICKS_PERIOD // 2)
