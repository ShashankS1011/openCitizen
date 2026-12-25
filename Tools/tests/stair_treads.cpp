// Walks, runs and flees over flights of steps with the rules of SpaceTread.h, as ASpaceNpc::FloorUnder and Advance put them together.
#include "SpaceTread.h"
#include <cassert>
#include <cstdio>
#include <functional>

struct FAt { double X, Y; };
using FGround = std::function<double(double, double)>; // the height at a place; the flights go up along X

// Is there a footing at the height of the place itself? (Four probes along the world's axes, however the flight lies.)
static bool Footing(const FGround& G, FAt P, bool Prior)
{
    const double Here = G(P.X, P.Y);
    SpaceTread::FFoot Foot;
    int Supported = 0;
    for (auto [X, Y] : {FAt{16,0}, FAt{-16,0}, FAt{0,16}, FAt{0,-16}}) {
        const double Z = G(P.X+X, P.Y+Y)-Here;
        if (Z > 26. || Z < -28.) continue; // out of the probe's reach
        Foot.Put(Z);
        Supported += std::abs(Z) <= 16.;
    }
    return Supported >= 3 || (!Prior && Foot.Holds());
}

// The foot of the body's capsule pushed ahead: how far it gets, and what it meets.
static bool Meets(const FGround& G, FAt P, FAt Way, double Reach, double Over, double Radius, FAt& Hit, double& Top)
{
    const double Bottom = G(P.X, P.Y)+Over-60.+Radius; // the middle of the lower ball
    for (double Go = 0.; Go <= Reach; Go += 1.)
        for (double A = 0.; A < 6.283; A += .2)
            for (double R = 0.; R <= Radius; R += 4.) {
                const FAt Q{P.X+Way.X*Go+std::cos(A)*R, P.Y+Way.Y*Go+std::sin(A)*R};
                if (G(Q.X, Q.Y) > Bottom-std::sqrt(Radius*Radius-R*R)) {
                    Hit = Q; Top = Bottom-std::sqrt(Radius*Radius-R*R)-G(P.X, P.Y); return true;
                }
            }
    return false;
}

struct FWalk { int Lost = 0, Stopped = 0; double Far = 0.; };

static FWalk Go(const FGround& G, FAt P, double Heading, double Speed, double Dt, double Length, bool Prior)
{
    FWalk Out;
    const FAt Way{std::cos(Heading), std::sin(Heading)};
    const double Step = Speed*Dt;
    for (double Gone = 0.; Gone < Length; Gone += Step) {
        FAt Hit{}; double Top = 0.;
        if (Meets(G, P, Way, Step+26., 92., 24., Hit, Top)) {
            const double X = Hit.X-P.X, Y = Hit.Y-P.Y, Off = std::hypot(X, Y), Here = G(P.X, P.Y);
            const auto Floor = [&](double Ahead, double& Z) {
                Z = G(P.X+X/Off*Ahead, P.Y+Y/Off*Ahead)-Here; return std::abs(Z) < 72.; };
            if (Prior || !SpaceTread::LeadsUp(Top, Off, Floor) || Meets(G, P, Way, Step+1., 98.+std::clamp(G(P.X+Way.X*Step, P.Y+Way.Y*Step)-G(P.X, P.Y), 0., 2.*SpaceTread::MaxRise), 24., Hit, Top)) { ++Out.Stopped; return Out; }
        }
        P = {P.X+Way.X*Step, P.Y+Way.Y*Step};
        Out.Far += Step;
        Out.Lost += !Footing(G, P, Prior);
    }
    return Out;
}

int main()
{
    constexpr double Pi = 3.14159265358979;
    int Walks = 0, Waded = 0, Held = 0;
    for (double Rise : {15., 18., 21.})
        for (double Tread : {26., 30., 34., 40.})
            for (int Lie = 0; Lie < 90; Lie += 15) // how the flight lies to the probes
                for (int Slant : {-50, -25, 0, 25, 50})
                    for (bool Up : {true, false})
                        for (double Speed : {105., 160., 330., 520.}) {
                            const double C = std::cos(Lie*Pi/180.), S = std::sin(Lie*Pi/180.);
                            const FGround G = [=](double X, double Y) { return Rise*std::clamp(std::ceil((X*C+Y*S)/Tread), 0., 12.); };
                            const double Heading = (Lie+Slant+(Up ? 0 : 180))*Pi/180., From = Up ? -60. : 12.*Tread+40.;
                            const double Long = (12.*Tread+80.)/std::cos(Slant*Pi/180.);
                            const FAt Start{C*From, S*From};
                            const FWalk Now = Go(G, Start, Heading, Speed, 1./30., Long, false);
                            if (Now.Lost || Now.Stopped) {
                                std::printf("rise %.0f tread %.0f lies %d slant %d %s at %.0f: %d steps without a floor, stopped %d after %.0f cm\n", Rise, Tread, Lie, Slant, Up ? "up" : "down", Speed, Now.Lost, Now.Stopped, Now.Far);
                                return 1;
                            }
                            const FWalk Then = Go(G, Start, Heading, Speed, 1./30., Long, true);
                            ++Walks; Waded += Then.Lost > 0; Held += Then.Stopped > 0;
                        }
    std::printf("%d walks, all on the treads; by the old rule %d lost the floor and %d were stopped\n", Walks, Waded, Held);
    assert(Waded+Held > 0);

    // What is no flight stays none: a crate, a wall, a bench before a wall, the top of a rail.
    const auto Blocks = [](const FGround& G) { return Go(G, {-80., 0.}, 0., 160., 1./30., 200., false).Stopped > 0; };
    assert(Blocks([](double X, double) { return X > 0. ? 60. : 0.; }));
    assert(Blocks([](double X, double) { return X > 0. ? 45. : 0.; }));
    assert(Blocks([](double X, double) { return X > 30. ? 200. : X > 0. ? 21. : 0.; }));
    assert(!Footing([](double X, double Y) { return std::hypot(X, Y) < 8. ? 20. : 0.; }, {0., 0.}, false)); // a bollard's foot
    assert(!Footing([](double X, double) { return std::abs(X) < 8. ? 90. : 0.; }, {0., 0.}, false));        // a rail

    // A flight is told from a kerb.
    const auto Heights = [](const FGround& G, double At) { return [=](double Along, double& Z) { Z = G(At+Along, 0.)-G(At, 0.); return true; }; };
    for (double Rise : {15., 18., 21.}) {
        const FGround Steps = [=](double X, double) { return Rise*std::clamp(std::ceil(X/30.), 0., 12.); };
        for (double At = 1.; At < 330.; At += 7.) assert(SpaceTread::Flight(Heights(Steps, At)));
        assert(!SpaceTread::Flight(Heights([=](double X, double) { return X > 0. ? Rise : 0.; }, 5.)));
    }
}
