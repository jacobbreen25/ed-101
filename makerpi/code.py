import time
import random
import board
import busio
import pwmio
import simpleio
import neopixel
import gc
from analogio import AnalogIn
from digitalio import DigitalInOut, Direction, Pull
import supervisor

import adafruit_framebuf
from adafruit_ht16k33.matrix import Matrix8x8

from adafruit_motor import motor
import adafruit_hcsr04
from person_sensor import PersonSensor, MODE_STANDBY
import adafruit_nunchuk
from adafruit_debouncer import Debouncer

from adafruit_esp32spi import adafruit_esp32spi
import adafruit_esp32spi.adafruit_esp32spi_socket as esp32socket
import adafruit_requests as requests
from adafruit_minimqtt import MQTT
import json

import constants

def ticks_diff(ticks):
    """
    name: ticks_diff

    params: 
        ticks - time in ms

    desc: calculate the difference between ticks and current time

    return: returns the difference in ms

    """
    diff = (supervisor.ticks_ms() - ticks) & constants._TICKS_MAX
    diff = ((diff + constants._TICKS_HALFPERIOD) & constants._TICKS_MAX) - constants._TICKS_HALFPERIOD
    return diff


def timestamp_ms():
    """
    name: timestamp_ms

    params:
        None

    desc: return the current time in ms

    return: returns the current time in ms
    """
    global _timestamp
    return ticks_diff(_timestamp)


def translate(sensor_val, in_from, in_to, out_from, out_to):
    """
    name: translate

    params:
        sensor_val - value to translate
        in_from - input range from
        in_to - input range to
        out_from - output range from
        out_to - output range to

    desc: translate a value from one range to another

    return: returns the translated value
    """
    out_range = out_to - out_from
    in_range = in_to - in_from
    in_val = sensor_val - in_from
    val = (float(in_val) / in_range) * out_range
    out_val = out_from + val

    if out_val < out_from:
        out_val = out_from
    elif out_val > out_to:
        out_val = out_to
    return out_val


def play(tune, duration):
    """
    name: play

    params:
        tune - list of frequencies
        duration - list of durations

    desc: play a tune on the piezo buzzer

    return: None
    """
    for i in range(len(tune)):
        simpleio.tone(constants.PIN_PIEZO, tune[i], duration=duration[i])


def get_sonar_distance():
    """
    name: get_sonar_distance

    params: 
        None

    desc: get the distance from the ultrasonic sensor

    return: returns the distance in cm
    """
    global ping
    try:
        return ping.distance
    except RuntimeError as ex:
        print(ex)
        return 100


def get_ldr(adc_pin):
    """
    name: get_ldr

    params: 
        adc_pin - pin connected to the LDR

    desc: get the value from the LDR

    return: returns the LDR value in percentage (0-100)
    
    """
    try:
        with AnalogIn(adc_pin) as ir:
            v = (ir.value / 65536.0) * 3.3
            return int(translate(v, 0.04, 3.1, 0, 100))
    except RuntimeError:
        return -1


def get_ldr_lr():
    """
    name: get_ldr_lr

    params:
        None

    desc: get the values from the left and right LDRs

    return: returns the light levels from the left and right LDRs
    
    """
    ldr_l = get_ldr(constants.PIN_LDR_LEFT)
    ldr_r = get_ldr(constants.PIN_LDR_RIGHT)
    return ldr_l, ldr_r


def set_throttle(left, right):
    """
    name: set_throttle

    params:
        left - left motor speed
        right - right motor speed

    desc: set the speed of the left and right motors

    returns: None
    
    """
    global motor1
    global motor2

    motor1.throttle = left
    motor2.throttle = right


def forward(left, right=None):
    """
    name: forward

    params:
        left - left motor speed
        right - right motor speed

    desc:
        set the speed of the left and right motors to move forward
        if right is None, set the right motor speed to the same as the left motor speed
    return: None
    
    """
    th_left = left
    if right:
        th_right = right
    else:
        th_right = left
    set_throttle(th_left, th_right)


def reverse(left, right=None):
    """
    name: reverse

    params:
        left - left motor speed
        right - right motor speed

    desc: set the speed of the left and right motors to move backward
        if right is None, set the right motor speed to the same as the left motor speed

    return: None
    """
    th_left = -left
    if right:
        th_right = -right
    else:
        th_right = -left
    set_throttle(th_left, th_right)


