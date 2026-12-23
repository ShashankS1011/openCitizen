#include "SpaceDogfight.h"
#include "SpaceFlightModel.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

// One ship chases another, guns on a small gimbal, as the game's fighters do. Each move is scored by
// how many bolts arrive in the time it takes, against flying straight and against the old corkscrew.
namespace
{
	using namespace spaceflight::pilot;
	using planet::cross;
	using planet::dot;
	using planet::length;
	using planet::normalized;

	void Check(const bool Good, const char* Caption)
	{
		if (!Good) { std::fprintf(stderr, "FAIL  %s\n", Caption); std::exit(1); }
	}

	constexpr double Bolt = 1100., Pi = 3.14159265358979;

	struct Result { double Shot = 0., Low = 1.e9, Turned = 0., Rolled = 0., Peak = 0.; Vec3d End; Motion Ship; double Gain = 0.; EMove Final = EMove::None; };

	struct Setup { double Density, Range, Gain, HeightM, Skill; int Fps = 60; double U = .3; double After = 1.; };

	enum { Straight = -1, Corkscrew = -2 };

	Result Chase(const int Kind, const Setup& In)
	{
		Motion Me, Foe;
		Controls MyStick, FoeStick;
		Sky Mine, Theirs;
		Mine.Density = Theirs.Density = In.Density;
		Mine.GroundM = Mine.AheadM = Theirs.GroundM = Theirs.AheadM = In.HeightM;
		Me.VelocityMps = {330., 0., 0.};
		Foe.VelocityMps = {330. + In.Gain, 0., 0.};
		Vec3d At{0., 0., 0.}, FoeAt{-In.Range, 8., -6.};
		Manoeuvre Move;
		const auto See = [&]
		{
			Scene Now;
			Now.Own = Me; Now.Air = Mine; Now.ThreatM = FoeAt - At; Now.ThreatMps = Foe.VelocityMps; Now.ThreatNose = Foe.Forward; Now.Skill = In.Skill;
			return Now;
		};
		if (Kind >= 0) { Move.Begin(static_cast<EMove>(Kind), See(), In.U); }
		const double Length = (Kind >= 0 ? Move.Duration : 2.4) + In.After, Dt = 1. / In.Fps;
		Result Out;
		int Hits = 0;
		double Trigger = 0.;
		struct FBolt { Vec3d At, V; double Age; };
		std::vector<FBolt> Bolts;
		Vec3d LastUp = Me.Up;
		for (double T = 0.; T < Length; T += Dt)
		{
			Order Goal;
			Goal.Skill = In.Skill;
			Goal.SpeedMps = 330.;
			Goal.Direction = Me.Forward;
			if (Kind == Corkscrew && T < 2.4)
			{
				const Vec3d Right = cross(Me.Up, Me.Forward);
				Goal.Direction = normalized(Me.Forward*.7 + Right*(.6*std::sin(T*2.4)) + Me.Up*(.5*std::cos(T*2.)));
				Goal.SpeedMps = 460.;
				Goal.Evasive = true;
			}
			else if (Kind >= 0 && Move.Active())
			{
				const Ask Want = Move.Step(Dt, See());
				Goal.Direction = Want.Direction; Goal.SpeedMps = Want.SpeedMps; Goal.RollRadSec = Want.RollRadSec;
				Goal.Drift = Want.Drift; Goal.DriftMps = Want.DriftMps; Goal.Evasive = true;
			}
			Out.Final = Move.Move;
			const Vec3d Was = Me.Forward;
			const Vec3d Step = Fly(Dt, Mine, Goal, MyStick, Me);
			At = At + Step; Mine.GroundM += Step.z; Mine.AheadM += Step.z;
			Check(std::abs(length(Me.Forward)-1.) < 1.e-6 && std::abs(dot(Me.Forward, Me.Up)) < 1.e-6, "axes stay square");
			const double Twist = std::atan2(dot(Me.Forward, cross(LastUp, Me.Up)), dot(LastUp, Me.Up));
			Out.Rolled += Twist;
			Out.Peak = std::max(Out.Peak, std::abs(Twist)/Dt);
			LastUp = Me.Up;
			Out.Turned += std::acos(std::clamp(dot(Was, Me.Forward), -1., 1.));
			// The shooter: leads, matches speed, no better a pilot than the one they chase.
			const Vec3d To = At - FoeAt;
			const double Far = length(To);
			const Vec3d Aim = normalized(To + (Me.VelocityMps - Foe.VelocityMps) * std::min(Far/Bolt, 3.));
			Order Hunt;
			Hunt.Skill = In.Skill;
			Hunt.Direction = Aim;
			Hunt.SpeedMps = std::clamp(length(Me.VelocityMps) + (Far - 520.)*.45, 90., 520.);
			const Vec3d FoeStep = Fly(Dt, Theirs, Hunt, FoeStick, Foe);
			FoeAt = FoeAt + FoeStep; Theirs.GroundM += FoeStep.z; Theirs.AheadM += FoeStep.z;
			const bool On = Far < 1700. && dot(Foe.Forward, Aim) > std::cos((4.5 + .75*In.Skill)*Pi/180.);
			// Aimed at where the target is going: right only if it goes on that way until the bolt is there.
			Trigger -= Dt;
			if (On && Trigger <= 0.) { Trigger = .17; Bolts.push_back({FoeAt, Foe.VelocityMps + Aim*Bolt, 0.}); }
			for (FBolt& Each : Bolts)
			{
				if (Each.Age > 3.) { continue; }
				const Vec3d Rel = At - Each.At, Past = (Each.V - Me.VelocityMps)*Dt;
				const double Along = std::clamp(dot(Rel, Past)/std::max(dot(Past, Past), 1.e-9), 0., 1.);
				if (length(Rel - Past*Along) < 11.) { ++Hits; Each.Age = 9.; continue; }
				Each.At = Each.At + Each.V*Dt;
				Each.Age += Dt;
			}
			Out.Low = std::min(Out.Low, Mine.GroundM);
		}
		Out.Shot = Hits/Length;
		// (Off my tail and onto theirs: 0 is where they began, 180 each has the other's place.)
		const Vec3d ToFoe = normalized(FoeAt - At);
		Out.Gain = (std::acos(std::clamp(-dot(Me.Forward, ToFoe), -1., 1.)) - std::acos(std::clamp(-dot(Foe.Forward, ToFoe), -1., 1.)))*180./Pi;
		Out.End = At;
		Out.Ship = Me;
		return Out;
	}

