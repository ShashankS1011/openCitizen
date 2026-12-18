#include "GroundNoisePage.h"

#include <algorithm>
#include <cmath>
#include <utility>

namespace ground_page {
namespace {
constexpr double marginM = .012;
constexpr int addressScale = 1 << addressBits;

struct Window {
    int origin[3]{};
    uint32_t count[3]{};  // cells in X and Y, lattice sample planes in Z
    uint32_t base = 0;
};
using Layout = std::array<Window, count>;

inline int wrap(int x, int modulus) {
    const int r = x % modulus;
    return r < 0 ? r + modulus : r;
}
uint32_t layout(const Bounds& box, Coverage requested, Layout& result) {
    const double lo[3] = {box.lo.x, box.lo.y, box.lo.z};
    const double hi[3] = {box.hi.x, box.hi.y, box.hi.z};
    for (int a = 0; a < 3; ++a) {
        if (!(lo[a] <= hi[a] && lo[a] >= -1.e8 && hi[a] <= 1.e8)) return 0;
    }
    if (requested != Coverage::Broad && requested != Coverage::Near && requested != Coverage::Study) return 0;
    uint32_t used = uint32_t(requested);
    for (int i = 0; i < int(requested); ++i) {
        Window& w = result[i];
        w.base = used;
        const auto& field = fields[i];
        const double warp[3] = {field.warpM.x, field.warpM.y, field.warpM.z};
        const int cells = field.cells();
        const double scale = double(cells) * 100. / tileCM;
        for (int a = 0; a < 3; ++a) {
            // Include the complete, unwrapped coordinate interval. Clip the
            // count only if a full period already fits in the address range.
            const int first = int(std::floor((lo[a] - warp[a] - marginM) * scale));
            const int last = int(std::floor((hi[a] + warp[a] + marginM) * scale));
            w.origin[a] = wrap(first, cells);
            w.count[a] = uint32_t(std::min(cells, last - first + 1) + (a == 2 ? 1 : 0));
        }
        const uint64_t texels = uint64_t(w.count[0]) * w.count[1] * w.count[2];
        if (texels > maxEntries - used) return 0;
        used += uint32_t(texels);
    }
    return (used + width - 1) / width * width;
}

// Explicit binary32 round points. The matching direct HLSL path uses
// precise scalar operations rather than a backend-dependent dot product.
inline float rounded(float x) {
    volatile float y = x;
    return y;
}
inline float fraction(int i) {
    const float u = rounded(float(i) * .1031f);
    return u - std::floor(u);
}
} // namespace

float scalarHash(int ix, int iy, int iz) {
    const float x = fraction(ix), y = fraction(iy), z = fraction(iz);
    const float a = rounded(x * rounded(y + 33.33f));
    const float b = rounded(y * rounded(z + 33.33f));
    const float c = rounded(z * rounded(x + 33.33f));
    const float d = rounded(rounded(a + b) + c);
    const float v = rounded(rounded(rounded(x + d) + rounded(y + d)) * rounded(z + d));
    return v - std::floor(v);
}

uint32_t estimate(const Bounds& bounds, Coverage requested) {
    Layout windows;
    return layout(bounds, requested, windows) * sizeof(Texel);
}

bool build(const Bounds& bounds, Coverage requested, Page& out, uint32_t budget) {
    out = {};
    Layout windows;
    const uint32_t total = layout(bounds, requested, windows);
    if (!total || total * sizeof(Texel) > budget) return false;
    Page page;
    page.coverage = requested;
    page.pixels.resize(total);
    for (int slot = 0; slot < int(requested); ++slot) {
        const Window& w = windows[slot];
        const int cells = fields[slot].cells();
        const auto index = [&](int a, uint32_t i) {
            return wrap(w.origin[a] + int(i), cells) + fields[slot].salt;
        };
        const uint32_t nx = w.count[0], ny = w.count[1];
        const uint32_t strideZ = nx * ny;
        // The low 12 bits store the wrapped origin. All packed values
        // remain below 2^24 and are represented exactly by a float.
        // Store the last legal lower-plane texel in the Z header as well.
        // Raster derivatives can launch helper lanes beyond a silhouette.
        const uint32_t last = w.base + strideZ * (w.count[2] - 1) - 1;
        page.pixels[slot] = {
            float(w.origin[0] + addressScale * nx),
            float(w.origin[1] + addressScale * strideZ),
            float(w.origin[2] + addressScale * last), float(w.base)
        };
        Texel* corners = page.pixels.data() + w.base;
        for (uint32_t z = 0; z < w.count[2]; ++z) {
            const int iz = index(2, z);
            for (uint32_t y = 0; y < ny; ++y) {
                const int iy = index(1, y), jy = index(1, y + 1);
                const int ix = index(0, 0);
                float a = y ? corners[-int(nx)][2] : scalarHash(ix, iy, iz);
                float b = scalarHash(ix, jy, iz);
                for (uint32_t x = 0; x < nx; ++x) {
                    const int jx = index(0, x + 1);
                    const float c = y ? corners[-int(nx)][3] : scalarHash(jx, iy, iz);
                    const float d = scalarHash(jx, jy, iz);
                    *corners++ = {a, c, b, d};
                    a = c;
                    b = d;
                }
            }
        }
    }
    out = std::move(page);
    return true;
}
} // namespace ground_page
