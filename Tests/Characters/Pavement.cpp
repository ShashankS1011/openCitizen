#include "SpacePavement.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <vector>

using namespace SpacePavement;

struct FRandom
{
	unsigned Key;
	double Next()
	{
		Key = Key*1664525u + 1013904223u;
		return (Key>>8)*(1./16777216.);
	}
};

struct FWalker
{
	FPair At, Origin, Velocity;
	double Pace;
	std::vector<FPair> Route;
	int Node = 0;
	FGait Gait;
	bool Done() const { return Node >= int(Route.size()); }

	FWalker(FPair Start, double Speed, std::initializer_list<FPair> Points)
		: At(Start), Origin(Start), Pace(Speed), Route(Points) {}
};

struct FStats
{
	double Gap = 1.e6, Peak = 0., Duration = 0.;
	int Contacts = 0;
};

void Simulate(int Scene, int Seed, FStats& Stats)
{
	FRandom Random{170481u*(unsigned(Seed)+11u)+59043u};
	const double Hz = Seed==0 ? 30. : 19.+Random.Next()*86.;
	const auto Drift = [&]() { return Seed==0 ? 0. : Random.Next()*24.-12.; };
	const auto Pace = [&]() { return Seed==0 ? 135. : 110.+Random.Next()*58.; };
	const double A = Drift(), B = Drift(), C = Drift(), D = Drift();
	std::vector<FWalker> People;
	const auto Add = [&](FPair Start, std::initializer_list<FPair> Way, double Speed=0.)
	{
		People.emplace_back(Start, Speed!=0. ? Speed : Pace(), Way);
	};

	if (Scene==0) { Add({-430.,A}, {{430.,A}}); Add({430.,B}, {{-430.,B}}); }
	if (Scene==1) { Add({-430.,A}, {{430.,A}}); Add({0.,B}, {}, -1.); }
	if (Scene==2) { Add({-430.,A}, {{430.,A}}); Add({-280.,B}, {{610.,B}}, 92.); }
	if (Scene==3) { Add({-415.,A}, {{415.,A}}); Add({B,-415.}, {{B,415.}}); }
	if (Scene==4)
	{
		Add({-430.,A}, {{430.,A}}); Add({430.,B}, {{-430.,B}});
		Add({C,-430.}, {{C,430.}}); Add({D,430.}, {{D,-430.}});
	}
	if (Scene==5 || Scene>=8)
	{
		// Opposing pairs turn around the same right-angle corner.
		Add({-430.,A}, {{0.,0.},{0.,430.}}); Add({B,430.}, {{0.,0.},{-430.,0.}});
		Add({-596.,C}, {{0.,0.},{0.,286.}}); Add({D,596.}, {{0.,0.},{-286.,0.}});
	}
	if (Scene==6)
	{
		Add({-430.,A}, {{0.,0.},{430.,0.}}); Add({430.,B}, {{0.,0.},{-430.,0.}});
		Add({C,-430.}, {{0.,0.},{0.,430.}}); Add({D,430.}, {{0.,0.},{0.,-430.}});
	}
	if (Scene==7)
	{
		Add({-420.,A}, {{0.,0.},{0.,430.}}); Add({-565.,B}, {{0.,0.},{0.,290.}});
		Add({-725.,C}, {{0.,0.},{0.,150.}}); Add({D,420.}, {{0.,0.},{-430.,0.}});
	}

	// Capsule-centre limits. The last cases add shop displays intruding
	// into the walking lane, including two on opposite sides of a bend.
	struct FBlock { double Left, Right, Back, Front; };
	std::vector<FBlock> Blocks;
	constexpr double Far = 2048.;
	if (Scene==5 || Scene==7 || Scene>=8)
	{
		const double Outside = Scene==8 ? 60. : Scene==10 ? 74. : Scene==11 ? 61. : 76.;
		const double Inside = Scene==9 ? 48. : Scene==11 ? 42. : Outside;
		Blocks = {{Outside,Far,-Far,Far}, {-Far,Far,-Far,-Outside}, {-Far,-Inside,Inside,Far}};
		if (Scene==10) { Blocks.push_back({-209.,-124.,22.,Far}); }
		if (Scene==11)
		{
			Blocks.push_back({-170.,-58.,38.,Far});
			Blocks.push_back({42.,Far,64.,131.});
		}
	}
	else
	{
		for (const double X : {-Far,80.})
		{
			for (const double Y : {-Far,80.})
			{
				Blocks.push_back({X,X+Far-80.,Y,Y+Far-80.});
			}
		}
	}

	double Time = 0.;
	for (int Frame=1; Time<25.; ++Frame)
	{
		double Dt = Seed==0 ? 1./Hz : std::max(.005, (1.+Random.Next()*.55-.25)/Hz);
		if (Seed && Frame%47==12) { Dt = .132+.067*Random.Next(); }
		bool Active = false;
		for (int I=0; I<int(People.size()); ++I)
		{
			FWalker& Walker = People[I];
			FLeg Course{};
			FPair X, Y;
			const auto Local = [&](FPair P) { return FPair{X.Dot(P), Y.Dot(P)}; };
			const auto World = [&](FPair P) { return X*P.X + Y*P.Y; };
			while (!Walker.Done())
			{
				const FPair Goal = Walker.Route[Walker.Node];
				X = (Goal - (Walker.Node==0 ? Walker.Origin : Walker.Route[Walker.Node-1])).Unit();
				Y = X.Right();
				const bool Last = Walker.Node+1==int(Walker.Route.size());
				Course = {Local(Goal-Walker.At), Last ? FPair{} : Local(Walker.Route[Walker.Node+1]-Goal),
					Last, Seed==0 ? 38. : 34.+double((Seed*7+I*17)%9)};
				if (!Course.Passed()) { break; }
				++Walker.Node;
			}
			if (Walker.Done()) { Walker.Velocity = {}; continue; }
			Active = true;
			FCrossing Street;
			for (int J=0; J<int(People.size()); ++J)
			{
				if (J==I) { continue; }
				const FWalker& Other = People[J];
				Street.Notice({Local(Other.At-Walker.At), Local(Other.Velocity), 60., J<I || Other.Done()});
			}

			const auto Sweep = [&](FPair Delta, double Extra, FPair& Wall, double& Free)
			{
				const double Length = Delta.Size()+Extra;
				const FPair Ray = World(Delta)*(Length/Delta.Size());
				double First = 1.;
				for (const auto& Block : Blocks)
				{
					double Enter = 0., Exit = 1.;
					FPair Normal;
					const auto Clip = [&](double P, double V, double Lo, double Hi, FPair Axis)
					{
						if (std::abs(V)<1.e-9) { return P>Lo && P<Hi; }
						const double Start = ((V>0. ? Lo : Hi)-P)/V;
						const double End = ((V>0. ? Hi : Lo)-P)/V;
						if (Start>Enter) { Enter=Start; Normal=Axis*(V>0. ? -1. : 1.); }
						Exit = std::min(Exit,End);
						return Enter < Exit;
					};
					if (Clip(Walker.At.X,Ray.X,Block.Left,Block.Right,{1.,0.})
						&& Clip(Walker.At.Y,Ray.Y,Block.Back,Block.Front,{0.,1.}) && Enter < First)
					{
						Wall = Local(Normal);
						First = Enter;
					}
				}
				if (First>=1.) { return true; }
				Free = std::max(0., Length*First-Delta.Size())/std::max(.01,Extra);
				++Stats.Contacts;
				return false;
			};
			const FPair Step = Walker.Gait.Step(Dt, Walker.Pace, Course, Local(Walker.Velocity), Street, Sweep);
			assert(std::isfinite(Step.Size()) && Step.Size() <= Walker.Pace*std::min(.1, Dt)+1.e-6);
			assert(Course.OffRouteSq(Step) <= std::max(79.*79., Course.OffRouteSq({}))+1.e-6);
			Walker.Velocity = World(Step)*(1./Dt);
			Walker.At = Walker.At + World(Step);
			for (const auto& Block : Blocks)
			{
				assert(Walker.At.X <= Block.Left+1.e-6 || Walker.At.X >= Block.Right-1.e-6
					|| Walker.At.Y <= Block.Back+1.e-6 || Walker.At.Y >= Block.Front-1.e-6);
			}
			Stats.Peak = std::max(Stats.Peak, Step.Size());
			for (const auto& Other : People)
			{
				if (&Other == &Walker) { continue; }
				const double Gap = (Walker.At-Other.At).Size();
				assert(Gap >= 55.999);
				Stats.Gap = std::min(Stats.Gap, Gap);
			}
		}
		if (!Active) { break; }
		Time += Dt;
	}
	for (const auto& Walker : People)
	{
		if (Walker.Route.empty()) { continue; }
		if (!Walker.Done()) { std::fprintf(stderr, "Stalled crossing %d / seed %d\n", Scene, Seed); }
		assert(Walker.Done() && (Walker.Route.back()-Walker.At).Size() <= 1.0001);
	}
	Stats.Duration = std::max(Stats.Duration, Time);
}