	void Scores()
	{
		const struct { const char* Name; Setup In; } Fights[] = {
			{"air, settled at 600 m", {1., 600., 0., 2600., 2.}},
			{"air, closing 130 m/s", {1., 700., 130., 2600., 2.}},
			{"space, settled at 600 m", {0., 600., 0., 1.e8, 2.}},
			{"space, closing 130 m/s", {0., 700., 130., 1.e8, 2.}},
		};
		// Averaged over starts: how many bolts arrive, and which of the two is behind the other when it is over.
		const auto Mean = [](const int Kind, const Setup& In)
		{
			Result Sum;
			double N = 0.;
			for (const double U : {.05, .3, .55, .8})
			for (const double Range : {-90., 0., 110., 260.})
			{
				Setup Each = In;
				Each.U = U; Each.Range += Range; Each.After = .3;
				const Result R = Chase(Kind, Each);
				Sum.Shot += R.Shot; Sum.Gain += R.Gain; N += 1.;
			}
			Sum.Shot /= N; Sum.Gain /= N;
			return Sum;
		};
		for (const auto& Fight : Fights)
		{
			const Result Plain = Mean(Straight, Fight.In), Old = Mean(Corkscrew, Fight.In);
			std::printf("%s\n   hits a second / angle gained, degrees: straight %.1f / %.0f, corkscrew %.1f / %.0f\n  ", Fight.Name, Plain.Shot, Plain.Gain, Old.Shot, Old.Gain);
			double Best = -1.e9;
			for (int I = 1; I < static_cast<int>(EMove::Count); ++I)
			{
				if (static_cast<EMove>(I) == EMove::Flip && Fight.In.Density > 0.) { continue; }
				const Result R = Mean(I, Fight.In);
				std::printf(" %s %.1f / %.0f;", MoveName(static_cast<EMove>(I)), R.Shot, R.Gain);
				Best = std::max(Best, R.Gain);
				Check(R.Shot < .45*Plain.Shot, "a manoeuvre is hit less than half as often as flying straight");
			}
			std::printf("\n");
			Check(Best > Old.Gain + 15., "something gains more position than the old corkscrew");
		}
	}

	void Shapes()
	{
		// Rolls are flown, not teleported, and come out the way up they should.
		for (const double Density : {0., 1.})
		{
			const Result R = Chase(static_cast<int>(EMove::Barrel), {Density, 600., 0., Density > 0. ? 3000. : 1.e8, 2.});
			std::printf("barrel, density %.0f: rolled %.0f deg, peak %.0f deg/s, up %.2f\n", Density, R.Rolled*180./Pi, R.Peak*180./Pi, R.Ship.Up.z);
			Check(std::abs(R.Rolled) > 5.4 && R.Peak < 8.5, "a whole roll, at a rate a hull can take");
			if (Density > 0.) { Check(R.Ship.Up.z > .7, "right way up afterwards in air"); }
		}
		const Result Dive = Chase(static_cast<int>(EMove::SplitS), {1., 800., 0., 2400., 2.});
		std::printf("split-S from 2400 m: lowest %.0f m, nose x %.2f\n", Dive.Low, Dive.Ship.Forward.x);
		Check(Dive.Low > 120. && Dive.Ship.Forward.x < -.4, "through the bottom of the loop, going back");
		const Result Zoom = Chase(static_cast<int>(EMove::Climb), {1., 800., 0., 400., 2.});
		std::printf("climbing reversal from 400 m: ends %.0f m up, nose x %.2f\n", Zoom.End.z, Zoom.Ship.Forward.x);
		Check(Zoom.End.z > 250. && Zoom.Ship.Forward.x < 0., "over the top");
		const Result Flip = Chase(static_cast<int>(EMove::Flip), {0., 700., 0., 1.e8, 3., 60, .3, 0.});
		std::printf("flip: nose x %.2f while going %.0f m/s along +x\n", Flip.Ship.Forward.x, Flip.Ship.VelocityMps.x);
		Check(Flip.Ship.Forward.x < -.9 && Flip.Ship.VelocityMps.x > 280., "facing back, still going forward");
	}

