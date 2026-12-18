#include "SpaceDriveVane.h"
#include "SpaceWyvernPressure.h"

#include <cstdio>
#include <cstdlib>

using namespace spaceflight;
using namespace spaceflight::induction;

namespace
{
	int Checks = 0;
	void Require(bool Good, const char* What)
	{
		++Checks;
		if (!Good) { std::fprintf(stderr,"pressure: %s\n",What); std::abort(); }
	}

	struct Result
	{
		double Speed = 0.;
		double Peak = 0.;
		double Radiator = 0.;
		double Spent = 0.;
		double Regained = 0.;
		double Charge = 0.;
		double Length = 0.;
		double Coil = 0.;
	};

	// Two runs from the same initial state and engine-pip allocation.
	// Drive the boost and coast phases with the production ship solver.
	Result Burn(int Hz, bool Rapid, double Density, bool Decoupled=false)
	{
		Environment Env;
		Env.LimitMps = Density>.1 ? 585. : 4165.;
		Env.Density = Density;
		Env.Agility = 1.05;
		Env.Gravity = 0.;
		State Flight;
		Circuit Loop;
		entry::Thermal Flow;
		Vec3d Speed,Rate;
		Controls Input;
		Loop.Rapid = Rapid;
		Input.Decoupled = Decoupled;
		const double Dt = 1./Hz;
		const int Sub = static_cast<int>(std::ceil(120.*Dt));
		const double StepDt = Dt/Sub;
		Result Out;
		for (int Frame=-Hz; Frame<3*Hz; ++Frame)
		{
			Input.Boost = Frame>=0 && Frame<2*Hz;
			Input.Stick.x = Input.Boost ? 1. : 0.;
			Loop.Apply(Env);
			for (int I=0; I<Sub; ++I)
			{
				const auto Part = Step(StepDt,Env,Input,Flight,Speed,{0.,0.,1.},Rate);
				Rate = Part.Rate;
				Speed = Rotate(Speed,-Part.RotationRad)+Part.DeltaMps;
			}
			Flow.Step(Dt,Env.Density,Speed);
			const auto Fuel = vane::ReadSupply(Flight.AxialLoad,Speed.x,Env.Density,Flight.Boost,1.,false,!Input.Decoupled);
			Command Run;
			Run.Online = true;
			Run.Spool = 1.;
			Run.AxialMps = Speed.x;
			Run.Boost = Fuel.Boost;
			Run.Demand = Fuel.Flow;
			Run.Humidity = 1.;
			Loop.Tick(Dt,Run,Flow);
			Require(Loop.Peak()==(Rapid ? PeakRapid : 1.),"mode selection");
			Require(Loop.Pump>=0. && Loop.Pump<=.52901 && Loop.Coil>=.0 && Loop.Coil<=1.,"pump bounds");
			Require(Flight.Reserve>=0. && Flight.Reserve<=1. && Flight.Boost<=Loop.Peak(),"boost bounds");
			Require(Loop.Rapid || (Env.MaxBoost==1. && Env.Recharge==1.),"automatic mode is stock propulsion");
			if (Frame==2*Hz-1)
			{
				Out.Speed = Speed.x;
				Out.Peak = Flight.Boost;
				Out.Radiator = Loop.MeanTravel();
				Out.Spent = 1.-Flight.Reserve;
				Out.Length = Loop.JetLengthCm(Fuel.Flow,Fuel.Boost)*.01;
				Out.Coil = Loop.Coil;
			}
		}
		Out.Regained = Flight.Reserve-(1.-Out.Spent);
		Out.Charge = Flight.RechargeRate;
		Require(Out.Coil>.43 && Out.Length>4.,"driven heat and flow");
		if (Decoupled && Density<=0.) { Require(std::abs(Speed.x-Out.Speed)<.003,"inertial vacuum coast"); }
		return Out;
	}

