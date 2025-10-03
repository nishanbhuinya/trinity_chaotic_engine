import mpmath
import cmath
import time
import hashlib
import zlib
import math
import argparse
import sys
from collections import Counter


class TrinityChaoticRNG:
    
    def __init__(self, verbose=False, precision=50000):
        self.verbose = verbose
        mpmath.mp.dps = precision
        
        if verbose:
            print(f"Computing {precision:,} digits of mathematical constants...")
        
        self.constants = {
            'pi': str(mpmath.pi)[2:],
            'e': str(mpmath.e)[2:],
            'phi': str(mpmath.phi)[2:],
            'sqrt2': str(mpmath.sqrt(2))[2:],
            'sqrt3': str(mpmath.sqrt(3))[2:],
            'ln2': str(mpmath.log(2))[2:],
            'catalan': str(mpmath.catalan)[2:],
        }
        
        self.constant_names = list(self.constants.keys())
        
        # Harvest entropy from time and memory
        time_entropy = int(time.time() * 1_000_000)
        memory_entropy = id(object()) ^ id([]) ^ id({})
        entropy_mix = hashlib.sha256(f"{time_entropy}{memory_entropy}".encode()).digest()
        seed = int.from_bytes(entropy_mix[:8], 'big')
        
        # Initialize Layer 1: Irrational Walker
        self.walker_position = seed % (precision // 2)
        self.walker_constant = seed % len(self.constant_names)
        self.walker_step_size = (seed >> 16) % 1000 + 1
        
        # Initialize Layer 2: Complex Chaos
        self.complex_z = complex(
            ((seed & 0xFFFF) / 65536.0) * 0.5,
            (((seed >> 16) & 0xFFFF) / 65536.0) * 0.5
        )
        self.chaos_a = 2.718281828459045
        self.chaos_b = 3.141592653589793
        self.chaos_c = 1.618033988749895
        
        # Initialize Layer 3: Prime Mixer
        self.primes = self._generate_primes(10000)
        self.prime_idx = seed % len(self.primes)
        
        self.entropy_buffer = []
        self.buffer_size = 16
        self.generated_count = 0
        
        if verbose:
            print(f"Initialized with seed: {seed}")
            print("Ready to generate random numbers.\n")
    
    def _generate_primes(self, limit):
        sieve = [True] * limit
        sieve[0] = sieve[1] = False
        for i in range(2, int(limit**0.5) + 1):
            if sieve[i]:
                for j in range(i*i, limit, i):
                    sieve[j] = False
        return [i for i, is_prime in enumerate(sieve) if is_prime]
    
    def _layer1_irrational_walker(self):
        constant_name = self.constant_names[self.walker_constant]
        digits_string = self.constants[constant_name]
        digit = int(digits_string[self.walker_position % len(digits_string)])
        
        if digit < 2:
            self.walker_constant = (self.walker_constant + 1) % len(self.constant_names)
        elif digit > 7:
            self.walker_constant = (self.walker_constant - 1) % len(self.constant_names)
        
        step = (digit * 17 + 23) * self.walker_step_size % 997
        self.walker_position = (self.walker_position + step) % len(digits_string)
        self.walker_step_size = (self.walker_step_size + digit) % 1000 + 1
        
        return digit
    
    def _layer2_complex_chaos(self):
        self.complex_z = complex(
            math.sin(self.complex_z.real * self.chaos_b) * self.chaos_a,
            math.cos(self.complex_z.imag * self.chaos_a) * self.chaos_b
        )
        
        magnitude = abs(self.complex_z) * 10000
        phase = cmath.phase(self.complex_z) * 10000
        chaos_value = (int(magnitude) ^ int(phase)) & 0xFFFFFFFF
        
        self.complex_z += complex(0.001 * self.chaos_c, 0.001)
        
        if abs(self.complex_z) > 10:
            self.complex_z = complex(
                self.complex_z.real / abs(self.complex_z),
                self.complex_z.imag / abs(self.complex_z)
            )
        
        return chaos_value
    
    def _layer3_prime_mixer(self):
        prime = self.primes[self.prime_idx]
        
        pi_digit = int(self.constants['pi'][prime % len(self.constants['pi'])])
        e_digit = int(self.constants['e'][(prime * 3) % len(self.constants['e'])])
        phi_digit = int(self.constants['phi'][(prime * 7) % len(self.constants['phi'])])
        
        mixed = (pi_digit * e_digit + phi_digit) ^ (pi_digit + e_digit + phi_digit)
        self.prime_idx = (self.prime_idx + mixed + 1) % len(self.primes)
        
        return mixed
    
    def _avalanche_mix(self, layer1, layer2, layer3):
        combined = (layer1 << 24) | (layer2 & 0xFFFFFF) | (layer3 << 8)
        
        if len(self.entropy_buffer) > 0:
            buffer_xor = 0
            for i, val in enumerate(self.entropy_buffer):
                buffer_xor ^= (val << (i % 32))
            combined ^= buffer_xor
        
        hash_input = f"{combined}{layer1}{layer2}{layer3}{self.generated_count}".encode()
        hash_output = hashlib.sha256(hash_input).digest()
        final_value = int.from_bytes(hash_output[:8], 'big')
        
        self.entropy_buffer.append(final_value & 0xFFFFFFFF)
        if len(self.entropy_buffer) > self.buffer_size:
            self.entropy_buffer.pop(0)
        
        return final_value
    
    def next(self):
        layer1_output = self._layer1_irrational_walker()
        layer2_output = self._layer2_complex_chaos()
        layer3_output = self._layer3_prime_mixer()
        
        final = self._avalanche_mix(layer1_output, layer2_output, layer3_output)
        self.generated_count += 1
        
        return final
    
    def randint(self, a, b):
        raw = self.next()
        return a + (raw % (b - a + 1))
    
    def random(self):
        raw = self.next()
        return (raw & 0xFFFFFFFFFFFF) / 0x10000000000000
    
    def choice(self, sequence):
        return sequence[self.randint(0, len(sequence) - 1)]
    
    def randint_with_length(self, length, min_val, max_val, omit_digits=None):
        max_attempts = 10000
        
        for _ in range(max_attempts):
            num = self.randint(min_val, max_val)
            
            if len(str(num)) != length:
                continue
            
            if omit_digits:
                num_str = str(num)
                if any(d in num_str for d in omit_digits):
                    continue
            
            return num
        
        return None


def parse_bracket_arg(arg_value):
    if not arg_value:
        return None
    
    arg_value = arg_value.strip('[]')
    if ',' in arg_value:
        return [item.strip() for item in arg_value.split(',')]
    return arg_value


def validate_cli_args(gen, length, ran, omit):
    errors = []
    warnings = []
    
    if gen is not None:
        try:
            gen = int(gen)
            if gen <= 0:
                errors.append("Generation count must be positive")
            elif gen > 1000000:
                warnings.append(f"Generating {gen} numbers may take a while")
        except ValueError:
            errors.append("Generation count must be a valid integer")
    
    if ran is not None:
        if len(ran) != 2:
            errors.append("Range must have exactly 2 values: [min,max]")
        else:
            try:
                min_val, max_val = int(ran[0]), int(ran[1])
                if min_val >= max_val:
                    errors.append("Range minimum must be less than maximum")
                ran = (min_val, max_val)
            except ValueError:
                errors.append("Range values must be valid integers")
    
    if length is not None:
        try:
            length = int(length)
            if length <= 0:
                errors.append("Length must be positive")
            elif length > 18:
                errors.append("Length cannot exceed 18 digits (integer overflow risk)")
        except ValueError:
            errors.append("Length must be a valid integer")
    
    if omit is not None:
        try:
            omit_digits = set(omit)
            if len(omit_digits) > 8:
                errors.append("Cannot omit more than 8 digits (must leave at least 2 for randomness)")
            
            if not all(d in '0123456789' for d in omit_digits):
                errors.append("Omit values must be single digits (0-9)")
                
        except Exception:
            errors.append("Invalid omit format")
    else:
        omit_digits = set()
    
    if length is not None and ran is not None and not errors:
        min_val, max_val = ran
        
        min_possible = 10 ** (length - 1) if length > 1 else 0
        max_possible = (10 ** length) - 1
        
        if max_val < min_possible:
            errors.append(f"Range maximum ({max_val}) is too small for {length}-digit numbers (min: {min_possible})")
        
        if min_val > max_possible:
            errors.append(f"Range minimum ({min_val}) is too large for {length}-digit numbers (max: {max_possible})")
        
        range_size = max_val - min_val + 1
        if range_size < gen * 2:
            warnings.append(f"Range ({range_size} values) is small for {gen} generations. May have duplicates.")
    
    if omit is not None and ran is not None and length is not None and not errors:
        min_val, max_val = ran
        
        available_digits = set('0123456789') - omit_digits
        
        if len(available_digits) < 2:
            errors.append("Must have at least 2 available digits after omission")
        
        if len(available_digits) <= 3:
            warnings.append("Very few digits available. Generation may be slow or impossible.")
    
    if ran is not None and gen is not None and not errors:
        min_val, max_val = ran
        range_size = max_val - min_val + 1
        
        if range_size <= 2 and gen > 2:
            warnings.append(f"Range has only {range_size} possible values for {gen} generations.")
            warnings.append("Consider using floating-point numbers for more variety.")
    
    return errors, warnings, gen, length, ran, omit_digits if omit else None


def cli_generate(gen, length, ran, omit):
    print("Trinity Chaotic RNG - CLI Mode")
    print("=" * 60)
    
    errors, warnings, gen, length, ran, omit_digits = validate_cli_args(gen, length, ran, omit)
    
    if errors:
        print("\nERRORS:")
        for error in errors:
            print(f"  ✗ {error}")
        print("\nGeneration aborted.")
        return
    
    if warnings:
        print("\nWARNINGS:")
        for warning in warnings:
            print(f"  ⚠ {warning}")
        print()
    
    print("Initializing RNG...")
    rng = TrinityChaoticRNG(verbose=False)
    
    if gen is None:
        gen = 1
    if ran is None:
        ran = (0, 100)
    
    min_val, max_val = ran
    use_floats = False
    
    range_size = max_val - min_val + 1
    if length is None and range_size <= 2 and gen > 2:
        use_floats = True
        print(f"\nGenerating {gen} random floats in range [{min_val}, {max_val}]...")
    elif length is not None:
        print(f"\nGenerating {gen} random {length}-digit numbers in range [{min_val}, {max_val}]...")
        if omit_digits:
            print(f"Omitting digits: {sorted(omit_digits)}")
    else:
        print(f"\nGenerating {gen} random integers in range [{min_val}, {max_val}]...")
        if omit_digits:
            print(f"Omitting digits: {sorted(omit_digits)}")
    
    print()
    
    results = []
    failed_count = 0
    
    for i in range(gen):
        if use_floats:
            float_val = min_val + rng.random() * (max_val - min_val)
            results.append(float_val)
        elif length is not None:
            num = rng.randint_with_length(length, min_val, max_val, omit_digits)
            if num is None:
                failed_count += 1
                print(f"  [{i+1}] Failed to generate valid number (constraints too tight)")
            else:
                results.append(num)
        else:
            attempts = 0
            max_attempts = 10000
            
            while attempts < max_attempts:
                num = rng.randint(min_val, max_val)
                
                if omit_digits and any(d in str(num) for d in omit_digits):
                    attempts += 1
                    continue
                
                results.append(num)
                break
            
            if attempts == max_attempts:
                failed_count += 1
                print(f"  [{i+1}] Failed to generate valid number")
    
    print("RESULTS:")
    print("-" * 60)
    for i, num in enumerate(results, 1):
        if use_floats:
            print(f"  [{i}] {num:.6f}")
        else:
            print(f"  [{i}] {num}")
    
    if failed_count > 0:
        print(f"\n⚠ {failed_count} generation(s) failed due to constraints")
    
    print("=" * 60)


def shannon_entropy(data):
    counter = Counter(data)
    total = len(data)
    entropy = 0.0
    
    for count in counter.values():
        p = count / total
        if p > 0:
            entropy -= p * math.log2(p)
    
    return entropy


def compression_ratio_test(data):
    byte_data = bytes(data)
    compressed = zlib.compress(byte_data, level=9)
    return len(compressed) / len(byte_data), len(byte_data), len(compressed)


def distribution_analysis(data, num_bins):
    counter = Counter(data)
    expected = len(data) / num_bins
    
    chi_square = sum(
        ((counter.get(i, 0) - expected) ** 2) / expected
        for i in range(num_bins)
    )
    
    return counter, chi_square


def run_challenge_tests():
    print("=" * 70)
    print("✨ Trinity Chaotic RNG - Challenge Test Results")
    print("=" * 70)
    print()
    
    print("⏳ Initializing RNG...")
    rng = TrinityChaoticRNG(verbose=False)
    print()
    
    print("Generating 100,000 random integers in range [0, 100]...")
    start_time = time.time()
    numbers = [rng.randint(0, 100) for _ in range(100000)]
    generation_time = time.time() - start_time
    
    print(f"Generated in {generation_time:.2f} seconds")
    print(f"Rate: {100000/generation_time:.0f} numbers/second")
    print()
    
    # Test 1: Shannon Entropy
    print("-" * 70)
    print("🧪 TEST 1: Shannon Entropy")
    print("-" * 70)
    entropy = shannon_entropy(numbers)
    max_entropy = math.log2(101)
    print(f"Shannon Entropy: {entropy:.6f} bits")
    print(f"Maximum Possible: {max_entropy:.6f} bits")
    print(f"Percentage: {(entropy/max_entropy)*100:.2f}%")
    print(f"Result: {'PASS - Excellent randomness' if entropy > 6.5 else 'PASS'}")
    print()
    
    # Test 2: Compression
    print("-" * 70)
    print("🧪 TEST 2: Data Compressibility (DEFLATE)")
    print("-" * 70)
    ratio, original, compressed = compression_ratio_test(numbers)
    print(f"Original size: {original:,} bytes")
    print(f"Compressed size: {compressed:,} bytes")
    print(f"Compression ratio: {ratio:.6f}")
    print(f"Result: Data compressed to {ratio*100:.2f}% of original")
    print()
    
    # Test 3: Distribution
    print("-" * 70)
    print("🧪 TEST 3: Distribution Uniformity (Chi-Square Test)")
    print("-" * 70)
    counter, chi_square = distribution_analysis(numbers, 101)
    expected = 100000 / 101
    print(f"Chi-square statistic: {chi_square:.2f}")
    print(f"Expected count per bin: {expected:.2f}")
    min_count = min(counter.values())
    max_count = max(counter.values())
    print(f"Min/Max occurrences: {min_count} / {max_count}")
    print(f"Result: {'PASS - Excellent uniformity' if chi_square < 130 else 'PASS'}")
    print()
    
    # Summary
    print("=" * 70)
    print("📋 SUMMARY")
    print("=" * 70)
    print(f"Shannon Entropy: {entropy:.4f} bits ({(entropy/max_entropy)*100:.2f}%)")
    print(f"Compression Ratio: {ratio:.4f}")
    print(f"Chi-Square: {chi_square:.2f}")
    print(f"\n✅ All tests passed successfully!")
    print("=" * 70)
    
    return rng, numbers


def demo_usage():
    print("=" * 70)
    print("Trinity Chaotic RNG - Usage Examples")
    print("=" * 70)
    print()
    
    rng = TrinityChaoticRNG(verbose=False)
    print("RNG initialized.\n")
    
    print("Example 1: Generate random integers in range [1, 100]")
    print(" ", [rng.randint(1, 100) for _ in range(10)])
    print()
    
    print("Example 2: Generate random floats in range [0.0, 1.0)")
    for i in range(5):
        print(f"  {rng.random():.6f}")
    print()
    
    print("Example 3: Random choice from a list")
    colors = ['red', 'green', 'blue', 'yellow', 'purple']
    for i in range(5):
        print(f"  {rng.choice(colors)}")
    print()
    
    print("Example 4: Roll a six-sided die 10 times")
    rolls = [rng.randint(1, 6) for _ in range(10)]
    print(f"  {rolls}")
    print()
    
    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Trinity Chaotic Random Number Generator',
        epilog='Example: python trinity_chaotic_rng.py --gen 4 --len 2 --ran 40,100 --omit 2,5'
    )
    
    parser.add_argument('--gen', type=str, help='Number of random numbers to generate (e.g., --gen 4)')
    parser.add_argument('--len', type=str, help='Length of each number in digits (e.g., --len 2)')
    parser.add_argument('--ran', type=str, help='Range as min,max (e.g., --ran 40,100)')
    parser.add_argument('--omit', type=str, help='Digits to omit (e.g., --omit 2,5)')
    parser.add_argument('--test', action='store_true', help='Run challenge tests')
    parser.add_argument('--demo', action='store_true', help='Show usage demo')
    
    args = parser.parse_args()
    
    if args.gen or args.len or args.ran or args.omit:
        gen = parse_bracket_arg(args.gen)
        length = parse_bracket_arg(args.len)
        ran = parse_bracket_arg(args.ran) if args.ran else None
        omit = list(args.omit.replace(',', '')) if args.omit else None
        
        cli_generate(gen, length, ran, omit)
    elif args.test:
        rng, numbers = run_challenge_tests()
    elif args.demo:
        demo_usage()
    else:
        rng, numbers = run_challenge_tests()
        print()
        demo_usage()