	void Ground()
	{
		// Whatever they choose, however low, nobody flies into the ground.
		int Dives = 0;
		for (const double Height : {90., 160., 300., 600., 1000., 1500., 2200.})
		for (int I = 1; I < static_cast<int>(EMove::Count); ++I)
		for (const double U : {.1, .5, .9})
		{
			if (static_cast<EMove>(I) == EMove::Flip) { continue; }
			const Result R = Chase(I, {1., 600., 40., Height, 2., 30, U});
			if (R.Low <= 20.) { std::fprintf(stderr, "%s from %.0f m: %.0f\n", MoveName(static_cast<EMove>(I)), Height, R.Low); }
			Check(R.Low > 20., "clear of the ground");
			Dives += static_cast<EMove>(I) == EMove::SplitS && R.Final == EMove::SplitS;
		}
		Check(Dives > 0, "some dives are flown");
	}

	void Rates()
	{
		for (int I = 1; I < static_cast<int>(EMove::Count); ++I)
		{
			const Setup In{I == static_cast<int>(EMove::Flip) ? 0. : 1., 700., 30., 3000., 2.};
			Setup Slow = In, Fast = In;
			Slow.Fps = 30; Fast.Fps = 120;
			const Result A = Chase(I, Slow), B = Chase(I, Fast);
			std::printf("%s: 30 and 120 Hz end %.0f m apart\n", MoveName(static_cast<EMove>(I)), length(A.End - B.End));
			Check(length(A.End - B.End) < 90., "the same move at any frame rate");
		}
	}

	void Choices()
	{
		Scene Now;
		Now.Own.VelocityMps = {330., 0., 0.};
		Now.ThreatM = {-600., 0., 0.};
		Now.ThreatMps = {330., 0., 0.};
		Now.Skill = 2.;
		Now.Air.Density = 1.;
		Now.Air.GroundM = Now.Air.AheadM = 400.;
		int Seen[static_cast<int>(EMove::Count)] = {};
		EMove Last = EMove::None;
		std::mt19937 Dice(7);
		const auto Roll = [&Dice] { return (Dice() >> 8)/16777216.; };
		for (int I = 0; I < 4000; ++I)
		{
			const EMove Next = Manoeuvre::Choose(Now, Last, Roll(), Roll());
			Check(Next != Last && Next != EMove::None, "never the same twice");
			Check(Next != EMove::SplitS && Next != EMove::Flip, "no dives without sky, no flips in air");
			++Seen[static_cast<int>(Next)];
			Last = Next;
		}
		int Kinds = 0;
		for (const int Each : Seen) { Kinds += Each > 80; }
		for (int I = 1; I < static_cast<int>(EMove::Count); ++I) { std::printf("%s %d  ", MoveName(static_cast<EMove>(I)), Seen[I]); }
		std::printf("(low, in air)\n");
		Check(Kinds >= 4, "variety");
		Now.Air.Density = 0.;
		Now.Air.GroundM = Now.Air.AheadM = 1.e8;
		int Flips = 0;
		for (int I = 0; I < 1000; ++I) { Flips += Manoeuvre::Choose(Now, EMove::Break, (I+.5)/1000., .5) == EMove::Flip; }
		Check(Flips > 100, "flips in vacuum");
		Check(Pressing(1, 0.) == 1 && Pressing(5, 1.) == 2 && Pressing(5, 3.) == 3, "turns at the quarry");
		for (int Lane = 0; Lane < 6; ++Lane)
		{
			const Vec3d Up{0., 0., 1.}, P = Perch({1., 0., 0.}, Up, Lane, 1500.);
			Check(P.z > 200. && length(P) > 1300. && P.x < 0., "waiting places are abeam, above and behind");
			for (int Other = 0; Other < Lane; ++Other) { Check(length(P - Perch({1., 0., 0.}, Up, Other, 1500.)) > 250., "with room between them"); }
		}
	}
}

int main()
{
	Scores();
	Shapes();
	Ground();
	Rates();
	Choices();
	std::puts("Dogfight checks passed");
}
