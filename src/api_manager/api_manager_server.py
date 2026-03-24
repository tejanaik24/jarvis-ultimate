from flask import Flask, request, jsonify
import os
import sys

# Add the parent directory of api_manager to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from api_manager.api_manager import APIManager

app = Flask(__name__)
api_manager = APIManager()

@app.route('/route_model', methods=['POST'])
def route_model():
    data = request.json
    task_description = data.get('task_description')
    long_context_flag = data.get('long_context_flag', False)

    if not task_description:
        return jsonify({'error': 'task_description is required'}), 400

    response = api_manager.query_model(task_description=task_description, long_context_flag=long_context_flag)
    # Return only the 'response' field from the manager's output for cleaner API response
    return jsonify({"model": response.get("model"), "response": response.get("response"), "api_key_used": response.get("api_key_used")})

if __name__ == '__main__':
    # In a real scenario, you'd manage the port more robustly
    app.run(host='0.0.0.0', port=5000)