	void Throttle(int Hz)
	{
		const auto Auto = Burn(Hz,false,0.);
		const auto Rapid = Burn(Hz,true,0.);
		const auto Dense = Burn(Hz,false,.89);
		const auto Cool = Burn(Hz,true,.89);
		const auto Drift = Burn(Hz,true,0.,true);
		Require(Auto.Peak>.999 && Rapid.Peak>.819 && Rapid.Peak<=.82,"peak limits");
		Require(Auto.Speed>Rapid.Speed*1.06,"measurable orbital tradeoff");
		Require(Auto.Spent>.39 && std::abs(Rapid.Spent-Auto.Spent)<.00001,"identical burn duration");
		Require(std::abs(Auto.Regained-.102)<.00001 && Rapid.Regained>Auto.Regained*1.31,"orbital recharge gain");
		Require(Cool.Regained>Dense.Regained*1.18 && Cool.Charge>Dense.Charge,"atmospheric gain");
		Require(Auto.Radiator>.96 && Dense.Radiator<.10,"cooling medium");
		Require(Auto.Length>Dense.Length+1.42 && Auto.Length<9.4,"visible expansion");
		Require(Drift.Regained>Auto.Regained,"rapid available in drift");
		std::printf("%3d Hz  AUTO / RAPID   v=%.2f/%.2f m/s   coast 1s=%.2f/%.2f%% (air %.2f/%.2f%%)   length=%.2f/%.2f m\n",
			Hz,Auto.Speed,Rapid.Speed,100.*Auto.Regained,100.*Rapid.Regained,100.*Dense.Regained,100.*Cool.Regained,
			Auto.Length,Dense.Length);
	}

	void Actuators()
	{
		double LastOpen=0.;
		for (int I=0; I<=100; ++I)
		{
			const double Open = Exposed(I*.01);
			Require(I==0 || Open>LastOpen,"inlet opens monotonically");
			Require(std::abs(Stroke(Open)-I*.01)<1.e-10,"projected shutter opening");
			LastOpen=Open;
		}
		Require(Exposed(-1.)==0. && Exposed(3.)==1.,"projected throat end stops");
		Mechanism Reference;
		Mechanism Alternate;
		Impeller A, B;
		for (double Goal : {1.,.13,.52,.04,.728,1.,.053,.83,0.})
		{
			const double Rate = Goal>Reference.Travel ? .91 : 1.39;
			for (int I=0; I<16; ++I)
			{
				Reference.Move(Goal,Rate,.142,.125);
				A.Step(Goal,.125);
				for (double Dt : {.033,.016,.012,.025,.039})
				{
					Alternate.Move(Goal,Rate,.142,Dt);
					B.Step(Goal,Dt);
				}
				Require(std::abs(A.TurnsPerSec-B.TurnsPerSec)<.000012,"impeller revs independent of frame rate");
				Require(std::abs(std::sin(A.PhaseRad)-std::sin(B.PhaseRad))<.00011,"spool integral");
				Require(std::abs(Reference.Travel-Alternate.Travel)<.00011,"stable through variable frames");
				Require(Alternate.Speed>=0. && Alternate.Speed<=1.,"actuator speed limit");
			}
		}
		Require(Reference.Travel==0. && Alternate.Travel==0.,"unquantized end stops");
	}

