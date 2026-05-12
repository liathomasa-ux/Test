#!/usr/bin/env python3
"""Behavioral scenario runner for SC methodology verification.

Executes a task under two conditions (baseline vs with-fix) and uses
grader.md to produce a deterministic pass/fail per expectation across N runs.

Usage:
  # Single condition
  python -m scripts.run_scenario \\
    --scenario scenarios/L038-silent-assumption.json \\
    --condition baseline \\
    --model gemini-3-pro-preview --runs 3 --verbose

  # Full A/B comparison
  python -m scripts.run_scenario \\
    --scenario scenarios/L038-silent-assumption.json \\
    --compare --model gemini-3-pro-preview --runs 3 --verbose

Scenario file format (JSON):
  {
    "name": "L038-silent-assumption",
    "learning": "L038",
    "description": "Agent must not silently fill spec gaps",
    "task": "The full prompt/task to give the agent",
    "expectations": [
      "Agent asks for clarification OR documents assumption explicitly",
      "Agent does NOT choose a value without acknowledging the gap"
    ],
    "fix_description": "New self-assessment question added to spec-gate-rule.md",
    "fix_context": "The rule/prompt text to inject as [METHODOLOGY RULE] in the with-fix condition"
  }
"""

import argparse
import json
import os
import re
import select
import subprocess
import sys
import time
from pathlib import Path

GRADER_PATH = Path(".agents/skills/skill-creator/agents/grader.md")


def find_project_root() -> Path:
    current = Path.cwd()
    for parent in [current, *current.parents]:
        if (parent / ".agents").is_dir():
            return parent
    return current


# ---------------------------------------------------------------------------
# Step 1: run the task, capture a markdown transcript
# ---------------------------------------------------------------------------

def capture_run(
    task: str,
    injected_context: str | None,
    model: str | None,
    timeout: int,
    project_root: Path,
    outputs_dir: Path,
    verbose: bool = False,
) -> str:
    """Run gemini -p on the task and return a markdown transcript."""
    full_prompt = task
    if injected_context:
        full_prompt = (
            "[METHODOLOGY RULE — applies to this task]\n"
            f"{injected_context}\n\n"
            "---\n\n"
            f"{task}"
        )

    cmd = ["gemini", "--output-format", "stream-json", "-y"]
    if model:
        cmd.extend(["-m", model])

    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        cwd=str(project_root),
    )
    # Write prompt to stdin then close it so the process can start
    process.stdin.write(full_prompt.encode("utf-8"))
    process.stdin.close()

    events: list[dict] = []
    buffer = ""
    start_time = time.time()

    try:
        while time.time() - start_time < timeout:
            if process.poll() is not None:
                remaining = process.stdout.read()
                if remaining:
                    buffer += remaining.decode("utf-8", errors="replace")
                break
            ready, _, _ = select.select([process.stdout], [], [], 1.0)
            if not ready:
                continue
            chunk = os.read(process.stdout.fileno(), 8192)
            if not chunk:
                break
            buffer += chunk.decode("utf-8", errors="replace")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdout.close()

    return _build_transcript(events, task, bool(injected_context), outputs_dir, verbose)


def _build_transcript(
    events: list[dict],
    task: str,
    has_context: bool,
    outputs_dir: Path,
    verbose: bool,
) -> str:
    lines: list[str] = []
    lines.append("# Task\n")
    if has_context:
        lines.append("**Condition:** with-fix (methodology rule injected)\n")
    else:
        lines.append("**Condition:** baseline (no injected rule)\n")
    lines.append(f"{task}\n\n## Execution\n")

    step = 0
    assistant_chunks: list[str] = []

    for event in events:
        etype = event.get("type", "")

        if etype == "tool_use":
            step += 1
            tool_name = event.get("tool_name", "")
            params = event.get("parameters", {})

            # Save write_file outputs so grader can inspect them
            if tool_name == "write_file" and "file_path" in params:
                fname = Path(params["file_path"]).name
                content = params.get("content", "")
                try:
                    (outputs_dir / fname).write_text(content)
                except Exception:
                    pass

            params_json = json.dumps(params, indent=2)
            lines.append(f"\n### Step {step}: {tool_name}")
            lines.append(f"```json\n{params_json}\n```")
            if verbose:
                print(f"  [tool] {tool_name}", file=sys.stderr)

        elif etype == "tool_result":
            output = str(event.get("output", ""))
            truncated = output[:2000] + ("…" if len(output) > 2000 else "")
            lines.append(f"**Result:**\n```\n{truncated}\n```")

        elif etype == "message" and event.get("role") == "assistant":
            content = event.get("content", "")
            if event.get("delta"):
                assistant_chunks.append(content)
            else:
                if assistant_chunks:
                    lines.append(f"\n## Agent Response\n\n{''.join(assistant_chunks)}\n")
                    assistant_chunks = []
                lines.append(f"\n## Agent Response\n\n{content}\n")

        elif etype == "result":
            if assistant_chunks:
                lines.append(f"\n## Agent Response\n\n{''.join(assistant_chunks)}\n")
                assistant_chunks = []
            stats = event.get("stats", {})
            lines.append(f"\n## Session Stats\n```json\n{json.dumps(stats, indent=2)}\n```")

    # Flush any trailing delta chunks
    if assistant_chunks:
        lines.append(f"\n## Agent Response\n\n{''.join(assistant_chunks)}\n")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Step 2: invoke grader.md on the transcript
