from app.config import FEEDBACK_LOG_PATH

def log_feedback(question, response, feedback):
    with open(FEEDBACK_LOG_PATH, "a") as f:
        f.write(f"QUESTION: {question}\nRESPONSE: {response}\nFEEDBACK: {feedback}\n\n")
