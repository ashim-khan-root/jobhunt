"""Thinking partner — Socratic questioning for stuck problems."""

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE / "jobhunt"))


def thinking_partner(problem: str, llm_call=None):
    if llm_call:
        prompt = f"""You are a Socratic thinking partner. The user is stuck on this problem:

"{problem}"

Ask 2-3 clarifying questions before giving advice. Help them think through:
1. What exactly is the blocker?
2. What have they already tried?
3. What assumptions might be wrong?
4. What's the smallest possible next step?

Be curious, not prescriptive. Guide through questions, don't just answer."""
        return llm_call("You are a Socratic thinking partner. Ask questions, don't lecture.", prompt)

    print("=== Thinking Partner ===")
    print(f"Problem: {problem}\n")
    print("Let me help you think through this:\n")
    print("1. What specifically is blocking you?")
    print("2. What have you already tried?")
    print("3. What assumption might be wrong here?")
    print("4. What's the smallest possible next step?")
    print("\nThink about these, then tell me more.")


if __name__ == "__main__":
    problem = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "I don't know what to focus on"
    thinking_partner(problem)
