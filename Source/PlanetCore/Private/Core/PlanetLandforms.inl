// Single landforms finer than the baked map, and which regions have them: impact craters, cinder cones and the lava
// around them, wind-cut ridges, tors, sea stacks. Every kind is a number in NatureParams, so a new world needs no new code.
// Part of PlanetTerrain.cpp. Each kind is zero, with no step, wherever its region ends.

namespace {

// How far a region shows a character: 0 outside .. 1. share: how much of the world does.
double regionOf(const NatureParams& n, const Vec3d& dir, double share, uint32_t salt) {
    if (share <= 0.0) { return 0.0; }
    const double wide = gradientNoise3(dir * (n.radiusM / n.regionM), n.seed + salt), need = 0.42 - 0.62 * share;
    if (wide < need - 0.35) { return 0.0; } // (the finer noise cannot make up for it)
    const double x = wide + 0.35 * gradientNoise3(dir * (n.radiusM / (0.31 * n.regionM)), n.seed + salt + 1u);
    return smoothstep(0.0, 0.07, x - need);
}

// The same for lava, which ends in tongues and islands of every size and not in one smooth line: solid in the
// middle of a field (1), scattered single flows towards its edge.
double lavaRegionOf(const NatureParams& n, const Vec3d& dir) {
    if (n.lava <= 0.0) { return 0.0; }
    const double wide = gradientNoise3(dir * (n.radiusM / n.regionM), n.seed + 27101u), need = 0.42 - 0.62 * n.lava;
    if (wide < need - 0.80) { return 0.0; }
    const Vec3d bent = bentDirection(dir, n.radiusM, 0.12 * n.regionM, 0.03 * n.regionM, n.seed + 27105u);
    double x = wide + 0.35 * gradientNoise3(dir * (n.radiusM / (0.31 * n.regionM)), n.seed + 27102u), size = 0.12 * n.regionM, much = 0.22;
    for (uint32_t o = 0; o < 4; ++o, size *= 0.42, much *= 0.62) { x += much * gradientNoise3(bent * (n.radiusM / size), n.seed + 27106u + o); }
    return smoothstep(-0.05, 0.26, x - need);
}

// Things that stand here and there: one at most in every cell of a lattice through the globe. Calls
// fn(middle, lots, distanceM) for each whose middle lies within reach (0.7 cells at most) of the point.
template <typename Fn>
void eachNear(const Vec3d& dir, double r, double cellM, double chance, uint32_t seed, const Fn& fn) {
    const double scale = r / cellM;
    const Vec3d q = dir * scale;
    const double x0 = std::floor(q.x - 0.5), y0 = std::floor(q.y - 0.5), z0 = std::floor(q.z - 0.5);
    // (The things of these eight cells are the same for thousands of neighbouring points, so each thread keeps the last ones.)
    struct Kept { double x = 0.5, y = 0.0, z = 0.0, scale = 0.0, chance = 0.0; uint32_t seed = 0; int count = 0; Vec3d at[8]; uint64_t lots[8] = {}; };
    static thread_local std::unique_ptr<Kept[]> table; // (never the table itself: see stampCellsKept)
    if (!table) { table.reset(new Kept[64]); }
    Kept& kept = table[(static_cast<uint64_t>(static_cast<int64_t>(x0) * 73856093 ^ static_cast<int64_t>(y0) * 19349663 ^ static_cast<int64_t>(z0) * 83492791) ^ seed) % 64u];
    if (kept.x == x0 && kept.y == y0 && kept.z == z0 && kept.scale == scale && kept.chance == chance && kept.seed == seed) {
        for (int k = 0; k < kept.count; ++k) { fn(kept.at[k], kept.lots[k], length(dir - kept.at[k]) * r); }
        return;
    }
    kept.x = x0; kept.y = y0; kept.z = z0; kept.scale = scale; kept.chance = chance; kept.seed = seed; kept.count = 0;
    for (int k = 0; k < 8; ++k) {
        const double x = x0 + (k & 1), y = y0 + ((k >> 1) & 1), z = z0 + (k >> 2);
        const uint64_t id = mix64(static_cast<uint64_t>(static_cast<int64_t>(x)) * 0x9E3779B97F4A7C15ull ^ mix64(static_cast<uint64_t>(static_cast<int64_t>(y)) * 0xC2B2AE3D27D4EB4Full
                                  ^ mix64(static_cast<uint64_t>(static_cast<int64_t>(z)) + seed)));
        if (hashToUnit(id) > chance) { continue; }
        const uint64_t more = mix64(id + 1u);
        const auto lot = [](uint64_t v, int from) { return static_cast<double>((v >> from) & 1023u) / 1023.0; };
        const Vec3d middle(x + 0.5 + 0.5 * (lot(more, 0) - 0.5), y + 0.5 + 0.5 * (lot(more, 10) - 0.5), z + 0.5 + 0.5 * (lot(more, 20) - 0.5));
        const double off = length(middle);
        if (std::fabs(off - scale) > 0.5) { continue; } // (its cell does not hold the ground)
        const Vec3d at = middle * (1.0 / off);
        kept.at[kept.count] = at; kept.lots[kept.count++] = mix64(id + 2u);
    }
    for (int k = 0; k < kept.count; ++k) { fn(kept.at[k], kept.lots[k], length(dir - kept.at[k]) * r); }
}
double lotOf(uint64_t v, int from) { return static_cast<double>((v >> from) & 1023u) / 1023.0; }

// Craters: a bowl or, when large, a flat floor with a peak, slumped walls, a sharp rim and thrown-out ground beyond it.
// Old ones are shallow and round-edged.
double cratersAt(const NatureParams& n, const Vec3d& dir, double region, double minWavelengthM, Landform& what) {
    double raise = 0.0, wide = n.craterM;
    for (int o = 0; o < 4; ++o, wide *= 0.40) {
        if (terrainFormWeight(wide * 0.3, minWavelengthM) <= 0.0) { break; }
        eachNear(dir, n.radiusM, wide * 2.4, 0.38, n.seed + 27000u + static_cast<uint32_t>(o), [&](const Vec3d&, uint64_t lots, double distance) {
            const double rim = wide * (0.32 + 0.18 * lotOf(lots, 0));
            if (distance > 2.3 * rim) { return; }
            const double age = lotOf(lots, 10), km = 2.0 * rim / 1000.0;
            const double ragged = 0.13 * gradientNoise3(dir * (n.radiusM / (0.55 * rim)), n.seed + 27010u) + 0.05 * gradientNoise3(dir * (n.radiusM / (0.17 * rim)), n.seed + 27011u);
            const double x = distance / rim * (1.0 + ragged);
            const double deep = 1000.0 * (km < 3.0 ? 0.17 * km : 0.295 * std::sqrt(km)) * lerpd(1.0, 0.28, age);
            const double lip = 0.24 * deep, seen = terrainFormWeight(rim * 0.6, minWavelengthM);
            double h;
            if (x < 1.0) {
                const double flat = smoothstep(2.0, 5.0, km) * 0.42;
                double wall = clampd((x - flat) / (1.0 - flat), 0.0, 1.0);
                if (km > 2.5) { wall = clampd(wall - 0.035 * std::sin(wall * 2.0 * kPi * 3.0), 0.0, 1.0); } // slumped terraces
                h = lerpd(-deep, lip, lerpd(wall * wall, smoothstep(0.0, 1.0, wall), 0.45 * age));
                if (km > 3.5) { h += 0.38 * deep * std::exp(-(x / 0.15) * (x / 0.15)) * (1.0 + 2.2 * ragged); }
            } else {
                h = lip * std::pow(x, -3.4) * (1.0 - smoothstep(1.35, 2.2, x));
            }
            raise += h * seen * region;
            what.crater = std::max(what.crater, region * (1.0 - age) * (1.0 - smoothstep(0.9, 1.9, x)));
        });
    }
    return raise;
}

// A volcanic field: sheets of lava with steep lobed fronts, humps and broken crust on them, and cones of cinder along the way.
double volcanoesAt(const NatureParams& n, const Vec3d& dir, double region, double minWavelengthM, Landform& what) {
    const double r = n.radiusM;
    double raise = 0.0;
    const Vec3d bent = bentDirection(dir, r, 1500.0, 420.0, n.seed + 27100u);
    double wide = 7600.0;
    for (int o = 0; o < 3; ++o, wide *= 0.62) {
        const double x = fbmOnSphere(bent, r, wide, 5, n.seed + 27110u + static_cast<uint32_t>(o) * 16u, minWavelengthM) + 0.36 * (region - 0.62);
        const double sheet = smoothstep(0.0, 0.012 + 0.10 * (1.0 - terrainOctaveWeight(3000.0, minWavelengthM)), x), thick = (o == 2 ? 11.0 : 7.0) * terrainOctaveWeight(60.0, minWavelengthM);
        what.aside = std::max(what.aside, smoothstep(-0.12, 0.004, x));
        if (sheet <= 0.0) { continue; }
        raise += sheet * thick * (0.75 + 1.3 * std::min(0.4, x)); // (thickest behind its front)
        what.lava = std::max(what.lava, sheet);
        what.fresh = lerpd(what.fresh, o == 2 ? 1.0 : 0.35 * o, sheet);
    }
    // Whole fields are young or old: the old ones are worn smooth and half buried in soil and dust.
    what.fresh *= smoothstep(-0.07, 0.09, gradientNoise3(dir * (r / (0.55 * n.regionM)), n.seed + 27170u) + 0.3 * gradientNoise3(dir * (r / (0.13 * n.regionM)), n.seed + 27171u)
                                              + 0.25 * fbmOnSphere(bent, r, 0.05 * n.regionM, 4, n.seed + 27172u, minWavelengthM));
    if (what.lava > 0.0) {
        const double humps = terrainOctaveWeight(50.0, minWavelengthM), crust = terrainOctaveWeight(9.0, minWavelengthM), blocks = terrainOctaveWeight(3.2, minWavelengthM);
        double skin = 0.0;
        if (humps > 0.0) { const double a = gradientNoise3(bent * (r / 85.0), n.seed + 27160u); skin += humps * (3.4 * (0.22 - std::fabs(a)) + 5.0 * a * smoothstep(0.1, 0.4, a)); }
        if (crust > 0.0) {
            // Smooth skin here, a jumble of tilted slabs there; one size of crack all over would look like a brain.
            const double jumble = smoothstep(-0.22, 0.30, gradientNoise3(dir * (r / 46.0), n.seed + 27163u) + 0.5 * gradientNoise3(dir * (r / 19.0), n.seed + 27164u));
            const Vec3d torn = bentDirection(dir, r, 9.0, 2.4, n.seed + 27165u);
            skin += crust * (0.5 + 1.1 * jumble) * (0.22 - std::fabs(gradientNoise3(torn * (r / 21.0), n.seed + 27161u) + 0.45 * gradientNoise3(torn * (r / 8.3), n.seed + 27166u)));
            if (blocks > 0.0) {
                skin += blocks * jumble * 0.85 * jointedBlocks(torn * (r / 4.2), Vec3d(0.5, -0.4, 0.3), n.seed + 27162u, minWavelengthM / 4.2, 0.8);
                skin += blocks * (1.0 - jumble) * 0.13 * gradientNoise3(torn * (r / 3.4), n.seed + 27167u);
            }
        }
        raise += what.lava * skin * lerpd(0.45, 1.0, what.fresh);
    }
    if (n.cones > 0.0) {
        eachNear(dir, r, 2500.0, 0.55 * n.cones, n.seed + 27200u, [&](const Vec3d& at, uint64_t lots, double distance) {
            const double foot = 240.0 + 520.0 * lotOf(lots, 0) * lotOf(lots, 10);
            if (distance > 1.35 * foot) { return; }
            const double ragged = 0.10 * gradientNoise3(dir * (r / (0.7 * foot)), n.seed + 27210u) + 0.035 * gradientNoise3(dir * (r / (0.16 * foot)), n.seed + 27211u);
            const double x = distance / foot * (1.0 + ragged), tall = foot * (0.44 + 0.16 * lotOf(lots, 20)), mouth = 0.20 + 0.10 * lotOf(lots, 30);
            // One side is often broken down where the lava ran out.
            const Vec3d side(lotOf(lots, 40) - 0.5, lotOf(lots, 50) - 0.5, lotOf(lots, 5) - 0.5), from = dir - at;
            const double breach = smoothstep(0.45, 0.95, dot(from, side) / std::max(1.0e-12, length(from) * length(side))) * smoothstep(0.35, 0.6, lotOf(lots, 25));
            double h;
            if (x > mouth) { const double t = clampd((1.0 - x) / (1.0 - mouth), -0.35, 1.0); h = t > 0.12 ? t : (t + 0.35 > 0.0 ? (t + 0.35) * (t + 0.35) / (4.0 * 0.235) * 0.51 : 0.0); }
            else { h = 1.0 - 0.52 * mouth / 0.25 * (1.0 - (x / mouth) * (x / mouth)); }
            h *= 1.0 - 0.45 * breach * (1.0 - smoothstep(0.5, 1.0, x));
            const double seen = terrainFormWeight(foot * 0.5, minWavelengthM) * region;
            // Rain has cut rills straight down its sides: none at the rim, deepest halfway, fanned out and filled again at the foot.
            if (x > mouth && x < 1.1 && distance > 1.0) {
                const Vec3d ray = from * (1.0 / length(from));
                const double down = clampd((x - mouth) / (1.0 - mouth), 0.0, 1.0), deep = smoothstep(0.05, 0.45, down) * (1.0 - smoothstep(0.70, 1.05, down)) * (1.0 - 0.6 * lotOf(lots, 35));
                double about = 6.5, much = 0.050;
                for (uint32_t i = 0; i < 3; ++i, about *= 2.1, much *= 0.52) {
                    const double weight = terrainOctaveWeight(2.4 * x * foot / about, minWavelengthM);
                    if (weight <= 0.0) { break; }
                    h += deep * weight * much * (0.30 - std::fabs(gradientNoise3(ray * about + side * (0.8 * down), n.seed + 27220u + i)) * 1.6);
                }
            }
            raise += tall * h * seen;
            const double on = seen * (1.0 - smoothstep(0.92, 1.12, x));
            what.cone = std::max(what.cone, on);
            // Scrub climbs an old cone from its foot, in tongues; young cinders and the top stay bare.
            const double climbed = h + 0.55 * gradientNoise3(dir * (r / (0.30 * foot)), n.seed + 27230u) + 0.35 * gradientNoise3(dir * (r / 26.0), n.seed + 27231u) + 0.9 * (lotOf(lots, 35) - 0.35);
            what.cinders = std::max(what.cinders, n.mosaic > 0.0 ? on * smoothstep(0.18, 0.52, climbed) : on);
            what.aside = std::max(what.aside, seen * (1.0 - smoothstep(0.98, 1.33, x)));
            what.fresh = std::max(what.fresh, on * lotOf(lots, 35));
        });
    }
    what.lava *= smoothstep(0.0, 0.3, region);
    what.cone *= smoothstep(0.0, 0.3, region);
    what.cinders = std::min(what.cinders, what.cone);
    what.aside *= smoothstep(0.0, 0.3, region);
    return raise;
}

// Soft rock planed by a wind that never turns: long keels with blunt heads, all pointing one way.
double yardangsAt(const NatureParams& n, const Vec3d& dir, double region, double minWavelengthM) {
    const double r = n.radiusM;
    const Vec3d pole(0.0, 0.0, 1.0), east = normalized(cross(pole, dir) + Vec3d(1.0e-9, 0.0, 0.0));
    const double turn = 1.5 * gradientNoise3(dir * (r / 260000.0), n.seed + 27300u);
    const Vec3d wind = east * std::cos(turn) + cross(dir, east) * std::sin(turn), across = cross(dir, wind);
    double h = 0.0;
    for (int o = 0; o < 5; ++o) {
        const bool small = o >= 3; // (three fleets of great ones through each other, and small ones in the lanes between)
        const double reach = small ? 150.0 - 40.0 * (o - 3) : 520.0 - 90.0 * o, tall = small ? 9.0 : 38.0 - 6.0 * o;
        const double seen = terrainFormWeight(0.16 * reach, minWavelengthM);
        if (seen <= 0.0) { break; }
        // The hull's outline is gnawed a little, or a fleet looks cast from one mould.
        const Vec3d place = bentDirection(dir, r, 0.30 * reach, 0.045 * reach, n.seed + 27310u + static_cast<uint32_t>(o));
        double hull = 0.0;
        eachNear(place, r, reach, small ? 0.7 : 0.95, n.seed + 27320u + static_cast<uint32_t>(o), [&](const Vec3d& at, uint64_t lots, double distance) {
            const double length = reach * (0.60 + 0.39 * lotOf(lots, 0)); // (never past the cells that eachNear looks into)
            if (distance > 0.7 * length) { return; }
            const Vec3d from = place - at;
            const double u = dot(from, wind) * r / length, v = std::fabs(dot(from, across)) * r, half = length * (0.100 + 0.050 * lotOf(lots, 10));
            if (u < -0.30 || u > 0.70) { return; }
            // A blunt head against the wind, widest just behind it, then a long tail that sinks and narrows to nothing.
            const double beam = u < 0.0 ? std::sqrt(std::max(0.0, 1.0 - u * u / 0.09)) : std::pow(1.0 - u / 0.70, 0.75);
            const double x = v / std::max(1.0e-6, half * beam);
            if (x >= 1.25) { return; }
            const double spine = smoothstep(-0.30, -0.17, u) * (1.0 - 0.72 * std::max(0.0, u) / 0.70);
            const double side = 0.80 * (1.0 - smoothstep(0.50, 1.25, x)) + 0.20 * (1.0 - std::min(1.0, x) * std::min(1.0, x));
            // (Never taller than its breadth allows: flanks beyond some fifty degrees are more than the ground's mesh can draw.)
            hull = std::max(hull, side * std::min(tall * spine * (0.55 + 0.45 * lotOf(lots, 20)), 0.72 * half * beam * std::min(1.0, 1.6 * spine)));
        });
        h = std::max(h, seen * hull);
    }
    return h * region;
}

// A great canyon: cliffs and slopes by turns from the rim down to a flat floor, with side arms that come in from both sides and
// die out in the tableland. Every cliff is a form in plan, tens of metres wide, and no step of the height, so a mesh can draw it.
// Returns how far down a place lies, 0 at the rim .. 1 on the floor.
double chasmAt(const NatureParams& n, const Vec3d& dir, double region, double minWavelengthM, Landform& what) {
    const double r = n.radiusM, wide = 34000.0, narrow = 7800.0, wall = 1150.0, bottom = 210.0;
    const double seen = terrainFormWeight(1400.0, minWavelengthM);
    if (seen <= 0.0) { return 0.0; }
    const Vec3d pole = std::fabs(dir.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0), u = normalized(cross(pole, dir)), v = cross(dir, u);
    // Metres to the line where a wandering noise is nought: its value over its own slope there.
    const auto line = [&](double size, double wander, double sway, uint32_t salt, double within) {
        const auto value = [&](const Vec3d& at) { return gradientNoise3(bentDirection(at, r, wander, sway, n.seed + salt) * (r / size), n.seed + salt + 8u); };
        const double here = value(dir);
        if (std::fabs(here) * size > 2.2 * within) { return 1.0e9; }
        const double step = 60.0, a = (value(dir + u * (step / r)) - here) / step, b = (value(dir + v * (step / r)) - here) / step;
        return std::fabs(here) / std::max(0.35 / size, std::sqrt(a * a + b * b));
    };
    const double main = line(wide, 7000.0, 1500.0, 27610u, 9000.0);
    if (main > 9000.0) { return 0.0; }
    // (0 at the rim, 1 at the foot; an arm is cut less deep the further it reaches back.)
    double e = 1.0 - (main - bottom) / wall;
    const double back = smoothstep(1200.0, 6800.0, main);
    if (back < 1.0) { e = std::max(e, (1.0 - (line(narrow, 2400.0, 420.0, 27630u, 1500.0) - 40.0) / (0.62 * wall)) * (1.0 - back)); }
    if (e < -0.35) { return 0.0; }
    // Buttresses and alcoves.
    double size = 900.0, much = 0.30 * smoothstep(-0.05, 0.22, e); // (none by themselves where an arm has died out)
    for (uint32_t o = 0; o < 5; ++o, size *= 0.42, much *= 0.50) {
        const double w = terrainOctaveWeight(size * 0.5, minWavelengthM);
        if (w <= 0.0) { break; }
        e += w * much * (0.24 - std::fabs(gradientNoise3(dir * (r / size), n.seed + 27650u + o)));
    }
    static constexpr double kAt[][2] = {{0.0, 0.0}, {0.05, 0.03}, {0.085, 0.25}, {0.27, 0.40}, {0.30, 0.55}, {0.345, 0.57}, {0.37, 0.67}, {0.62, 0.90}, {0.80, 0.975}, {1.0, 1.0}};
    double deep = e <= 0.0 ? 0.0 : 1.0;
    for (int k = 0; k + 1 < 10 && e > 0.0 && e < 1.0; ++k) {
        if (e < kAt[k + 1][0]) { deep = lerpd(kAt[k][1], kAt[k + 1][1], (e - kAt[k][0]) / (kAt[k + 1][0] - kAt[k][0])); break; }
    }
    deep = lerpd(smoothstep(0.0, 0.8, e), deep, terrainFormWeight(60.0, minWavelengthM)) * seen;
    what.canyon = std::max(what.canyon, region * smoothstep(0.0, 0.04, deep));
    what.floor = std::max(what.floor, region * smoothstep(0.93, 0.985, deep));
    what.aside = std::max(what.aside, region * smoothstep(-0.30, 0.0, e));
    return deep;
}

// Where a low coast meets the sea. In sheltered water the tide leaves mud, and drains off it through creeks that branch
// upward and die out in the marsh; on an open shore the waves throw up ridge behind ridge along the beach, and bars before it.
double strandAt(const NatureParams& n, const CreekTree* creeks, const Vec3d& dir, double h, double mapM, double sheltered, double minWavelengthM) {
    const double r = n.radiusM;
    double raise = 0.0;
    if (sheltered > 0.0) {
        double cut = 0.0, wide = 760.0;
        if (creeks) { cut = creeks->cutAt(dir, h, clampd(1.0 - 0.38 * h, 0.2, 1.25), minWavelengthM); }
        for (int i = 0; i < 4 && !creeks; ++i, wide *= 0.44) {
            const double w = 0.030 * wide * clampd(1.0 - 0.38 * h, 0.2, 1.25); // half its width: they open toward the sea
            const double seen = terrainOctaveWeight(3.0 * w, minWavelengthM);
            if (seen <= 0.0 || w <= 0.0) { break; }
            const Vec3d q = bentDirection(dir, r, 0.9 * wide, 0.20 * wide, n.seed + 27600u + static_cast<uint32_t>(i));
            const double off = std::fabs(gradientNoise3(q * (r / wide), n.seed + 27610u + static_cast<uint32_t>(i))) * 0.42 * wide;
            // (The small ones begin beside the great ones and never reach the open flat's middle.)
            const double top = 2.0 - 0.28 * i;
            const double here = (1.0 - smoothstep(top - 0.9, top, h)) * smoothstep(-2.6, -0.7, h);
            cut = std::max(cut, seen * here * (0.95 - 0.17 * i) * (1.0 - smoothstep(0.25 * w, 1.25 * w, off)));
        }
        // The marsh stands a step above the mud.
        const double edge = h - 0.80 - 0.22 * gradientNoise3(dir * (r / 210.0), n.seed + 27630u) - 0.10 * gradientNoise3(dir * (r / 47.0), n.seed + 27631u) * terrainOctaveWeight(47.0, minWavelengthM);
        raise += sheltered * (0.32 * smoothstep(-0.05, 0.05, edge) * (1.0 - smoothstep(1.2, 2.6, h)) - cut);
    }
    if (sheltered < 1.0) {
        const double much = (1.0 - sheltered) * (1.0 - n.shores) * terrainOctaveWeight(70.0, minWavelengthM); // (shoreForm lays its own)
        const double sway = 0.5 * gradientNoise3(dir * (r / 900.0), n.seed + 27640u) + 0.16 * gradientNoise3(dir * (r / 210.0), n.seed + 27641u);
        // (Counted along the map's own height, so that they run with the coast as it was when each was the beach.)
        const double line = 0.5 + 0.5 * std::cos(2.0 * kPi * (mapM / 0.85 + sway));
        raise += much * 0.75 * line * line * smoothstep(1.0, 2.0, h) * (1.0 - smoothstep(4.5, 9.0, h));
        const double bar = 0.5 + 0.5 * std::cos(2.0 * kPi * (mapM / 1.1 + 1.6 * sway));
        raise += much * 0.85 * bar * bar * bar * smoothstep(-2.6, -1.0, h) * (1.0 - smoothstep(-0.5, 0.2, h)) * smoothstep(-0.15, 0.25, gradientNoise3(dir * (r / 640.0), n.seed + 27642u));
    }
    return raise * n.strand;
}

} // namespace

