import os
import sys
from flask import Flask, render_template, jsonify, request
from auto_farm_engine import engine
import mumu_auto_prototype as macro_bot

app = Flask(__name__, template_folder="templates")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status', methods=['GET'])
def get_status():
    return jsonify(engine.get_status_summary())

@app.route('/api/start', methods=['POST'])
def start_farm():
    data = request.json or {}
    macro_name = data.get('macro_name', 'AutoFarmMoneyEp1')
    row_index = int(data.get('row_index', 3))
    
    success = engine.start(macro_name=macro_name, row_index=row_index)
    return jsonify({"success": success, "message": "Started Auto Farm" if success else "Already running"})

@app.route('/api/stop', methods=['POST'])
def stop_farm():
    success = engine.stop()
    return jsonify({"success": success, "message": "Stopped Auto Farm"})

@app.route('/api/pause', methods=['POST'])
def pause_farm():
    is_paused = engine.toggle_pause()
    return jsonify({"is_paused": is_paused, "message": "Paused" if is_paused else "Resumed"})

@app.route('/api/quick_test', methods=['POST'])
def quick_test():
    data = request.json or {}
    action = data.get('action', '')
    
    if action == 'three_dots':
        pos = macro_bot.find_template_in_region(macro_bot.THREE_DOTS_IMG, threshold=0.60)
        msg = f"Test 3-dots: {'Found at ' + str(pos[:2]) if pos else 'Not found'}"
    elif action == 'op_recorder':
        pos = macro_bot.find_template_in_region(macro_bot.OP_RECORDER_IMG, threshold=0.60)
        msg = f"Test Recorder: {'Found at ' + str(pos[:2]) if pos else 'Not found'}"
    elif action == 'check_card':
        has_card = engine.check_and_solve_captcha()
        msg = "Found card/CAPTCHA modal and solved it" if has_card else "No card or CAPTCHA detected"
    else:
        msg = "Invalid test action"

    return jsonify({"message": msg})

if __name__ == '__main__':
    print("=========================================================")
    print("   AutoMarcro & Auto Farm Web Dashboard Server")
    print("=========================================================")
    print("Localhost Web App URL:")
    print(" -> http://localhost:5000")
    print("=========================================================")
    app.run(host='0.0.0.0', port=5000, debug=False)
