# FindingPrime

A memory-efficient prime number generator using the **Segmented Sieve of Eratosthenes**.

Generates primes from 2 up to 10,000,000,000 (10 billion) and outputs comma-separated `.txt` files organized by digit length.

## Features

- **Memory-safe**: Uses segmented sieve — only loads ~10M numbers at a time
- **Auto-splitting**: Files split before hitting GitHub's 100MB limit
- **Organized output**: Separate folders per digit length (3-digit through 10-digit)
- **Configurable**: Adjust segment size, file size limits, and digit range

## Usage

```bash
# Generate all primes (3-digit to 10-digit)
python3 finding_prime.py

# Or import and use in your own code
from finding_prime import segmented_sieve_range, simple_sieve

small_primes = simple_sieve(100_000)
primes = segmented_sieve_range(1_000_000, 2_000_000, small_primes)
print(primes[:10])  # [1000003, 1000033, 1000037, ...]
```

## Output Structure

```
prime/
├── 3-digit/primes.txt          # 143 primes
├── 4-digit/primes.txt          # 1,061 primes
├── 5-digit/primes.txt          # 8,363 primes
├── 6-digit/primes.txt          # 68,906 primes
├── 7-digit/primes.txt          # 586,081 primes
├── 8-digit/primes.txt          # ~5.1M primes
├── 9-digit/primes.txt          # split into parts (~45M primes total)
│   ├── primes.txt
│   ├── primes_part2.txt
│   ├── primes_part3.txt
│   ├── primes_part4.txt
│   └── primes_part5.txt
└── 10-digit/                   # split into parts (~404M primes total)
    ├── primes.txt
    ├── primes_part2.txt
    └── ...
```

## How It Works

### Simple Sieve (for small primes)
Standard Sieve of Eratosthenes for primes up to √N. Used as the base for segmented sieving.

### Segmented Sieve (for large ranges)
1. Divide the range [low, high] into segments of configurable size (default: 10M)
2. For each segment, mark composites using pre-computed small primes
3. Remaining unmarked numbers are prime
4. Write primes to file, auto-splitting when approaching size limits

### Memory Usage
- Simple sieve: ~100KB (primes up to 100,000)
- Each segment: ~10MB (10M byte array)
- Peak RAM: ~15MB regardless of total range

## Stats

| Digit | Count | Range |
|-------|------:|-------|
| 3 | 143 | 101 – 997 |
| 4 | 1,061 | 1,009 – 9,973 |
| 5 | 8,363 | 10,007 – 99,991 |
| 6 | 68,906 | 100,003 – 999,983 |
| 7 | 586,081 | 1,000,003 – 9,999,991 |
| 8 | ~5,096,000 | 10,000,007 – 99,999,989 |
| 9 | ~45,041,000 | 100,000,007 – 999,999,937 |
| 10 | ~404,204,000 | 1,000,000,007 – 9,999,999,967 |

## License

MIT