// Rise over run of the broad ground round a place, from a ring wide enough that it never drops to nothing on the top of a swell.
template <class Broad>
double ringSlope(const Vec3d& dir, double radiusM, const Broad& broad) {
    const double step = 220.0 / radiusM, here = broad(dir);
    const Vec3d e = normalized(cross(std::fabs(dir.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0), dir)), n = cross(dir, e);
    double sum = 0.0;
    for (const Vec3d& to : {e, e * -1.0, n, n * -1.0}) { const double d = broad(normalized(dir + to * step)) - here; sum += d * d; }
    return std::sqrt(0.5 * sum) / 220.0;
}

// Where the land runs into the sea at a slope of one in thousands, every bump of a hand's breadth is an island: the shore breaks up into
// specks of land and water half a kilometre wide. No real shore does: the waves lay the sand they stir up along one line. How far that
// line is follows from height and slope of the broad ground, and the beach is laid along it: a foreshore of one in fourteen, the berm,
// the dunes with their gaps, low dry ground behind; before it a terrace with a bar, and then water deep enough to be sea.
double TerrainModel::shoreForm(const Vec3d& dir, double heightM, double slope, double open, double minWavelengthM, double& quiet) const {
    const double r = Params.radiusM;
    const uint32_t seed = Params.seed + 27700u;
    const double low = (1.0 - smoothstep(1.0 / 60.0, 1.0 / 22.0, slope)) * (1.0 - smoothstep(3.6, 5.6, std::fabs(heightM)));
    quiet = lerpd(1.0, lerpd(0.03, 1.0, smoothstep(0.0, 1.1, std::fabs(heightM))), low);
    const double share = low * open;
    if (share <= 0.0) { return heightM; }
    const double off = heightM / std::max(slope, 2.0e-5); // metres to the waterline, seaward below 0
    const double sway = gradientNoise3(dir * (r / 420.0), seed), wide = 1.0 + 0.45 * gradientNoise3(dir * (r / 1900.0), seed + 1u);
    double formed;
    if (off >= 0.0) {
        const double x = off / wide, seen = terrainOctaveWeight(30.0, minWavelengthM);
        const double berm = 1.25 + 0.35 * sway, beach = berm * (1.0 - std::exp(-x / 16.0)) - 0.30 * smoothstep(24.0, 48.0, x);
        // (Two ridges: the young one near the beach is broken by gaps, the old one behind it lower and rounder.)
        const double lump = gradientNoise3(dir * (r / 95.0), seed + 2u) + 0.35 * gradientNoise3(dir * (r / 33.0), seed + 3u) * terrainOctaveWeight(33.0, minWavelengthM);
        const double a = (x - 78.0 - 14.0 * sway) / 24.0, b = (x - 158.0 - 34.0 * sway) / 42.0;
        const double stand = lerpd(0.25, 1.0, smoothstep(-0.42, 0.10, lump)) * smoothstep(-0.30, 0.10, gradientNoise3(dir * (r / 2600.0), seed + 4u));
        const double dunes = seen * stand * (3.6 * std::exp(-a * a) + 2.2 * std::exp(-b * b)) * (1.0 + 0.5 * lump);
        const double back = beach * (1.0 - 0.45 * smoothstep(60.0, 260.0, x)); // what the ground behind is lifted to
        const double soft = 0.5, gap = heightM - back;
        const double ground = gap > soft ? heightM : gap < -soft ? back : back + (gap + soft) * (gap + soft) / (4.0 * soft);
        formed = ground + dunes;
    } else {
        const double x = -off / wide, bar = (x - 92.0 - 16.0 * sway) / 20.0;
        const double floor = -1.1 * (1.0 - std::exp(-x / 13.0)) - 2.9 * smoothstep(40.0, 320.0, x)
                             + 0.75 * std::exp(-bar * bar) * smoothstep(-0.25, 0.15, gradientNoise3(dir * (r / 240.0), seed + 5u)) * terrainOctaveWeight(40.0, minWavelengthM);
        const double soft = 0.4, gap = floor - heightM;
        formed = gap > soft ? heightM : gap < -soft ? floor : floor - (gap + soft) * (gap + soft) / (4.0 * soft);
    }
    return lerpd(heightM, formed, share);
}

