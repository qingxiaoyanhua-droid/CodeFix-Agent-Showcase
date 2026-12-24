"""Offline walkthrough. Only fixed, trusted examples are executed."""
import json
import tempfile
from pathlib import Path

from src.core.cot_react_agent import CoTReActAgent, ReflectionMemory, SessionStore, SkillManager

BUG = "def add(a, b):\n    return a - b"
FIX = "def add(a, b):\n    return a + b"
CASES = [{"function": "add", "input": [a, b], "output": a + b}
         for a, b in [(2, 3), (-2, 4), (0, 0)]]


def replay(first=BUG, second=FIX):
    candidates = iter([first, second])

    def generate(prompt, system=""):
        return "<fixed_code>\n" + next(candidates) + "\n</fixed_code>"

    def review(prompt, system=""):
        if "senior code reviewer" in system:
            return json.dumps({"status": "BUG_DETECTED", "hint": "Use addition."})
        return "{}"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        agent = CoTReActAgent(
            generate, review, max_iterations=2,
            reflection_memory=ReflectionMemory(memory_path=str(root / "reflections.json")),
            skill_manager=SkillManager(skills_dir=str(root / "skills")),
            session_store=SessionStore(sessions_dir=str(root / "sessions")),
        )
        return agent.fix_bug("Return the sum of two numbers", BUG, CASES)


if __name__ == "__main__":
    result = replay()
    for item in result.iterations:
        verification = item.execution_result
        print(f"Attempt {item.iteration}: {verification.success} {verification.error_message or ''}")
    print(result.fixed_code)
    if not result.success or len(result.iterations) != 2:
        raise SystemExit("Unexpected replay outcome")