def stop():
    """
    name: stop

    params:
        None

    desc: stop the motors

    return: None
    """
    set_throttle(0.0, 0.0)


def free():
    """
    name: free

    params:
        None

    desc: free the motors

    return: None
    """
    set_throttle(None, None)


def spin_cw_180(spd=constants.DEFAULT_SPEED, duration=0.0):
    """
    name: spin_cw_180

    params:
        spd - speed of the motors
        duration - time to spin in seconds

    desc: spin the robot 180 degrees clockwise

    return:
    """
    set_throttle(spd, -spd)
    if duration > 0.0:
        time.sleep(duration)
        set_throttle(None, None)


def spin_ccw_180(spd=constants.DEFAULT_SPEED, duration=0.0):
    """
    name: spin_ccw_180

    params: 
        spd - speed of the motors
        duration - time to spin in seconds

    desc: spin the robot 180 degrees counter-clockwise

    return:
    """
    set_throttle(-spd, spd)
    if duration > 0.0:
        time.sleep(duration)
        set_throttle(None, None)


def execute_cmd(cmd):
    """
    name: execute_cmd

    params:
        cmd - command to execute

    desc: command controller, will execute the command based on the input

    return: None
    """
    if cmd == 'HL':
        stop()

    elif cmd == 'FW':
        forward(constants.DEFAULT_SPEED, constants.DEFAULT_SPEED)

    elif cmd == 'FL':
        forward(constants.DEFAULT_SPEED - constants.TURN_SPEED, constants.DEFAULT_SPEED)

    elif cmd == 'FR':
        forward(constants.DEFAULT_SPEED, constants.DEFAULT_SPEED - constants.TURN_SPEED)

    elif cmd == 'RV':
        reverse(constants.DEFAULT_SPEED, constants.DEFAULT_SPEED)

    elif cmd == 'RL':
        reverse(constants.DEFAULT_SPEED - constants.TURN_SPEED, constants.DEFAULT_SPEED)

    elif cmd == 'RR':
        reverse(constants.DEFAULT_SPEED, constants.DEFAULT_SPEED - constants.TURN_SPEED)

    elif cmd == 'SL':
        spin_ccw_180()

    elif cmd == 'SR':
        spin_cw_180()


def escape(rev=0.5):
    """
    name: escape

    params: 
        rev - reverse time in seconds

    desc: reverse for rev seconds, spin 180 degrees, then forward

    return: None

    """
    free()

    reverse(constants.DEFAULT_SPEED)
    time.sleep(rev)
    free()

    if random.randint(0, 1) == 0:
        spin_cw_180(duration=0.4)
    else:
        spin_ccw_180(duration=0.4)
    time.sleep(1.0)


def process_faces(faces):
    """
    name: process_faces

    params: 
        faces - list of faces detected

    desc: Processes the faces detected by the person sensor and returns the largest face

    return: returns the largest face detected or None if no face is detected
    """
    global _face_threshold

    fat_face = None
    fat_face_area = 0

    if len(faces) > 0:
        for face in faces:
            width = face.box_right - face.box_left
            height = face.box_bottom - face.box_top
            area = width * height
            if area > fat_face_area:
                fat_face = face
                fat_face_area = area

    if fat_face_area > _face_threshold:
        return fat_face
    else:
        return None


def steer_by_face(face):
    """
    name: steer_by_face

    params: 
        face - face object detected by the person sensor

    desc: Steer the robot based on the position of the face

    return: returns the steering direction
    """
    if face:
        target = face.box_left + ((face.box_right - face.box_left) / 2)
        steer = constants.STEER_FWD
        if target > 127 + constants.CENTER_ZONE:
            steer = constants.STEER_RIGHT
        elif target < 127 - constants.CENTER_ZONE:
            steer = constants.STEER_LEFT
        else:
            steer = constants.STEER_FWD
        return steer
    else:
        return constants.STEER_STOP


def set_light_threshold():
    """
    name: set_light_threshold

    params:
        None

    desc: set the light threshold based on the current light level

    return: returns the light threshold
    """
    global _min_light_threshold

    # Sample current light level and use it to set threshold
    _min_light_threshold = max(get_ldr_lr()) + 5
    print("Light threshold level: {}".format(_min_light_threshold))
    return _min_light_threshold


