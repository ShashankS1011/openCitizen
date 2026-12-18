#include "SpaceFlightCourse.h"
#include "SpaceFlightModel.h"
#include "SpaceFlightReplay.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight::course;
	using planet::cross;
	using planet::dot;
	using planet::length;
	using planet::normalized;

	int Checks = 0;

	void Require(bool Pass, const char* Caption)
	{
		++Checks;
		if (!Pass)
		{
			std::fprintf(stderr, "FAIL  %s\n", Caption);
			std::exit(1);
		}
	}

	Track Loop(const bool Vacuum = false, const bool Mirror = false, const bool Ridge = false)
	{
		Track Course;
		Course.Layout(Vacuum, Mirror);
		if (Ridge)
		{
			Course.ClearLeg(4, -30.);
			Course.ClearLeg(12, -140.);
		}
		Course.Build();
		return Course;
	}

	void LayoutTrials()
	{
		for (const bool Vacuum : {false, true})
		{
			const Track Normal = Loop(Vacuum);
			const Track Mirror = Loop(Vacuum, true);
			const Track Ridge = Loop(Vacuum, false, true);
			Require(Normal.LengthM > 6000. && Normal.LengthM < 13000., "contained within local flight range");
			Require(Normal.Time() > 57. && Normal.Time() < 85., "a roughly minute-long lap");
			Require(Ridge.Rings[4].CenterM.z >= 235. && Ridge.Rings[5].CenterM.z >= 235., "clear a high ridge");
			Require(Ridge.Rings[12].CenterM.z >= 125. && Ridge.Rings[13].CenterM.z >= 125., "clear a second ridge");
			Require(std::abs(Mirror.Time()-Normal.Time()) < .001, "mirrored route is equally long");
			Require(length(Ridge.Rings[0].CenterM - Ridge.Rings[Legs].CenterM) < .001, "start/finish seam");
			Require(length(Ridge.Rings[0].Forward - Ridge.Rings[Legs].Forward) < .001, "same finish orientation");
			for (int I = 0; I < Legs; ++I)
			{
				const Gate& Ring = Ridge.Rings[I];
				Require(length(cross(Ring.Forward, Ring.Right)-Ring.Up) < .0001
					&& std::abs(length(Ring.Up)-1.) < .0001, "gate orthonormal basis");
				const Vec3d Delta = Ridge.Rings[I+1].CenterM - Ring.CenterM;
				Require(std::abs(Delta.z) <= (Vacuum ? .561 : .236) * std::hypot(Delta.x, Delta.y),
					"terrain detours preserve a climbable slope");
				Require(std::abs(Normal.Rings[I].BankRad + Mirror.Rings[I].BankRad) < .00001, "bank sign follows turn");
				Require(Ring.Offset(Ring.CenterM + Ring.Right*(Ring.HalfWidthM*.99)) < 1.
					&& Ring.Offset(Ring.CenterM + Ring.Up*(Ring.HalfHeightM*1.01)) > 1., "tilted elliptical boundary");
				const Aim Path = Ridge.At(Ring.PaceSec);
				Require(length(Path.PositionM - Ring.CenterM) < .001
					&& length(Path.VelocityMps - Ring.Forward*Ring.VelocityMps) < .001, "continuous tangent at every ring");
			}
		}
	}

	void TimingTrials()
	{
		const Track Course = Loop();
		const Gate& G = Course.Rings[0];
		Lap Time;
		Time.Stage(Course, G.CenterM + G.Forward*134.);
		const auto Cross = [&](const double Dt, const Vec3d& To, const Vec3d& Up)
		{
			return Time.Travel(Course, Dt, To, Up, {});
		};
		Require(Cross(.08, G.CenterM-G.Forward*20., G.Up) == Event::None && Time.Ready(), "reversing does not count");
		const Vec3d Wide = G.CenterM + G.Right*155.;
		Cross(.1, Wide - G.Forward*10., G.Up);
		Cross(.1, Wide + G.Forward*10., G.Up);
		Require(Time.Ready() && Time.Misses == 0, "missing start does not burn time");
		Require(Time.Returning && Time.Medal() == 0, "route back to missed start");
		Cross(.1, G.CenterM-G.Forward*10., G.Up);
		Require(Cross(.1, G.CenterM+G.Forward*30., G.Up) == Event::Started, "swept start");
		Require(std::abs(Time.TimeSec - .075) < .0001, "fractional first frame");
		const Gate& A = Course.Rings[1];
		Require(Cross(1., A.CenterM + A.Right*115. - A.Forward*10., A.Up) == Event::None, "front approach");
		Require(Cross(.1, A.CenterM + A.Right*115. + A.Forward*10., A.Up) == Event::Missed, "miss and continue");
		Require(Time.Misses == 1 && std::abs(Time.Score()-5.175) < .0001, "single four second penalty");
		const Gate& B = Course.Rings[2];
		Cross(.1, B.CenterM - B.Forward*10., B.Up);
		Require(Cross(.1, B.CenterM + B.Forward*10., -B.Up) == Event::Cleared, "inverted centre crossing");
		const Gate& C = Course.Rings[3];
		Cross(.1, C.CenterM - C.Forward*10., C.Up);
		Require(Cross(.1, C.CenterM+C.Forward*10., C.Up) == Event::Matched, "aligned centre crossing");
		Require(Time.Matched == 1, "bank bonus");
		Require(Time.Results[0] == Event::Missed && Time.Results[1] == Event::Cleared
			&& Time.Results[2] == Event::Matched, "per-ring grade history");
		Require(Time.TimedOut(Course, Vec3d(9000., 0., 0.)), "abandoned circuit");
		Time.ElapsedSec += 123.;
		Require(Time.TimedOut(Course, C.CenterM), "timed out at current gate");
		Time.Stage(Course, G.CenterM-G.Forward*1.);
		Require(Time.Score() == 0. && Time.Misses == 0 && Time.Matched == 0 && !Time.TimedOut(Course, G.CenterM), "fresh start");
		Require(Cross(.12, A.CenterM+A.Forward*12., A.Up) == Event::Matched && Time.Next == 2, "swept multiple crossings");
	}

	void PaceTrials()
	{
		for (const bool Vacuum : {false, true})
		{
			for (const int Fps : {20, 30, 60, 144})
			{
				const Track Course = Loop(Vacuum, true, !Vacuum);
				PacePilot Ghost;
				Ghost.Launch(Course);
				const Vec3d Wind = Vacuum ? Vec3d() : Vec3d(-8., 11., 3.);
				const double Dt = 1./Fps;
				Lap Time;
				Time.Stage(Course, Ghost.PositionM - Ghost.Craft.Forward*1.);
				double Worst = 0.;
				int Clears = 0;
				while (Ghost.TimeSec + 1.e-7 < Course.Time())
				{
					Ghost.Step(Course, Dt, Wind);
					const Aim Plan = Course.At(Ghost.TimeSec);
					Worst = std::max(Worst, length(Ghost.PositionM-Plan.PositionM));
					if (Time.Travel(Course, Dt, Ghost.PositionM, Ghost.Craft.Up, Wind) != Event::None) { ++Clears; }
				}
				Time.Travel(Course, .05, Ghost.PositionM + Ghost.Craft.VelocityMps*.05, Ghost.Craft.Up, Wind);
				Require(Worst < 10., "pace pilot stays close to posted splits");
				Require(Clears >= Legs && Time.Misses == 0 && Time.Complete(), "pace pilot completes every ring");
				Require(std::abs(Time.SplitSec) < .11, "actual pace pilot and posted time agree");
				const double Before = Time.Score();
				Time.Travel(Course, Dt, {}, {}, Wind);
				Require(Time.Score() == Before && !Time.TimedOut(Course, {}), "score frozen on completion");
				std::printf("Pace  %s %d Hz, %.1fkm, %.2fs, worst route error %.2fm\n",
					Vacuum ? "vacuum" : "air", Fps, Course.LengthM*.001, Time.Score(), Worst);
			}
		}
	}
	// Fly the same course using only normal stick/roll, W and a single
	// middle-button press. No position correction or direct thrust override.
	struct Pilot
	{
		spaceflight::Environment Air;
		spaceflight::State State;
		spaceflight::Controls Input;
		Vec3d V;
		Vec3d Right{0., 1., 0.};
		Vec3d Up{0., 0., 1.};
		Vec3d Rate;
		Vec3d Position;
		Vec3d Wind;
		Lap Time;
		Replay Recorded;

		Vec3d ToWorld(const Vec3d& Local) const
		{
			return {dot(Local, cross(Right, Up)), dot(Local, Right), dot(Local, Up)};
		}

		Vec3d ToShip(const Vec3d& World) const
		{
			return cross(Right, Up)*World.x + Right*World.y + Up*World.z;
		}

		Pose Here() const
		{
			return {Position,ToWorld({1.,0.,0.}),ToWorld({0.,0.,1.})};
		}

		void AimAt(const Track& Course)
		{
			const double TargetMps = Course.Vacuum ? 177. : 103.;
			const Guide Cue = Course.Sight(Time.Next, Position, TargetMps*1.43);
			const Vec3d AimAxis = ToShip(normalized(Cue.PositionM-Position));
			const double Roll = std::atan2(-Up.y, Up.z);
			Input.Rates = {(Roll - Cue.BankRad)*2.16, -AimAxis.z*2.7, AimAxis.y*2.7};
		}

		void Step(const Track& Course, const double Dt)
		{
			AimAt(Course);
			const double TargetMps = Course.Vacuum ? 177. : 103.;
			const bool Hold = State.HoldMps == 0. && V.x >= TargetMps;
			State.SetSpeed(0, Hold, V.x, Air.LimitMps);
			Input.Stick.x = State.HoldMps > 0. ? 0. : 1.;
			Move(Course, Dt);
		}

		void Move(const Track& Course, const double Dt)
		{
			const int N = std::max(1, static_cast<int>(std::ceil(Dt*120.)));
			const double H = Dt/N;
			for (int I = 0; I < N; ++I)
			{
				Air.WindMps = ToShip(Wind);
				const auto Pulse = spaceflight::Step(H, Air, Input, State, V, Up, Rate);
				Right = spaceflight::Rotate(Right, -Pulse.RotationRad);
				Up = spaceflight::Rotate(Up, -Pulse.RotationRad);
				V = spaceflight::Rotate(V, -Pulse.RotationRad) + Pulse.DeltaMps;
				Rate = Pulse.Rate;
				Position = Position + ToWorld(V - Pulse.DeltaMps*.5)*H;
			}
			const auto Passed=Time.Travel(Course, Dt, Position, ToWorld({0., 0., 1.}), Wind);
			Recorded.Tick(Dt,Time,Passed,Here());
		}
	};

	void FlyAgain(const Track& Course, Pilot& Craft, int Fps)
	{
		const double Dt=1./Fps;
		Craft.Input={};
		Craft.Input.Brake=true;
		for (int I=0; I<2*Fps; ++I) { Craft.Move(Course,Dt); }
		Craft.Time.Stage(Course,Craft.Position);
		Craft.Recorded.Stage(Craft.Here());
		Require(Craft.Time.Returning && Craft.Recorded.Best.Complete(),"retry after brake, last run ready");
		Craft.Input={};
		const auto& G=Course.Rings[0];
		const Vec3d Mark=G.CenterM-G.Forward*(G.HalfWidthM*3.15);
		double Time=0.;
		for (; Time<15.; Time+=Dt)
		{
			const Vec3d Gap=Mark-Craft.Position;
			if (length(Gap)<27. && length(Craft.V)<34.) { break; }
			const Vec3d Axis=Craft.ToShip({1.,0.,0.});
			const Vec3d Ask=Craft.ToShip(Gap)*1.06-Craft.V*.28;
			Craft.Input.Stick=Ask*(1./std::max(Course.LimitMps(),length(Ask)/.74));
			Craft.Input.Rates={-std::atan2(Craft.Up.y,Craft.Up.z)*2.3,-Axis.z*2.3,Axis.y*2.3};
			Craft.Move(Course,Dt);
		}
		Require(Time<15. && !Craft.Time.Returning && Craft.Time.Ready(),"reverse thrust behind start");
		Require(Craft.Recorded.Current.Frames()==0,"reverse passage untimed");
		double Shown=0., EaseSec=0., BrakeSec=0.;
		for (int I=0; I<35*Fps && Craft.Time.Next<3; ++I)
		{
			Craft.Input={};
			Craft.AimAt(Course);
			Craft.Input.Stick.x=Craft.Time.Next>=2 ? 1. : .422;
			const auto Approach=ApproachCorner(Course,Craft.Time,Craft.ToWorld(Craft.V),Course.LimitMps());
			if (Craft.Time.Next==2)
			{
				if (Approach.Call==Advice::Ease) { EaseSec+=Dt; }
				if (Approach.Call==Advice::Brake) { BrakeSec+=Dt; }
				if (BrakeSec>0.)
				{
					Craft.Input.Stick.x=.63;
					Craft.Input.Brake=length(Craft.V)>Approach.TargetMps*1.11;
				}
			}
			Pose Echo;
			if (Craft.Recorded.Pilot(Craft.Time,Course,Echo) && length(Echo.PositionM-Craft.Position)>60.) { Shown+=Dt; }
			Craft.Move(Course,Dt);
		}
		std::printf("Retry %s %3dHz. reverse %.2fs, visible %.2fs, ease %.2fs, brake %.2fs, misses %d\n",
			Course.Vacuum ? "orbit" : "air",Fps,Time,Shown,EaseSec,BrakeSec,Craft.Time.Misses);
		Require(Shown>2. && Craft.Time.Next>=3 && Craft.Time.Misses==0,"racing recording through chicane");
		Require(EaseSec>.3 && BrakeSec>0.,"advisory before hard turn");
	}

	double PilotTrial(const int Fps, const bool Vacuum, const bool Mirror)
	{
		const Track Course = Loop(Vacuum, Mirror, Mirror && !Vacuum);
		Pilot Craft;
		Craft.Position = {Vacuum ? -1380. : -860., 0., Vacuum ? 0. : -184.};
		Craft.Air.Density = Vacuum ? 0. : .93;
		Craft.Air.Gravity = Vacuum ? 0. : 9.8;
		Craft.Air.LimitMps = Course.LimitMps();
		Craft.Wind = Vacuum ? Vec3d() : Vec3d(-5., 11., 1.);
		Craft.Time.Stage(Course, Craft.Position);
		Craft.Recorded.Stage(Craft.Here());
		for (int I = 1; I < 120*Fps && !Craft.Time.Complete(); ++I)
		{
			Craft.Step(Course, 1./Fps);
		}
		std::printf("Pilot  %s %d Hz, %.2fs, %d gates, %d aligned, %d miss, split %+.2fs\n",
			Vacuum ? "vacuum" : "air", Fps, Craft.Time.Score(), Craft.Time.Next, Craft.Time.Matched,
			Craft.Time.Misses, Craft.Time.SplitSec);
		Require(Craft.Time.Complete() && Craft.Time.Misses == 0, "Wyvern can clear all gates under normal controls");
		Require(Craft.Time.Matched >= 11, "bank and centre matches achievable with mouse and roll");
		Require(Craft.Time.Medal() >= 2, "clean lap earns silver or gold");
		const double Result=Craft.Time.Score();
		FlyAgain(Course,Craft,Fps);
		return Result;
	}

	void PilotTrials()
	{
		for (const bool Vacuum : {false, true})
		{
			for (const bool Mirror : {false, true})
			{
				const double Slow = PilotTrial(20, Vacuum, Mirror);
				const double Fast = PilotTrial(144, Vacuum, Mirror);
				Require(std::abs(Slow - Fast) < 2.5, "comparable scores across frame rates");
			}
		}
	}

	void GuideTrials()
	{
		Visor View{10.,20.,490.,380.};
		double From,To;
		Require(!View.Clip(32.,405.,485.,399.,From,To),"trail below cockpit hidden");
		Require(View.Clip(25.,200.,25.,560.,From,To) && From==0. && To==.5,"clip panel near edge");
		Require(View.Clip(190.,560.,190.,200.,From,To) && From==.5 && To==1.,"reverse stroke");
		Require(View.Clip(-470.,160.,970.,160.,From,To) && std::abs(From-1./3.)<.0001 && std::abs(To-2./3.)<.0001,"stroke spans both edges");
		for (const bool High : {false,true})
		{
			const auto Route = Loop(High);
			for (const auto& G : Route.Rings)
			{
				const Vec3d Here = G.CenterM-G.Forward*195.;
				const auto Good = G.Read(Here,G.Forward*130.,G.Right,G.Up);
				Require(Good.OnMark() && std::abs(Good.Seconds-1.5)<.0001,"centred approach");
				const auto Early = G.Read(Here,G.Forward*42.,G.Right,G.Up);
				Require(!Early.Aiming(),"long forecast suppressed");
				const auto Behind = G.Read(Here,G.Forward*-71.,G.Right,G.Up);
				Require(!Behind.Aiming() && !Behind.OnMark(),"receding plane");
				const auto Drift = G.Read(Here,G.Forward*195.+G.Right*G.HalfWidthM*.72,G.Right,G.Up);
				Require(Drift.Aiming() && !Drift.OnMark() && std::abs(Drift.Radius-.72)<.0001,"drift projects into outer ring");
				const auto Right = G.Read(Here,G.Forward*130.,G.Up,G.Right*-1.);
				Require(Right.RollRad>1.55 && !Right.OnMark(),"roll to starboard");
				const auto Left = G.Read(Here,G.Forward*130.,G.Up*-1.,G.Right);
				Require(Left.RollRad < -1.55 && !Left.OnMark(),"roll to port");
			}
		}
	}
}

int main()
{
	GuideTrials();
	LayoutTrials();
	TimingTrials();
	PaceTrials();
	PilotTrials();
	std::printf("PASS  %d course checks\n", Checks);
}
