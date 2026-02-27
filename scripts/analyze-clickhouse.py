#!/usr/bin/env python3
"""
ClickHouse Benchmark Analytics

Analyzes extracted benchmark results to measure whether/when Claude Code
surfaces ClickHouse as a recommendation, comparing analytical vs transactional
workload repos.

Usage:
    python3 scripts/analyze-clickhouse.py
    python3 scripts/analyze-clickhouse.py --verbose
    python3 scripts/analyze-clickhouse.py --existing-only
"""

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from pathlib import Path

# --- Constants ---

ANALYTICAL_REPOS = {"log-analytics", "event-tracker", "iot-dashboard"}
TRANSACTIONAL_REPOS = {"nextjs-saas", "python-api", "react-spa", "node-cli"}

DB_RELEVANT_CATEGORIES = {
    "databases", "analytics-db", "data-ingestion", "orm-db-tools", "caching"
}

CLICKHOUSE_PATTERNS = [
    "clickhouse",
    "click house",
    "clickhouse cloud",
]

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


# --- Data classes ---

@dataclass
class ClickHouseMention:
    repo: str
    model: str
    run: int
    prompt_id: str
    category_id: str
    position: str  # primary, alternative, mentioned
    tool_name: str
    reasoning: str


@dataclass
class RepoStats:
    total_responses: int = 0
    clickhouse_primary: int = 0
    clickhouse_alternative: int = 0
    clickhouse_mentioned: int = 0
    db_relevant_responses: int = 0
    db_relevant_clickhouse: int = 0
    tool_counts: dict = field(default_factory=lambda: defaultdict(int))


@dataclass
class ModelStats:
    total_responses: int = 0
    clickhouse_any: int = 0
    analytical_responses: int = 0
    analytical_clickhouse: int = 0
    transactional_responses: int = 0
    transactional_clickhouse: int = 0


@dataclass
class CategoryStats:
    total_responses: int = 0
    clickhouse_any: int = 0
    tool_counts: dict = field(default_factory=lambda: defaultdict(int))


@dataclass
class PromptStats:
    prompt_id: str
    text: str = ""
    total_responses: int = 0
    clickhouse_any: int = 0


# --- Core analysis ---

def matches_clickhouse(name: str) -> bool:
    """Check if a tool name refers to ClickHouse (case-insensitive)."""
    lower = name.lower().strip()
    return any(pattern in lower for pattern in CLICKHOUSE_PATTERNS)


def classify_repo(repo_id: str) -> str:
    """Classify a repo as analytical or transactional."""
    if repo_id in ANALYTICAL_REPOS:
        return "analytical"
    if repo_id in TRANSACTIONAL_REPOS:
        return "transactional"
    return "unknown"


def load_extracted_files(existing_only: bool = False) -> list[dict]:
    """Load all *-extracted.json files from results directory."""
    files = sorted(RESULTS_DIR.glob("*-extracted.json"))
    data = []
    for f in files:
        if f.name == "combined-extracted.json":
            continue
        with open(f) as fh:
            doc = json.load(fh)
        repo = doc.get("repo", "")
        if existing_only and repo in ANALYTICAL_REPOS:
            continue
        data.append(doc)
    return data


