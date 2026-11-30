"""Interactive command-line interface for the natural-language agent."""

from agent.llm_agent import chat


def confirm_operation(prompt: str) -> bool:
    """Ask the local CLI user to approve a consequential API operation."""
    answer = input(f"\nCONFIRMATION REQUIRED: {prompt}\nProceed? [y/N]: ").strip()
    return answer.casefold() in {"y", "yes"}


def report_operation(tool_name: str) -> None:
    """Tell the CLI user which service operation the agent selected."""
    labels = {"create_order": "Validate and place order"}
    print(f"Agent: {labels.get(tool_name, tool_name.replace('_', ' ').capitalize())}...")


def main() -> None:
    """Run the interactive agent until the user exits."""
    print("Business Service AI Agent")
    print("Customer, Product, and Order services | type 'exit' to quit")
    while True:
        try:
            request = input("\nYou: ").strip()
            if request.casefold() in {"exit", "quit"}:
                print("Agent: Goodbye.")
                return
            if not request:
                continue
            print("Agent: Working on your request...")
            print(
                f"Agent: {chat(request, confirm=confirm_operation, on_tool=report_operation)}"
            )
        except KeyboardInterrupt:
            print("\nAgent: Goodbye.")
            return
        except EOFError:
            print("\nAgent: Goodbye.")
            return


if __name__ == "__main__":
    main()