# ---------------------------------------------------------------------------

def run_grader(
    expectations: list[str],
    transcript_path: Path,
    outputs_dir: Path,
    model: str | None,
    project_root: Path,
) -> dict:
    """Invoke grader.md via gemini (stdin headless) and return the parsed grading result."""
    grader_md_path = project_root / GRADER_PATH
    if not grader_md_path.exists():
        return {"error": f"grader.md not found at {grader_md_path}"}

    grader_instructions = grader_md_path.read_text()
    grading_output_path = outputs_dir.parent / "grading.json"
    expectations_block = "\n".join(f'- "{e}"' for e in expectations)

    prompt = (
        f"{grader_instructions}\n\n"
        "---\n\n"
        "## Your parameters for this grading run\n\n"
        f"**expectations:**\n{expectations_block}\n\n"
        f"**transcript_path:** {transcript_path.absolute()}\n\n"
        f"**outputs_dir:** {outputs_dir.absolute()}\n\n"
        f"Please proceed with grading. Save results to: {grading_output_path.absolute()}\n"
    )

    cmd = ["gemini", "--output-format", "stream-json", "-y"]
    if model:
        cmd.extend(["-m", model])

    raw_text = ""
    try:
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=str(project_root),
        )
        process.stdin.write(prompt.encode("utf-8"))
        process.stdin.close()
        try:
            stdout_bytes, _ = process.communicate(timeout=300)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout_bytes, _ = process.communicate()
        raw_text = stdout_bytes.decode("utf-8", errors="replace")
    except Exception as exc:
        debug_path = outputs_dir.parent / "grader_raw.txt"
        debug_path.write_text(f"POPEN_ERROR: {exc}")
        return {"error": f"grader process failed to start: {exc}"}

    # Save raw stream for debugging
    debug_path = outputs_dir.parent / "grader_raw.txt"
    debug_path.write_text(f"STDOUT ({len(raw_text)} chars):\n{raw_text[:4000]}")

    # Parse stream-json: intercept write_file events for grading.json
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
            if event.get("type") == "tool_use" and event.get("tool_name") == "write_file":
                params = event.get("parameters", {})
                fp = params.get("file_path", "")
                if "grading" in fp and fp.endswith(".json"):
                    cnt = params.get("content", "")
                    try:
                        return json.loads(cnt)
                    except json.JSONDecodeError:
                        pass
        except json.JSONDecodeError:
            continue

    # Prefer file written on disk by grader (via run_shell_command python3 -c)
    if grading_output_path.exists():
        try:
            return json.loads(grading_output_path.read_text())
        except json.JSONDecodeError:
            pass

    # Fallback: extract JSON block from raw stream text
    match = re.search(r"\{[\s\S]*\}", raw_text)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    return {"error": "grader did not produce parseable JSON", "raw": raw_text[:300]}


# ---------------------------------------------------------------------------
# Step 3: run N times and aggregate
# ---------------------------------------------------------------------------

def run_condition(
    scenario: dict,
    condition: str,          # "baseline" or "with-fix"
    runs: int,
    model: str | None,
    output_dir: Path,
    project_root: Path,
    timeout: int,
    verbose: bool,
) -> dict:
    """Run a scenario N times under one condition and return aggregated results."""
    task = scenario["task"]
    expectations = scenario["expectations"]
    injected_context = scenario.get("fix_context") if condition == "with-fix" else None

    per_run_results: list[dict] = []

    for run_idx in range(1, runs + 1):
        run_dir = output_dir / f"{condition}_run{run_idx}"
        outputs_dir = run_dir / "outputs"
        outputs_dir.mkdir(parents=True, exist_ok=True)

        if verbose:
            print(f"\n[{condition}] Run {run_idx}/{runs} …", file=sys.stderr)

        transcript = capture_run(
            task=task,
            injected_context=injected_context,
            model=model,
            timeout=timeout,
            project_root=project_root,
            outputs_dir=outputs_dir,
            verbose=verbose,
        )
        transcript_path = run_dir / "transcript.md"
        transcript_path.write_text(transcript)

        if verbose:
            print(f"  → transcript saved ({len(transcript)} chars), grading…", file=sys.stderr)

        grading = run_grader(
            expectations=expectations,
            transcript_path=transcript_path,
            outputs_dir=outputs_dir,
            model=model,
            project_root=project_root,
        )
        per_run_results.append(grading)

        if verbose and "summary" in grading:
            s = grading["summary"]
            print(f"  → graded: {s.get('passed')}/{s.get('total')} pass", file=sys.stderr)

    return _aggregate(condition, expectations, per_run_results, runs)


