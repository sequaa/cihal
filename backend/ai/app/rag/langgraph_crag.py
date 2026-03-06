"""LangGraph CRAG (Corrective RAG) implementation for OPIc evaluation."""

import logging
from typing import Literal

from langgraph.graph import StateGraph, END

from app.rag.state import EvaluationState
from app.rag.document_grader import get_document_grader
from app.rag.query_transformer import get_query_transformer
from app.rag.hybrid_retriever import get_hybrid_retriever
from app.rag.vector_store import search_reranked

logger = logging.getLogger(__name__)

# Maximum retries for query transformation
MAX_RETRIES = 2


def retrieve_node(state: EvaluationState) -> EvaluationState:
    """
    Retrieve documents from vector store.

    This is the entry node that fetches documents based on the current query.
    """
    query = state.get("query", "")

    if not query:
        logger.warning("Empty query, using default evaluation query")
        target_level = state.get("target_level", "IH")
        query = f"OPIc {target_level} 평가 기준 발음 유창성"

    logger.info(f"Retrieving documents for query: {query[:50]}...")

    # Use reranked search for better precision (fetches 15, reranks to top 5)
    # Hybrid search can be used if BM25 index is built
    documents = search_reranked(query, k=5, fetch_k=15)

    logger.info(f"Retrieved {len(documents)} documents")

    return {
        **state,
        "documents": documents,
    }


def grade_documents_node(state: EvaluationState) -> EvaluationState:
    """
    Grade retrieved documents for relevance.

    Uses DocumentGrader to determine if documents are relevant
    to the evaluation task.
    """
    documents = state.get("documents", [])
    query = state.get("query", "")

    if not documents:
        logger.warning("No documents to grade")
        return {
            **state,
            "grade_result": "not_relevant",
        }

    grader = get_document_grader()

    # First do quick keyword-based pre-filter
    quick_result = grader.quick_grade(documents, query)

    if quick_result == "not_relevant":
        # If quick grade fails, don't waste LLM calls
        logger.info("Quick grade: not relevant, skipping LLM grading")
        return {
            **state,
            "grade_result": "not_relevant",
        }

    # Do full LLM-based grading
    relevant_docs, grade_result = grader.grade_documents(documents, query)

    return {
        **state,
        "documents": relevant_docs if relevant_docs else documents,
        "grade_result": grade_result,
    }


def transform_query_node(state: EvaluationState) -> EvaluationState:
    """
    Transform query for better retrieval.

    Called when documents are deemed not relevant.
    """
    query = state.get("query", "")
    question = state.get("question", "")
    target_level = state.get("target_level", "IH")
    retry_count = state.get("retry_count", 0)

    transformer = get_query_transformer()

    new_query = transformer.transform(
        query=query,
        question=question,
        target_level=target_level,
        retry_count=retry_count,
    )

    logger.info(f"Query transformed (retry {retry_count + 1}): {new_query[:50]}...")

    return {
        **state,
        "query": new_query,
        "retry_count": retry_count + 1,
    }


def decide_next_step(
    state: EvaluationState,
) -> Literal["transform_query", "evaluate"]:
    """
    Conditional edge: decide whether to transform query or proceed to evaluation.

    Returns:
        "transform_query" if documents not relevant and retries remaining
        "evaluate" if documents are relevant or max retries reached
    """
    grade_result = state.get("grade_result", "")
    retry_count = state.get("retry_count", 0)

    if grade_result == "relevant":
        logger.info("Documents relevant, proceeding to evaluation")
        return "evaluate"

    if retry_count >= MAX_RETRIES:
        logger.info(f"Max retries ({MAX_RETRIES}) reached, proceeding with current documents")
        return "evaluate"

    logger.info(f"Documents not relevant, transforming query (retry {retry_count + 1})")
    return "transform_query"


def build_crag_graph() -> StateGraph:
    """
    Build the CRAG workflow graph.

    Graph structure:
        retrieve -> grade_documents -> [conditional]
                                        ├─ relevant -> END
                                        └─ not_relevant -> transform_query -> retrieve

    Note: The actual evaluation is done separately after the graph completes.
    This graph only handles the retrieval and document grading loop.
    """
    # Create graph with state schema
    workflow = StateGraph(EvaluationState)

    # Add nodes
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("grade_documents", grade_documents_node)
    workflow.add_node("transform_query", transform_query_node)

    # Add edges
    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "grade_documents")

    # Conditional edge from grade_documents
    workflow.add_conditional_edges(
        "grade_documents",
        decide_next_step,
        {
            "evaluate": END,
            "transform_query": "transform_query",
        },
    )

    # transform_query leads back to retrieve
    workflow.add_edge("transform_query", "retrieve")

    return workflow


# Compiled graph instance
_compiled_graph = None


def get_crag_graph():
    """Get or create the compiled CRAG graph."""
    global _compiled_graph
    if _compiled_graph is None:
        workflow = build_crag_graph()
        _compiled_graph = workflow.compile()
    return _compiled_graph


def run_crag_retrieval(
    query: str,
    question: str,
    target_level: str = "IH",
    speech_analysis: dict | None = None,
) -> EvaluationState:
    """
    Run CRAG retrieval workflow.

    This function runs the CRAG loop to get relevant documents
    for OPIc evaluation.

    Args:
        query: Initial search query
        question: OPIc question being evaluated
        target_level: Target OPIc level
        speech_analysis: Speech analysis results (optional)

    Returns:
        Final EvaluationState with retrieved documents
    """
    from app.rag.state import create_initial_state

    # Create initial state
    initial_state = create_initial_state(
        transcript="",  # Not needed for retrieval
        question=question,
        speech_analysis=speech_analysis or {},
        target_level=target_level,
    )
    initial_state["query"] = query

    # Run the graph
    graph = get_crag_graph()

    logger.info(f"Running CRAG retrieval for: {query[:50]}...")

    final_state = graph.invoke(initial_state)

    logger.info(
        f"CRAG complete: {len(final_state.get('documents', []))} documents, "
        f"grade={final_state.get('grade_result')}, "
        f"retries={final_state.get('retry_count', 0)}"
    )

    return final_state
