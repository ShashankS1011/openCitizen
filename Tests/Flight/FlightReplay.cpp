#include "SpaceFlightReplay.h"
#include "SpaceCourseShapes.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight::course;
	using planet::length;

	int Checks=0;

	void Require(bool Condition, const char* Name)
	{
		++Checks;
		if (Condition) { return; }
		std::fprintf(stderr,"Replay failed: %s\n",Name);
		std::exit(1);
	}

	Pose Fly(const Track& Route, double Time)
	{
		const auto& Start=Route.Rings[0];
		if (Time<0. || Time>Route.Time())
		{
			return {Start.CenterM+Start.Forward*((Time<0. ? Time : Time-Route.Time())*Start.VelocityMps),
				Start.Forward,Start.Up};
		}
		auto Sample = Route.At(Time);
		const auto Axis=normalized(Sample.VelocityMps);
		const auto Right=normalized(cross(Vec3d(0.,0.,1.),Axis));
		const auto Up=cross(Axis,Right);
		const double Roll=.6*std::sin(Time*.97);
		return {Sample.PositionM,Axis,Up*std::cos(Roll)+Right*std::sin(Roll)};
	}

	void Follow(const Track& Route, Replay& Take, const int Fps, double Ratio)
	{
		double T=-.19, Worst=0.;
		int Frame=0;
		auto Begin = Fly(Route,T*Ratio);
		Lap Trial;
		Trial.Stage(Route,Begin.PositionM);
		Take.Stage(Begin);
		while (!Trial.Complete() && T<160.)
		{
			const double Dt=(Frame++%143==87) ? .121 : 1./Fps;
			T+=Dt;
			const Pose Here=Fly(Route,T*Ratio);
			const auto Crossed=Trial.Travel(Route,Dt,Here.PositionM,Here.Up,{0.,-6.,.0});
			Take.Tick(Dt,Trial,Crossed,Here);
			Pose Other;
			bool Visible = Take.Pilot(Trial,Route,Other);
			if (Trial.Ready() || Trial.Complete())
			{
				Require(!Visible,"no projection at start or finish");
				continue;
			}
			if (Take.Source==Trace::Pace)
			{
				Require(Visible==(Trial.TimeSec<Route.Time()),"AI visible during the benchmark lap");
				if (Visible) { Require(length(Other.PositionM-Trial.Rival.PositionM)<1.e-5,"live pilot follows simulated track"); }
			}
			else if (Take.Source==Trace::Personal && Trial.TimeSec<Take.Best.Duration)
			{
				Require(Visible,"personal trace present before end");
				Require(std::abs(length(Other.Forward)-1.)<1.e-7 && std::abs(length(Other.Up)-1.)<1.e-7,"extents");
				Require(std::abs(dot(Other.Forward,Other.Up))<1.e-7,"orthogonal frame");
				Require(length(Other.PositionM-Take.Best.Read(Trial.TimeSec).PositionM)<.0001,"time alignment");
			}
		}
		Require(Trial.Complete() && Trial.Misses==0 && Take.Current.Complete(),"completed lap");
		Require(std::abs(Take.Current.Duration-Route.Time()/Ratio)<.002,"sub-frame start and finish");
		Require(length(Take.Current.Read(.0).PositionM-Route.Rings[0].CenterM)<.15,"interpolated timing line");
		Require(length(Take.Current.Read(180.).PositionM-Route.Rings[0].CenterM)<.15,"exact end");
		for (double T0=0.; T0<Take.Current.Duration; T0+=.079)
		{
			const auto Expected=Fly(Route,T0*Ratio);
			const auto Actual=Take.Current.Read(T0);
			Worst=std::max(Worst,length(Actual.PositionM-Expected.PositionM));
		}
		std::printf("%s %3dHz %.2fx. %d poses, %.4fs, worst %.3fm\n", Route.Vacuum ? "upper" : "lower", Fps, Ratio,
			Take.Current.Frames(),Take.Current.Duration,Worst);
		Require(Worst<.45,"maximum playback position error with stalls");
		if (Take.Best.Complete())
		{
			Require(std::abs(Take.Behind(Trial)-(Trial.Score()-Take.Best.Score))<1.e-6,"split compares score to own best");
		}
	}

	void LongDetour()
	{
		Tape History;
		History.Begin({});
		for (int I=1; I<=36000; ++I) { History.Append({Vec3d(5.*I,I,-I)},I*.05); }
		Require(History.Frames()<=Tape::Capacity && History.Interval()>.4,"strict sample bound");
		for (double T=0.; T<1800.; T+=.19)
		{
			Require(length(History.Read(T).PositionM-Vec3d(100.*T,T*20.,-T*20.))<1.e-6,"decimation keeps timing");
		}
		Pose A;
		Pose B;
		B.Forward={-1.,0.,0.};
		Require(length(A.Between(B,.5).Forward)>.999,"opposed attitudes");
	}

	void Projection(const Track& Route)
	{
		const auto Validate=[](const ProjectionMesh& Mesh, const std::size_t Limit)
		{
			const auto& Vertices=Mesh.Vertices;
			const auto& F=Mesh.Faces;
			Require(!Vertices.empty() && F.size()%3==0 && F.size()<=3*Limit,"draw budget");
			for (const auto& V : Vertices)
			{
				Require(length(V.PositionM)<1500. && V.Alpha>=0. && V.Alpha<1. && V.Light>=0.
					&& V.Light<=1. && V.Pulse>=0. && V.Pulse<=1.,"finite geometry and intensities");
			}
			for (int Index : F) { Require(Index>=0 && std::size_t(Index)<Vertices.size(),"triangle index"); }
			for (std::size_t I=0; I<F.size(); I+=3)
			{
				const auto A=Vertices[F[I]].PositionM;
				const auto B=Vertices[F[I+1]].PositionM;
				const auto C=Vertices[F[I+2]].PositionM;
				Require(length(cross(B-A,C-A))>.0001,"non-degenerate surface");
			}
		};
		const auto Ship=DrawPaceShip();
		Validate(Ship,380);
		double Nose=0.,Wing=0.;
		for (const auto& V : Ship.Vertices)
		{
			Nose=std::max(Nose,V.PositionM.x);
			Wing=std::max(Wing,std::abs(V.PositionM.y));
		}
		Require(Nose>12.4 && Nose<12.7 && Wing>11. && Wing<11.6,"projection fits the Wyvern airframe");
		for (int I=0; I<=Legs; ++I)
		{
			const auto Course=DrawBeacons(Route,I);
			Validate(Course,160);
			Require(Ship.Faces.size()+Course.Faces.size()<=500*3,"total projection triangle budget");
			const auto& Gate=Route.Rings[I];
			double Lower=0.;
			for (const auto& V : Course.Vertices)
			{
				Lower=std::min(Lower,dot(V.PositionM,Gate.Forward));
				Require(dot(V.PositionM,Gate.Forward)<-.1*Gate.HalfWidthM ||
					std::abs(dot(V.PositionM,Gate.Right))>.9*Gate.HalfWidthM,"clear timing window");
			}
			Require(Lower<-Gate.HalfWidthM*1.5,"path extends behind the gate");
			if (I==0) { std::printf("Course draws. %zu pace triangles, %zu approach\n",Ship.Faces.size()/3,Course.Faces.size()/3); }
		}
		Require(DrawBeacons(Route,Legs+1).Vertices.empty(),"hide completed course");
	}

	void CornerCues(const Track& Route)
	{
		const auto& G=Route.Rings[3];
		Lap Trial;
		Trial.Next=3;
		const double Speed=G.VelocityMps;
		Trial.LastM=G.CenterM-G.Forward*(Speed*.73);
		auto Call=[&](double Ratio)
		{
			return ApproachCorner(Route,Trial,G.Forward*(Speed*Ratio),Route.LimitMps()).Call;
		};
		Require(Call(1.)==Advice::Continue,"quiet on speed");
		Require(Call(1.19)==Advice::Ease,"ease on approach");
		Require(Call(1.83)==Advice::Brake,"over-speed brake");
		Require(Call(-1.83)==Advice::Continue,"moving away");
		const auto V=G.Forward*(Speed*1.87);
		const auto Full=ApproachCorner(Route,Trial,V,Route.LimitMps(),4.,1.);
		const auto Low=ApproachCorner(Route,Trial,V,Route.LimitMps(),.0,1.);
		const auto Dialled=ApproachCorner(Route,Trial,V,Speed*.8,4.,1.);
		Require(Low.BrakeM>Full.BrakeM,"lower allocation moves warning earlier");
		Require(Dialled.BrakeM>Full.BrakeM && Dialled.TargetMps<Speed,"governor limits recommended speed and reserve");
		Trial.Returning=true;
		Require(Call(1.83)==Advice::Rejoin,"re-entry before braking");
	}
}

int main()
{
	LongDetour();
	for (bool Upper : {false,true})
	{
		Track Route;
		Route.Layout(Upper,Upper);
		Route.ClearLeg(3,10.);
		Route.Build();
		Projection(Route);
		CornerCues(Route);
		Replay Take;
		Take.NextTrace();
		Require(Take.Source==Trace::Off,"unavailable best skipped");
		Take.NextTrace();
		Follow(Route,Take,23,1.);
		Follow(Route,Take,30,.85);
		Require(Take.Source==Trace::Personal && Take.Best.Score<Take.Current.Score,"fastest preserved");
		Follow(Route,Take,144,1.18);
		Require(Take.Source==Trace::Personal && Take.Best.Score>Take.Current.Score,"new personal best");
		Take.NextTrace();
		Take.Stage({});
		Require(Take.Source==Trace::Off && Take.Best.Score<Route.Time(),"disabled preference retained");
		Take.NextAid(); Take.NextAid(); Take.NextAid();
		Require(Take.Aid==Guidance::Coach,"aids cycle");
	}
	std::printf("Replay checks passed: %d\n",Checks);
}

