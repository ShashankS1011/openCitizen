#include "SpaceCrewCalls.h"

#include <cstdio>
#include <cstdlib>
#include <vector>

// What the crew call out in a fight: the right thing, at the right hour of the clock, once, and never over one another.
namespace
{
	using namespace SpaceCrewCalls;
	void Check(const bool Good, const char* What) { if (!Good) { std::fprintf(stderr, "FAIL  %s\n", What); std::exit(1); } }

	struct Said { double At; FCall Call; };
	struct Fight
	{
		FCrew Crew; std::vector<FSight> Seen; FScene Scene; std::vector<Said> Log; double Now = 0.;
		void Run(const double Seconds)
		{
			for (double T = 0.; T < Seconds; T += 1./60.)
			{
				Now += 1./60.; Scene.Seen = Seen.data(); Scene.Count = static_cast<int>(Seen.size());
				const FCall Call = Crew.Step(1./60., Scene);
				if (Call.Kind != ECall::None) { Log.push_back({Now, Call}); }
			}
		}
		int Count(const ECall Kind) const { int N = 0; for (const Said& Each : Log) { N += Each.Call.Kind == Kind; } return N; }
		const FCall& Last(const ECall Kind) const { for (std::size_t I = Log.size(); I-- > 0;) { if (Log[I].Call.Kind == Kind) { return Log[I].Call; } } std::fprintf(stderr, "FAIL  never said %d\n", static_cast<int>(Kind)); std::exit(1); }
	};
	FSight At(const std::uint32_t Id, const double X, const double Y, const double Z) { FSight Out; Out.Id = Id; Out.X = X; Out.Y = Y; Out.Z = Z; return Out; }
}

int main()
{
	Check(Clock(1., 0.) == 12 && Clock(0., 1.) == 3 && Clock(-1., 0.) == 6 && Clock(-1., -.001) == 6 && Clock(0., -1.) == 9 && Clock(1., -.6) == 11, "the clock");
	Check(High(1., 0., 1.) == 1 && High(1., 0., -1.) == -1 && High(1., 0., .1) == 0, "high and low");

	Fight F;
	F.Run(20.);
	Check(F.Log.empty(), "an empty sky is quiet");

	// Four turn up within half a second of one another: one call, and all four counted.
	F.Seen = {At(1, 0., 4000., 100.), At(2, 100., 5000., 0.)};
	F.Run(.3);
	F.Seen.push_back(At(3, 0., 5200., 0.)); F.Seen.push_back(At(4, 0., 5400., 0.));
	F.Run(12.);
	Check(F.Log.size() == 1 && F.Last(ECall::Contacts).Number == 4 && F.Last(ECall::Contacts).Clock == 3, "four contacts, one call, three o'clock");

	// One settles on her tail.
	F.Seen[0] = At(1, -700., 40., 0.); F.Seen[0].NoseOn = .99;
	F.Run(6.);
	Check(F.Count(ECall::OnTail) == 1 && F.Last(ECall::OnTail).Clock == 6, "on the tail, once");
	F.Seen[0].NoseOn = .2;

	// Shields: said once as it goes, again only when it has come back.
	F.Scene.Shield[1] = 0.; F.Run(10.);
	Check(F.Count(ECall::ShieldGone) == 1 && F.Last(ECall::ShieldGone).Face == 1, "the aft shield, once");
	F.Scene.Shield[1] = .9; F.Run(16.);
	Check(F.Count(ECall::ShieldBack) == 1, "and back");
	F.Scene.Hull = .5; F.Run(8.); F.Scene.Hull = .2; F.Run(8.);
	Check(F.Count(ECall::HullLow) == 1 && F.Count(ECall::HullWorse) == 1, "the hull, twice in all");

	// The one she is after is hurt, dodges, and goes; then the rest.
	F.Seen[1].Target = true; F.Run(6.); F.Seen[1].Health = .6; F.Run(6.);
	Check(F.Count(ECall::GoodHits) == 1, "good hits");
	F.Seen[1] = At(2, 600., 0., 0.); F.Seen[1].Target = true; F.Seen[1].Health = .6; F.Seen[1].Move = EMove::Break; F.Run(8.);
	Check(F.Count(ECall::Dodging) == 1 && F.Last(ECall::Dodging).Move == EMove::Break, "its break");
	F.Seen.erase(F.Seen.begin()+1); F.Scene.Kills = 1; F.Run(6.);
	Check(F.Last(ECall::Kill).Number == 3, "three left");
	const int Before = F.Count(ECall::Kill);
	F.Seen.pop_back(); F.Run(10.); // (one that ran is nobody's kill)
	Check(F.Count(ECall::Kill) == Before && F.Count(ECall::LastOne) == 0, "one that ran is not a kill");
	F.Seen.pop_back(); F.Scene.Kills = 2; F.Run(5.);
	Check(F.Count(ECall::LastOne) == 1, "the last one");
	F.Seen.clear(); F.Scene.Kills = 3; F.Run(5.);
	Check(F.Count(ECall::AllClear) == 1, "all clear");

	double Closest = 100.;
	for (std::size_t I = 1; I < F.Log.size(); ++I) { Closest = std::fmin(Closest, F.Log[I].At-F.Log[I-1].At); }
	Check(Closest > 2.2, "never over one another");

	// Kills from before anybody was listening are no news.
	Fight Late; Late.Scene.Kills = 5; Late.Run(8.);
	Check(Late.Log.empty(), "old kills are not called");
	Late.Crew.Miss(); Late.Scene.Kills = 7; Late.Run(8.);
	Check(Late.Log.empty(), "nor those made while nobody was aboard");

	// A long, noisy fight is not a running commentary.
	Fight G; G.Seen = {At(9, 500., 0., 0.), At(10, -600., 0., 0.), At(11, 0., 900., 500.)}; G.Seen[0].Target = true;
	for (int I = 0; I < 120; ++I)
	{
		G.Seen[0].Move = static_cast<EMove>(I%8); G.Seen[0].Health = 1.-.01*(I%100); G.Seen[1].NoseOn = I%5 < 3 ? .99 : 0.; G.Scene.Shield[I%4] = I%7 ? .8 : 0.; G.Seen[2].Waiting = I%30 < 15;
		G.Run(1.);
	}
	std::printf("calls: %zu in a fight of %.0f s, %zu in two noisy minutes, closest %.1f s\n", F.Log.size(), F.Now, G.Log.size(), Closest);
	Check(G.Log.size() > 8 && G.Log.size() < 34, "two minutes of fighting: a word every few seconds at most");
	return 0;
}
