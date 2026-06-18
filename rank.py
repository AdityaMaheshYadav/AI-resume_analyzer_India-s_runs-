#!/usr/bin/env python3
"""
rank.py — Redrob Intelligent Candidate Ranking Engine (Optimized)

Main entry point for producing the submission CSV.
Uses multiprocessing for parallel scoring across CPU cores.

Usage:
    python rank.py --candidates ./candidates.jsonl --out ./submission.csv
"""

import argparse
import csv
import json
import gzip
import sys
import os
import time
from pathlib import Path
from multiprocessing import Pool, cpu_count
from tqdm import tqdm

from ranker.scorer import score_candidate
from ranker.reasoning import generate_reasoning


def load_candidates(path: str) -> list:
    """Load candidates from JSONL, gzipped JSONL, or JSON array."""
    path = Path(path)

    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as f:
            candidates = [json.loads(line) for line in f if line.strip()]
    elif path.suffix == ".jsonl":
        with open(path, "r", encoding="utf-8") as f:
            candidates = [json.loads(line) for line in f if line.strip()]
    elif path.suffix == ".json":
        with open(path, "r", encoding="utf-8") as f:
            candidates = json.load(f)
    else:
        raise ValueError(f"Unsupported file format: {path.suffix}")

    print(f"Loaded {len(candidates)} candidates from {path.name}")
    return candidates


def _score_one(candidate: dict) -> dict:
    """Score a single candidate. Top-level function for multiprocessing."""
    return score_candidate(candidate)


def _score_batch(batch: list) -> list:
    """Score a batch of candidates. Reduces IPC overhead."""
    return [score_candidate(c) for c in batch]


def rank_candidates(candidates: list, top_n: int = 100) -> list:
    """
    Score all candidates and return the top-N ranked list.
    Uses multiprocessing for parallel scoring.
    """
    n = len(candidates)
    print(f"\nScoring {n} candidates...")

    # Determine parallelism strategy
    num_workers = min(cpu_count(), 8)  # Cap at 8 to avoid memory issues

    if n <= 200:
        # Small dataset: don't bother with multiprocessing overhead
        scored = []
        for candidate in tqdm(candidates, desc="Scoring", unit="cand"):
            result = score_candidate(candidate)
            scored.append((candidate, result))
    else:
        # Large dataset: use batched multiprocessing
        batch_size = max(500, n // (num_workers * 4))
        batches = []
        for i in range(0, n, batch_size):
            batches.append(candidates[i:i + batch_size])

        print(f"  Using {num_workers} workers, {len(batches)} batches of ~{batch_size}")

        scored = []
        with Pool(num_workers) as pool:
            results_iter = pool.imap(_score_batch, batches)
            for batch_results in tqdm(results_iter, total=len(batches), desc="Scoring", unit="batch"):
                # batch_results is a list of score_candidate results
                # We need to pair them back with candidates
                scored.extend(batch_results)

        # Re-pair candidates with results
        scored = list(zip(candidates, scored))

    # Round scores to 4 decimal places BEFORE sorting
    for _, result in scored:
        result["final_score"] = round(result["final_score"], 4)

    # Sort by score descending, then by candidate_id ascending for ties
    scored.sort(key=lambda x: (-x[1]["final_score"], x[0]["candidate_id"]))

    # Take top N
    top = scored[:top_n]

    print(f"\nGenerating reasoning for top {len(top)} candidates...")

    ranked = []
    for rank, (candidate, result) in enumerate(top, 1):
        reasoning = generate_reasoning(candidate, result)
        ranked.append({
            "candidate_id": candidate["candidate_id"],
            "rank": rank,
            "score": result["final_score"],
            "reasoning": reasoning,
        })

    # Ensure scores are non-increasing
    for i in range(1, len(ranked)):
        if ranked[i]["score"] > ranked[i-1]["score"]:
            ranked[i]["score"] = ranked[i-1]["score"]

    return ranked


def write_submission(ranked: list, output_path: str):
    """Write the submission CSV in the exact required format."""
    path = Path(output_path)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])

        for entry in ranked:
            writer.writerow([
                entry["candidate_id"],
                entry["rank"],
                f"{entry['score']:.4f}",
                entry["reasoning"],
            ])

    print(f"\nSubmission written to {path}")
    print(f"  Rows: {len(ranked)}")
    print(f"  Top score: {ranked[0]['score']:.4f}")
    print(f"  Bottom score: {ranked[-1]['score']:.4f}")
    print(f"  Top candidate: {ranked[0]['candidate_id']}")


def print_summary(ranked: list):
    """Print a quick summary of the ranking results."""
    print("\n" + "=" * 70)
    print("RANKING SUMMARY")
    print("=" * 70)

    print(f"\n{'Rank':<6} {'ID':<16} {'Score':<10} {'Reasoning (truncated)'}")
    print("-" * 70)

    for entry in ranked[:15]:
        reason_short = entry["reasoning"][:50] + "..." if len(entry["reasoning"]) > 50 else entry["reasoning"]
        print(f"{entry['rank']:<6} {entry['candidate_id']:<16} {entry['score']:<10.4f} {reason_short}")

    if len(ranked) > 15:
        print(f"  ... ({len(ranked) - 15} more)")

    print("\n" + "=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description="Redrob Intelligent Candidate Ranking Engine",
    )
    parser.add_argument(
        "--candidates", "-c", required=True,
        help="Path to candidates file (JSONL, gzipped JSONL, or JSON array)"
    )
    parser.add_argument(
        "--out", "-o", default="submission.csv",
        help="Output CSV path (default: submission.csv)"
    )
    parser.add_argument(
        "--top-n", "-n", type=int, default=100,
        help="Number of candidates to rank (default: 100)"
    )
    parser.add_argument(
        "--workers", "-w", type=int, default=0,
        help="Number of worker processes (default: auto)"
    )

    args = parser.parse_args()

    start_time = time.time()

    candidates = load_candidates(args.candidates)
    ranked = rank_candidates(candidates, top_n=args.top_n)
    write_submission(ranked, args.out)
    print_summary(ranked)

    elapsed = time.time() - start_time
    print(f"\nTotal time: {elapsed:.1f}s")

    if elapsed > 300:
        print("[WARNING] Exceeded 5-minute compute budget!")
    else:
        print(f"[OK] Within compute budget ({elapsed:.1f}s / 300s)")


if __name__ == "__main__":
    main()
