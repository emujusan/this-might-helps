#!/usr/bin/env python3
"""
FindingPrime — Segmented Sieve Prime Number Generator

Memory-efficient prime generation using Segmented Sieve of Eratosthenes.
Generates primes from a configurable range and outputs comma-separated .txt files
organized by digit length. Auto-splits files before hitting GitHub's 100MB limit.

Algorithm Overview:
    1. Use the classic Sieve of Eratosthenes to find all "small" primes up to √N.
       These small primes are needed as the base for the segmented sieve.
    2. Divide the target range into fixed-size segments (default: 10 million).
    3. For each segment, create a boolean array and mark composites by iterating
       through the small primes and crossing off their multiples.
    4. Whatever remains unmarked is prime — write it to the output file.
    5. If the output file approaches the size limit, split it into parts.

Memory Profile:
    - Small primes array:  ~100 KB (primes up to 100,000)
    - Segment array:       ~10 MB  (10 million bytes)
    - Peak RAM:            ~15 MB  regardless of total range size
    - No full-range array: Unlike simple sieve, we never allocate O(N) memory.

Usage:
    python3 finding_prime.py

Configuration:
    Edit the constants below to change behavior.
"""

import math   # For integer square root (isqrt)
import os     # For file and directory operations
import time   # For timing and progress reporting

# ─── Configuration ───────────────────────────────────────────────────────────
# Adjust these values to control what gets generated and how.

MIN_DIGITS = 3              # Minimum digit length to generate (inclusive)
MAX_DIGITS = 10             # Maximum digit length to generate (inclusive)
SEGMENT_SIZE = 10_000_000   # Numbers processed per segment — controls peak memory
                            # (each segment uses ~SEGMENT_SIZE bytes of RAM)
MAX_FILE_BYTES = 95_000_000 # Maximum output file size before splitting
                            # (kept under GitHub's 100 MB file size limit)
OUTPUT_BASE = "prime"       # Root output folder name
# ─────────────────────────────────────────────────────────────────────────────


def simple_sieve(limit):
    """
    Classic Sieve of Eratosthenes — finds all primes up to `limit`.

    How it works:
        1. Create a boolean array of size (limit + 1), initially all True.
        2. Starting from 2, for each number that is still marked True:
           - It is prime.
           - Mark all of its multiples as False (composite).
        3. Optimization: start marking from p² (smaller multiples already handled).
        4. Optimization: use bytearray for memory efficiency (1 byte per entry).

    Why we need this:
        The segmented sieve needs all primes up to √N to correctly identify
        composites in any range. This function produces those "base" primes.

    Args:
        limit (int): Upper bound of the sieve (inclusive).

    Returns:
        list[int]: All prime numbers from 2 up to `limit`.

    Complexity:
        Time:  O(n log log n)   — near-linear for practical purposes
        Space: O(n)             — one byte per number in [0, limit]
    """
    # Edge case: no primes below 2
    if limit < 2:
        return []

    # Initialize boolean array: 1 = prime candidate, 0 = composite
    # bytearray is used instead of list[bool] for memory efficiency
    is_prime = bytearray(b'\x01') * (limit + 1)

    # 0 and 1 are not prime by definition
    is_prime[0] = 0
    if limit >= 1:
        is_prime[1] = 0

    # Iterate through potential primes from 2 to √limit
    for i in range(2, int(math.isqrt(limit)) + 1):
        if is_prime[i]:
            # i is prime — mark all multiples of i as composite.
            # Start from i² because smaller multiples (2i, 3i, ..., (i-1)i)
            # have already been marked by smaller primes.
            # Slice assignment is a Python optimization for bulk operations.
            is_prime[i * i :: i] = bytearray(len(is_prime[i * i :: i]))

    # Collect all indices still marked as prime into a list
    return [i for i in range(2, limit + 1) if is_prime[i]]