def steer_by_light():
    """
    name: steer_by_light

    params: 
        None

    desc: steer the robot based on the light levels from the LDRs

    return: returns the steering direction
    """
    global _min_light_threshold

    lux_l, lux_r = get_ldr_lr()
#    print(lux_l, lux_r)
    max_lux = max(lux_l, lux_r)
    if max_lux >= _min_light_threshold:
        diff_lux = abs(lux_l - lux_r)
        if diff_lux >= constants._steer_light_diff:
            if lux_l > lux_r:
                # print("Left : {} > {}".format(lux_l, _min_light_threshold))
                return constants.STEER_LEFT
            elif lux_r > lux_l:
                # print("Right: {} > {}".format(lux_r, _min_light_threshold))
                return constants.STEER_RIGHT
        else:
            return constants.STEER_FWD

    # print("---")
    return constants.STEER_STOP


def steering_wheel(steer_dir, steer_offset=0.2):
    """
    name: steering_wheel

    params: 
        steer_dir - steering direction
        steer_offset - steering offset

    desc: steer the robot based on the steering direction

    return: None
    """
    global _steer_dir

    if steer_dir == constants.STEER_STOP and _steer_dir != constants.STEER_STOP:
        free()
        _steer_dir = constants.STEER_STOP
        return

    _steer_dir = steer_dir
    if _steer_dir == constants.STEER_FWD:
        set_throttle(constants.STEER_SPEED, constants.STEER_SPEED)

    elif _steer_dir == constants.STEER_LEFT:
        lsp = constants.STEER_SPEED - steer_offset
        set_throttle(lsp, constants.STEER_SPEED)

    elif _steer_dir == constants.STEER_RIGHT:
        rsp = constants.STEER_SPEED - steer_offset
        set_throttle(constants.STEER_SPEED, rsp)


def is_nunchuck():
    """
    name: is_nunchuck

    params:
        None

    desc: check if the nunchuck is connected

    return: returns True if the nunchuck is connected, False otherwise
    """
    global i2c0
    global _nc
    try:
        _nc = adafruit_nunchuk.Nunchuk(i2c0)
        return True
    except ValueError:
        _nc = None
        return False


def read_nunchuck():
    """
    name: read_nunchuck

    params: 
        None

    desc: read the nunchuck joystick and buttons

    return: returns the command to execute
    """
    global _nc
    global _last_command
    global _command_lookup

    if _nc:
        x, y = _nc.joystick

        # Eliminate spurious reads
        if x == 255 or y == 255:
            return None

        relX = round(translate(x, 0, 255, -1.0, 1.0), 0)
        relY = round(translate(y, 0, 255, -1.0, 1.0), 0)

        cmd = _command_lookup[(relX, relY)]
        #    print("joystick = {},{} = {}".format(relX, relY, cmd))

        # New command
        if cmd != _last_command:
            # Command safety interlock (must go through halt first)
            if cmd == 'HL' or _last_command == 'HL' or cmd[0] == _last_command[0]:
                _last_command = cmd
                return cmd

    return None


def display_text(text_to_show, delay=0.05):
    """
    name: display_text

    params: 
        text_to_show - text to display
        delay - delay between frames

    desc: display text on the matrix

    return: None
    """
    global matrix

    # Create a framebuffer for our display
    buf = bytearray(16)  # 1 bytes tall x 16 wide = 16 bytes
    fb = adafruit_framebuf.FrameBuffer(buf, 8, 8, adafruit_framebuf.MVLSB)

    for i in range(len(text_to_show) * 8):
        fb.fill(0)
        fb.text(text_to_show, -i + 8, 0, color=1)
        matrix.fill(0)

        for x in range(8):
            # using the FrameBuffer text result
            bite = buf[8 - x]
            for y in range(8):
                bit = 1 << y & bite
                # if bit > 0 then set the pixel brightness
                if bit:
                    matrix[8 - x, y] = 1
        time.sleep(delay)


def display_char(char):
    """
    name: display_char

    params: 
        char - character to display

    desc: display a character on the matrix

    return: None
    """
    global matrix

    # Create a framebuffer for our display
    buf = bytearray(16)  # 1 bytes tall x 16 wide = 16 bytes
    fb = adafruit_framebuf.FrameBuffer(buf, 16, 8, adafruit_framebuf.MVLSB)

    fb.fill(0)
    fb.text(char, 1, 0, color=1)
    matrix.fill(0)

    for x in range(8):
        # using the FrameBuffer text result
        bite = buf[x]
        for y in range(8):
            bit = 1 << y & bite            # if bit > 0 then set the pixel brightness
            if bit:
                matrix[x, y] = 1