	void Pressure(int Hz)
	{
		const double Dt = 1./Hz;
		Circuit Loop;
		entry::Thermal Flow;
		Command Run;
		Run.Online = true;
		Run.Spool = 1.;
		Run.Demand = .61;
		Run.RudderRad = .91;
		Run.Humidity = .86;
		auto Hold = [&](double Seconds,double Density,double Airspeed)
		{
			for (int I=0; I<static_cast<int>(std::round(Hz*Seconds)); ++I)
			{
				Flow.Step(Dt,Density,{Airspeed,0.,0.});
				Run.AxialMps = Airspeed;
				const auto Previous = Loop;
				Loop.Tick(Dt,Run,Flow);
				Require(Loop.Rotor.TurnsPerSec>=0. && Loop.Rotor.TurnsPerSec<=Impeller::FullRate,"impeller limits");
				Require(Loop.Rotor.PhaseRad>=0. && Loop.Rotor.PhaseRad<6.283186,"bounded impeller state");
				const double GateRate = Loop.Gate.Travel>Previous.Gate.Travel ? 1.62 : 2.35;
				Require(std::abs(Loop.Gate.Travel-Previous.Gate.Travel)<=Dt*GateRate+.00011,"intake slew");
				for (int Side=0; Side<2; ++Side)
				{
					const double P = Loop.Panel[Side].Travel;
					const double Before = Previous.Panel[Side].Travel;
					const double Rate = P>Before ? .91 : 1.39;
					Require(P>=0. && P<=1. && std::abs(P-Before)<=Dt*Rate+.00011,"independent radiator slew");
				}
			}
		};
		Hold(2.,0.,114.);
		Require(Loop.Panel[0].Travel>Loop.Panel[1].Travel+.13,"bias into right turn");
		Run.RudderRad = -.91;
		Hold(2.,0.,114.);
		Require(Loop.Panel[1].Travel>Loop.Panel[0].Travel+.13,"bias into left turn");
		Require(Loop.Gate.Travel==0. && Loop.Mach==0. && Loop.Vapour==0.,"airless world");
		Hold(2.,1.,140.);
		Require(Exposed(Loop.Gate.Travel)>.69 && Loop.MeanTravel()<.056,"inlet takeover");
		Require(Loop.Rotor.TurnsPerSec>.42,"air through both compressors");
		Hold(1.,1.,341.);
		Require(Loop.Vapour>.7 && Loop.Pulse<.013,"sustained transonic");
		Hold(1.,1.,950.);
		Require(Exposed(Loop.Gate.Travel)>.08 && Exposed(Loop.Gate.Travel)<.22,"ram air relief");
		Hold(1.,1.,1250.);
		Require(Loop.Vapour==0. && Loop.Sheet==0. && Exposed(Loop.Gate.Travel)<.063,"compression closes inlet");
		Hold(2.,.12,3900.);
		Require(Loop.Gate.Travel==0. && Loop.MeanTravel()==0. && Flow.Sheath>.87,"hot entry locked");
		Hold(3.,.89,202.);
		Require(Loop.Gate.Travel>.64 && Loop.Armed,"back in air");
		Run.BendRad = .72;
		Hold(1.,.89,196.);
		Require(Loop.Sheet>.69 && Loop.Vapour<.002,"wing root cloud below Mach 1");
		Run.Docking = true;
		Hold(2.,.91,195.);
		Require(Loop.Sheet==0. && Loop.Gate.Travel==0. && Loop.MeanTravel()==0.,"no protrusions on approach");
		Run.Docking = false;
		Run.InTunnel = true;
		Hold(1.,.91,200.);
		Require(Loop.Mach==0. && Loop.Sheet==0. && Loop.Pulse==0.,"travel transition");
		Run.InTunnel = false;
		Run.Demand = Run.Boost = 1.;
		Loop.Rapid = true;
		Hold(5.,0.,1340.);
		Require(Loop.Coil>.87 && Loop.Pump>.35 && Loop.MeanTravel()>.99,"hot circuit");
		Run.Landed = true;
		Hold(1.,1.,120.);
		Require(Loop.Coil>.30 && Loop.Coil<.55 && Loop.MeanTravel()<.041,"residual pad heat");
		Hold(5.,1.,120.);
		Require(Loop.Pump==0. && Loop.Coil<.018 && Loop.Actuation==0. && Loop.MeanTravel()==0. && Loop.Gate.Travel==0.,"pad decay");
		Require(Loop.Rotor.TurnsPerSec==0.,"impeller stopped");
		const double ParkedAngle = Loop.Rotor.PhaseRad;
		Hold(14.,1.,120.);
		Require(Loop.Rotor.PhaseRad==ParkedAngle,"no idle chatter");
		Require(Loop.Coil==0. && Loop.Sheet==0. && Loop.Mach==0. && Loop.Load==0.,"parked equilibrium");
		Run.Landed = false;
		Run.Online = false;
		Hold(1.,0.,104.);
		Require(Loop.Coil==0. && Loop.Recovery()==1. && Loop.MeanTravel()==0.,"power off");
	}

