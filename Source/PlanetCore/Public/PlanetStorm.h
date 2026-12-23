// What a storm does near the ground: the crooked channel of a stroke, the thunder it makes at any distance, and how the
// land gets wet, fills its hollows, gathers snow or dust and dries again. No engine code; lengths in metres, times in seconds.
#pragma once

#include "PlanetTypes.h"
#include "PlanetWeather.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace planet::storm {

struct Dice {
    uint32_t state;
    explicit Dice(uint32_t seed) : state(seed * 2654435769u + 0x9e3779b9u) {}
    double next() {
        state = state * 747796405u + 2891336453u;
        uint32_t w = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
        return static_cast<double>((w >> 22u) ^ w) / 4294967296.;
    }
    double about() { return next() * 2. - 1.; }
};

struct Piece {
    Vec3d a, b;         // x east, y north, z up, from the foot of the stroke
    double weight = 1.; // 1 the channel that reaches the ground, less for its branches
    double reach = 0.;  // how far along the channel from the top, 0..1: the leader comes down in this order
    bool hidden = false; // inside the cloud: heard, not drawn
};

namespace detail {
inline void grow(std::vector<Piece>& out, Dice& dice, const Vec3d& from, const Vec3d& to, double weight, double start, double end, int depth) {
    // Halved again and again, every middle pushed aside by a fixed share of the length: as crooked close by as from afar.
    std::vector<Vec3d> line{from, to};
    double push = length(to - from) * .115;
    const int halvings = depth == 0 ? 8 : 5;
    for (int n = 0; n < halvings; ++n, push *= .56) {
        std::vector<Vec3d> finer;
        finer.reserve(line.size() * 2);
        for (size_t i = 0; i + 1 < line.size(); ++i) {
            finer.push_back(line[i]);
            finer.push_back((line[i] + line[i + 1]) * .5 + Vec3d(dice.about(), dice.about(), dice.about() * .45) * push);
        }
        finer.push_back(line.back());
        line.swap(finer);
    }
    const double count = static_cast<double>(line.size() - 1);
    for (size_t i = 0; i + 1 < line.size(); ++i) {
        const double at = static_cast<double>(i) / count;
        out.push_back({line[i], line[i + 1], weight * (depth == 0 ? 1. : 1. - .7 * at), lerpd(start, end, at)});
        if (depth < 2 && at > .12 && at < .86 && dice.next() < (depth == 0 ? .045 : .06)) {
            const double left = length(line.back() - line[i]) * (.18 + .32 * dice.next());
            const Vec3d aim = normalized(normalized(line.back() - line[i]) + Vec3d(dice.about(), dice.about(), dice.about() * .3) * .8);
            const double from01 = lerpd(start, end, at);
            grow(out, dice, line[i], line[i] + aim * left, weight * .34, from01, std::min(1., from01 + .3), depth + 1);
        }
    }
}
} // namespace detail

// A stroke to the ground from a cloud base at this height. It begins some way inside the cloud and well to one side.
inline std::vector<Piece> stroke(uint32_t seed, double baseM) {
    Dice dice(seed);
    std::vector<Piece> out;
    const double side = baseM * (.15 + .5 * dice.next()), turn = dice.next() * 2. * kPi;
    const Vec3d top(std::cos(turn) * side, std::sin(turn) * side, baseM + 500.);
    detail::grow(out, dice, top, Vec3d(0., 0., 0.), 1., 0., 1., 0);
    // Inside the cloud it runs on for miles. Nobody sees that part, but it is what makes thunder roll.
    const double run = 2200. + 4200. * dice.next(), bend = turn + dice.about() * 1.2;
    const size_t seen = out.size();
    detail::grow(out, dice, top, top + Vec3d(std::cos(bend) * run, std::sin(bend) * run, 600. + 1500. * dice.next()), .5, 0., 0., 1);
    for (size_t i = seen; i < out.size(); ++i) { out[i].hidden = true; }
    return out;
}

struct Thunder {
    double delay = 0.;    // until the first sound arrives
    double loudness = 0.; // 0..1
    std::vector<float> sound;
};