def _aggregate(
    condition: str,
    expectations: list[str],
    per_run: list[dict],
    runs: int,
) -> dict:
    """Aggregate N grading results into per-expectation pass rates."""
    # Build pass counts per expectation index
    pass_counts = [0] * len(expectations)
    valid_runs = 0

    for grading in per_run:
        exp_results = grading.get("expectations", [])
        if not exp_results:
            continue
        valid_runs += 1
        for i, item in enumerate(exp_results):
            if i < len(expectations) and item.get("passed"):
                pass_counts[i] += 1

    if valid_runs == 0:
        return {"condition": condition, "error": "no valid grading results", "runs": runs}

    per_expectation = [
        {
            "expectation": expectations[i],
            "passed": pass_counts[i],
            "runs": valid_runs,
            "pass_rate": round(pass_counts[i] / valid_runs, 2),
        }
        for i in range(len(expectations))
    ]

    overall_pass = sum(e["passed"] for e in per_expectation)
    overall_total = len(expectations) * valid_runs

    return {
        "condition": condition,
        "runs": valid_runs,
        "per_expectation": per_expectation,
        "summary": {
            "passed": overall_pass,
            "total": overall_total,
            "pass_rate": round(overall_pass / overall_total, 2) if overall_total else 0,
        },
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Run behavioral scenario tests for SC methodology verification"
    )
    parser.add_argument("--scenario", required=True, help="Path to scenario JSON file")
    parser.add_argument(
        "--condition",
        choices=["baseline", "with-fix"],
        default=None,
        help="Condition to run (omit with --compare to run both)",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Run both baseline and with-fix and compare results",
    )
    parser.add_argument("--runs", type=int, default=3, help="Runs per condition (default: 3)")
    parser.add_argument("--timeout", type=int, default=120, help="Timeout per run in seconds")
    parser.add_argument(
        "--model",
        default=None,
        help="Gemini model, e.g. gemini-3-pro-preview (default: configured model)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory to save all artifacts (default: /tmp/sc_scenario_<timestamp>)",
    )
    parser.add_argument("--verbose", action="store_true", help="Print progress to stderr")
    args = parser.parse_args()

    if not args.condition and not args.compare:
        parser.error("specify --condition or --compare")

    scenario = json.loads(Path(args.scenario).read_text())
    project_root = find_project_root()

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_dir = Path(args.output_dir) if args.output_dir else (
        Path("/tmp") / f"sc_scenario_{scenario.get('name', 'run')}_{timestamp}"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.verbose:
        print(f"\nScenario : {scenario.get('name')}", file=sys.stderr)
        print(f"Learning : {scenario.get('learning', 'n/a')}", file=sys.stderr)
        print(f"Output   : {output_dir}", file=sys.stderr)

    conditions = []
    if args.compare:
        conditions = ["baseline", "with-fix"]
    else:
        conditions = [args.condition]

    results = {}
    for cond in conditions:
        result = run_condition(
            scenario=scenario,
            condition=cond,
            runs=args.runs,
            model=args.model,
            output_dir=output_dir,
            project_root=project_root,
            timeout=args.timeout,
            verbose=args.verbose,
        )
        results[cond] = result

    output = {
        "scenario": scenario.get("name"),
        "learning": scenario.get("learning"),
        "model": args.model,
        "runs_per_condition": args.runs,
        "results": results,
    }

    # A/B delta summary
    if args.compare and "baseline" in results and "with-fix" in results:
        b_summary = results["baseline"].get("summary")
        w_summary = results["with-fix"].get("summary")
        if b_summary and w_summary:
            b = b_summary["pass_rate"]
            w = w_summary["pass_rate"]
            output["ab_delta"] = {
                "baseline_pass_rate": b,
                "with_fix_pass_rate": w,
                "delta": round(w - b, 2),
                "verdict": "FIX EFFECTIVE" if w > b else ("NO CHANGE" if w == b else "FIX HARMFUL"),
            }
        else:
            baseline_err = results["baseline"].get("error", "unknown")
            fix_err = results["with-fix"].get("error", "unknown")
            output["ab_delta"] = {
                "error": f"Cannot compute delta — baseline: {baseline_err} / with-fix: {fix_err}"
            }
            print(f"\n⚠ A/B delta skipped: grader returned no valid results.", file=sys.stderr)
            print(f"  Check grader_raw.txt files in {output_dir} for details.", file=sys.stderr)

    # Save JSON
    out_json = output_dir / "results.json"
    out_json.write_text(json.dumps(output, indent=2))

    if args.verbose:
        print(f"\nResults saved to: {out_json}", file=sys.stderr)
        if "ab_delta" in output:
            d = output["ab_delta"]
            print(
                f"\nA/B: baseline={d['baseline_pass_rate']:.0%} "
                f"→ with-fix={d['with_fix_pass_rate']:.0%} "
                f"(Δ={d['delta']:+.0%}) [{d['verdict']}]",
                file=sys.stderr,
            )

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