// How far a shore is closed in by land, 0 to 1.
double TerrainModel::shelterAt(const Vec3d& dir) const {
    if (!Nature) { return 0.0; }
    const NatureMap& map = *Nature->map;
    const double sway = gradientNoise3(dir * (Nature->p.radiusM / 5200.0), Nature->p.seed + 27650u), wide = map.at(dir, 7000.0).heightM;
    if (Nature->p.shores <= 0.0) { return smoothstep(-16.0, 0.0, wide + 9.0 * sway); }
    // (The height alone would call all that lies inland a bay and all before it open sea, with the change along the waterline itself. In a
    // bay the land stands higher the wider one looks; on a straight coast it is the same at every width, on the beach as before and behind it.)
    const NatureSample near = map.at(dir, 2500.0);
    return smoothstep(0.30, 0.62, 0.42 + 0.030 * (wide - near.heightM) + 0.40 * sway + 0.25 * (near.alluvium - 0.4));
}

// What stands on the map's own ground at a place, and what it is made of, for the height and for the colour alike.
// A plain is not flat to a walker: the last storm ran over it in tracks side by side straight down the fall, each cut a little into
// the ground, and between them it swells and sinks, with mounds where scrub has caught the dust.
double plainsAt(const NatureParams& n, const Vec3d& dir, const NatureSample& m, double open, double minWavelengthM, Landform& what) {
    const double r = n.radiusM, fall = length(m.uphill);
    double raise = 0.0;
    if (n.washes > 0.0 && terrainOctaveWeight(17.0, minWavelengthM) > 0.0) {
        const double ran = open * smoothstep(0.003, 0.010, fall) * smoothstep(-0.25, 0.15, gradientNoise3(dir * (r / 2600.0), n.seed + 28110u));
        if (ran > 0.0) {
            const Vec3d down = m.uphill * (-1.0 / fall);
            const Vec3d q = dir + Vec3d(gradientNoise3(dir * (r / 170.0), n.seed + 28111u), gradientNoise3(dir * (r / 170.0), n.seed + 28112u), gradientNoise3(dir * (r / 170.0), n.seed + 28113u)) * (24.0 / r);
            double wide = 52.0, deep = 1.0;
            for (uint32_t i = 0; i < 2; ++i, wide *= 0.36, deep *= 0.38) {
                const double weight = terrainOctaveWeight(0.55 * wide, minWavelengthM);
                if (weight <= 0.0) { break; }
                double here = 0.0;
                for (int k = -4; k <= 4; ++k) { here += gradientNoise3((q + down * (0.9 * k * wide / r)) * (r / wide), n.seed + 28114u + i); }
                const double cut = smoothstep(0.85, 1.40, here) * ran * weight; // (a flat bed between low banks)
                raise -= n.washes * deep * cut * lerpd(0.45, 1.0, smoothstep(1.1, 2.6, here));
                what.wash = std::max(what.wash, cut * (i == 0 ? 1.0 : 0.7));
            }
        }
    }
    if (n.hummocks > 0.0) {
        double wide = 120.0, much = 0.85;
        for (int i = 0; i < 3; ++i, wide *= 0.40, much *= 0.46) {
            const double weight = terrainOctaveWeight(wide, minWavelengthM);
            if (weight <= 0.0) { return raise; }
            const double swell = open * weight * much * gradientNoise3(dir * (r / wide), octaveSeed(n.seed + 28120u, i));
            raise += n.hummocks * swell;
            if (n.mosaic > 0.0) { what.rise = clampd(what.rise + 2.0 * swell, -1.0, 1.0); }
        }
        if (const double weight = terrainOctaveWeight(4.0, minWavelengthM); weight > 0.0) {
            const double crowd = smoothstep(-0.05, 0.35, gradientNoise3(dir * (r / 85.0), n.seed + 28130u)) * (1.0 - what.wash);
            if (crowd > 0.0) {
                const double mound = open * weight * crowd * smoothstep(0.22, 0.62, gradientNoise3(dir * (r / 9.0), n.seed + 28131u));
                raise += n.hummocks * 0.42 * mound;
                if (n.mosaic > 0.0) { what.mound = mound; }
            }
        }
    }
    return raise;
}

