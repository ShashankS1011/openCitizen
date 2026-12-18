#include "SpaceFlightCourse.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::course
{
	using planet::clampd;
	using planet::cross;
	using planet::dot;
	using planet::length;
	using planet::normalized;

	namespace
	{
		// A shallow reversal, a high right arc, a descending chicane and
		// a bank back through the starting ring. The upper course trades
		// the wing's coordinated turn for a steeper three-dimensional line.
		constexpr Vec3d Sites[Legs] = {
			{0.,0.,0.}, {580.,0.,18.}, {1020.,-251.,96.}, {1455.,-272.,65.},
			{1910.,0.,22.}, {2160.,429.,-61.}, {2038.,868.,-36.}, {1651.,1190.,26.},
			{1210.,1215.,89.}, {645.,1005.,62.}, {132.,1070.,20.}, {-348.,945.,-52.},
			{-585.,484.,-20.}, {-449.,109.,44.}
		};

		Vec3d Horizontal(const Vec3d& Point) { return Vec3d(Point.x, Point.y, 0.); }

		Aim Sample(const Gate& A, const Gate& B, const double T)
		{
			// Cubic Hermite interpolation through the centre of each gate,
			// with the same tangent and speed on both sides of that gate.
			const double Seconds = B.PaceSec - A.PaceSec;
			const double U = clampd((T - A.PaceSec) / Seconds, 0., 1.);
			const Vec3d Delta = B.CenterM - A.CenterM;
			const Vec3d First = A.Forward * (Seconds * A.VelocityMps);
			const Vec3d Last = B.Forward * (Seconds * B.VelocityMps);
			const Vec3d Cubic = First + Last - Delta*2.;
			const Vec3d Square = Delta*3. - First*2. - Last;
			return {A.CenterM + (First + (Square + Cubic*U)*U)*U,
				(First + (Square*2. + Cubic*(3.*U))*U) * (1./Seconds)};
		}
	}

	double Gate::Offset(const Vec3d& PointM) const
	{
		const Vec3d Error = PointM - CenterM;
		return std::hypot(dot(Error, Right)/HalfWidthM, dot(Error, Up)/HalfHeightM);
	}

	Approach Gate::Read(const Vec3d& PointM, const Vec3d& FlightVelocity, const Vec3d& WingRight, const Vec3d& Roof) const
	{
		Approach Result;
		const double Tilt = dot(Up,Roof);
		Result.RollRad = std::atan2(dot(Up,WingRight),Tilt);
		Result.Aligned = Tilt > MatchedCos;
		const double GapM = dot(CenterM-PointM,Forward);
		const double Along = dot(FlightVelocity,Forward);
		if (GapM >= 0. && Along > 3.)
		{
			Result.Seconds = GapM/Along;
			Result.Radius = Offset(PointM+FlightVelocity*Result.Seconds);
		}
		return Result;
	}

	bool Visor::Clip(const double X1, const double Y1, const double X2, const double Y2, double& From, double& To) const
	{
		From = 0.;
		To = 1.;
		const auto Axis = [&From,&To](const double Pos, const double Span, const double Lo, const double Hi)
		{
			if (std::abs(Span)<1.e-7) { return Pos>=Lo && Pos<=Hi; }
			const double A=(Lo-Pos)/Span;
			const double B=(Hi-Pos)/Span;
			From=std::max(From,std::min(A,B));
			To=std::min(To,std::max(A,B));
			return To>From;
		};
		return Axis(X1,X2-X1,Left,Right) && Axis(Y1,Y2-Y1,Top,Bottom);
	}

	void Track::Layout(const bool InVacuum, const bool Mirror)
	{
		Vacuum = InVacuum;
		const double Scale = Vacuum ? 1.63 : 1.;
		for (int I = 0; I < Legs; ++I)
		{
			const Vec3d& S = Sites[I];
			const double Height = Vacuum ? S.z*3.4 : S.z;
			Rings[I].CenterM = Vec3d(S.x*Scale, S.y*(Mirror ? -Scale : Scale), Height);
		}
		Rings[Legs] = Rings[0];
	}

	void Track::ClearLeg(const int Leg, const double HighestGroundZ)
	{
		// Lifting both ends guarantees at least this much room anywhere on
		// the straight segment, including over a ridge between the gates.
		if (Leg >= 0 && Leg < Legs)
		{
			const double Floor = HighestGroundZ + 265.;
			Rings[Leg].CenterM.z = std::max(Rings[Leg].CenterM.z, Floor);
			Gate& To = Rings[(Leg+1)%Legs];
			To.CenterM.z = std::max(To.CenterM.z, Floor);
		}
	}

	void Track::Build()
	{
		LengthM = 0.;
		// An upper envelope of cones limits the climb rate without lowering
		// any ring back into a terrain sample. The loop seam is included.
		const double Gradient = Vacuum ? .56 : .235;
		for (int I = 0; I < Legs; ++I)
		{
			for (int J = 0; J < Legs; ++J)
			{
				const Vec3d Gap = Horizontal(Rings[J].CenterM - Rings[I].CenterM);
				Rings[I].CenterM.z = std::max(Rings[I].CenterM.z, Rings[J].CenterM.z - Gradient*length(Gap));
			}
		}
		for (int I = 0; I < Legs; ++I)
		{
			Gate& G = Rings[I];
			const Vec3d Arrive = normalized(G.CenterM - Rings[(I+Legs-1)%Legs].CenterM);
			const Vec3d Leave = normalized(Rings[(I+1)%Legs].CenterM - G.CenterM);
			G.Forward = normalized(Arrive + Leave);
			const Vec3d Across = normalized(cross(Vec3d(0.,0.,1.), G.Forward));
			const Vec3d Roof = cross(G.Forward, Across);
			const double Turn = std::atan2(cross(Arrive,Leave).z, dot(Horizontal(Arrive), Horizontal(Leave)));
			G.BankRad = clampd(Turn*(Vacuum ? .66 : .91), -.93, .93);
			G.Right = Across*std::cos(G.BankRad) - Roof*std::sin(G.BankRad);
			G.Up = cross(G.Forward, G.Right);
			G.HalfWidthM = Vacuum ? 161. : 107.;
			G.HalfHeightM = G.HalfWidthM*.80;
			G.VelocityMps = (Vacuum ? 197. : 116.) * (1. - .29*std::abs(G.BankRad));
		}
		Rings[Legs] = Rings[0];
		Rings[0].PaceSec = 0.;
		for (int I = 0; I < Legs; ++I)
		{
			const Gate& A = Rings[I];
			Gate& B = Rings[I+1];
			const double Span = length(B.CenterM - A.CenterM);
			LengthM += Span;
			B.PaceSec = A.PaceSec + 2.*Span / (A.VelocityMps + B.VelocityMps);
		}
	}

	Aim Track::At(const double TimeSec) const
	{
		int I = 0;
		while (I+1 < Legs && TimeSec > Rings[I+1].PaceSec)
		{
			++I;
		}
		return Sample(Rings[I], Rings[I+1], TimeSec);
	}

	Guide Track::Sight(const int Next, const Vec3d& PointM, const double LeadM) const
	{
		const int Index = std::clamp(Next, 0, Legs);
		const Gate& G = Rings[Index];
		const double RemainingM = dot(G.CenterM - PointM, G.Forward);
		if (RemainingM <= -5.)
		{
			// After flying wide or approaching from the wrong side, bring
			// the pilot round behind the gate before aiming at the ring.
			return {G.CenterM - G.Forward*(G.HalfWidthM*2.35), 0.};
		}
		double Clock = G.PaceSec - RemainingM / G.VelocityMps;
		double Bank = G.BankRad;
		double Speed = G.VelocityMps;
		if (Index > 0)
		{
			const Gate& A = Rings[Index-1];
			const double PastM = std::max(0., dot(PointM - A.CenterM, A.Forward));
			const double Alpha = clampd(PastM/std::max(1., PastM+RemainingM), 0., 1.);
			Clock = A.PaceSec + (G.PaceSec - A.PaceSec)*Alpha;
			Bank = A.BankRad + (G.BankRad - A.BankRad)*planet::smoothstep(.08, .73, Alpha);
			Speed = A.VelocityMps + (G.VelocityMps - A.VelocityMps)*Alpha;
		}
		const double Ahead = Clock + LeadM / Speed;
		if (Ahead > Time())
		{
			return {Rings[Legs].CenterM + Rings[Legs].Forward*((Ahead - Time()) * Speed), Bank};
		}
		return {At(Ahead).PositionM, Bank};
	}

	void PacePilot::Launch(const Track& Course)
	{
		*this = {};
		PositionM = Course.Rings[0].CenterM;
		Craft.Forward = Course.Rings[0].Forward;
		Craft.Up = Course.Rings[0].Up;
		Craft.VelocityMps = Craft.Forward*Course.Rings[0].VelocityMps;
	}

	void PacePilot::Step(const Track& Course, const double Dt, const Vec3d& WindMps)
	{
		pilot::Sky Sky;
		Sky.Density = Course.Vacuum ? 0. : .93;
		Sky.WindMps = WindMps;
		pilot::Order Goal;
		Goal.Skill = 2.;
		Goal.Joining = true;
		double Remaining = std::min(Dt, Course.Time() - TimeSec);
		while (Remaining > 1.e-8)
		{
			const double H = std::min(.033, Remaining);
			const Aim Path = Course.At(TimeSec);
			const Aim Preview = Course.At(TimeSec + .35);
			const Aim Heading = Course.At(TimeSec + .22);
			Goal.Direction = normalized(Heading.VelocityMps - WindMps*.4);
			Goal.MatchMps = Preview.VelocityMps + (Path.PositionM - PositionM)*1.65;
			Goal.SpeedMps = length(Goal.MatchMps);
			PositionM = PositionM + pilot::Fly(H, Sky, Goal, Stick, Craft);
			TimeSec += H;
			Remaining -= H;
		}
	}

	void Lap::Stage(const Track& Course, const Vec3d& PointM)
	{
		*this = {};
		LastM = PointM;
		Returning = dot(LastM - Course.Rings[0].CenterM, Course.Rings[0].Forward) > 0.;
		Rival.Launch(Course);
	}

	int Lap::Medal() const
	{
		if (!Complete()) { return 0; }
		if (!Misses && Matched >= 10 && SplitSec <= 0.) { return 3; }
		if (Misses <= 1 && Matched >= 6 && SplitSec <= 12.) { return 2; }
		return 1;
	}

	bool Lap::TimedOut(const Track& Course, const Vec3d& PointM) const
	{
		return !Complete() && (ElapsedSec - LastGateSec > 120. || length(PointM - Course.Rings[Next].CenterM) > 4400.);
	}

	Event Lap::Travel(const Track& Course, const double Dt, const Vec3d& PointM, const Vec3d& Up, const Vec3d& WindMps)
	{
		if (Complete() || Dt <= 0.)
		{
			return Event::None;
		}
		const double PreviousTime = TimeSec;
		Event Update = Event::None;
		// Swept crossing, including the fraction of the frame spent either
		// side of the timing line. Going backward never scores a gate.
		double Fraction = 0.;
		while (!Complete())
		{
			const Gate& G = Course.Rings[Next];
			const double Before = dot(LastM-G.CenterM, G.Forward);
			const double After = dot(PointM-G.CenterM, G.Forward);
			if (Before > .0 || After <= .0)
			{
				break;
			}
			const double T = -Before/(After-Before);
			const double Radius = G.Offset(LastM + (PointM-LastM)*T);
			if (T < Fraction || Radius > (Ready() ? 1. : 2.7))
			{
				break;
			}
			if (Ready())
			{
				TimeSec = 0.;
				Update = Event::Started;
			}
			else
			{
				TimeSec += Dt*(T-Fraction);
				if (Radius > 1.)
				{
					++Misses;
					PenaltySec += 4.;
					Update = Event::Missed;
				}
				else if (Radius <= .5 && dot(Up, G.Up) > MatchedCos)
				{
					++Matched;
					Update = Event::Matched;
				}
				else
				{
					Update = Event::Cleared;
				}
			}
			if (!Ready()) { Results[Next-1] = Update; }
			Fraction = T;
			LastGateSec = ElapsedSec + Dt*T;
			SplitSec = Score() - G.PaceSec;
			++Next;
			if (Complete())
			{
				Update = Event::Finished;
			}
			LastEvent = Update;
			Returning = false;
		}
		if (!Complete())
		{
			const Gate& G = Course.Rings[Next];
			const double AheadM = dot(PointM - G.CenterM, G.Forward);
			Returning = AheadM > (Returning ? -1.12*G.HalfWidthM : 5.);
		}
		if (!Ready() && !Complete())
		{
			TimeSec += Dt*(1.-Fraction);
		}
		Rival.Step(Course, TimeSec-PreviousTime, WindMps);
		ElapsedSec += Dt;
		LastM = PointM;
		return Update;
	}
}
