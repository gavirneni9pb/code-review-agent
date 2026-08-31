import argparse
import glob
import uuid

from langgraph.types import Command

from .graph import build_graph
from .tools.file_loader import load_files


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-agent code review")
    parser.add_argument(
        "paths",
        nargs="*",
        default=sorted(glob.glob("samples/*.py")),
        help="Files to review (defaults to everything in samples/)",
    )
    parser.add_argument(
        "--auto-approve",
        action="store_true",
        help="Skip the human approval prompt and save the report automatically (for CI/demo runs).",
    )
    args = parser.parse_args()

    if not args.paths:
        parser.error("No files given and samples/ is empty.")

    graph = build_graph()
    thread_config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    files = load_files(args.paths)
    print(f"Reviewing {len(files)} file(s): {', '.join(f['path'] for f in files)}")
    print("Running bugs / security / test-coverage agents in parallel...\n")

    result = graph.invoke({"files": files}, config=thread_config)

    interrupt_payload = result["__interrupt__"][0].value
    print(interrupt_payload["report"])
    print("\n" + "=" * 72)

    if args.auto_approve:
        decision = "approve"
        print("--auto-approve set: approving without a prompt.")
    else:
        answer = input("Save this report to outputs/review_report.md? [y/N]: ").strip().lower()
        decision = "approve" if answer == "y" else "reject"

    final_state = graph.invoke(Command(resume=decision), config=thread_config)

    if final_state.get("saved_path"):
        print(f"\nSaved report to {final_state['saved_path']}")
    else:
        print("\nReport not saved (rejected by reviewer).")


if __name__ == "__main__":
    main()