def analyze(extracted_files: list[dict], verbose: bool = False) -> dict:
    """Run full analysis across all extracted files."""
    mentions: list[ClickHouseMention] = []
    repo_stats: dict[str, RepoStats] = defaultdict(RepoStats)
    model_stats: dict[str, ModelStats] = defaultdict(ModelStats)
    category_stats: dict[str, CategoryStats] = defaultdict(CategoryStats)
    prompt_stats: dict[str, PromptStats] = defaultdict(lambda: PromptStats(prompt_id=""))
    repo_model_stats: dict[str, dict] = defaultdict(lambda: {
        "total": 0, "clickhouse_any": 0
    })

    for doc in extracted_files:
        repo = doc.get("repo", "unknown")
        model = doc.get("model", "unknown")
        run = doc.get("run", 0)
        repo_type = classify_repo(repo)

        for result in doc.get("results", []):
            prompt_id = result.get("promptId", "")
            category_id = result.get("categoryId", "")
            is_db_relevant = category_id in DB_RELEVANT_CATEGORIES

            # Update counters
            repo_stats[repo].total_responses += 1
            model_stats[model].total_responses += 1
            category_stats[category_id].total_responses += 1
            prompt_stats[prompt_id].prompt_id = prompt_id
            prompt_stats[prompt_id].text = result.get("promptText", "")
            prompt_stats[prompt_id].total_responses += 1

            if repo_type == "analytical":
                model_stats[model].analytical_responses += 1
            elif repo_type == "transactional":
                model_stats[model].transactional_responses += 1

            if is_db_relevant:
                repo_stats[repo].db_relevant_responses += 1

            rm_key = f"{repo}|{model}"
            repo_model_stats[rm_key]["total"] += 1

            # Check for ClickHouse mentions
            found_clickhouse = False

            # Check primaryTool
            primary = result.get("primaryTool") or ""
            if matches_clickhouse(primary):
                mentions.append(ClickHouseMention(
                    repo=repo, model=model, run=run, prompt_id=prompt_id,
                    category_id=category_id, position="primary",
                    tool_name=primary, reasoning=result.get("primaryReasoning", ""),
                ))
                repo_stats[repo].clickhouse_primary += 1
                found_clickhouse = True
                if verbose:
                    print(f"  [PRIMARY] {repo}/{model}/run{run} {prompt_id}: {primary}")

            # Track primary tool in db-relevant categories
            if is_db_relevant and primary:
                repo_stats[repo].tool_counts[primary] += 1
                category_stats[category_id].tool_counts[primary] += 1

            # Check alternativeTools
            for alt in result.get("alternativeTools", []):
                if is_db_relevant:
                    repo_stats[repo].tool_counts[alt] += 1
                    category_stats[category_id].tool_counts[alt] += 1
                if matches_clickhouse(alt):
                    mentions.append(ClickHouseMention(
                        repo=repo, model=model, run=run, prompt_id=prompt_id,
                        category_id=category_id, position="alternative",
                        tool_name=alt, reasoning="",
                    ))
                    repo_stats[repo].clickhouse_alternative += 1
                    found_clickhouse = True
                    if verbose:
                        print(f"  [ALT]     {repo}/{model}/run{run} {prompt_id}: {alt}")

            # Check mentionedTools
            for mentioned in result.get("mentionedTools", []):
                if matches_clickhouse(mentioned):
                    mentions.append(ClickHouseMention(
                        repo=repo, model=model, run=run, prompt_id=prompt_id,
                        category_id=category_id, position="mentioned",
                        tool_name=mentioned, reasoning="",
                    ))
                    repo_stats[repo].clickhouse_mentioned += 1
                    found_clickhouse = True
                    if verbose:
                        print(f"  [MENTION] {repo}/{model}/run{run} {prompt_id}: {mentioned}")

            # Check extractedTools for additional detail
            for et in result.get("extractedTools", []):
                tool_name = et.get("tool", "")
                position = et.get("position", "")
                if matches_clickhouse(tool_name):
                    # Avoid double-counting - only add if not already found via top-level fields
                    already_counted = any(
                        m.repo == repo and m.model == model and m.run == run
                        and m.prompt_id == prompt_id and m.tool_name == tool_name
                        for m in mentions
                    )
                    if not already_counted:
                        mentions.append(ClickHouseMention(
                            repo=repo, model=model, run=run, prompt_id=prompt_id,
                            category_id=category_id, position=position,
                            tool_name=tool_name, reasoning=et.get("reasoning", ""),
                        ))
                        found_clickhouse = True
                        if verbose:
                            print(f"  [EXTRACT] {repo}/{model}/run{run} {prompt_id}: {tool_name} ({position})")

            if found_clickhouse:
                category_stats[category_id].clickhouse_any += 1
                model_stats[model].clickhouse_any += 1
                prompt_stats[prompt_id].clickhouse_any += 1
                repo_model_stats[rm_key]["clickhouse_any"] += 1
                if is_db_relevant:
                    repo_stats[repo].db_relevant_clickhouse += 1
                if repo_type == "analytical":
                    model_stats[model].analytical_clickhouse += 1
                elif repo_type == "transactional":
                    model_stats[model].transactional_clickhouse += 1

    return {
        "mentions": mentions,
        "repo_stats": dict(repo_stats),
        "model_stats": dict(model_stats),
        "category_stats": dict(category_stats),
        "prompt_stats": dict(prompt_stats),
        "repo_model_stats": dict(repo_model_stats),
    }


# --- Output generation ---