def segmented_sieve_range(low, high, small_primes):
    """
    Segmented Sieve of Eratosthenes for an arbitrary range [low, high].

    How it works:
        Instead of sieving all numbers from 0 to high (which requires O(high)
        memory), we only sieve the segment [low, high]. To determine which
        numbers in this segment are composite, we only need primes up to √high.
        For each such prime p, we find its first multiple within [low, high]
        and mark all multiples of p in the segment as composite.

        This means we only allocate (high - low + 1) bytes of memory,
        regardless of how large high is. For a segment of 10 million,
        that's only ~10 MB.

    Why not just use simple_sieve for everything?
        For ranges up to ~10^8, simple_sieve works fine (needs ~100 MB RAM).
        But for ranges up to 10^10, simple_sieve would need ~10 GB RAM,
        which most machines don't have. Segmented sieve solves this by
        processing the range in chunks.

    Args:
        low (int):         Lower bound of the range (inclusive).
        high (int):        Upper bound of the range (inclusive).
        small_primes (list[int]): All primes up to √high, from simple_sieve().

    Returns:
        list[int]: All prime numbers in the range [low, high].

    Complexity:
        Time:  O((high - low + 1) × log log high)
        Space: O(high - low + 1)  — only the segment, not the full range
    """
    # Empty range — nothing to do
    if low > high:
        return []

    # Size of the segment
    size = high - low + 1

    # Initialize boolean array for this segment: all True (prime candidates)
    is_prime = bytearray(b'\x01') * size

    # Handle edge cases at the boundary of the segment
    # If the segment starts at 0, mark 0 and 1 as not prime
    if low == 0:
        is_prime[0] = 0
        if size > 1:
            is_prime[1] = 0
    elif low == 1:
        is_prime[0] = 0

    # Mark composites using each small prime
    for p in small_primes:
        # Optimization: if p² exceeds high, all remaining unmarked numbers
        # in the segment are prime (no smaller factor exists). We can stop.
        if p * p > high:
            break

        # Find the first multiple of p that falls within [low, high].
        # Math: ceiling(low / p) * p = ((low + p - 1) // p) * p
        # But we start from max(p², first_multiple) because multiples
        # smaller than p² are already handled by smaller primes.
        start = max(p * p, ((low + p - 1) // p) * p)

        # Mark every multiple of p in the segment as composite
        for j in range(start, high + 1, p):
            is_prime[j - low] = 0  # Offset by low to get array index

    # Collect all primes: indices where is_prime is still True,
    # converted back to actual numbers by adding the offset (low)
    return [i + low for i in range(size) if is_prime[i]]


def write_primes_file(primes_list, filepath):
    """
    Write a list of prime numbers to a comma-separated text file.

    Output format: 101,103,107,109,113,...
    - Numbers are separated by commas
    - No trailing comma at the end
    - Single line (no newlines between numbers)

    Args:
        primes_list (list[int]): Prime numbers to write.
        filepath (str):          Path to the output file.

    Returns:
        int: Size of the written file in bytes.
    """
    with open(filepath, 'w') as f:
        # join() is more efficient than writing one number at a time
        f.write(','.join(str(p) for p in primes_list))
    return os.path.getsize(filepath)


def _get_filename(folder, part_num):
    """
    Generate an output filename for a given part number.

    Part 1 uses the base name "primes.txt".
    Parts 2+ use "primes_part2.txt", "primes_part3.txt", etc.

    Args:
        folder (str):   Output directory path.
        part_num (int): Part number (1-based).

    Returns:
        str: Full file path.
    """
    if part_num == 1:
        return os.path.join(folder, "primes.txt")
    return os.path.join(folder, f"primes_part{part_num}.txt")


def generate_primes_for_digits(digits, small_primes):
    """
    Generate all prime numbers with the specified number of digits.

    This is the main workhorse function. It:
    1. Calculates the range [10^(digits-1), 10^digits - 1]
    2. Processes the range in segments using segmented_sieve_range()
    3. Accumulates primes in a buffer
    4. Flushes the buffer to a file when it approaches the size limit
    5. Repeats until the entire range is processed

    File splitting logic:
        Each comma-separated entry takes approximately (digit_count + 1) bytes
        (the number itself plus the comma separator). We track the estimated
        file size and flush to disk when adding the next entry would exceed
        MAX_FILE_BYTES. The first file is "primes.txt", subsequent files are
        "primes_part2.txt", "primes_part3.txt", etc.

    Args:
        digits (int):      Number of digits (e.g., 8 means primes from 10^7 to 10^8-1).
        small_primes (list[int]): Pre-computed primes up to √(10^digits).

    Returns:
        tuple: (total_count, files_written)
            - total_count (int): Total number of primes found.
            - files_written (list): List of (filename, count, size) tuples.
    """
    # Calculate the range bounds
    low = 10 ** (digits - 1)  # Smallest number with this many digits
    high = 10 ** digits - 1   # Largest number with this many digits

    # Create output directory
    folder = os.path.join(OUTPUT_BASE, f"{digits}-digit")
    os.makedirs(folder, exist_ok=True)

    # State tracking for file splitting
    current_part = 1       # Which part file we're writing to
    current_batch = []     # Accumulated primes waiting to be written
    current_size = 0       # Estimated size of current_batch in bytes
    total_count = 0        # Running total of all primes found
    files_written = []     # Record of all files produced

    # Process the range in segments
    seg_start = low
    while seg_start <= high:
        # Determine the end of this segment (don't go past high)
        seg_end = min(seg_start + SEGMENT_SIZE - 1, high)

        # Run the segmented sieve on this segment
        primes = segmented_sieve_range(seg_start, seg_end, small_primes)

        # Process each prime found in this segment
        for p in primes:
            # Estimate the byte cost of adding this prime to the file
            # Format is "number," so: digit_count + 1 (for the comma)
            entry_size = len(str(p)) + 1

            # If adding this entry would push the file over the limit,
            # flush the current batch to disk first
            if current_size + entry_size > MAX_FILE_BYTES and len(current_batch) > 0:
                # Write the current batch to a file
                fname = _get_filename(folder, current_part)
                fsize = write_primes_file(current_batch, fname)
                files_written.append((fname, len(current_batch), fsize))
                print(f"    Written {os.path.basename(fname)}: "
                      f"{len(current_batch):,} primes, {fsize / 1e6:.1f} MB")

                # Reset for the next part
                current_part += 1
                current_batch = []
                current_size = 0

            # Add this prime to the current batch
            current_batch.append(p)
            current_size += entry_size

        # Update total count and move to the next segment
        total_count += len(primes)
        seg_start = seg_end + 1

    # Flush any remaining primes in the buffer
    if current_batch:
        fname = _get_filename(folder, current_part)
        fsize = write_primes_file(current_batch, fname)
        files_written.append((fname, len(current_batch), fsize))
        print(f"    Written {os.path.basename(fname)}: "
              f"{len(current_batch):,} primes, {fsize / 1e6:.1f} MB")

    return total_count, files_written


def main():
    """
    Main entry point. Orchestrates the entire prime generation process.

    Steps:
        1. Print configuration summary.
        2. Generate base primes using simple_sieve (all primes up to √(10^MAX_DIGITS)).
        3. For each digit length from MIN_DIGITS to MAX_DIGITS:
           a. Generate primes using segmented sieve.
           b. Write output files, auto-splitting as needed.
        4. Print summary statistics.
    """
    t0 = time.time()

    # The largest number we'll need to check
    max_number = 10 ** MAX_DIGITS - 1
    # We need base primes up to √(max_number) for the segmented sieve
    sqrt_max = int(math.isqrt(max_number)) + 1

    # Print configuration
    print(f"FindingPrime — Segmented Sieve Generator")
    print(f"{'=' * 60}")
    print(f"  Digit range:     {MIN_DIGITS}-digit to {MAX_DIGITS}-digit")
    print(f"  Max number:      {max_number:,}")
    print(f"  Segment size:    {SEGMENT_SIZE:,}")
    print(f"  Max file size:   {MAX_FILE_BYTES / 1e6:.0f} MB")
    print(f"  Output folder:   {OUTPUT_BASE}/")
    print()

    # ── Step 1: Generate base primes ──────────────────────────────────────
    # These are needed by the segmented sieve to identify composites.
    # We only need primes up to √(10^MAX_DIGITS), which is at most 100,000
    # for 10-digit generation. This step is fast and uses minimal memory.
    print(f"[1/2] Generating base primes up to {sqrt_max:,}...")
    small_primes = simple_sieve(sqrt_max)
    print(f"      Found {len(small_primes):,} base primes")
    print()

    # ── Step 2: Generate primes for each digit length ─────────────────────
    print(f"[2/2] Generating primes by digit length...")
    grand_total = 0      # Total primes across all digit lengths
    all_files = []       # All output files produced

    for digits in range(MIN_DIGITS, MAX_DIGITS + 1):
        low = 10 ** (digits - 1)
        high = 10 ** digits - 1
        print(f"\n  {digits}-digit ({low:,} – {high:,}):")

        # Time this digit length separately
        dt0 = time.time()
        count, files = generate_primes_for_digits(digits, small_primes)
        dt = time.time() - dt0

        # Report results for this digit length
        total_mb = sum(s for _, _, s in files) / 1e6
        print(f"  → {count:,} primes | {len(files)} file(s) | "
              f"{total_mb:.1f} MB | {dt:.1f}s")

        grand_total += count
        all_files.extend(files)

    # ── Final Summary ─────────────────────────────────────────────────────
    elapsed = time.time() - t0
    total_data = sum(s for _, _, s in all_files) / 1e6
    print(f"\n{'=' * 60}")
    print(f"DONE!")
    print(f"  Total primes:   {grand_total:,}")
    print(f"  Total files:    {len(all_files)}")
    print(f"  Total data:     {total_data:.1f} MB")
    print(f"  Elapsed time:   {elapsed:.1f}s ({elapsed / 60:.1f} min)")
    print(f"  Output folder:  {OUTPUT_BASE}/")


if __name__ == "__main__":
    main()
