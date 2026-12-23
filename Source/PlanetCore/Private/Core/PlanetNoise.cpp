#include "PlanetNoise.h"

#if (defined(__x86_64__) || defined(_M_X64)) && !defined(PLANET_NARROW_NOISE)
#define PLANET_WIDE_NOISE
#include <immintrin.h>
#if defined(_MSC_VER)
#include <intrin.h>
#endif
#endif

namespace planet {

namespace {

// (The parts of x, y and z are handed in ready made: the eight corners of a cell share them.)
constexpr uint64_t kX = 0x9E3779B97F4A7C15ull, kY = 0xC2B2AE3D27D4EB4Full, kZ = 0x165667B19E3779F9ull;

uint32_t mixLattice(uint64_t h) {
    h ^= h >> 32;
    h *= 0xD6E8FEB86659FD93ull;
    h ^= h >> 32;
    h *= 0xD6E8FEB86659FD93ull;
    h ^= h >> 32;
    return static_cast<uint32_t>(h);
}

// The twelve edge directions of a cube (Perlin's "improved noise" gradient set).
double latticeGradient(uint32_t h, double x, double y, double z) {
    // One bit per hash nibble. Preserve the order and signs of the two
    // terms, including the repeated directions in slots 12 through 15.
    // Selects avoid eight unpredictable switch jumps per noise sample.
    const uint32_t bit = 1u << (h & 15u);
    const double a = (bit & 0xaf00u) ? y : x;
    const double b = (bit & 0x500fu) ? y : z;
    return ((bit & 0xeaaau) ? -a : a) + ((bit & 0x8cccu) ? -b : b);
}

double quinticFade(double t) {
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
}

#ifdef PLANET_WIDE_NOISE
// The same sums as below, four corners of the cell at a time: every step is the same operation in the same order, so the answer is the
// same to the last bit (compared on two million points when it was written; compare again after any change). Only for processors that have it, asked once.
#if defined(_MSC_VER) && !defined(__clang__)
#define PLANET_WIDE // (this compiler takes the wide instructions anywhere; asking the processor first stays our business)
#else
#define PLANET_WIDE __attribute__((target("avx2")))
#endif
PLANET_WIDE inline __m256i wideTimes(__m256i a, __m256i lowOfB, __m256i highOfB) {
    const __m256i cross = _mm256_add_epi64(_mm256_mul_epu32(_mm256_srli_epi64(a, 32), lowOfB), _mm256_mul_epu32(a, highOfB));
    return _mm256_add_epi64(_mm256_mul_epu32(a, lowOfB), _mm256_slli_epi64(cross, 32));
}
PLANET_WIDE inline __m256d wideCorners(__m256i h, __m256d x, __m256d y, __m256d z) {
    const __m256i low = _mm256_set1_epi64x(0x6659FD93ll), high = _mm256_set1_epi64x(0xD6E8FEB8ll);
    h = _mm256_xor_si256(h, _mm256_srli_epi64(h, 32)); h = wideTimes(h, low, high);
    h = _mm256_xor_si256(h, _mm256_srli_epi64(h, 32)); h = wideTimes(h, low, high);
    h = _mm256_and_si256(_mm256_xor_si256(h, _mm256_srli_epi64(h, 32)), _mm256_set1_epi64x(15));
    // (Bit h of each mask, moved to the top of its lane, is what the blends and the signs read.)
    const __m256i to = _mm256_sub_epi64(_mm256_set1_epi64x(63), h);
    const __m256d a = _mm256_blendv_pd(x, y, _mm256_castsi256_pd(_mm256_sllv_epi64(_mm256_set1_epi64x(0xaf00), to)));
    const __m256d b = _mm256_blendv_pd(z, y, _mm256_castsi256_pd(_mm256_sllv_epi64(_mm256_set1_epi64x(0x500f), to)));
    const __m256d sign = _mm256_set1_pd(-0.0);
    const __m256d turnA = _mm256_and_pd(sign, _mm256_castsi256_pd(_mm256_sllv_epi64(_mm256_set1_epi64x(0xeaaa), to)));
    const __m256d turnB = _mm256_and_pd(sign, _mm256_castsi256_pd(_mm256_sllv_epi64(_mm256_set1_epi64x(0x8ccc), to)));
    return _mm256_add_pd(_mm256_xor_pd(a, turnA), _mm256_xor_pd(b, turnB));
}
PLANET_WIDE double wideNoise(const Vec3d& p, uint32_t seed) {
    const __m256d at = _mm256_set_pd(0.0, p.z, p.y, p.x), base = _mm256_floor_pd(at), in = _mm256_sub_pd(at, base);
    alignas(32) double whole[4], t[4], f[4];
    _mm256_store_pd(whole, base); _mm256_store_pd(t, in);
    const __m256d fade = _mm256_mul_pd(_mm256_mul_pd(_mm256_mul_pd(in, in), in), _mm256_add_pd(_mm256_mul_pd(in,
        _mm256_sub_pd(_mm256_mul_pd(in, _mm256_set1_pd(6.0)), _mm256_set1_pd(15.0))), _mm256_set1_pd(10.0)));
    _mm256_store_pd(f, fade);
    const uint64_t x0 = static_cast<uint64_t>(static_cast<int64_t>(whole[0])) * kX, x1 = x0 + kX, y0 = static_cast<uint64_t>(static_cast<int64_t>(whole[1])) * kY, y1 = y0 + kY;
    const uint64_t zz = static_cast<uint64_t>(static_cast<int64_t>(whole[2])) * kZ, salt = static_cast<uint64_t>(seed) * 0xD6E8FEB86659FD93ull;
    // Lanes: (0,0) (1,0) (0,1) (1,1) in x and y; the first four below, the others above.
    const __m256i flat = _mm256_set_epi64x(static_cast<int64_t>(x1 ^ y1), static_cast<int64_t>(x0 ^ y1), static_cast<int64_t>(x1 ^ y0), static_cast<int64_t>(x0 ^ y0));
    const __m256d x = _mm256_set_pd(t[0] - 1.0, t[0], t[0] - 1.0, t[0]), y = _mm256_set_pd(t[1] - 1.0, t[1] - 1.0, t[1], t[1]);
    const __m256d low = wideCorners(_mm256_xor_si256(flat, _mm256_set1_epi64x(static_cast<int64_t>(zz ^ salt))), x, y, _mm256_set1_pd(t[2]));
    const __m256d high = wideCorners(_mm256_xor_si256(flat, _mm256_set1_epi64x(static_cast<int64_t>((zz + kZ) ^ salt))), x, y, _mm256_set1_pd(t[2] - 1.0));
    // Along x for all four edges at once, then y, then z: a + (b - a) * t, as lerpd does it.
    const __m256d from = _mm256_unpacklo_pd(low, high), to = _mm256_unpackhi_pd(low, high); // (n00 n01 n10 n11)
    const __m256d nx = _mm256_add_pd(from, _mm256_mul_pd(_mm256_sub_pd(to, from), _mm256_set1_pd(f[0])));
    const __m128d near = _mm256_castpd256_pd128(nx), far = _mm256_extractf128_pd(nx, 1);
    const __m128d nxy = _mm_add_pd(near, _mm_mul_pd(_mm_sub_pd(far, near), _mm_set1_pd(f[1])));
    const double n0 = _mm_cvtsd_f64(nxy), n1 = _mm_cvtsd_f64(_mm_unpackhi_pd(nxy, nxy));
    return n0 + (n1 - n0) * f[2];
}
#if defined(_MSC_VER)
// (Without the compiler's own helper, which clang has no library for on Windows: the processor must have AVX2, and the system must save the wide registers.)
#if defined(__clang__)
__attribute__((target("xsave")))
#endif
bool hasWide() {
    int r[4];
    __cpuid(r, 0);
    if (r[0] < 7) { return false; }
    __cpuid(r, 1);
    if ((r[2] & (1 << 27)) == 0 || (r[2] & (1 << 28)) == 0 || (_xgetbv(0) & 6) != 6) { return false; }
    __cpuidex(r, 7, 0);
    return (r[1] & (1 << 5)) != 0;
}
const bool gWide = hasWide();
#else
const bool gWide = [] { __builtin_cpu_init(); return __builtin_cpu_supports("avx2") != 0; }();
#endif
#endif

} // namespace

double gradientNoise3(const Vec3d& p, uint32_t seed) {
#ifdef PLANET_WIDE_NOISE
    if (gWide) { return wideNoise(p, seed); }
#endif
    const double fx = std::floor(p.x);
    const double fy = std::floor(p.y);
    const double fz = std::floor(p.z);
    const int64_t ix = static_cast<int64_t>(fx);
    const int64_t iy = static_cast<int64_t>(fy);
    const int64_t iz = static_cast<int64_t>(fz);
    const double x = p.x - fx;
    const double y = p.y - fy;
    const double z = p.z - fz;

    const double u = quinticFade(x);
    const double v = quinticFade(y);
    const double w = quinticFade(z);

    const uint64_t x0 = static_cast<uint64_t>(ix) * kX, x1 = x0 + kX, y0 = static_cast<uint64_t>(iy) * kY, y1 = y0 + kY;
    const uint64_t z0 = static_cast<uint64_t>(iz) * kZ ^ static_cast<uint64_t>(seed) * 0xD6E8FEB86659FD93ull;
    const uint64_t z1 = (static_cast<uint64_t>(iz) * kZ + kZ) ^ static_cast<uint64_t>(seed) * 0xD6E8FEB86659FD93ull;
    const double n000 = latticeGradient(mixLattice(x0 ^ y0 ^ z0), x, y, z);
    const double n100 = latticeGradient(mixLattice(x1 ^ y0 ^ z0), x - 1.0, y, z);
    const double n010 = latticeGradient(mixLattice(x0 ^ y1 ^ z0), x, y - 1.0, z);
    const double n110 = latticeGradient(mixLattice(x1 ^ y1 ^ z0), x - 1.0, y - 1.0, z);
    const double n001 = latticeGradient(mixLattice(x0 ^ y0 ^ z1), x, y, z - 1.0);
    const double n101 = latticeGradient(mixLattice(x1 ^ y0 ^ z1), x - 1.0, y, z - 1.0);
    const double n011 = latticeGradient(mixLattice(x0 ^ y1 ^ z1), x, y - 1.0, z - 1.0);
    const double n111 = latticeGradient(mixLattice(x1 ^ y1 ^ z1), x - 1.0, y - 1.0, z - 1.0);

    const double nx00 = lerpd(n000, n100, u);
    const double nx10 = lerpd(n010, n110, u);
    const double nx01 = lerpd(n001, n101, u);
    const double nx11 = lerpd(n011, n111, u);
    const double nxy0 = lerpd(nx00, nx10, v);
    const double nxy1 = lerpd(nx01, nx11, v);
    return lerpd(nxy0, nxy1, w);
}

} // namespace planet
