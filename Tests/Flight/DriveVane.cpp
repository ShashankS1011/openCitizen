#include "SpaceDriveVane.h"
#include "SpaceFlightModel.h"

#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight::vane;

	void Require(bool Test, const char* Name)
	{
		if (!Test)
		{
			std::fprintf(stderr, "Drive vane check failed: %s\n", Name);
			std::abort();
		}
	}

	void Check(const Bank& Jet)
	{
		Require(Jet.Position >= 0. && Jet.Position <= 1., "hinge stroke");
		Require(Jet.Level >= 0. && Jet.Level <= 1., "pressure bounds");
		Require(Jet.PointerM() >= InnerMarkM && Jet.PointerM() <= InnerMarkM + DialTravelM, "cursor on scale");
		Require(Jet.MouthXM() < -10.9 && Jet.MouthXM() > -11.05, "plume starts inside collar");
		Require(Jet.RadiusM()/Jet.Aspect() < Jet.GapM(), "plume narrower than the physical opening");
		Require(Jet.Aspect() > 1. && Jet.Aspect() < 1.9, "aperture aspect");
	}

	void Step(Banks& Engines, const Command& Pilot, int Hz, int Frames)
	{
		for (int Frame=0; Frame<Frames; ++Frame)
		{
			Engines.Tick(1./Hz,Pilot);
			for (const auto& Jet : Engines.Jets) { Check(Jet); }
		}
	}

	void Timing()
	{
		for (double Target : {.029,.4,.99})
		{
			for (double Start : {0.,.244,1.})
			{
				for (double Dt : {.007,.048,.124,.277})
				{
					Bank Single, Many;
					Single.Position = Many.Position = Start;
					Single.Step(Dt,Target);
					for (int K=0; K<13; ++K) { Many.Step(Dt/13.,Target); }
					Require(std::abs(Many.Position-Single.Position)<1.e-10,"actuator motion through a stall");
					Require(Single.Position>=std::min(Start,Target) && Single.Position<=std::max(Start,Target), "no overshoot");
				}
			}
		}
	}

	void Manifold()
	{
		using namespace spaceflight;
		Environment Space;
		Space.LimitMps = 4000.;
		for (const Vec3d Commanded : {Vec3d(0.,1.,0.),Vec3d(0.,0.,1.),Vec3d(-1.,0.,0.)})
		{
			Controls Input;
			Input.Stick = Commanded;
			Input.Boost = true;
			State Pilot;
			double Total = 0.;
			for (int I=0; I<64; ++I)
			{
				Total = Step(1./120.,Space,Input,Pilot,{},{0.,0.,1.},{}).Load;
			}
			Require(Total>.55 && Pilot.AxialLoad==0.,"lift and reverse manoeuvres use auxiliary drives");
			const auto Output=ReadSupply(Pilot.AxialLoad,0.,0.,Pilot.Boost,1.,false,true);
			Require(Output.Flow<.1 && Output.Boost==0.,"no flare behind a lateral burn");
		}
		Require(ReadSupply(0.,380.,1.,0.,1.,false,false).Flow==0.,"free drift");
		Require(ReadSupply(0.,380.,1.,0.,1.,false,true).Flow>.29,"sustain against drag");
		Require(ReadSupply(0.,380.,0.,0.,1.,false,true).Flow<.08,"vacuum idle");
	}

	void Reversal(int Fps)
	{
		using namespace spaceflight;
		Environment High;
		High.Gravity=7.7;
		High.LimitMps=4000.;
		High.GroundGapM=117000.;
		State Pilot;
		Vec3d V, Up(0.,0.,1.), Rate;
		Banks Gates;
		double Peak = 0., Left = 0., Right = 0.;
		const int Slices = static_cast<int>(std::ceil(120./Fps));
		for (int Frame=0; Frame<13*Fps; ++Frame)
		{
			const double T = static_cast<double>(Frame)/Fps;
			Controls Input;
			Input.Stick.x = T<1.58 || T>10.13 ? 0. : T<7.81 ? .537 : 1.;
			Input.Rates.z = T<3.8 || T>7.93 ? 0. : T<5.79 ? .492 : -.492;
			Input.Boost = T>8.37 && T<9.87;
			Input.Brake = T>10.13;
			for (int K=0; K<Slices; ++K)
			{
				const auto Result = Step(1./(Slices*Fps),High,Input,Pilot,V,Up,Rate);
				Rate = Result.Rate;
				Up = Rotate(Up,-Result.RotationRad);
				V = Rotate(V,-Result.RotationRad)+Result.DeltaMps;
			}
			const auto Feed=ReadSupply(Pilot.AxialLoad,V.x,High.Density,Pilot.Boost,1.,Input.Brake,true);
			Command Load;
			Load.Spool=1.;
			Load.Demand=Feed.Flow;
			Load.Boost=Feed.Boost;
			Load.YawRad=Rate.z;
			Load.Braking=Input.Brake;
			Gates.Tick(1./Fps,Load);
			for (const auto& Jet : Gates.Jets) { Check(Jet); }
			const double P=Gates.Jets[0].Position;
			const double S=Gates.Jets[1].Position;
			Peak=std::max(Peak,std::min(P,S));
			Left=std::max(Left,P-S);
			Right=std::max(Right,S-P);
		}
		std::printf("Matched turn at %d Hz: peak %.3f, signed split +%.3f/-%.3f, brake %.3f\n",
			Fps,Peak,Left,Right,Gates.Jets[0].Position);
		Require(Peak>.81 && Gates.Jets[0].Position<.37,"pressure range in yaw pass");
		Require(Left>.089 && Right>.089,"visible asymmetric pressure into both turns");
	}

	void Sequence(int Fps)
	{
		Banks Rig;
		Command Pilot;
		Pilot.Landed = true;
		Pilot.Spool = 1.;
		Pilot.Density = .999;
		Step(Rig,Pilot,Fps,Fps);
		Require(Rig.Jets[0].Position==0., "closed during boarding");
		Pilot.Ready = true;
		Step(Rig,Pilot,Fps,Fps);
		Require(Rig.Jets[0].Position > .05 && Rig.Jets[0].Level==.0, "idling before launch");
		Pilot.Landed = false;
		Pilot.Demand = .49;
		Step(Rig,Pilot,Fps,Fps);
		const auto Before = Rig.Jets[Port];
		Require(Before.Position>.45 && Before.Position<.53, "half power");
		Pilot.YawRad = .63;
		Step(Rig,Pilot,Fps,Fps);
		Require(Rig.Jets[Port].PointerM() > Rig.Jets[Starboard].PointerM()+.011, "positive yaw opens port vanes");
		Require(std::abs(Rig.Jets[Port].Level+Rig.Jets[Starboard].Level-2.*Pilot.Demand)<1.e-9, "balanced supply");
		Pilot.YawRad = -.41;
		Step(Rig,Pilot,Fps,Fps);
		Require(Rig.Jets[Port].Position < Rig.Jets[Starboard].Position-.18, "yaw reversal");
		Pilot.YawRad = 0.;
		Pilot.Density = 0.;
		Step(Rig,Pilot,Fps,Fps);
		const auto Coast = Rig.Jets[Port];
		Require(Coast.Position>Before.Position+.12, "expansion in vacuum");
		Pilot.Boost = 1.;
		Pilot.Demand = 1.;
		Step(Rig,Pilot,Fps,Fps);
		const auto Full = Rig.Jets[Port];
		Require(Full.Position==1., "fully opened");
		Pilot.Braking = true;
		Step(Rig,Pilot,Fps,Fps);
		Require(Rig.Jets[Port].Position<.24 && Rig.Jets[Port].Level <= .13, "brake unloads drive");
		Pilot.Spool = .0;
		Pilot.Braking = false;
		Step(Rig,Pilot,Fps,Fps*2);
		Require(Rig.Jets[Port].Position==0. && Rig.Jets[Starboard].Level==0., "electrical shutdown");
		if (Fps==60)
		{
			std::printf("Throttle .49, yaw level: %.2f deg in air, %.2f deg in vacuum. Boost aperture %.1f cm\n",
				Before.Position*13.,Coast.Position*13.,Full.GapM()*200.);
		}
	}
}

int main()
{
	Timing();
	Manifold();
	for (int Fps : {12, 20, 24, 30, 60, 144}) { Sequence(Fps); Reversal(Fps); }
	std::puts("Wyvern exhaust and pointers OK");
}