// Recorded profile at the lip of the west road junction. The earlier
// 17 cm capsule bottom and 16 cm toe check could pin a walker here.
static_assert(SweepCenter-SweepHalf>MaxCurbCm && MaxCurbCm>=20.988);
static_assert(SweepCenter+SweepHalf>=175. && MaxCurbCm<23.);
int main(int Argc, char** Argv)
{
	// A blocked floor never falls through to a waypoint snap. At low
	// frame rates even a moving walker cannot spend more than 18 cm.
	FGait Gait;
	const FLeg Leg{{370.,0.},{0.,340.},false};
	const auto NoFloor = [](FPair,double,FPair&,double&) { return false; };
	const auto Clear = [](FPair,double,FPair&,double&) { return true; };
	for (double Dt : {0.,-.01,.033,.20,1.4})
	{
		assert(Gait.Step(Dt,193.,Leg,{}, {},NoFloor).Sq()==0.);
	}
	const FPair Step = Gait.Step(1.8,193.,Leg,{}, {},Clear);
	assert(Step.Size() > 0. && Step.Size() <= 18.0001);
	assert((!FLeg{{9.,0.},{-128.,0.},false}.Passed()));
	assert((!FLeg{{-9.,0.},{},true}.Passed()));

	// A short joint with no wall normal. Both near-foot and far-foot
	// support must be tested for every candidate on either approach.
	for (double Sign : {1.,-1.})
	{
		for (double Hz : {24.,30.,37.,48.,60.,90.})
		{
			FPair Pos{-16.33, Sign*.2}, Velocity;
			FGait Final;
			Final.Pace=118.;
			int Retries=0;
			for (int I=0; I<int(2.*Hz) && Pos.Sq()>1.; ++I)
			{
				auto Joint = [&](FPair Delta, double, FPair&, double&)
				{
					const FPair Next = Pos+Delta;
					if (Next.X>-16. && Next.X<-10. && std::abs(Next.Y)<2.1)
					{
						++Retries;
						return false;
					}
					return true;
				};
				const auto Next=Final.Step(1./Hz,138.,{Pos*(-1.),{},true},Velocity,{},Joint);
				assert(Next.Size()<=138./Hz+1.e-6);
				Pos=Pos+Next;
				Velocity=Next*Hz;
				assert(Pos.X<=-16. || Pos.X>=-10. || std::abs(Pos.Y)>=2.1);
			}
			assert(Retries>0 && Pos.Sq()<=1.);
		}
	}
	FCrossing Full;
	for (int I=0; I<20; ++I) { Full.Notice({{220.-5.*I,0.},{},60.,true}); }
	Full.Notice({{69.,0.},{},72.,true});
	assert(Full.Count == FCrossing::Capacity && Full.Protect({15.,0.}).X <= 1.001);

	const int Seeds = Argc==2 ? std::atoi(Argv[1]) : 96;
	FStats Stats;
	for (int Scene=0; Scene<12; ++Scene)
	{
		for (int Seed=0; Seed<=Seeds; ++Seed) { Simulate(Scene, Seed, Stats); }
	}
	assert(Stats.Contacts>0 && Stats.Peak<=16.801);
	std::printf("Pavement %d trials, %.2f cm minimum spacing, %.2f cm peak step, %.2f s longest walk\n",
		12*(Seeds+1), Stats.Gap, Stats.Peak, Stats.Duration);
}
