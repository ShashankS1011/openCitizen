// Takes that move people themselves (SpaceBodyStride.h), on takes made up here: they end where the route wants them, the ground under a
// planted foot stands still, and where nothing fits without being bent out of shape nothing is offered.
#include "SpaceBodyStride.h"
#include <cstdio>
using namespace SpaceBody;

static int Failed = 0;
static void Check(bool bOk, const char* What, double Value = 0.) { std::printf("%s %s (%.3f)\n", bOk ? "ok  " : "FAIL", What, Value); Failed += !bOk; }

/** Somebody walks (cm/s by time), turning (rad by time); each foot stands for half of every second and swings for the other. */
template<typename V, typename W> static FStrideTake Make(EStride Kind, double Length, V Speed, W Turn)
{
	FStrideTake T; T.Kind = Kind;
	FSpot At; double Way = 0.;
	for (int I = 0; I <= int(Length*30.); ++I)
	{
		const double S = I/30.; At.Turn = Turn(S);
		T.Root.push_back(At);
		FStance F; for (int L = 0; L < 2; ++L) { F.Foot[L][0] = L ? -9. : 9.; F.Foot[L][1] = 30.*std::cos(6.2832*Way/130.+(L ? 3.14159 : 0.)); }
		T.Feet.push_back(F);
		const double Step = Speed(S)/30.; Way += Step; At.X -= std::sin(At.Turn)*Step; At.Y += std::cos(At.Turn)*Step;
	}
	T.Measure();
	return T;
}

int main()
{
	const auto Up = [](double A, double B, double T) { T = std::clamp((T-A)/(B-A), 0., 1.); return T*T*(3.-2.*T); };
	std::vector<FStrideTake> Takes;
	Takes.push_back(Make(EStride::Stop, 2.4, [&](double T) { return 130.*(1.-Up(1.2, 2., T)); }, [](double) { return 0.; }));
	for (double Side : {-1., 1.}) { Takes.push_back(Make(EStride::Corner, 2.4, [](double) { return 130.; }, [&, Side](double T) { return Side*1.5708*Up(.8, 1.6, T); })); }
	for (double Side : {-1., 1.}) { Takes.push_back(Make(EStride::Away, 2., [&](double T) { return 130.*Up(.5, 1.2, T); }, [&, Side](double T) { return Side*3.1416*Up(.2, 1.3, T); })); }
	for (size_t I = 0; I < Takes.size(); ++I) { Takes[I].Clip = int(I); }

	double Worst = 0.; int Found = 0, Asked = 0;
	for (double Left = 100.; Left < 200.; Left += 7.)
	{
		FStride Go; FWanted W; W.Kind = EStride::Stop; W.Pace = 130.; W.To = {0., Left, 0.}; W.Speed = 128.; W.Feet = Takes[0].Stance(.4); ++Asked;
		if (!Go.Choose(Takes, W, 60.)) { continue; }
		++Found; FSpot Is; while (!Go.Done()) { Is = Put(Is, Go.Step(1./30.)); }
		Worst = std::max(Worst, std::hypot(Is.X, Is.Y-Left));
	}
	Check(Found > Asked/2, "a stop is found from most places", double(Found)/Asked);
	Check(Worst < .6, "and ends on the spot, cm", Worst);

	Worst = 0.; Found = Asked = 0; double Lead = 0.;
	for (double Turn : {-1.9, -1.57, -1.25, 1.25, 1.57, 1.9})
	{
		FStride Go; FWanted W; W.Kind = EStride::Corner; W.Pace = 130.; W.Speed = 130.; W.Straight = 500.; W.To = {0., 120., Turn}; W.Feet = Takes[1].Stance(.2); ++Asked;
		if (!Go.Choose(Takes, W, 60.)) { continue; }
		++Found; FSpot Is; while (!Go.Done()) { Is = Put(Is, Go.Step(1./60.)); }
		Worst = std::max(Worst, std::abs(Round(Is.Turn-Turn)));
		// How far beside the way out they come out.
		Lead = std::max(Lead, std::abs((Is.X)*std::cos(Turn)+(Is.Y-120.)*std::sin(Turn)));
	}
	Check(Found == Asked, "a corner is found for 70 to 110 degrees", Found);
	Check(Worst < .01, "and they face along the way out, rad", Worst);
	Check(Lead < 40., "and are on it, or near, cm", Lead);

	{
		FStride Go; FWanted W; W.Kind = EStride::Corner; W.Pace = 130.; W.Speed = 130.; W.Straight = 500.; W.To = {0., 120., .6}; W.Feet = Takes[1].Stance(.2);
		Check(!Go.Choose(Takes, W, 60.), "nothing for a bend of 35 degrees");
		W.Kind = EStride::Away; W.Speed = 0.; W.To = {0., 0., -3.}; W.Straight = 30.;
		Check(!Go.Choose(Takes, W, 60.), "nothing where the way is shorter than the take");
		W.Straight = 400.;
		Check(Go.Choose(Takes, W, 60.) && Go.Take->Turns < 0., "the other way about over the left", Go.Take ? Go.Take->Turns : 0.);
	}
	// However the frames fall, they come out of a take at the pace they had in it.
	for (const bool bNow : {true, false})
	{
		bWalksOut = bNow; double Least = 1.;
		for (double Hz = 23.; Hz < 121.; Hz += 1.7)
		{
			FStride Go; FWanted W; W.Kind = EStride::Away; W.Pace = 130.; W.To = {0., 0., -3.}; W.Straight = 400.;
			if (!Go.Choose(Takes, W, 60.)) { continue; }
			double Was = 0.; for (;;) { const FSpot D = Go.Step(1./Hz); const double Is = std::hypot(D.X, D.Y)*Hz; if (Go.Done()) { Least = std::min(Least, Is/Was); break; } Was = Is; }
		}
		Check(bNow ? Least > .97 : Least < .5, bNow ? "nobody loses pace in the last frame of a start" : "(and did before)", Least);
	}
	return Failed != 0;
}
