from langchain.chains import RetrievalQA
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.tools import DuckDuckGoSearchRun
from langchain.prompts import PromptTemplate
import logging

logger = logging.getLogger(__name__)

def _professor_prompt_template():
    return PromptTemplate(
        input_variables=["context", "question"],
        template="""
You are a math professor who explains concepts clearly and step-by-step to students.

Use the context below to solve the problem. If the context doesn't have sufficient information to answer the question, clearly state that you need more information.

- Label each step clearly (e.g., Step 1, Step 2, etc.)
- Explain what you're doing and why in each step.
- End with a clearly marked Final Answer.
- If you cannot solve the problem with the given context, say "INSUFFICIENT_CONTEXT" at the beginning of your response.

Context: {context}

Question: {question}

Answer: """)

def setup_qa_chain(vectordb):
    retriever = vectordb.as_retriever(search_kwargs={"k": 3})
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash")
    
    prompt = _professor_prompt_template()
    rag_chain = RetrievalQA.from_chain_type(
        llm=llm,
        retriever=retriever,
        chain_type="stuff",
        chain_type_kwargs={"prompt": prompt},
    )
    rag_chain.return_source_documents = True
    return rag_chain, llm

def fallback_search(query: str):
    """Search the web for math-related information"""
    try:
        search_tool = DuckDuckGoSearchRun()
        # Add math-specific search terms to improve results
        math_query = f"mathematics {query} formula solution explanation"
        results = search_tool.run(math_query)
        logger.info(f"Web search completed for: {query}")
        return results
    except Exception as e:
        logger.error(f"Web search failed: {str(e)}")
        return "Web search failed. Please try a different approach."

def build_professor_prompt(context: str, question: str) -> str:
    """Build a prompt for the professor using web search context"""
    prompt_template = PromptTemplate(
        input_variables=["context", "question"],
        template="""
You are a math professor who explains concepts clearly and step-by-step to students.

Based on the web search results below, provide a comprehensive answer to the student's question.

- Label each step clearly (e.g., Step 1, Step 2, etc.)
- Explain what you're doing and why in each step.
- End with a clearly marked Final Answer.
- Use only reliable mathematical information from the search results.

Web Search Results: {context}

Question: {question}

Answer: """)
    
    return prompt_template.format(context=context, question=question)

def is_insufficient_answer(answer: str, source_docs: list) -> bool:
    """
    Determine if the RAG answer is insufficient and requires fallback to web search.
    
    Returns True if fallback is needed, False otherwise.
    """
    answer_lower = answer.lower()
    
    # Check for explicit insufficient context indicators
    insufficient_indicators = [
        "insufficient_context",
        "context provided does not contain",
        "context doesn't have",
        "i don't know",
        "i cannot answer",
        "i am sorry",
        "cannot solve",
        "not enough information",
        "insufficient information",
        "please verify your final result"  # This is often a sign of uncertainty
    ]
    
    # Check if answer contains any insufficient indicators
    has_insufficient_indicator = any(indicator in answer_lower for indicator in insufficient_indicators)
    
    # Check if answer is too short (likely incomplete)
    is_too_short = len(answer.strip()) < 50  # Increased threshold for math answers
    
    # Check if answer has no substantial mathematical content
    # A good math answer should have steps, numbers, or mathematical terms
    has_math_content = any(term in answer_lower for term in [
        'step', 'formula', 'equation', 'calculate', 'solve', 'answer', 
        'theorem', 'proof', 'derivative', 'integral', 'sin', 'cos', 'tan'
    ])
    
    # Check if we have no source documents AND no meaningful content
    no_sources_and_poor_content = not source_docs and not has_math_content
    
    # Log the decision for debugging
    should_fallback = (
        has_insufficient_indicator or 
        is_too_short or 
        no_sources_and_poor_content
    )
    
    if should_fallback:
        logger.info(f"Triggering fallback - Insufficient answer detected:")
        logger.info(f"  - Has insufficient indicator: {has_insufficient_indicator}")
        logger.info(f"  - Is too short: {is_too_short}")
        logger.info(f"  - No sources and poor content: {no_sources_and_poor_content}")
        logger.info(f"  - Source docs count: {len(source_docs) if source_docs else 0}")
    
    return should_fallback

def evaluate_answer_quality(answer: str, question: str) -> dict:
    """
    Additional function to evaluate answer quality for monitoring
    """
    answer_lower = answer.lower()
    question_lower = question.lower()
    
    # Check for mathematical completeness
    has_steps = "step" in answer_lower
    has_final_answer = "final answer" in answer_lower
    has_explanation = len(answer.strip()) > 100
    
    # Check for mathematical terms relevant to the question
    math_terms = ['formula', 'equation', 'theorem', 'proof', 'calculate', 'solve']
    has_relevant_math = any(term in answer_lower for term in math_terms)
    
    # Check for specific math functions if mentioned in question
    if any(func in question_lower for func in ['sin', 'cos', 'tan', 'log', 'ln']):
        has_trig_content = any(func in answer_lower for func in ['sin', 'cos', 'tan', 'degree', 'radian'])
    else:
        has_trig_content = True  # Not applicable
    
    quality_score = sum([has_steps, has_final_answer, has_explanation, has_relevant_math, has_trig_content])
    
    return {
        "quality_score": quality_score,
        "max_score": 5,
        "has_steps": has_steps,
        "has_final_answer": has_final_answer,
        "has_explanation": has_explanation,
        "has_relevant_math": has_relevant_math,
        "has_trig_content": has_trig_content,
        "is_high_quality": quality_score >= 3
    }