def save_program():
    """
    name: save_program

    params: 
        None

    desc: save the program to a file

    return: None
    """
    global _program
    try:
        with open("/program.txt", "w") as fp:
            for cmd in _program:
                fp.write(str(cmd[0]) + "," + str(cmd[1]) + "\n")
            fp.flush()
            fp.close()
    except OSError:
        pixels[0] = constants.constants.COLOR_ERROR


def load_program():
    """
    name: load_program

    params: 
        None

    desc: load the program from a file

    return: None
    """
    global _program
    _program = []
    try:
        with open("/program.txt", "r") as fp:
            line = fp.readline().strip()
            while line != '':
                tup = line.split(",")
                _program.append((int(tup[0]), tup[1]))
                line = fp.readline().strip()

    except OSError:
        pixels[0] = constants.COLOR_ERROR


def next_mode():
    """
    name: next_mode

    params: 
        None

    desc: increment the mode and display the new mode on the matrix

    return: None
    """
    global _mode
    global _active
    global matrix

    _mode += 1
    if _mode == constants.BOT_MODE_END:
        _mode = constants.BOT_MODE_IDLE

    display_char(constants._mode_icons[_mode])

    _active = False
    matrix.blink_rate = 0
    pixels[0] = constants.COLOR_OFF
    play([500], [0.05])


def program_fetch():
    """
    name: program_fetch

    params:
        None

    desc: fetch the next instruction from the program

    return: a generator that yields the next instruction
    """
    global _program

    pc = 0
    while pc < len(_program):
        yield _program[pc]
        pc += 1


# Initialize MQTT client and ESP32 for WiFi mode
wifi_spi = busio.SPI(constants.PIN_WIFI_SCK, constants.PIN_WIFI_MOSI, constants.PIN_WIFI_MISO)
wifi_radio = adafruit_esp32spi.ESP_SPIcontrol(wifi_spi, constants.PIN_WIFI_CS, constants.PIN_WIFI_BUSY, constants.PIN_WIFI_RST)
esp32socket.set_interface(wifi_radio)

def mqtt_message(client, topic, message):
    """
    name: mqtt_message

    params:
        topic - topic of the message
        msg - message payload

    desc: callback function for MQTT messages

    return: None
    """
    try:
        cmd = json.loads(message)
    except Exception:
        cmd = {"raw": message}
    # handle command JSON here: e.g., {"action":"run_program", "code":"..."} or simple drive commands
    handle_incoming_command(cmd)

def init_mode():
    """
    name: init_mode

    params:
        None

    desc: initialize the mode based on the current mode

    return: None
    """
    global _mode
    global _program
    global _program_executer
    global _fetch_next
    global _timestamp
    global _inst_count
    global mqtt
    global wifi_radio

    if _mode == constants.BOT_MODE_RECORD:
        _program = [(0, 'HL')]
        _timestamp = supervisor.ticks_ms()
        gc.collect()

    elif _mode == constants.BOT_MODE_PLAYBACK:
        load_program()
        _program_executer = program_fetch()
        _fetch_next = True
        _timestamp = supervisor.ticks_ms()
        _inst_count = 0

    elif _mode == constants.BOT_MODE_WANDER:
        forward(constants.DEFAULT_SPEED)

    elif _mode == constants.BOT_MODE_LIGHT:
        set_light_threshold()
    elif _mode == constants.BOT_MODE_WIFI:
        wifi_radio.connect_AP(constants.WIFI_SSID, constants.WIFI_PASSWORD)
        # create MQTT client over esp32 socket
        mqtt = MQTT.MQTT(broker=constants.SERVER_IP, client_id=constants.ROBOT_ID, socket=esp32socket)
        mqtt.on_message = mqtt_message
        mqtt.connect()
        mqtt.subscribe("robots/{}/cmd".format(constants.ROBOT_ID))


def close_mode():
    """
    name: close_mode

    params: 
        None

    desc: close the current mode and free the motors

    return: None
    """
    global _mode
    global _program
    global _program_executer
    global _fetch_next

    if _mode == constants.BOT_MODE_RECORD:
        save_program()

    elif _mode == constants.BOT_MODE_PLAYBACK:
        _program = []
        _program_executer = None
        _fetch_next = False

    elif _mode == constants.BOT_MODE_WANDER:
        free()

    elif _mode == constants.BOT_MODE_LIGHT:
        free()