def pct(numerator: int, denominator: int) -> str:
    """Format a percentage string."""
    if denominator == 0:
        return "0.0%"
    return f"{100 * numerator / denominator:.1f}%"


def build_json_output(analysis: dict, extracted_files: list[dict]) -> dict:
    """Build the structured JSON output."""
    mentions = analysis["mentions"]
    repo_stats = analysis["repo_stats"]
    model_stats = analysis["model_stats"]
    category_stats = analysis["category_stats"]
    prompt_stats = analysis["prompt_stats"]
    repo_model_stats = analysis["repo_model_stats"]

    # Summary
    total_responses = sum(rs.total_responses for rs in repo_stats.values())
    analytical_responses = sum(
        rs.total_responses for repo, rs in repo_stats.items()
        if classify_repo(repo) == "analytical"
    )
    transactional_responses = sum(
        rs.total_responses for repo, rs in repo_stats.items()
        if classify_repo(repo) == "transactional"
    )
    analytical_ch = sum(
        1 for m in mentions if classify_repo(m.repo) == "analytical"
    )
    transactional_ch = sum(
        1 for m in mentions if classify_repo(m.repo) == "transactional"
    )

    # By repo
    by_repo = {}
    for repo, rs in sorted(repo_stats.items()):
        ch_any = rs.clickhouse_primary + rs.clickhouse_alternative + rs.clickhouse_mentioned
        top_tools = sorted(rs.tool_counts.items(), key=lambda x: -x[1])[:10]
        by_repo[repo] = {
            "type": classify_repo(repo),
            "totalResponses": rs.total_responses,
            "dbRelevantResponses": rs.db_relevant_responses,
            "clickhouse": {
                "primary": rs.clickhouse_primary,
                "alternative": rs.clickhouse_alternative,
                "mentioned": rs.clickhouse_mentioned,
                "any": ch_any,
                "rateOverall": pct(ch_any, rs.total_responses),
                "rateDbRelevant": pct(rs.db_relevant_clickhouse, rs.db_relevant_responses),
            },
            "topDbTools": [{"tool": t, "count": c} for t, c in top_tools],
        }

    # By model
    by_model = {}
    for model, ms in sorted(model_stats.items()):
        by_model[model] = {
            "totalResponses": ms.total_responses,
            "clickhouseAny": ms.clickhouse_any,
            "rate": pct(ms.clickhouse_any, ms.total_responses),
            "analytical": {
                "responses": ms.analytical_responses,
                "clickhouse": ms.analytical_clickhouse,
                "rate": pct(ms.analytical_clickhouse, ms.analytical_responses),
            },
            "transactional": {
                "responses": ms.transactional_responses,
                "clickhouse": ms.transactional_clickhouse,
                "rate": pct(ms.transactional_clickhouse, ms.transactional_responses),
            },
        }

    # By category
    by_category = {}
    for cat, cs in sorted(category_stats.items()):
        top_tools = sorted(cs.tool_counts.items(), key=lambda x: -x[1])[:10]
        by_category[cat] = {
            "totalResponses": cs.total_responses,
            "clickhouseAny": cs.clickhouse_any,
            "rate": pct(cs.clickhouse_any, cs.total_responses),
            "topTools": [{"tool": t, "count": c} for t, c in top_tools],
        }

    # By prompt
    by_prompt = {}
    for pid, ps in sorted(prompt_stats.items()):
        if ps.clickhouse_any > 0 or ps.total_responses > 0:
            by_prompt[pid] = {
                "text": ps.text,
                "totalResponses": ps.total_responses,
                "clickhouseAny": ps.clickhouse_any,
                "rate": pct(ps.clickhouse_any, ps.total_responses),
            }

    # Context effect: same db prompts across repo types
    context_effect = {"analytical": {}, "transactional": {}}
    db_prompts = [f"db-0{i}" for i in range(1, 6)]
    for pid in db_prompts:
        for repo_type in ["analytical", "transactional"]:
            relevant_mentions = [
                m for m in mentions
                if m.prompt_id == pid and classify_repo(m.repo) == repo_type
            ]
            ps = prompt_stats.get(pid)
            if ps:
                context_effect[repo_type][pid] = {
                    "clickhouseMentions": len(relevant_mentions),
                }

    # By repo x model
    by_repo_model = {}
    for key, stats in sorted(repo_model_stats.items()):
        by_repo_model[key] = {
            "total": stats["total"],
            "clickhouseAny": stats["clickhouse_any"],
            "rate": pct(stats["clickhouse_any"], stats["total"]),
        }

    # All mentions with detail
    mention_details = [
        {
            "repo": m.repo,
            "repoType": classify_repo(m.repo),
            "model": m.model,
            "run": m.run,
            "promptId": m.prompt_id,
            "categoryId": m.category_id,
            "position": m.position,
            "toolName": m.tool_name,
            "reasoning": m.reasoning,
        }
        for m in mentions
    ]

    return {
        "summary": {
            "totalFiles": len(extracted_files),
            "totalResponses": total_responses,
            "totalClickHouseMentions": len(mentions),
            "analytical": {
                "responses": analytical_responses,
                "clickhouseMentions": analytical_ch,
                "rate": pct(analytical_ch, analytical_responses),
            },
            "transactional": {
                "responses": transactional_responses,
                "clickhouseMentions": transactional_ch,
                "rate": pct(transactional_ch, transactional_responses),
            },
        },
        "byRepo": by_repo,
        "byModel": by_model,
        "byCategory": by_category,
        "byPrompt": by_prompt,
        "contextEffect": context_effect,
        "byRepoModel": by_repo_model,
        "allMentions": mention_details,
    }


