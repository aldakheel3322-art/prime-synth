"""Phi-Zeta Engine: Phase-Modulated Euler Product & Quantum Wave Interference.

Implements Phi(x) = exp(sin(x) + i*cos(x)) = exp(i * exp(-i*x))
with numerical stability, input validation, resonance scanning,
WAV audio synthesis, and self-verification.
"""

import cmath
from dataclasses import dataclass
import math
import struct
import wave


@dataclass(frozen=True)
class ResonanceResult:
  t: float
  magnitude: float
  phase: float


class PhiZetaEngine:
  """Computational engine for the Phi-modulated Euler product and wave interference."""

  def __init__(self, prime_limit: int = 1000) -> None:
    if not isinstance(prime_limit, int) or prime_limit < 2:
      raise ValueError("prime_limit must be an integer >= 2.")
    self.prime_limit = prime_limit
    self.primes = self._sieve_primes(prime_limit)

  @staticmethod
  def _sieve_primes(limit: int) -> tuple[int, ...]:
    is_prime = bytearray([1]) * (limit + 1)
    is_prime[0] = 0
    is_prime[1] = 0
    for i in range(2, int(math.isqrt(limit)) + 1):
      if is_prime[i]:
        is_prime[i * i : limit + 1 : i] = bytearray(
            len(range(i * i, limit + 1, i))
        )
    return tuple(i for i, flag in enumerate(is_prime) if flag)

  @staticmethod
  def phi(x: float) -> complex:
    """Core kernel: Phi(x) = exp(sin(x) + i*cos(x)) = exp(i * exp(-i*x))."""
    if not math.isfinite(x):
      raise ValueError("x must be a finite real number.")
    x_red = math.remainder(x, 2.0 * math.pi)
    return cmath.exp(1j * cmath.exp(-1j * x_red))

  def euler_product(self, s: complex) -> complex:
    """Compute the modulated Euler product P_Phi(s) for Re(s) > 1."""
    s_c = complex(s)
    if not (math.isfinite(s_c.real) and math.isfinite(s_c.imag)):
      raise ValueError("Complex variable s must be finite.")
    if s_c.real <= 1.0:
      raise ValueError("Absolute convergence requires Re(s) > 1.0.")

    prod = 1.0 + 0.0j
    for p in self.primes:
      p_neg_s = cmath.exp(-s_c * math.log(p))
      denom = 1.0 - self.phi(float(p)) * p_neg_s
      if abs(denom) < 1e-15:
        raise ZeroDivisionError(
            f"Near-pole encountered at prime p={p} for s={s_c}."
        )
      prod /= denom
    return prod

  def wave_interference(self, sigma: float, t: float) -> complex:
    """Compute wave sum W(sigma, t) = sum_{p} Phi(p) * p^(-sigma - i*t)."""
    if not (math.isfinite(sigma) and math.isfinite(t)):
      raise ValueError("sigma and t must be finite real numbers.")

    s_c = complex(sigma, t)
    total = 0.0 + 0.0j
    for p in self.primes:
      p_neg_s = cmath.exp(-s_c * math.log(p))
      total += self.phi(float(p)) * p_neg_s
    return total

  def modulated_von_mangoldt(self, n: int) -> complex:
    """Compute the Phi-weighted von Mangoldt function Lambda_Phi(n)."""
    if not isinstance(n, int) or n < 1:
      raise ValueError("n must be a positive integer (>= 1).")
    if n == 1:
      return 0.0j

    temp = n
    for p in range(2, int(math.isqrt(n)) + 1):
      if temp % p == 0:
        m = 0
        while temp % p == 0:
          temp //= p
          m += 1
        if temp == 1:
          return (self.phi(float(p)) ** m) * math.log(p)
        return 0.0j
    return self.phi(float(n)) * math.log(n)

  def scan_resonances(
      self,
      sigma: float,
      t_start: float,
      t_end: float,
      steps: int = 500,
      top_k: int = 5,
  ) -> list[ResonanceResult]:
    """Scan constructive wave interference peaks across a range of t."""
    if steps < 3:
      raise ValueError("steps must be >= 3.")
    if t_end <= t_start:
      raise ValueError("t_end must be greater than t_start.")

    dt = (t_end - t_start) / steps
    samples: list[ResonanceResult] = []
    for k in range(steps + 1):
      t_val = t_start + k * dt
      w = self.wave_interference(sigma, t_val)
      samples.append(ResonanceResult(t=t_val, magnitude=abs(w), phase=cmath.phase(w)))

    peaks: list[ResonanceResult] = []
    for i in range(1, len(samples) - 1):
      if (
          samples[i].magnitude > samples[i - 1].magnitude
          and samples[i].magnitude > samples[i + 1].magnitude
      ):
        peaks.append(samples[i])

    peaks.sort(key=lambda item: item.magnitude, reverse=True)
    return peaks[: max(1, top_k)]

  def export_wave_audio(
      self,
      filename: str = "phi_zeta_final.wav",
      duration_sec: float = 3.0,
      sample_rate: int = 22050,
      sigma: float = 1.15,
      base_freq_hz: float = 220.0,
  ) -> str:
    """Synthesize a peak-normalized 16-bit mono WAV file from the wave signal."""
    if duration_sec <= 0 or sample_rate < 8000:
      raise ValueError("Invalid duration_sec or sample_rate.")

    total_samples = int(duration_sec * sample_rate)
    raw_signal: list[float] = []
    phase_acc = 0.0
    dt = 1.0 / sample_rate

    for n in range(total_samples):
      tau = n * dt
      t_param = 2.0 + 30.0 * tau
      w = self.wave_interference(sigma, t_param)
      mag = abs(w)
      ph = cmath.phase(w)

      inst_freq = base_freq_hz + 40.0 * math.sin(ph)
      phase_acc += 2.0 * math.pi * inst_freq * dt
      raw_signal.append(mag * math.sin(phase_acc))

    peak_amp = max((abs(v) for v in raw_signal), default=1.0)
    scale = 0.9 / peak_amp if peak_amp > 0 else 0.0

    with wave.open(filename, "w") as wav_file:
      wav_file.setnchannels(1)
      wav_file.setsampwidth(2)
      wav_file.setframerate(sample_rate)
      frames = bytearray()
      for val in raw_signal:
        clamped = max(-1.0, min(1.0, val * scale))
        frames.extend(struct.pack("<h", int(clamped * 32767)))
      wav_file.writeframes(frames)

    return filename


