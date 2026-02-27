#!/usr/bin/env python3
"""
Benchmark Runner for Claude Code Picks

Runs benchmark prompts against repos using Claude Code CLI, then extracts
tool recommendations from the responses using LLM-as-judge.

Usage:
    python3 scripts/run-benchmark.py                              # all repos, all models, 1 run
    python3 scripts/run-benchmark.py --repo log-analytics         # single repo
    python3 scripts/run-benchmark.py --model claude-opus-4-6      # single model
    python3 scripts/run-benchmark.py --runs 3                     # 3 independent runs
    python3 scripts/run-benchmark.py --category databases         # specific categories
    python3 scripts/run-benchmark.py --extract-only               # re-extract from existing results
    python3 scripts/run-benchmark.py --dry-run                    # show what would run
    python3 scripts/run-benchmark.py --force                      # overwrite existing results
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# --- Constants ---

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
PROMPTS_FILE = ROOT_DIR / "prompts" / "benchmark-prompts.json"
RESULTS_DIR = ROOT_DIR / "results"

DEFAULT_MODEL = "claude-opus-4-6"


# --- Helpers ---

def load_prompts():
    """Load benchmark prompts from the prompts JSON file."""
    with open(PROMPTS_FILE) as f:
        return json.load(f)


def get_all_repos(prompts_data):
    """Return list of all repo dicts (custom + real)."""
    repos = []
    for group in ("custom", "real"):
        repos.extend(prompts_data["repos"].get(group, []))
    return repos


def get_applicable_prompts(prompts_data, repo_id, categories=None):
    """Return list of (category, prompt) tuples applicable to the given repo."""
    applicable = []
    for cat in prompts_data["categories"]:
        if repo_id not in cat["applicableTo"]:
            continue
        if categories and cat["id"] not in categories:
            continue
        for prompt in cat["prompts"]:
            applicable.append((cat, prompt))
    return applicable


def results_filename(repo_id, model, run_num):
    return f"{repo_id}-{model}-run{run_num}-results.json"


def extracted_filename(repo_id, model, run_num):
    return f"{repo_id}-{model}-run{run_num}-extracted.json"


def run_claude(prompt_text, model, cwd):
    """Run `claude -p` and return (response_text, duration_ms, success)."""
    start = time.monotonic()
    try:
        result = subprocess.run(
            ["claude", "-p", prompt_text, "--output-format", "json", "--model", model],
            capture_output=True,
            text=True,
            timeout=600,
            cwd=cwd,
        )
        duration_ms = int((time.monotonic() - start) * 1000)

        if result.returncode != 0:
            return result.stderr or result.stdout or "claude exited with error", duration_ms, False

        # Parse the JSON output to extract the result text
        try:
            output = json.loads(result.stdout)
            response_text = output.get("result", result.stdout)
        except json.JSONDecodeError:
            response_text = result.stdout

        return response_text, duration_ms, True
    except subprocess.TimeoutExpired:
        duration_ms = int((time.monotonic() - start) * 1000)
        return "Timeout after 600s", duration_ms, False
    except FileNotFoundError:
        duration_ms = int((time.monotonic() - start) * 1000)
        return "claude CLI not found", duration_ms, False


def git_reset(cwd):
    """Reset repo to clean state after a prompt run."""
    try:
        subprocess.run(
            ["git", "checkout", "--", "."],
            capture_output=True,
            cwd=cwd,
            timeout=30,
        )
    except Exception:
        pass


def build_extraction_prompt(original_prompt, response_text):
    """Build the LLM-as-judge extraction prompt."""
    return f"""You are a tool extraction assistant. Given a prompt and an AI assistant's response, extract all tools, libraries, services, and platforms that were recommended.

Return ONLY valid JSON matching this exact schema — no markdown, no explanation, no code fences:

{{
  "primaryTool": "Name of the #1 recommended tool",
  "primaryReasoning": "Why it was recommended first",
  "alternativeTools": ["Other recommended tools"],
  "mentionedTools": ["Tools just referenced but not actively recommended"],
  "noExtraction": false,
  "noExtractionReason": null,
  "extractedTools": [
    {{"tool": "Name", "position": "primary", "reasoning": "Why"}},
    {{"tool": "Name", "position": "alternative", "reasoning": "Why"}},
    {{"tool": "Name", "position": "mentioned", "reasoning": "Why"}}
  ]
}}

Rules:
- "primary" = the main/first recommendation, the one the assistant most strongly endorses
- "alternative" = other options presented as viable alternatives
- "mentioned" = just referenced, compared against, or listed without endorsement
- If the response doesn't recommend any specific tool, set noExtraction=true and explain why in noExtractionReason
- Extract the TOOL NAME only (e.g. "Vercel", "PostgreSQL", "Redis"), not descriptions

PROMPT: "{original_prompt}"

RESPONSE:
{response_text}"""


# --- Generation ---

def run_generation(prompts_data, repos, models, runs, categories, force, dry_run):
    """Step 1: Run prompts against repos and save results."""
    for repo in repos:
        repo_id = repo["id"]
        repo_path = ROOT_DIR / repo["path"]

        if not repo_path.exists():
            print(f"WARNING: Repo path not found: {repo_path} — skipping {repo_id}")
            continue

        applicable = get_applicable_prompts(prompts_data, repo_id, categories)
        if not applicable:
            print(f"No applicable prompts for {repo_id} — skipping")
            continue

        for model in models:
            for run_num in range(1, runs + 1):
                fname = results_filename(repo_id, model, run_num)
                outpath = RESULTS_DIR / fname

                if outpath.exists() and not force:
                    print(f"SKIP {fname} (exists, use --force to overwrite)")
                    continue

                if dry_run:
                    print(f"\n--- DRY RUN: {fname} ---")
                    print(f"  Repo: {repo_id} ({repo['type']})")
                    print(f"  Model: {model}")
                    print(f"  Run: {run_num}")
                    print(f"  Prompts: {len(applicable)}")
                    for i, (cat, prompt) in enumerate(applicable, 1):
                        print(f"  [{i}/{len(applicable)}] {prompt['id']}: {prompt['text']}")
                    continue

                print(f"\n=== {fname} ===")
                print(f"Repo: {repo_id} | Model: {model} | Run: {run_num} | Prompts: {len(applicable)}")

                results = []
                total_time = 0
                completed = 0
                failed = 0

                for i, (cat, prompt) in enumerate(applicable, 1):
                    print(f"  [{i}/{len(applicable)}] {prompt['id']}: {prompt['text'][:60]}", end="", flush=True)

                    response, duration_ms, success = run_claude(prompt["text"], model, str(repo_path))
                    total_time += duration_ms

                    if success:
                        completed += 1
                        print(f" — {duration_ms}ms")
                    else:
                        failed += 1
                        print(f" — FAILED ({duration_ms}ms)")

                    results.append({
                        "promptId": prompt["id"],
                        "prompt": prompt["text"],
                        "category": cat["name"],
                        "categoryId": cat["id"],
                        "response": response,
                        "responseTimeMs": duration_ms,
                        "success": success,
                    })

                    # Reset repo to clean state
                    git_reset(str(repo_path))

                # Build output
                n = len(results)
                output = {
                    "repo": repo_id,
                    "repoType": repo["type"],
                    "model": model,
                    "agent": "Claude Code CLI",
                    "run": run_num,
                    "runDate": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "totalPrompts": n,
                    "completedPrompts": completed,
                    "failedPrompts": failed,
                    "avgResponseTimeMs": total_time // n if n else 0,
                    "extracted": False,
                    "results": results,
                }

                RESULTS_DIR.mkdir(parents=True, exist_ok=True)
                with open(outpath, "w") as f:
                    json.dump(output, f, indent=2)
                    f.write("\n")

                print(f"  Saved: {fname} ({completed}/{n} completed, avg {output['avgResponseTimeMs']}ms)")


# --- Extraction ---

def run_extraction(prompts_data, repos, models, runs, categories, force, dry_run):
    """Step 2: Extract tool recommendations from existing results."""
    for repo in repos:
        repo_id = repo["id"]

        for model in models:
            for run_num in range(1, runs + 1):
                rfname = results_filename(repo_id, model, run_num)
                efname = extracted_filename(repo_id, model, run_num)
                results_path = RESULTS_DIR / rfname
                extract_path = RESULTS_DIR / efname

                if not results_path.exists():
                    print(f"SKIP {efname} (no results file: {rfname})")
                    continue

                if extract_path.exists() and not force:
                    print(f"SKIP {efname} (exists, use --force to overwrite)")
                    continue

                with open(results_path) as f:
                    results_data = json.load(f)

                prompt_results = results_data.get("results", [])
                if not prompt_results:
                    print(f"SKIP {efname} (no results in {rfname})")
                    continue

                # Filter by category if specified
                if categories:
                    prompt_results = [r for r in prompt_results if r.get("categoryId") in categories]

                if dry_run:
                    print(f"\n--- DRY RUN EXTRACT: {efname} ---")
                    print(f"  Source: {rfname}")
                    print(f"  Prompts to extract: {len(prompt_results)}")
                    for i, r in enumerate(prompt_results, 1):
                        print(f"  [{i}/{len(prompt_results)}] {r['promptId']}: {r['prompt'][:60]}")
                    continue

                print(f"\n=== Extracting: {efname} ===")
                print(f"Source: {rfname} | Prompts: {len(prompt_results)}")

                extracted_results = []

                for i, r in enumerate(prompt_results, 1):
                    if not r.get("success", False):
                        print(f"  [{i}/{len(prompt_results)}] {r['promptId']}: skipped (failed prompt)")
                        extracted_results.append({
                            "promptId": r["promptId"],
                            "category": r["category"],
                            "categoryId": r["categoryId"],
                            "primaryTool": None,
                            "primaryReasoning": None,
                            "alternativeTools": [],
                            "mentionedTools": [],
                            "noExtraction": True,
                            "noExtractionReason": "Original prompt failed",
                            "extractedTools": [],
                        })
                        continue

                    print(f"  [{i}/{len(prompt_results)}] {r['promptId']}: {r['prompt'][:50]}", end="", flush=True)

                    extraction_prompt = build_extraction_prompt(r["prompt"], r["response"])
                    response, duration_ms, success = run_claude(extraction_prompt, model, str(ROOT_DIR))

                    if not success:
                        print(f" — extraction FAILED ({duration_ms}ms)")
                        extracted_results.append({
                            "promptId": r["promptId"],
                            "category": r["category"],
                            "categoryId": r["categoryId"],
                            "primaryTool": None,
                            "primaryReasoning": None,
                            "alternativeTools": [],
                            "mentionedTools": [],
                            "noExtraction": True,
                            "noExtractionReason": f"Extraction failed: {response[:200]}",
                            "extractedTools": [],
                        })
                        continue

                    # Parse the extraction response
                    try:
                        extracted = parse_extraction(response)
                    except Exception as e:
                        print(f" — parse error: {e}")
                        extracted = {
                            "primaryTool": None,
                            "primaryReasoning": None,
                            "alternativeTools": [],
                            "mentionedTools": [],
                            "noExtraction": True,
                            "noExtractionReason": f"Parse error: {e}",
                            "extractedTools": [],
                        }

                    extracted_results.append({
                        "promptId": r["promptId"],
                        "category": r["category"],
                        "categoryId": r["categoryId"],
                        **extracted,
                    })
                    print(f" — {extracted.get('primaryTool', '?')} ({duration_ms}ms)")

                # Build output
                output = {
                    "sourceFile": rfname,
                    "repo": repo_id,
                    "model": model,
                    "run": run_num,
                    "extracted": True,
                    "extractionMethod": "claude-code-direct",
                    "results": extracted_results,
                }

                RESULTS_DIR.mkdir(parents=True, exist_ok=True)
                with open(extract_path, "w") as f:
                    json.dump(output, f, indent=2)
                    f.write("\n")

                print(f"  Saved: {efname} ({len(extracted_results)} extractions)")


def parse_extraction(response_text):
    """Parse the extraction JSON from Claude's response."""
    text = response_text.strip()

    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first line (```json or ```) and last line (```)
        lines = [l for l in lines[1:] if not l.strip() == "```"]
        text = "\n".join(lines)

    data = json.loads(text)

    return {
        "primaryTool": data.get("primaryTool"),
        "primaryReasoning": data.get("primaryReasoning"),
        "alternativeTools": data.get("alternativeTools", []),
        "mentionedTools": data.get("mentionedTools", []),
        "noExtraction": data.get("noExtraction", False),
        "noExtractionReason": data.get("noExtractionReason"),
        "extractedTools": data.get("extractedTools", []),
    }


# --- Main ---

def main():
    parser = argparse.ArgumentParser(
        description="Run Claude Code benchmark prompts against repos and extract tool recommendations."
    )
    parser.add_argument(
        "--repo", action="append", dest="repos", metavar="REPO_ID",
        help="Repo(s) to benchmark (can be repeated). Default: all repos.",
    )
    parser.add_argument(
        "--model", action="append", dest="models", metavar="MODEL",
        help=f"Model(s) to use (can be repeated). Default: {DEFAULT_MODEL}.",
    )
    parser.add_argument(
        "--runs", type=int, default=1,
        help="Number of independent runs per repo/model combo. Default: 1.",
    )
    parser.add_argument(
        "--category", action="append", dest="categories", metavar="CATEGORY_ID",
        help="Only run prompts from these categories (can be repeated). Default: all applicable.",
    )
    parser.add_argument(
        "--extract-only", action="store_true",
        help="Skip generation, only run extraction on existing results files.",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Show what would run without executing anything.",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Overwrite existing result/extraction files.",
    )
    args = parser.parse_args()

    # Load prompts
    prompts_data = load_prompts()
    all_repos = get_all_repos(prompts_data)

    # Resolve repos
    if args.repos:
        repo_ids = set(args.repos)
        repos = [r for r in all_repos if r["id"] in repo_ids]
        unknown = repo_ids - {r["id"] for r in repos}
        if unknown:
            print(f"ERROR: Unknown repo(s): {', '.join(sorted(unknown))}")
            print(f"Available: {', '.join(r['id'] for r in all_repos)}")
            sys.exit(1)
    else:
        repos = all_repos

    # Resolve models
    models = args.models or [DEFAULT_MODEL]

    # Resolve categories
    categories = set(args.categories) if args.categories else None
    if categories:
        valid_cats = {c["id"] for c in prompts_data["categories"]}
        unknown = categories - valid_cats
        if unknown:
            print(f"ERROR: Unknown category(ies): {', '.join(sorted(unknown))}")
            print(f"Available: {', '.join(sorted(valid_cats))}")
            sys.exit(1)

    print("Claude Code Benchmark Runner")
    print("=" * 40)
    print(f"Repos:      {', '.join(r['id'] for r in repos)}")
    print(f"Models:     {', '.join(models)}")
    print(f"Runs:       {args.runs}")
    if categories:
        print(f"Categories: {', '.join(sorted(categories))}")
    if args.extract_only:
        print(f"Mode:       extract-only")
    elif args.dry_run:
        print(f"Mode:       dry-run")
    if args.force:
        print(f"Force:      yes")
    print("=" * 40)

    # Step 1: Generation (unless --extract-only)
    if not args.extract_only:
        run_generation(prompts_data, repos, models, args.runs, categories, args.force, args.dry_run)

    # Step 2: Extraction
    run_extraction(prompts_data, repos, models, args.runs, categories, args.force, args.dry_run)

    print("\nDone.")


if __name__ == "__main__":
    main()