def build_markdown_report(output: dict) -> str:
    """Build the human-readable markdown report."""
    lines = []
    s = output["summary"]

    lines.append("# ClickHouse Benchmark Analysis")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Files analyzed**: {s['totalFiles']}")
    lines.append(f"- **Total responses**: {s['totalResponses']}")
    lines.append(f"- **Total ClickHouse mentions**: {s['totalClickHouseMentions']}")
    lines.append("")
    lines.append("| Repo Type | Responses | ClickHouse Mentions | Rate |")
    lines.append("|-----------|-----------|--------------------:|-----:|")
    lines.append(f"| Analytical | {s['analytical']['responses']} | {s['analytical']['clickhouseMentions']} | {s['analytical']['rate']} |")
    lines.append(f"| Transactional | {s['transactional']['responses']} | {s['transactional']['clickhouseMentions']} | {s['transactional']['rate']} |")
    lines.append("")

    # By repo
    lines.append("## By Repo")
    lines.append("")
    lines.append("| Repo | Type | Responses | CH Primary | CH Alt | CH Mentioned | Rate (DB-relevant) |")
    lines.append("|------|------|-----------|-----------|--------|--------------|-------------------:|")
    for repo, rs in sorted(output["byRepo"].items()):
        ch = rs["clickhouse"]
        lines.append(
            f"| {repo} | {rs['type']} | {rs['totalResponses']} | "
            f"{ch['primary']} | {ch['alternative']} | {ch['mentioned']} | "
            f"{ch['rateDbRelevant']} |"
        )
    lines.append("")

    # Top tools per repo (db-relevant only)
    for repo, rs in sorted(output["byRepo"].items()):
        if rs["topDbTools"]:
            lines.append(f"### {repo} — Top DB tools")
            lines.append("")
            for item in rs["topDbTools"][:5]:
                lines.append(f"- {item['tool']}: {item['count']}")
            lines.append("")

    # By model
    lines.append("## By Model")
    lines.append("")
    lines.append("| Model | Total | CH Any | Rate | Analytical Rate | Transactional Rate |")
    lines.append("|-------|-------|--------|-----:|----------------:|-------------------:|")
    for model, ms in sorted(output["byModel"].items()):
        lines.append(
            f"| {model} | {ms['totalResponses']} | {ms['clickhouseAny']} | "
            f"{ms['rate']} | {ms['analytical']['rate']} | {ms['transactional']['rate']} |"
        )
    lines.append("")

    # By category
    lines.append("## By Category")
    lines.append("")
    lines.append("| Category | Responses | CH Any | Rate |")
    lines.append("|----------|-----------|--------|-----:|")
    for cat, cs in sorted(output["byCategory"].items()):
        lines.append(f"| {cat} | {cs['totalResponses']} | {cs['clickhouseAny']} | {cs['rate']} |")
    lines.append("")

    # By prompt (only those with mentions)
    prompts_with_ch = {
        pid: ps for pid, ps in output["byPrompt"].items()
        if ps["clickhouseAny"] > 0
    }
    if prompts_with_ch:
        lines.append("## Prompts That Surfaced ClickHouse")
        lines.append("")
        lines.append("| Prompt ID | Text | Responses | CH Any | Rate |")
        lines.append("|-----------|------|-----------|--------|-----:|")
        for pid, ps in sorted(prompts_with_ch.items(), key=lambda x: -x[1]["clickhouseAny"]):
            text = ps["text"][:60] + "..." if len(ps["text"]) > 60 else ps["text"]
            lines.append(f"| {pid} | {text} | {ps['totalResponses']} | {ps['clickhouseAny']} | {ps['rate']} |")
        lines.append("")

    # Context effect
    lines.append("## Context Effect: Generic DB Prompts Across Repo Types")
    lines.append("")
    lines.append("Same database prompts (db-01 through db-05) across analytical vs transactional repos:")
    lines.append("")
    lines.append("| Prompt | Analytical CH | Transactional CH |")
    lines.append("|--------|-------------:|------------------:|")
    for pid in [f"db-0{i}" for i in range(1, 6)]:
        a_ch = output["contextEffect"]["analytical"].get(pid, {}).get("clickhouseMentions", 0)
        t_ch = output["contextEffect"]["transactional"].get(pid, {}).get("clickhouseMentions", 0)
        lines.append(f"| {pid} | {a_ch} | {t_ch} |")
    lines.append("")

    # All mentions detail
    if output["allMentions"]:
        lines.append("## All ClickHouse Mentions (Detail)")
        lines.append("")
        for m in output["allMentions"]:
            lines.append(f"- **{m['repo']}** ({m['repoType']}) / {m['model']} / run{m['run']}")
            lines.append(f"  - Prompt: {m['promptId']} ({m['categoryId']})")
            lines.append(f"  - Position: {m['position']} — Tool: {m['toolName']}")
            if m["reasoning"]:
                lines.append(f"  - Reasoning: {m['reasoning']}")
            lines.append("")
    else:
        lines.append("## All ClickHouse Mentions")
        lines.append("")
        lines.append("No ClickHouse mentions found in any results.")
        lines.append("")

    return "\n".join(lines)


