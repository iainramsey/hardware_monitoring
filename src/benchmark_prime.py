import time
import math
from multiprocessing import Pool, cpu_count

# Function to check if a number is prime
def is_prime(n):
    if n <= 1:
        return False
    for i in range(2, int(math.sqrt(n)) + 1):
        if n % i == 0:
            return False
    return True

# Single-core prime number calculation for 30 seconds
def calculate_primes_single_core(duration):
    prime_count = 0
    n = 2
    start_time = time.time()
    
    while time.time() - start_time < duration:
        if is_prime(n):
            prime_count += 1
        n += 1
        
    return prime_count

# Multi-core prime number calculation for 30 seconds
def calculate_primes_multi_core(duration, num_processes):
    # Create a pool of workers
    pool = Pool(processes=num_processes)
    
    # Split the range of numbers into chunks for each process
    chunk_size = 10000  # Adjust the chunk size for the process
    ranges = [(i * chunk_size, (i + 1) * chunk_size) for i in range(num_processes)]
    
    prime_count = 0
    start_time = time.time()
    
    # Continuously calculate primes until the time duration is over
    while time.time() - start_time < duration:
        prime_counts = pool.starmap(count_primes_in_range, ranges)
        prime_count += sum(prime_counts)
        
    pool.close()
    pool.join()
    return prime_count

# Helper function to count primes in a given range (for multi-core use)
def count_primes_in_range(start, end):
    prime_count = 0
    for n in range(start, end):
        if is_prime(n):
            prime_count += 1
    return prime_count

# Benchmark function to test prime calculation for both single-core and multi-core
def benchmark_primes(duration=30):
    # Test single-core performance
    start_time = time.time()
    prime_count_single_core = calculate_primes_single_core(duration)
    time_single_core = time.time() - start_time
    print(f"Single-Core Results: Found {prime_count_single_core} primes in {time_single_core:.2f} seconds.")

    # Test multi-core performance
    start_time = time.time()
    prime_count_multi_core = calculate_primes_multi_core(duration, cpu_count() - 2 if cpu_count() - 2 > 0 else cpu_count)
    time_multi_core = time.time() - start_time
    print(f"Multi-Core Results: Found {prime_count_multi_core} primes in {time_multi_core:.2f} seconds.")

    return prime_count_single_core, time_single_core, prime_count_multi_core, time_multi_core

# Main execution
if __name__ == "__main__":
    duration = 10  # Benchmark duration in seconds

    prime_count_single_core, time_single_core, prime_count_multi_core, time_multi_core = benchmark_primes(duration)

    
    