double TerrainModel::landformsAt(const Vec3d& dir, const NatureSample& m, double minWavelengthM, Landform& what) const {
    const NatureParams& n = Nature->p;
    const double r = n.radiusM, slope = length(m.uphill);
    double raise = 0.0;
    const double ashore = n.sea ? smoothstep(20.0, 90.0, m.heightM) : 1.0, free = (1.0 - smoothstep(3.0, 20.0, m.sandM)) * ashore;
    if (const double region = regionOf(n, dir, n.craters, 27001u) * ashore; region > 0.0) { raise += cratersAt(n, dir, region, minWavelengthM, what); }
    if (const double region = lavaRegionOf(n, dir) * ashore * (1.0 - smoothstep(0.10, 0.28, slope)); region > 0.0) { raise += volcanoesAt(n, dir, region, minWavelengthM, what); }
    if (const double region = regionOf(n, dir, n.yardangs, 27301u) * free * (1.0 - smoothstep(0.05, 0.14, slope)) * (1.0 - 0.8 * m.alluvium); region > 0.0) {
        raise += yardangsAt(n, dir, region, minWavelengthM) * (1.0 - what.lava);
        what.yardang = region * (1.0 - what.lava);
    }
    // Tors: what is left of the hilltops where the ground around them has rotted away, blocks piled on blocks.
    if (const double region = regionOf(n, dir, n.tors, 27401u) * free * smoothstep(0.02, 0.06, m.rugged) * (1.0 - smoothstep(0.2, 0.34, slope)) * (1.0 - smoothstep(0.30, 0.42, m.flow)) * (1.0 - m.alluvium);
        region > 0.0 && terrainOctaveWeight(14.0, minWavelengthM) > 0.0) {
        eachNear(dir, r, 330.0, 0.30, n.seed + 27410u, [&](const Vec3d&, uint64_t lots, double distance) {
            const double foot = 16.0 + 34.0 * lotOf(lots, 0);
            if (distance > foot) { return; }
            const Vec3d q = dir * r;
            const double pile = jointedBlocks(Vec3d(q.x, q.y, q.z) * (1.0 / 6.5), Vec3d(0.1, -0.08, 0.05), n.seed + 27420u, minWavelengthM / 6.5, 0.8);
            const double x = distance / foot + 0.30 * gradientNoise3(dir * (r / 11.0), n.seed + 27430u);
            const double on = 1.0 - smoothstep(0.45, 0.80, x + 0.22 * pile);
            const double seen = terrainOctaveWeight(14.0, minWavelengthM) * region;
            raise += seen * on * (3.0 + 8.0 * lotOf(lots, 10) + 3.4 * pile);
            what.tor = std::max(what.tor, seen * on);
        });
    }
    // (Not on lava or in a crater, not where sand lies, nor on the bed of a real river.)
    const double open = free * (1.0 - smoothstep(0.06, 0.16, slope)) * (1.0 - std::max({what.lava, what.cone, what.crater, what.tor})) * (1.0 - smoothstep(0.42, 0.62, m.flow)) * (1.0 - smoothstep(0.55, 0.9, m.alluvium));
    if (open > 0.0 && minWavelengthM < 120.0) { raise += plainsAt(n, dir, m, open, minWavelengthM, what); }
    return raise;
}

Landform TerrainModel::landformAt(const Vec3d& dir, double minWavelengthM) const {
    Landform what;
    if (Nature) {
        const NatureSample m = natureAt(dir, minWavelengthM);
        landformsAt(dir, m, minWavelengthM, what);
        if (const double region = canyonRegion(dir, m); region > 0.0) { chasmAt(Nature->p, dir, region, minWavelengthM, what); }
    }
    return what;
}