def record(cmd):
    """
    name: record

    params: 
        cmd - command to record

    desc: record the command with a timestamp

    return: None
    """
    global _program
    global _timestamp

    entry = (timestamp_ms(), cmd)
    _program.append(entry)

# Initialize buttons
pin_btn1 = DigitalInOut(board.GP21)
pin_btn1.direction = Direction.INPUT
pin_btn1.pull = Pull.UP
btn1 = Debouncer(pin_btn1)

pin_btn2 = DigitalInOut(board.GP20)
pin_btn2.direction = Direction.INPUT
pin_btn2.pull = Pull.UP
btn2 = Debouncer(pin_btn2)

# Initialize Neopixel RGB LEDs
pixels = neopixel.NeoPixel(board.GP18, 2)
pixels.fill(0)

# # Calibrate dongle detection
# calibrate_detect = DigitalInOut(board.GP7)
# calibrate_detect.direction = Direction.INPUT
# calibrate_detect.pull = Pull.UP

# Setup left DC motor
pwm_ain1 = pwmio.PWMOut(constants.PWM_AIN1, frequency=50)
pwm_ain2 = pwmio.PWMOut(constants.PWM_AIN2, frequency=50)
motor1 = motor.DCMotor(pwm_ain1, pwm_ain2)

# Setup right DC motor
pwm_bin1 = pwmio.PWMOut(constants.PWM_BIN1, frequency=50)
pwm_bin2 = pwmio.PWMOut(constants.PWM_BIN2, frequency=50)
motor2 = motor.DCMotor(pwm_bin1, pwm_bin2)

# Setup bumper switch
bump_sw = DigitalInOut(constants.PIN_BUMPER_SW)
bump_sw.direction = Direction.INPUT
bump_sw.pull = Pull.UP

# Setup ultrasonic distance sensor
ping = adafruit_hcsr04.HCSR04(trigger_pin=board.GP4, echo_pin=board.GP5)

# Setup I2C bus for person sensor and Nunchuck
i2c0 = busio.I2C(constants.PIN_NUM_CAM_1, constants.PIN_NUM_CAM_2, frequency=100000)
person_sensor = PersonSensor(i2c0, False)
person_sensor.set_mode(MODE_STANDBY)
person_sensor.erase_ids()
person_sensor.enable_debug_mode(True)

i2c1 = busio.I2C(constants.PIN_SCREEN_1, constants.PIN_SCREEN_2, frequency=100000)
matrix = Matrix8x8(i2c1, address=0x70)
matrix.blink_rate = 0
matrix.brightness = 0.5

display_text("ED-101")
print()

# Setup nunchuck if plugged in
while not is_nunchuck():
    #print("Nunchuck not available")
    display_text("Plug in Nunchuck")
    time.sleep(0.5)
gc.collect()
# print(gc.mem_free())

time.sleep(1.0)
display_char(constants._mode_icons[_mode])
_timestamp = supervisor.ticks_ms()
_program_executer = None
_fetch_next = True
_inst = None
_inst_count = 0

