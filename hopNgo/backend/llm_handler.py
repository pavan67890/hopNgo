from langchain_openai import ChatOpenAI
import json
import os
from dotenv import load_dotenv
from logger import llm_logger

# Load environment variables
load_dotenv()

# Initialize the LLM client
def get_llm_client():
    # Use OpenAI API with proper error handling
    llm_logger.info("Initializing LLM client")
    try:
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.7
        )
        llm_logger.info("LLM client initialized successfully with OpenAI")
        return llm
    except Exception as e:
        llm_logger.error(f"Error initializing LLM: {str(e)}", exc_info=True)
        llm_logger.warning("Falling back to mock LLM implementation")
        # Return a mock LLM for development/testing
        return MockLLM()

class MockLLM:
    """Mock LLM class for development/testing when API is unavailable"""
    def invoke(self, prompt):
        llm_logger.info("MockLLM: Processing prompt")
        llm_logger.debug(f"MockLLM: Prompt content: {prompt[:100]}...")
        
        # Return a simple mock response based on the prompt content
        if "extract travel details" in prompt:
            llm_logger.info("MockLLM: Returning travel details response")
            response = """
            {
                "needs_clarification": false,
                "origin": "New York",
                "destination": "Boston",
                "date": "tomorrow",
                "preferred_time": "morning",
                "budget": null,
                "journey_duration": null,
                "travel_type": "train"
            }
            """
            llm_logger.debug(f"MockLLM: Response: {response}")
            return MockResponse(response)
        elif "analyze these travel options" in prompt:
            llm_logger.info("MockLLM: Returning travel recommendation")
            response = "I recommend taking the 9:00 AM Amtrak train from New York to Boston. It's a comfortable 4-hour journey with scenic views along the coast. The ticket costs approximately $79, which is a good value for this route."
            llm_logger.debug(f"MockLLM: Response: {response}")
            return MockResponse(response)
        else:
            llm_logger.info("MockLLM: Returning default action response")
            return MockResponse('{"action": "finish"}')

class MockResponse:
    """Mock response object that mimics the structure of LangChain responses"""
    def __init__(self, content):
        self.content = content

def parse_intent(user_command):
    """
    Parse the user's command to extract travel intent and details.
    Ask follow-up questions if necessary information is missing.
    """
    llm_logger.info(f"Parsing user intent from command: '{user_command}'")
    llm = get_llm_client()
    
    prompt = f"""
    You are Travi, an AI travel assistant. Analyze the user's command and extract travel details.
    
    User command: "{user_command}"
    
    Extract the following information:
    - Origin location
    - Destination location
    - Travel date
    - Preferred time of travel (morning, afternoon, evening, night)
    - Budget constraints
    - Journey duration preferences
    - Travel type (train, bus, flight, or any)
    
    If any essential information is missing (origin, destination, date), formulate a follow-up question to ask the user.
    If all essential information is present, extract as many preferences as possible from the command.
    
    Return your response as a JSON object with the following structure:
    {{
        "needs_clarification": true/false,
        "clarification_question": "Your follow-up question here if needed",
        "origin": "extracted origin or null",
        "destination": "extracted destination or null",
        "date": "extracted date or null",
        "preferred_time": "extracted time preference or null",
        "budget": "extracted budget constraint or null",
        "journey_duration": "extracted duration preference or null",
        "travel_type": "extracted travel type or 'any'"
    }}
    """
    
    llm_logger.info("Sending prompt to LLM")
    llm_logger.debug(f"Prompt: {prompt}")
    
    try:
        response = llm.invoke(prompt)
        llm_logger.info("Received response from LLM")
        llm_logger.debug(f"Raw response: {response.content}")
        
        # Extract JSON from the response
        response_text = response.content
        json_start = response_text.find('{')
        json_end = response_text.rfind('}') + 1
        json_str = response_text[json_start:json_end]
        
        parsed_json = json.loads(json_str)
        llm_logger.info(f"Successfully parsed intent: origin={parsed_json.get('origin')}, destination={parsed_json.get('destination')}, date={parsed_json.get('date')}")
        return parsed_json
    except Exception as e:
        llm_logger.error(f"Error parsing LLM response: {str(e)}", exc_info=True)
        llm_logger.warning("Returning default clarification response")
        return {
            "needs_clarification": True,
            "clarification_question": "I'm having trouble understanding your request. Could you please tell me where you want to travel from, where to, and on what date?"
        }

def get_next_action(html_content, current_objective):
    """
    Determine the next action to take based on the current webpage and objective.
    """
    llm = get_llm_client()
    
    prompt = f"""
    You are an expert web automation pilot. Your task is to navigate a travel website to find the best options.
    
    Current objective: {current_objective}
    
    Here is a simplified version of the current webpage:
    ```html
    {html_content}
    ```
    
    Based on the current state of the page and the objective, determine the single next action to take.
    Choose from these actions:
    1. click - Click on an element (provide the selector)
    2. type - Type text into an input field (provide the selector and text)
    3. scroll - Scroll the page (provide direction: up, down)
    4. scrape - Extract data from the page (provide what to extract)
    5. finish - End the automation process (when objective is complete)
    
    Return your decision as a JSON object with the following structure:
    {{
        "action": "click/type/scroll/scrape/finish",
        "selector": "CSS selector if applicable",
        "text": "Text to type if applicable",
        "direction": "Scroll direction if applicable",
        "data_to_extract": "Description of data to extract if applicable"
    }}
    
    Only include the relevant fields for the chosen action.
    """
    
    response = llm.invoke(prompt)
    
    try:
        # Extract JSON from the response
        response_text = response.content
        json_start = response_text.find('{')
        json_end = response_text.rfind('}') + 1
        json_str = response_text[json_start:json_end]
        
        return json.loads(json_str)
    except Exception as e:
        print(f"Error parsing LLM response: {str(e)}")
        return {"action": "finish", "error": str(e)}

def analyze_results(results, user_preferences):
    """
    Analyze the scraped travel options and provide a recommendation based on user preferences.
    """
    # First check if we have any results to analyze
    if not results or len(results) == 0:
        return "I couldn't find any travel options matching your criteria. Would you like to try with different dates or destinations?"
    
    llm = get_llm_client()
    
    # Convert results to a string representation
    results_str = json.dumps(results, indent=2)
    
    # Extract user preferences
    origin = user_preferences.get('origin', 'unknown')
    destination = user_preferences.get('destination', 'unknown')
    date = user_preferences.get('date', 'unknown')
    preferred_time = user_preferences.get('preferred_time')
    budget = user_preferences.get('budget')
    journey_duration = user_preferences.get('journey_duration')
    travel_type = user_preferences.get('travel_type', 'any')
    
    prompt = f"""
    You are Travi, an expert AI travel assistant. Analyze these travel options and provide a recommendation.
    
    User is traveling from {origin} to {destination} on {date}.
    
    Additional preferences:
    - Preferred time: {preferred_time if preferred_time else 'Not specified'}
    - Budget constraints: {budget if budget else 'Not specified'}
    - Journey duration preferences: {journey_duration if journey_duration else 'Not specified'}
    - Travel type preference: {travel_type}
    
    Here are the travel options I found:
    {results_str}
    
    Analyze these options and recommend the best one based on the user's preferences.
    If there are multiple good options, mention the top 2-3 with their pros and cons.
    If the user had specific preferences, explain how your recommendation meets those preferences.
    Keep your response conversational and helpful, like a travel agent would speak.
    
    Your recommendation should be 3-5 sentences long.
    """
    
    response = llm.invoke(prompt)
    return response.content