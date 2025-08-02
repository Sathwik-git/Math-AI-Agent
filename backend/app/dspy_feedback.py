import dspy
import os

gemini_lm = dspy.LM('gemini-2.0-flash', api_key=os.getenv('GEMINI_API_KEY'))
dspy.settings.configure(lm=gemini_lm)



# Define the feedback signature
class FeedbackSignature(dspy.Signature):
    original_question = dspy.InputField(desc="The original question from the user")
    original_answer = dspy.InputField(desc="The initial answer given by the LLM")
    human_feedback = dspy.InputField(desc="Feedback from the user")
    revised_answer = dspy.OutputField(desc="The improved response after feedback")

# Initialize DSPy module
refiner = dspy.ChainOfThought(FeedbackSignature)

