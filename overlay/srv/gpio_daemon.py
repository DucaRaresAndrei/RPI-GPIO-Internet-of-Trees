import os
import sys
import time
import json
import random
import signal
import socket
import threading

try:
    import gpiod
    USE_GPIOD = True
except ImportError:
    USE_GPIOD = False

GPIO_CHIP = '/dev/gpiochip0'
NUM_LEDS = 20
LED_PINS = list(range(NUM_LEDS))
SOCKET_PATH = '/tmp/gpio_control.sock'
STATE_FILE = '/tmp/gpio_state.json'
ANIMATION_INTERVAL = 0.5

running = True
animation_running = False
current_pattern = 'chase'
led_states = [False] * NUM_LEDS
led_colors = ['red', 'green', 'blue', 'yellow', 'magenta', 'cyan'] * 4

chip = None
lines = None

def init_gpio():
    global chip, lines
    if USE_GPIOD:
        try:
            chip = gpiod.Chip(GPIO_CHIP)
            lines = []
            for pin in LED_PINS:
                line = chip.get_line(pin)
                line.request(consumer='gpio_daemon', type=gpiod.LINE_REQ_DIR_OUT)
                lines.append(line)
            return True
        except Exception as e:
            print(f'GPIO init error: {e}')
            return False
    return True

def set_gpio(pin, value):
    global led_states
    led_states[pin] = value
    if USE_GPIOD and lines:
        try:
            lines[pin].set_value(1 if value else 0)
        except:
            pass

def all_off():
    for i in range(NUM_LEDS):
        set_gpio(i, False)

def all_on():
    for i in range(NUM_LEDS):
        set_gpio(i, True)

def pattern_chase():
    pos = 0
    while animation_running:
        all_off()
        set_gpio(pos, True)
        save_state()
        pos = (pos + 1) % NUM_LEDS
        time.sleep(ANIMATION_INTERVAL)

def pattern_blink():
    state = False
    while animation_running:
        state = not state
        if state:
            all_on()
        else:
            all_off()
        save_state()
        time.sleep(ANIMATION_INTERVAL)

def pattern_random():
    while animation_running:
        for i in range(NUM_LEDS):
            set_gpio(i, random.choice([True, False]))
        save_state()
        time.sleep(ANIMATION_INTERVAL)

def pattern_alternate():
    state = False
    while animation_running:
        for i in range(NUM_LEDS):
            if state:
                set_gpio(i, i % 2 == 0)
            else:
                set_gpio(i, i % 2 == 1)
        save_state()
        state = not state
        time.sleep(ANIMATION_INTERVAL)

PATTERNS = {
    'chase': pattern_chase,
    'blink': pattern_blink,
    'random': pattern_random,
    'alternate': pattern_alternate,
}

animation_thread = None

def start_animation():
    global animation_running, animation_thread
    if animation_running:
        return
    animation_running = True
    pattern_func = PATTERNS.get(current_pattern, pattern_chase)
    animation_thread = threading.Thread(target=pattern_func, daemon=True)
    animation_thread.start()

def stop_animation():
    global animation_running
    animation_running = False
    all_off()
    save_state()

def save_state():
    state = {
        'running': animation_running,
        'pattern': current_pattern,
        'leds': [{'on': led_states[i], 'color': led_colors[i]} for i in range(NUM_LEDS)]
    }
    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f)
    except:
        pass

def handle_command(cmd):
    global current_pattern
    cmd = cmd.strip().lower()
    if cmd == 'start':
        start_animation()
        return 'OK'
    elif cmd == 'stop':
        stop_animation()
        return 'OK'
    elif cmd.startswith('pattern:'):
        pattern = cmd.split(':')[1]
        if pattern in PATTERNS:
            current_pattern = pattern
            if animation_running:
                stop_animation()
                start_animation()
            return 'OK'
        return 'Unknown pattern'
    return 'Unknown command'

def socket_server():
    if os.path.exists(SOCKET_PATH):
        os.remove(SOCKET_PATH)
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(SOCKET_PATH)
    os.chmod(SOCKET_PATH, 0o666)
    server.listen(5)
    server.settimeout(1.0)
    while running:
        try:
            conn, _ = server.accept()
            data = conn.recv(1024).decode().strip()
            if data:
                response = handle_command(data)
                conn.send(response.encode())
            conn.close()
        except socket.timeout:
            continue
        except:
            pass
    server.close()

def signal_handler(sig, frame):
    global running, animation_running
    running = False
    animation_running = False
    all_off()
    sys.exit(0)

def main():
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    init_gpio()
    all_off()
    save_state()
    socket_thread = threading.Thread(target=socket_server, daemon=True)
    socket_thread.start()
    while running:
        time.sleep(1)

if __name__ == '__main__':
    main()
