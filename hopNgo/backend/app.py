from flask import Flask, request, jsonify
from flask_cors import CORS
import threading
import time
import json
from llm_handler import parse_intent, analyze_results
from automation_controller import run_automation
from logger import app_logger

app = Flask(__name__)
CORS(app)

# Log all requests
@app.before_request
def log_request():
    app_logger.info(f"Request: {request.method} {request.path} - Headers: {dict(request.headers)}")
    if request.data:
        app_logger.debug(f"Request data: {request.get_data(as_text=True)}")

# Log all responses
@app.after_request
def log_response(response):
    app_logger.info(f"Response: {response.status} - {response.status_code}")
    app_logger.debug(f"Response data: {response.get_data(as_text=True)}")
    return response

# Global state to store automation results
automation_state = {
    "status": "idle",
    "result": None,
    "recommendation": None
}

@app.route('/api/process_voice_command', methods=['POST'])
def process_voice_command():
    app_logger.info("Processing voice command")
    data = request.json
    command = data.get('command', '')
    
    app_logger.info(f"Received command: '{command}'")
    
    if not command:
        app_logger.warning("No command provided in request")
        return jsonify({"error": "No command provided"}), 400
    
    try:
        # Parse the user's intent using the LLM
        app_logger.info("Calling LLM to parse intent")
        intent_response = parse_intent(command)
        app_logger.info(f"LLM intent response: {json.dumps(intent_response)}")
        
        # If the LLM needs more information, return a clarification question
        if intent_response.get('needs_clarification'):
            app_logger.info("Clarification needed, returning question to user")
            return jsonify({
                "type": "clarification",
                "message": intent_response.get('clarification_question')
            })
        
        # If we have all the information, start the automation process
        app_logger.info("Starting automation process")
        automation_state["status"] = "in_progress"
        
        # Start automation in a separate thread
        thread = threading.Thread(
            target=run_automation_task,
            args=(intent_response,)
        )
        thread.daemon = True
        thread.start()
        app_logger.info(f"Automation thread started with ID: {thread.ident}")
        
        response_message = f"I'll search for {intent_response.get('travel_type', 'travel')} options from {intent_response.get('origin')} to {intent_response.get('destination')} on {intent_response.get('date')}. Please wait while I gather information."
        app_logger.info(f"Returning confirmation: {response_message}")
        
        return jsonify({
            "type": "confirmation",
            "message": response_message
        })
    except Exception as e:
        app_logger.error(f"Error processing voice command: {str(e)}", exc_info=True)
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@app.route('/api/get_final_recommendation', methods=['GET'])
def get_final_recommendation():
    app_logger.info(f"Checking recommendation status: {automation_state['status']}")
    
    if automation_state["status"] == "idle":
        app_logger.info("Automation not started yet")
        return jsonify({"status": "not_started"})
    
    if automation_state["status"] == "in_progress":
        app_logger.info("Automation still in progress")
        return jsonify({"status": "in_progress"})
    
    if automation_state["status"] == "complete":
        app_logger.info("Automation complete, returning recommendation")
        app_logger.debug(f"Recommendation: {automation_state['recommendation']}")
        return jsonify({
            "status": "complete",
            "recommendation": automation_state["recommendation"]
        })
    
    app_logger.warning("Automation in error state")
    return jsonify({"status": "error", "message": "An error occurred during automation"})

def run_automation_task(intent_data):
    app_logger.info(f"Starting automation task with intent: {json.dumps(intent_data)}")
    try:
        # Run the automation to gather travel options
        app_logger.info("Calling automation controller")
        results = run_automation(intent_data)
        app_logger.info(f"Received {len(results) if results else 0} results from automation")
        app_logger.debug(f"Raw results: {json.dumps(results) if results else 'None'}")
        
        # Store the raw results
        automation_state["result"] = results
        
        # Analyze the results and generate a recommendation
        if results and len(results) > 0:
            app_logger.info("Analyzing results to generate recommendation")
            recommendation = analyze_results(results, intent_data)
            app_logger.info("Recommendation generated successfully")
            app_logger.debug(f"Recommendation: {recommendation}")
            automation_state["recommendation"] = recommendation
        else:
            app_logger.warning("No results found, setting default recommendation")
            automation_state["recommendation"] = "I couldn't find any travel options matching your criteria. Would you like to try with different dates or destinations?"
        
        # Update the state to complete
        app_logger.info("Automation task completed successfully")
        automation_state["status"] = "complete"
    except Exception as e:
        app_logger.error(f"Error in automation: {str(e)}", exc_info=True)
        automation_state["status"] = "error"
        automation_state["recommendation"] = f"Sorry, I encountered an error while searching for travel options: {str(e)}. Please try again later."

if __name__ == '__main__':
    app.run(debug=True, port=5000)