# The Big Loop
while True:
    # Select next mode when not active
    if not _active:
        btn1.update()
        if btn1.fell:
            next_mode()

        if _nc:
            _nc_buttons = _nc.buttons
            if _nc_buttons.Z:
                while _nc.buttons.Z:
                    time.sleep(0.001)
                next_mode()

    # Mode activation - bumper switch or nunchuck button C
    if _mode != constants.BOT_MODE_IDLE:
        # Bump switch start
        if not _active and not bump_sw.value:
            _active = True
            pixels[0] = constants.COLOR_ACTIVE
            matrix.blink_rate = 2
            while not bump_sw.value:
                time.sleep(0.1)
            init_mode()
            time.sleep(1.0)

        # Button 2 cancel
        if _active:
            btn2.update()
            if btn2.fell:
                if _active:
                    _active = False
                    pixels[0] = constants.COLOR_OFF
                    matrix.blink_rate = 0
                    close_mode()

        if _nc:
            _nc_buttons = _nc.buttons
            if _nc_buttons.C:
                while _nc.buttons.C:
                    time.sleep(0.001)

                if _active:
                    _active = False
                    pixels[0] = constants.COLOR_OFF
                    matrix.blink_rate = 0
                    close_mode()
                else:
                    _active = True
                    pixels[0] = constants.COLOR_ACTIVE
                    matrix.blink_rate = 2
                    init_mode()

    # When active execute the current mode
    if _active:
        # Some modes use the bumper and ping distance to escape badness
        if _mode == constants.BOT_MODE_WANDER or _mode == constants.BOT_MODE_LIGHT:
            # Bumper
            if not bump_sw.value:
                escape()
                forward(constants.DEFAULT_SPEED)
                _last_command = 'FW'

            # Ping distance every 500 ms
            if supervisor.ticks_ms() % 500 == 0:
                # Distance
                dist = get_sonar_distance()
                if dist < 18:
                    escape(0.3)
                    forward(constants.DEFAULT_SPEED)
                    _last_command = 'FW'

        # Remote control mode
        if _mode == constants.BOT_MODE_REMOTE:
            remote()
        # Record program mode
        elif _mode == constants.BOT_MODE_RECORD:
            record()
        # Playback program mode
        elif _mode == constants.BOT_MODE_PLAYBACK:
            playback()
        # Person (face) in-place tracking
        elif _mode == constants.BOT_MODE_TRACK_FACE:
            track_face()
        # Follow flashlight
        elif _mode == constants.BOT_MODE_LIGHT:
            light()
        elif _mode == constants.BOT_MODE_WIFI:
            wifi()

    def wifi():
        global mqtt, _last_telemetry_ts
        try:
            mqtt.loop()
        except Exception as e:
            print("MQTT loop error:", e)
        # publish telemetry periodically (e.g., once per second)
        now = supervisor.ticks_ms()
        if now - _last_telemetry_ts > 1000:
            telemetry = {
                "id": constants.ROBOT_ID,
                #"battery": read_battery_percent(),   # implement or reuse your battery reading
                "status": "idle" if not _active else "busy",
                "motor_1": {"position": 0},          # fill with real data
            }
            mqtt.publish("robots/{}/telemetry".format(constants.ROBOT_ID), json.dumps(telemetry), retain=True)
            _last_telemetry_ts = now

    def wander():
        return

    def light():
        if supervisor.ticks_ms() % 100 == 0:
            # Get steering direction based on LDR light levels
            sbl = steer_by_light()
            steering_wheel(sbl, 0.15)

    def record():
        if _nc:
            ncmd = read_nunchuck()
            if ncmd:
                record(ncmd)
                execute_cmd(ncmd)

    def playback():
        try:
            if _fetch_next:
                _inst = next(_program_executer)
                _fetch_next = False

            ts = timestamp_ms()
            if ts >= _inst[0]:
                execute_cmd(_inst[1])
                _fetch_next = True
                _inst_count += 1
                # print(ts, _inst)

        except StopIteration:
            _program_executer = None
            _active = False
            pixels[0] = constants.COLOR_OFF
            matrix.blink_rate = 0
            close_mode()
            print("executed {} instructions".format(_inst_count))

    def remote():
        if _nc:
            ncmd = read_nunchuck()
            if ncmd:
                execute_cmd(ncmd)

    def track_face():
        # Every 250 ms
        if supervisor.ticks_ms() % 250 == 0:
            try:
                person_sensor.trigger_single_shot()
                faces = person_sensor.get_faces()
                found_face = process_faces(faces)
            except BaseException as ex:
                pixels[0] = constants.COLOR_ERROR
                print(ex)

            sbf = steer_by_face(found_face)
            print(sbf)
            if sbf == constants.STEER_LEFT:
                spin_ccw_180(spd=constants.FACE_TURN_SPEED, duration=0.15)
                time.sleep(0.1)
            elif sbf == constants.STEER_RIGHT:
                spin_cw_180(spd=constants.FACE_TURN_SPEED, duration=0.15)
                time.sleep(0.1)
            # If the area of the box is not large enough and we are not steering, move forward
            elif sbf == constants.STEER_FWD:
                # Calculate the area of the face box using the box_left, box_right, box_top, and box_bottom
                face_area = (found_face.box_right - found_face.box_left) * (found_face.box_bottom - found_face.box_top)
                if face_area < 650:
                    forward(constants.FACE_SPEED, constants.FACE_SPEED)
                    time.sleep(0.1)
                else:
                    stop()
            elif sbf == constants.STEER_STOP:
                stop()