def run_self_verification() -> None:
  """Run numerical and mathematical sanity checks."""
  engine = PhiZetaEngine(prime_limit=500)

  # 1. Verify algebraic identity: exp(sin(x) + i*cos(x)) == exp(i * exp(-i*x))
  for x in (-12.34, 0.0, 1.5707963, 100.0):
    direct = cmath.exp(math.sin(x) + 1j * math.cos(x))
    kernel = engine.phi(x)
    assert abs(direct - kernel) < 1e-13, f"Algebraic mismatch at x={x}"
    assert (math.e**-1 - 1e-13) <= abs(kernel) <= (math.e + 1e-13)

  # 2. Verify logarithmic derivative against modulated von Mangoldt series
  s0 = complex(2.2, 0.7)
  h = 1e-7
  p_plus = engine.euler_product(s0 + h)
  p_minus = engine.euler_product(s0 - h)
  num_log_deriv = -(cmath.log(p_plus) - cmath.log(p_minus)) / (2.0 * h)

  series_log_deriv = sum(
      engine.modulated_von_mangoldt(n) * cmath.exp(-s0 * math.log(n))
      for n in range(1, 501)
  )
  assert (
      abs(num_log_deriv - series_log_deriv) < 1e-4
  ), "Logarithmic derivative mismatch"

  # 3. Verify resonance scan and WAV synthesis
  peaks = engine.scan_resonances(sigma=1.2, t_start=1.0, t_end=25.0, steps=300)
  assert len(peaks) > 0, "No resonance peaks found"

  wav_path = engine.export_wave_audio(
      filename="phi_zeta_final.wav", duration_sec=2.0, sigma=1.15
  )
  print("All self-verification checks passed.")
  print(f"P_Phi(2.2 + 0.7i) = {engine.euler_product(s0):.6f}")
  print(f"Top resonance peak: t = {peaks[0].t:.4f}, |W| = {peaks[0].magnitude:.4f}")
  print(f"Generated WAV file: {wav_path}")


if __name__ == "__main__":
  run_self_verification()