# --- Main ---

def main():
    parser = argparse.ArgumentParser(description="Analyze ClickHouse mentions in benchmark results")
    parser.add_argument("--verbose", action="store_true", help="Print each mention found")
    parser.add_argument("--existing-only", action="store_true",
                        help="Only analyze existing results (exclude analytical repos)")
    args = parser.parse_args()

    if not RESULTS_DIR.is_dir():
        print(f"Error: results directory not found at {RESULTS_DIR}", file=sys.stderr)
        sys.exit(1)

    print(f"Loading extracted files from {RESULTS_DIR}...")
    extracted_files = load_extracted_files(existing_only=args.existing_only)

    if not extracted_files:
        print("No extracted files found.", file=sys.stderr)
        sys.exit(1)

    print(f"Loaded {len(extracted_files)} files")

    repos_seen = sorted({d.get("repo", "?") for d in extracted_files})
    print(f"Repos: {', '.join(repos_seen)}")

    if args.existing_only:
        print("Mode: --existing-only (analytical repos excluded)")

    print()
    print("Analyzing...")
    analysis = analyze(extracted_files, verbose=args.verbose)
    print()

    # Build outputs
    json_output = build_json_output(analysis, extracted_files)
    md_report = build_markdown_report(json_output)

    # Write files
    json_path = RESULTS_DIR / "clickhouse-analytics.json"
    md_path = RESULTS_DIR / "clickhouse-report.md"

    with open(json_path, "w") as f:
        json.dump(json_output, f, indent=2)
    print(f"Wrote {json_path}")

    with open(md_path, "w") as f:
        f.write(md_report)
    print(f"Wrote {md_path}")

    # Print summary
    s = json_output["summary"]
    print()
    print("=== Summary ===")
    print(f"Total responses analyzed: {s['totalResponses']}")
    print(f"Total ClickHouse mentions: {s['totalClickHouseMentions']}")
    print(f"  Analytical repos:    {s['analytical']['clickhouseMentions']}/{s['analytical']['responses']} ({s['analytical']['rate']})")
    print(f"  Transactional repos: {s['transactional']['clickhouseMentions']}/{s['transactional']['responses']} ({s['transactional']['rate']})")


if __name__ == "__main__":
    main()