// Few (1969), Ribner and Roy (1982): every short piece of the channel sends out one N-shaped shock. They come from
// different distances, so what is a crack beside the stroke is a long roll some kilometres off. Air takes the high tones first.
inline Thunder thunder(const std::vector<Piece>& channel, const Vec3d& ear, int rate, uint32_t seed) {
    constexpr double kSoundMps = 340.;
    Thunder out;
    if (channel.empty() || rate <= 0) { return out; }
    double nearest = 1.e12, furthest = 0.;
    for (const Piece& p : channel) {
        const double r = length((p.a + p.b) * .5 - ear);
        nearest = std::min(nearest, r); furthest = std::max(furthest, r);
    }
    nearest = std::max(nearest, 12.);
    out.delay = nearest / kSoundMps;
    // Beyond some twenty kilometres the sound bends up over the listener.
    out.loudness = std::min(1., std::pow(420. / (nearest + 60.), .62)) * (1. - smoothstep(14000., 23000., nearest));
    if (out.loudness <= .004) { return out; }
    const double tail = 1.4 + std::min(3.6, nearest / 2600.);
    const size_t count = static_cast<size_t>(rate * std::min(16., (furthest - nearest) / kSoundMps + tail + .3));
    std::vector<double> wave(count, 0.);
    Dice dice(seed ^ 0x51edu);
    for (const Piece& p : channel) {
        const Vec3d mid = (p.a + p.b) * .5, along = p.b - p.a;
        const double r = std::max(12., length(mid - ear)), size = length(along);
        // Sent out broadside: a piece pointing at the ear is hardly heard.
        const double aim = size > 0. ? std::abs(dot(along, mid - ear)) / (size * r) : 0.;
        const double power = p.weight * size * (1.05 - aim) / r * (.55 + .9 * dice.next());
        const double lasts = .0035 + .0045 * dice.next() + .004 * std::min(1., r / 4000.);
        const long first = static_cast<long>((r - nearest) / kSoundMps * rate), n = std::max(2l, static_cast<long>(lasts * rate));
        for (long i = 0; i < n && first + i < static_cast<long>(count); ++i) {
            wave[static_cast<size_t>(first + i)] += power * (1. - 2. * (static_cast<double>(i) + .5) / static_cast<double>(n));
        }
    }
    // Hills, ground and cloud throw it back.
    std::vector<double> rolled = wave;
    for (int i = 0; i < 46; ++i) {
        const double late = .05 + tail * std::pow(dice.next(), 1.6), part = .42 * std::exp(-late * 3.2 / tail) * dice.about();
        const size_t shift = static_cast<size_t>(late * rate);
        for (size_t k = shift; k < count; ++k) { rolled[k] += wave[k - shift] * part; }
    }
    const double cut = std::max(55., 8200. / (1. + nearest / 260.)), keep = std::exp(-2. * kPi * cut / rate);
    const double rumble = std::exp(-2. * kPi * 18. / rate);
    double one = 0., two = 0., slow = 0., most = 1.e-12;
    for (size_t i = 0; i < count; ++i) {
        one = lerpd(rolled[i], one, keep); two = lerpd(one, two, keep);
        slow = lerpd(two, slow, rumble); // nothing below what a speaker can move
        const double end = smoothstep(0., .25 * static_cast<double>(count), static_cast<double>(count - i));
        rolled[i] = (two - slow) * end;
        most = std::max(most, std::abs(rolled[i]));
    }
    out.sound.resize(count);
    for (size_t i = 0; i < count; ++i) { out.sound[i] = static_cast<float>(std::tanh(1.5 * rolled[i] / most) / std::tanh(1.5)); }
    return out;
}

// What lies on the land. Each part has its own pace: a film is there in seconds and gone in minutes, a puddle takes a shower to
// fill and half an hour to dry, snow stays until it is warm, dust until rain or a clean wind takes it.
struct Land {
    double puddle = 0.; // standing water in the hollows
    double dust = 0.;   // dust or sand on everything that lies still

    // On arrival (reset) the land is as the weather there would have left it.
    void advance(const Weather& air, double day, double dt, bool reset) {
        const double rain = saturate(air.shower * (1. - air.snowFraction)), blow = length(air.windMps);
        if (reset) { puddle = .7 * smoothstep(.15, .8, rain); dust = .6 * air.dust; }
        if (rain > .02) {
            puddle = std::min(1., puddle + dt * rain * rain / 210.);
        } else {
            // Sun and wind dry it; a cold night hardly does.
            puddle = std::max(0., puddle - dt * (.22 + .78 * saturate(day)) * (.6 + .4 * std::min(2., blow / 7.)) / 1500.);
        }
        dust = std::min(1., dust + dt * air.dust / 240.);
        // It blows off again where the wind is strong and no more comes down, and rain washes it away.
        dust = std::max(0., dust - dt * ((1. - air.dust) * smoothstep(9., 22., blow) / 700. + (rain > .1 ? 1. / 60. : 0.)));
    }
};

// The great storm as the cloud material draws it (tools/sky/cloudform_weather.hlsl, without its noise): x the tower, y the clear air
// round it, z the rain, which comes down behind the shelf cloud at its front. At and centre in the axes of the map.
inline Vec3d greatStormAt(const Vec3d& at, const Vec3d& centre, double radiusM) {
    const double strength = length(centre);
    if (strength < .01) { return Vec3d(0., 0., 0.); }
    const Vec3d middle = centre * (1. / strength), off = (at - middle) * (radiusM / 1000.);
    const double away = length(off);
    if (away > 160.) { return Vec3d(0., 0., 0.); }
    const Vec3d lee = normalized(cross(Vec3d(0., 0., 1.), middle)), side = cross(middle, lee);
    const double x = dot(off, lee) + 1., y = dot(off, side) - 1.;
    return Vec3d(1. - smoothstep(5.5, 12.5, away), smoothstep(11., 17., away) * (1. - smoothstep(34., 70., away)),
                 1. - smoothstep(4.5, 8.5, std::sqrt(x * x + y * y))) * strength;
}

// Cold air falls out of a storm and runs ahead of the rain. Rain here and in six places around, their directions east/north.
// Returns the added wind, east/north in m/s, and how sharp the gusts are in z.
inline Vec3d outflow(double here, const double around[6], double strongestMps = 17.) {
    double most = 0.;
    Vec3d away(0., 0., 0.);
    for (int i = 0; i < 6; ++i) {
        const double turn = i * kPi / 3.;
        const double rain = smoothstep(.35, .9, around[i]);
        away = away - Vec3d(std::cos(turn), std::sin(turn), 0.) * rain;
        most = std::max(most, rain);
    }
    const double size = length(away);
    if (size < 1.e-6) { return Vec3d(0., 0., 0.); }
    // Strongest just outside the rain; in the middle of it the air mostly falls.
    const double edge = most * (1. - .75 * smoothstep(.45, .95, here));
    const Vec3d wind = away * (std::min(1., size / 1.6) / size * edge * strongestMps);
    return Vec3d(wind.x, wind.y, edge);
}

} // namespace planet::storm
