import os
import sys
from flask import Flask, render_template, jsonify, request, Response
from auto_farm_engine import engine
import mumu_auto_prototype as macro_bot

app = Flask(__name__, template_folder="templates")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status', methods=['GET'])
def get_status():
    return jsonify(engine.get_status_summary())

@app.route('/api/stream_frame', methods=['GET'])
def get_stream_frame():
    frame_bytes = engine.get_latest_frame()
    if frame_bytes:
        return Response(frame_bytes, mimetype='image/jpeg')
    return Response(b'', mimetype='image/jpeg')

@app.route('/api/start', methods=['POST'])
def start_farm():
    data = request.json or {}
    macro_part1 = data.get('macro_part1', 'AutoFarmMoneyEp1')
    row_part1 = int(data.get('row_part1', 3))
    macro_part3 = data.get('macro_part3', 'Leavetoloby')
    row_part3 = int(data.get('row_part3', 4))
    
    success = engine.start(
        macro_part1=macro_part1, row_part1=row_part1,
        macro_part3=macro_part3, row_part3=row_part3
    )
    return jsonify({"success": success, "message": "Started Auto Farm" if success else "Already running"})

@app.route('/api/stop', methods=['POST'])
def stop_farm():
    success = engine.stop()
    return jsonify({"success": success, "message": "Stopped Auto Farm"})

@app.route('/api/pause', methods=['POST'])
def pause_farm():
    is_paused = engine.toggle_pause()
    return jsonify({"is_paused": is_paused, "message": "Paused" if is_paused else "Resumed"})

if __name__ == '__main__':
    print("=========================================================")
    print("   AutoMarcro & Auto Farm Web Dashboard (0.3s Streamer)")
    print("=========================================================")
    print("Localhost Web App URL:")
    print(" -> http://localhost:5000")
    print("=========================================================")
    app.run(host='0.0.0.0', port=5000, debug=False)
