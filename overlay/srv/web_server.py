import os
import json
import socket
from flask import Flask, render_template, jsonify, request

app = Flask(__name__, 
            template_folder='/opt/www/templates',
            static_folder='/opt/www/static')

SOCKET_PATH = '/tmp/gpio_control.sock'
STATE_FILE = '/tmp/gpio_state.json'

def send_command(cmd):
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect(SOCKET_PATH)
        sock.send(cmd.encode())
        response = sock.recv(1024).decode()
        sock.close()
        return response
    except Exception as e:
        return f'Error: {e}'

def get_led_state():
    try:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
    except:
        pass
    return {
        'running': False,
        'pattern': 'chase',
        'leds': [{'on': False, 'color': 'red'} for _ in range(20)]
    }

@app.route('/')
def index():
    state = get_led_state()
    return render_template('index.html', state=state)

@app.route('/api/status')
def api_status():
    state = get_led_state()
    return jsonify(state)

@app.route('/api/start', methods=['POST'])
def api_start():
    result = send_command('start')
    return jsonify({'status': result})

@app.route('/api/stop', methods=['POST'])
def api_stop():
    result = send_command('stop')
    return jsonify({'status': result})

@app.route('/api/pattern', methods=['POST'])
def api_pattern():
    pattern = request.json.get('pattern', 'chase')
    result = send_command(f'pattern:{pattern}')
    return jsonify({'status': result})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80, threaded=True)
