from pathlib import Path

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .agents.bugs_agent import analyze_bugs
from .agents.orchestrator import orchestrate
from .agents.security_agent import analyze_security
from .agents.test_coverage_agent import analyze_test_coverage
from .state import ReviewState

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"


def human_approval(state: ReviewState) -> dict:
    """Pause the graph and hand the drafted report to a human before anything is written.

    Saving the report is the only write action in this agent, so per the framework it
    always waits for approval — analysis (reads) upstream stays fully autonomous.
    """
    decision = interrupt({"report": state["report"]})
    return {"approval_decision": decision}


def save_report(state: ReviewState) -> dict:
    if state.get("approval_decision") != "approve":
        return {"saved_path": None}

    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = OUTPUT_DIR / "review_report.md"
    out_path.write_text(state["report"], encoding="utf-8")
    return {"saved_path": str(out_path)}


def build_graph():
    graph = StateGraph(ReviewState)

    graph.add_node("bugs", analyze_bugs)
    graph.add_node("security", analyze_security)
    graph.add_node("tests", analyze_test_coverage)
    graph.add_node("orchestrator", orchestrate)
    graph.add_node("human_approval", human_approval)
    graph.add_node("save_report", save_report)

    graph.add_edge(START, "bugs")
    graph.add_edge(START, "security")
    graph.add_edge(START, "tests")
    graph.add_edge("bugs", "orchestrator")
    graph.add_edge("security", "orchestrator")
    graph.add_edge("tests", "orchestrator")
    graph.add_edge("orchestrator", "human_approval")
    graph.add_edge("human_approval", "save_report")
    graph.add_edge("save_report", END)

    return graph.compile(checkpointer=MemorySaver())