	void Sonic(int Hz)
	{
		const double Dt = 1./Hz;
		for (bool Dry : {true,false})
		{
			Circuit Loop;
			entry::Thermal Flow;
			Command Run;
			Run.Online = true;
			Run.Spool = 1.;
			Run.Humidity = Dry ? 0. : .65;
			Run.BendRad = .4;
			auto Observe = [&](double U)
			{
				Run.AxialMps = 340.*U;
				Flow.Step(Dt,1.,{Run.AxialMps,0.,0.});
				Loop.Tick(Dt,Run,Flow);
				if (Dry) { Require(Loop.Vapour==0. && Loop.Sheet==0.,"no water on dry worlds"); }
			};
			Observe(1.1);
			Require(!Loop.Armed && Loop.Pulse==0.,"no impulse on teleport");
			Observe(.89);
			Require(Loop.Armed,"armed below threshold");
			Observe(1.01);
			Require(Loop.Pulse>.99 && !Loop.Armed,"one pulse");
			for (int I=0; I<Hz*2; ++I) { Observe(I%2 ? .979 : 1.008); }
			Require(Loop.Pulse==0. && !Loop.Armed,"threshold chatter suppressed");
			if (!Dry) { Require(Loop.Vapour>.59,"humid cloud"); }
			Observe(.82);
			Observe(1.36);
			Require(Loop.Pulse==0. && !Loop.Armed,"jump bypasses impulse");
			Observe(-1.04);
			Require(!Loop.Armed,"reverse does not arm");
		}
	}

	// A closed-loop speed capture followed by a turn through a crosswind.
	// Include one-frame command latency and a hitch on a shutter frame.
	void Pass(int Hz,double GapM,double Wind,bool Delayed)
	{
		const double FrameTime = 1./Hz;
		State Pilot;
		Environment Env;
		Env.Gravity = 9.65;
		Env.Agility = 1.05;
		Env.Turbulence = .24;
		Circuit Loop;
		entry::Thermal Edge;
		Controls Previous;
		Vec3d Up(0.,0.,1.), Rate, Speed, Draft(Wind,.24*Wind,0.);
		double LastDt = FrameTime;
		double PeakSpeed = 0., Pulse = 0., Veil = 0., Wing = 0., Bank = 0., Gate = 0.;
		double AslM = 1995.;
		int Crossings = 0;
		for (int Leg=1; Leg<=3; ++Leg)
		{
			const double End = Leg==1 ? 5.24 : Leg==2 ? 4.56 : 4.94;
			for (double T=0.; T<End;)
			{
				const double F = Delayed && T>.96 && T<.96+FrameTime ? .147 : FrameTime;
				const double Dt = MotionSeconds(F);
				Env.GroundGapM = GapM + AslM - 1995.;
				Env.LimitMps = 1.0413*(25.+.35*Env.GroundGapM);
				Env.Density = RelativeDensity(1.,AslM,24000.);
				Loop.Apply(Env);
				const double V = planet::length(Speed);
				const double Pitch = std::asin(Up.x);
				Controls Input;
				if (Leg==2 && T>.52)
				{
					Input.Rates.y = (Pitch-.033)*2.04;
					Input.Stick.x = T>2.84 || Loop.Mach<.7 ? 1. :
						std::clamp((V+486.*(1.047-Loop.Mach))/Env.LimitMps,.06,1.);
				}
				if (Leg==3)
				{
					Input.Brake = T<1. && V>298.;
					Input.Stick.x = Input.Brake ? 0. : std::clamp(257./Env.LimitMps,.15,.94);
					Input.Rates.y = (Pitch-.055)*2.05;
					Input.Rates.z = T>.55 && T<4.71 ? .529 : 0.;
				}
				if (Delayed)
				{
					std::swap(Input,Previous);
					Input.Rates = Input.Rates*(LastDt/F);
					LastDt = F;
				}
				const int N = static_cast<int>(std::ceil(Dt*120.));
				const double StepDt = Dt/N;
				for (int I=0; I<N; ++I)
				{
					Env.WindMps = Draft;
					const auto Imp = Step(StepDt,Env,Input,Pilot,Speed,Up,Rate);
					Rate = Imp.Rate;
					Draft = Rotate(Draft,-Imp.RotationRad);
					Up = Rotate(Up,-Imp.RotationRad);
					Speed = Rotate(Speed,-Imp.RotationRad)+Imp.DeltaMps;
					AslM += StepDt*planet::dot(Up,Speed);
				}
				Edge.Step(Dt,Env.Density,Speed-Draft);
				const auto Thrust = vane::ReadSupply(Pilot.AxialLoad,Speed.x,Env.Density,Pilot.Boost,1.,Pilot.Braking,true);
				Command Cmd;
				Cmd.Online = true;
				Cmd.Spool = 1.;
				Cmd.Demand = Thrust.Flow;
				Cmd.AxialMps = Speed.x-Draft.x;
				Cmd.RudderRad = Rate.z;
				Cmd.BendRad = std::hypot(Rate.y,Rate.z);
				Cmd.Humidity = .54;
				const double LastPulse = Loop.Pulse;
				Loop.Tick(Dt,Cmd,Edge);
				if (Loop.Pulse>LastPulse) { ++Crossings; }
				if (Leg==2)
				{
					PeakSpeed = std::max(PeakSpeed,Edge.AirspeedMps);
					Pulse = std::max(Pulse,Loop.Pulse);
					Veil = std::max(Veil,Loop.Vapour);
					Gate = std::max(Gate,Loop.Gate.Travel);
				}
				if (Leg==3 && Loop.Mach<.91)
				{
					Wing = std::max(Wing,Loop.Sheet);
					Bank = std::max(Bank,std::abs(std::atan2(Up.y,Up.z)));
				}
				T += F;
			}
			if (Leg==1) { Require(Loop.Gate.Travel>.47 && Loop.MeanTravel()<.13,"air idle"); }
		}
		Require(Pulse>.31 && PeakSpeed>373. && Crossings==1,"one audible accelerating pass");
		Require(Veil>.2 && Gate>.5,"measurable pressure cloud and gate response");
		Require(Wing>.15 && Bank>.384,"subsonic turn with wing vapour");
	}

