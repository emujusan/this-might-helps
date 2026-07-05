#!/usr/bin/env python3
"""
FindingPrime — Segmented Sieve Prime Number Generator

Memory-efficient prime generation using Segmented Sieve of Eratosthenes.
Generates primes from a configurable range and outputs comma-separated .txt files
organized by digit length. Auto-splits files before hitting GitHub's 100MB limit.

Usage:
    python3 finding_prime.py

Configuration:
    Edit the constants below to change behavior.
"""

import math
import os
import time

# ─── Configuration ───────────────────────────────────────────
MIN_DIGITS = 3          # Minimum digit length to generate
MAX_DIGITS = 10         # Maximum digit length to generate
SEGMENT_SIZE = 10_000_000   # Numbers per segment (memory ~ SEGMENT_SIZE bytes)
MAX_FILE_BYTES = 95_000_000 # Max file size before splitting (under GitHub 100MB)
OUTPUT_BASE = "prime"   # Output folder name
# ─────────────────────────────────────────────────────────────


def simple_sieve(limit):
    """
    Standard Sieve of Eratosthenes.
    Returns a list of all primes up to `limit`.
    
    Time:  O(n log log n)
    Space: O(n)
    
    Used to generate small primes needed as base for segmented sieve.
    For segmented sieve of range [a, b], we need all primes up to √b.
    """
    if limit < 2:
        return []
    
    is_prime = bytearray(b'\x01') * (limit + 1)
    is_prime[0] = 0
    if limit >= 1:
        is_prime[1] = 0
    
    for i in range(2, int(math.isqrt(limit)) + 1):
        if is_prime[i]:
            # Mark all multiples of i as composite
            is_prime[i * i::i] = bytearray(len(is_prime[i * i::i]))
    
    return [i for i in range(2, limit + 1) if is_prime[i]]


def segmented_sieve_range(low, high, small_primes):
    """
    Segmented Sieve of Eratosthenes for the range [low, high].
    
    Uses pre-computed `small_primes` (all primes up to √high) to mark
    composites in the target range. Only one segment's worth of memory
    is used at a time.
    
    Args:
        low:         Lower bound of range (inclusive)
        high:        Upper bound of range (inclusive)
        small_primes: List of primes up to √high (from simple_sieve)
    
    Returns:
        List of primes in [low, high]
    
    Time:  O((high - low) log log high)
    Space: O(high - low)  — only one segment in memory
    """
    if low > high:
        return []
    
    size = high - low + 1
    is_prime = bytearray(b'\x01') * size
    
    # Handle edge cases at the start
    if low == 0:
        is_prime[0] = 0
        if size > 1:
            is_prime[1] = 0
    elif low == 1:
        is_prime[0] = 0
    
    # Mark composites using each small prime
    for p in small_primes:
        if p * p > high:
            break
        
        # Find the first multiple of p that is >= low
        # (but start from max(p*p, first_multiple) to avoid re-marking)
        start = max(p * p, ((low + p - 1) // p) * p)
        
        # Mark all multiples of p in this range
        for j in range(start, high + 1, p):
            is_prime[j - low] = 0
    
    return [i + low for i in range(size) if is_prime[i]]


def write_primes_file(primes_list, filepath):
    """
    Write a list of primes to a comma-separated text file.
    
    Format: 101,103,107,109,113,...
    No trailing comma.
    """
    with open(filepath, 'w') as f:
        f.write(','.join(str(p) for p in primes_list))
    return os.path.getsize(filepath)


def generate_primes_for_digits(digits, small_primes):
    """
    Generate all primes with the specified number of digits.
    
    Uses segmented sieve to process the range in chunks, and auto-splits
    output files when they approach the size limit.
    
    Args:
        digits:      Number of digits (e.g., 8 for primes from 10^7 to 10^8-1)
        small_primes: Pre-computed primes up to √(10^digits)
    
    Returns:
        (total_count, list_of_files_written)
    """
    low = 10 ** (digits - 1)
    high = 10 ** digits - 1
    
    folder = os.path.join(OUTPUT_BASE, f"{digits}-digit")
    os.makedirs(folder, exist_ok=True)
    
    current_part = 1
    current_batch = []
    current_size = 0
    total_count = 0
    files_written = []
    
    seg_start = low
    while seg_start <= high:
        seg_end = min(seg_start + SEGMENT_SIZE - 1, high)
        primes = segmented_sieve_range(seg_start, seg_end, small_primes)
        
        for p in primes:
            # Estimate size of this entry (number + comma)
            entry_size = len(str(p)) + 1
            
            # Check if adding this entry would exceed file size limit
            if current_size + entry_size > MAX_FILE_BYTES and len(current_batch) > 0:
                # Flush current batch to file
                fname = _get_filename(folder, current_part)
                fsize = write_primes_file(current_batch, fname)
                files_written.append((fname, len(current_batch), fsize))
                print(f"    Written {os.path.basename(fname)}: "
                      f"{len(current_batch):,} primes, {fsize / 1e6:.1f} MB")
                
                current_part += 1
                current_batch = []
                current_size = 0
            
            current_batch.append(p)
            current_size += entry_size
        
        total_count += len(primes)
        seg_start = seg_end + 1
    
    # Flush remaining primes
    if current_batch:
        fname = _get_filename(folder, current_part)
        fsize = write_primes_file(current_batch, fname)
        files_written.append((fname, len(current_batch), fsize))
        print(f"    Written {os.path.basename(fname)}: "
              f"{len(current_batch):,} primes, {fsize / 1e6:.1f} MB")
    
    return total_count, files_written


def _get_filename(folder, part_num):
    """Generate filename for a given part number."""
    if part_num == 1:
        return os.path.join(folder, "primes.txt")
    return os.path.join(folder, f"primes_part{part_num}.txt")


def main():
    """
    Main entry point. Generates primes for all configured digit lengths.
    """
    t0 = time.time()
    
    # Calculate the maximum number we'll sieve up to
    max_number = 10 ** MAX_DIGITS - 1
    sqrt_max = int(math.isqrt(max_number)) + 1
    
    print(f"FindingPrime — Segmented Sieve Generator")
    print(f"Range: {MIN_DIGITS}-digit to {MAX_DIGITS}-digit")
    print(f"Max number: {max_number:,}")
    print(f"Segment size: {SEGMENT_SIZE:,}")
    print(f"Max file size: {MAX_FILE_BYTES / 1e6:.0f} MB")
    print()
    
    # Step 1: Generate base primes using simple sieve
    print(f"[1/2] Generating base primes up to {sqrt_max:,}...")
    small_primes = simple_sieve(sqrt_max)
    print(f"      Found {len(small_primes):,} base primes")
    print()
    
    # Step 2: Generate primes for each digit length
    print(f"[2/2] Generating primes by digit length...")
    grand_total = 0
    all_files = []
    
    for digits in range(MIN_DIGITS, MAX_DIGITS + 1):
        low = 10 ** (digits - 1)
        high = 10 ** digits - 1
        print(f"\n  {digits}-digit ({low:,} – {high:,}):")
        
        dt0 = time.time()
        count, files = generate_primes_for_digits(digits, small_primes)
        dt = time.time() - dt0
        
        total_mb = sum(s for _, _, s in files) / 1e6
        print(f"  → {count:,} primes | {len(files)} file(s) | "
              f"{total_mb:.1f} MB | {dt:.1f}s")
        
        grand_total += count
        all_files.extend(files)
    
    # Summary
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
