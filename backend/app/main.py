from fastapi import FastAPI, HTTPException
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from app.models import QueryInput
from app.vector_store import init_vector_store
from app.agent import setup_qa_chain, fallback_search, is_insufficient_answer, build_professor_prompt
from app.utils import log_feedback
from app.dspy_feedback import refiner
from app.guardrails_config import GuardrailsManager
from dotenv import load_dotenv
from datetime import datetime
import logging

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Secure Math Tutor API", version="2.0.0")

# Initialize components
vectordb = init_vector_store()
qa_chain, llm = setup_qa_chain(vectordb)
guardrails_manager = GuardrailsManager(llm=llm)
origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/ask")
async def ask_question(query: QueryInput,request: Request):
    """
    Endpoint with vector store RAG and fallback web search for math questions
    """
    try:
        logger.info(f"Incoming JSON: {await request.json()}")
        # Step 1: Input Validation
        input_validation = guardrails_manager.validate_input(query.question)
        if not input_validation["valid"]:
            logger.warning(f"Input validation failed: {input_validation['error']}")
            raise HTTPException(
                status_code=400,
                detail={
                    "error": input_validation["error"],
                    "type": "input_validation_error"
                }
            )

        processed_question = input_validation["processed_input"]
        logger.info(f"Input validated: {query.question[:50]}...")

        # Step 2: Try Vector Store QA
        rag_response = qa_chain({"query": processed_question})
        answer = rag_response["result"]
        source_docs = rag_response.get("source_documents", [])

        used_fallback = False

        # Step 3: Fallback to Web Search if needed
        if is_insufficient_answer(answer, source_docs):
            logger.info("Insufficient RAG answer — falling back to web search")
            web_context = fallback_search(processed_question)
            fallback_prompt = build_professor_prompt(web_context, processed_question)
            answer = llm.invoke(fallback_prompt)
            used_fallback = True

        # Step 4: Handle Feedback if provided
        if query.user_feedback:
            logger.info("Processing user feedback")
            refined = refiner(
                original_question=query.question,
                original_answer=query.original_answer,
                human_feedback=query.user_feedback
            )
            answer = refined.revised_answer
            log_feedback(query.question, answer, query.user_feedback)

        # Step 5: Output Validation
        output_validation = guardrails_manager.validate_output(str(answer))
        if not output_validation["valid"]:
            logger.error(f"Output validation failed: {output_validation['error']}")
            return {
                "response": """I apologize, but I cannot provide a complete response to your question at this time. 
Please try rephrasing your mathematics question, and I'll do my best to help you learn step by step.

If you're working on a specific math problem, please provide:
1. The complete problem statement
2. What type of math this is (algebra, geometry, calculus, etc.)
3. Any specific steps you're struggling with
""",
                "validation_warning": "Response was modified for safety"
            }

        processed_response = output_validation["processed_response"]
        logger.info("Output validated successfully")

        return {
            "response": processed_response.strip(),
            "used_fallback": used_fallback,
            "validation_passed": True,
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "An unexpected error occurred while processing your mathematics question.",
                "type": "internal_server_error"
            }
        )


@app.get("/")
def read_root():
    return {
        "message": "Secure Agentic RAG Math Tutor is running with Guardrails protection",
        "features": [
            "Input validation and filtering",
            "Output safety checks",
            "Mathematics-focused content only",
            "Educational structure enforcement",
            "Toxicity and profanity filtering"
        ],
        "version": "2.0.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "guardrails_active": True,
        "timestamp": datetime.now().isoformat()
    }