	void Geometry()
	{
		using C = Condensation;
		const auto Tile = [](const C& A,const C& B,const C& D,const C& E)
		{
			const auto AB = B.PositionM-A.PositionM;
			const auto AD = D.PositionM-A.PositionM;
			const auto DE = E.PositionM-D.PositionM;
			const auto BE = E.PositionM-B.PositionM;
			Require(planet::length(planet::cross(AB,AD))>.0001 && planet::length(planet::cross(DE,BE))>.0001,"nonzero area");
			Require(A.PositionM.x<=3.68 || std::abs(A.PositionM.y)>=2.41,"no cockpit crossing");
			Require(A.Crest>=0. && A.Crest<=1. && A.Stream>=0. && A.Stream<=1.,"bounded gradients");
		};
		for (int U=0; U<C::Layers; ++U)
		{
			Require(planet::length(C::Bow(U,0).PositionM-C::Bow(U,C::Sectors).PositionM)<.00001,"closed pressure seam");
			for (int V=0; V<C::Sectors; ++V)
			{
				Tile(C::Bow(U,V),C::Bow(U+1,V),C::Bow(U,V+1),C::Bow(U+1,V+1));
			}
		}
		for (int S : {-1,1})
		for (int U=0; U<C::Bands; ++U)
		for (int V=0; V<C::Chords; ++V)
		{
			Tile(C::Wing(S,U,V),C::Wing(S,U+1,V),C::Wing(S,U,V+1),C::Wing(S,U+1,V+1));
		}
		Require(C::Vertices<1300 && C::Triangles<=2400,"fixed vertex and draw budget");
	}
}

int main()
{
	Actuators();
	Geometry();
	for (int Hz : {15,24,30,47,60,90,120,144,240})
	{
		Throttle(Hz);
		Pressure(Hz);
		Sonic(Hz);
		for (double Gap : {1190.,1710.,1990.})
		for (double Wind : {-14.,0.,14.})
		for (bool Late : {false,true}) { Pass(Hz,Gap,Wind,Late); }
	}
	std::printf("Pressure circuit %d checks passed\n",Checks);
}
