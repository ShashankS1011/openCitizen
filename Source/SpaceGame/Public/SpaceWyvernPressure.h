#pragma once

#include "SpaceAtmosphericEntry.h"

#include <algorithm>
#include <cmath>

// Wyvern cooling circuit. All inputs are local to the airframe, in SI
// units or normalized fractions. This continues to run without any art.
// The two pump modes affect the boost reserve in the ordinary flight solver.
namespace spaceflight::induction
{
	constexpr double GateXM = 4.487;
	constexpr double GateZM = 1.316;
	constexpr double BearingM = .432;
	constexpr double GateDeg = 66.;
	constexpr double RotorXM = 3.979;
	constexpr double RotorYM = 3.786;
	constexpr double RotorOffsetM = .354;
	constexpr double AxleXM = -7.168;
	constexpr double AxleYM = 5.169;
	constexpr double AxleZM = 2.272;
	constexpr double SpanM = 2.633;
	constexpr double FoldDeg = 51.7;
	constexpr double SpreadDeg = 19.8;
	constexpr double PeakRapid = .82;
	constexpr double RadPerDeg = .017453292519943295;

	inline double Unit(double V) { return std::clamp(V,0.,1.); }
	inline double Ramp(double Lo,double Hi,double V) { return entry::Thermal::Ramp(Lo,Hi,V); }
	inline double Smooth(double Current,double Goal,double Seconds,double Rate)
	{
		const double Next = Goal+(Current-Goal)*std::exp(-Seconds*Rate);
		return std::abs(Next-Goal)<.00001 ? Goal : Next;
	}

	struct Command
	{
		double AxialMps = 0.;
		double Demand = 0.;
		double Boost = 0.;
		double Core = 0.;
		double Spool = 0.;
		double RudderRad = 0.;
		double BendRad = 0.;    // turning rate about either transverse axis
		double Humidity = 0.;   // dry worlds are always zero
		double Ice = 0.;
		bool Landed = false;
		bool Docking = false;
		bool Online = false;
		bool InTunnel = false;
		bool Vent = false;
	};

	struct Mechanism
	{
		double Travel = 0.;
		double Target = 0.;
		double Speed = 0.;

		// Cruise at the actuator speed and resolve only the remaining
		// distance exponentially. This makes a constant order reproducible
		// through a sequence of unequal time steps.
		void Move(double Goal,double Rate,double Tau,double Dt)
		{
			Target = Unit(Goal);
			const double Delta = Travel-Target;
			const double D = std::abs(Delta);
			const double Linear = std::clamp(D/Rate-Tau,0.,Dt);
			const double Residual = (D-Linear*Rate)*std::exp((Linear-Dt)/Tau);
			const double Next = Residual<.0001 ? Target : Target+std::copysign(Residual,Delta);
			Speed = Unit(std::abs(Next-Travel)/std::max(.00001,Rate*Dt));
			Travel = Next;
		}
	};

	// The vertical throat grows by the projected height lost as each
	// shutter folds back. Convert flow demand to stroke at the actuator,
	// and read the actual exposed fraction for cooling and instruments.
	inline double Exposed(double Travel)
	{
		constexpr double Angle=GateDeg*RadPerDeg;
		return (1.-std::cos(Angle*Unit(Travel)))/(1.-std::cos(Angle));
	}
	inline double Stroke(double Fraction)
	{
		constexpr double Angle=GateDeg*RadPerDeg;
		return std::acos(1.-Unit(Fraction)*(1.-std::cos(Angle)))/Angle;
	}

	struct Impeller
	{
		double TurnsPerSec = 0.;
		double PhaseRad = 0.;
		// Keep all nine blades below the sampling limit even at 15 Hz.
		static constexpr double FullRate = .68;
		void Step(double Demand,double Dt)
		{
			const double Goal = FullRate*Unit(Demand);
			const double Rate = Goal>TurnsPerSec ? 5.85 : 3.89;
			const double Next = Smooth(TurnsPerSec,Goal,Dt,Rate);
			if (Next>0. || TurnsPerSec>0.)
			{
				// Integral of the first-order spool response. Keep the
				// angle bounded even on interplanetary journeys.
				constexpr double Turn = 360.*RadPerDeg;
				const double Travel = Goal*Dt+(TurnsPerSec-Next)/Rate;
				PhaseRad=std::fmod(PhaseRad+Turn*std::max(.0,Travel),Turn);
			}
			TurnsPerSec=Next;
		}
	};

	// Condensation wraps a loose elliptical pressure front and the
	// cambered upper surface on either side. UVs are independent of
	// world pose. The vertex buffer never needs to change in flight.
	struct Condensation
	{
		Vec3d PositionM;
		double Stream = 0., Across = 0., Side = 0., Crest = 0.;

		static constexpr int Sectors = 48;
		static constexpr int Layers = 13;
		static constexpr int Inside = 14; // station at 2.41 m
		static constexpr int Outside = 36; // station at 10.61 m
		static constexpr int Bands = Outside-Inside;
		static constexpr int Chords = 12;
		static constexpr int Vertices = (Sectors+1)*(Layers+1)+2*(Bands+1)*(Chords+1);
		static constexpr int Triangles = (Sectors*Layers+2*Bands*Chords)*2;

		static Condensation Bow(int Ring, int Sector)
		{
			const double T = static_cast<double>(Ring)/Layers;
			const double U = static_cast<double>(Sector)/Sectors;
			const double Sin = std::sin(U*6.283185307179586);
			const double Cos = std::cos(U*6.283185307179586);
			const double X = 3.68-(5.97+2.86*T)*T-1.42*Sin*Sin;
			const double Y = Sin*(2.34+11.49*T);
			const double Z = 1.31+Cos*(1.18+5.54*T);
			const double Crest = (.54+.46*std::abs(Sin))*Ramp(0.,.12,T)*(1.-Ramp(.81,1.,T));
			return {{X,Y,Z},T,U,0.,Crest};
		}

		static Condensation Wing(int Sign, int Row, int Column)
		{
			const auto& Site = entry::Profile(Inside+Row,true,true);
			const double V = (Site.Beam-2.41)/(10.61-2.41);
			const double T = static_cast<double>(Column)/Chords;
			const double Tip = Ramp(.39,.96,V);
			const double Crown = Ramp(2.32,2.64,Site.Beam)*(1.-Ramp(4.42,6.45,Site.Beam));
			const double X = Site.Front+.186-T*(7.72-1.14*Tip);
			const double Y = Sign*(Site.Beam+T*(.58+.54*Tip));
			const double Rise = Crown*.67*Ramp(.01,.357,T)+(.47+.61*Tip)*std::sin(T*2.09);
			const double Z = Site.Centre+Site.HalfHeight+.09+Rise;
			const double Crest = Ramp(0.,.152,V)*(1.-Ramp(.738,1.,V))*(1.-Ramp(.78,1.,T));
			return {{X,Y,Z},T,V,static_cast<double>(Sign),Crest};
		}
	};

	struct Circuit
	{
		Mechanism Gate;
		Impeller Rotor;
		Mechanism Panel[2];
		double Load = 0.;          // pump demand
		double Coil = 0.;          // retained heat in the exchanger loop
		double Pump = 0.;          // extra fraction of baseline cooling
		double Actuation = 0.;
		double Vacuum = 1.;
		double Mach = 0.;
		double Pulse = 0.;
		double Vapour = 0.;
		double Sheet = 0.;
		bool Rapid = false;
		bool Armed = false;

		double MeanTravel() const { return .5*(Panel[0].Travel+Panel[1].Travel); }
		double AngleRad(int Side) const
		{
			return RadPerDeg*(FoldDeg+(SpreadDeg-FoldDeg)*Panel[Side].Travel);
		}
		double Peak() const { return Rapid ? PeakRapid : 1.; }
		double Recovery() const { return 1.+(Rapid ? Pump : 0.); }
		// Exterior flow length from the moving exhaust lip. The light
		// passes through a further 82 cm sleeve between the iris and lip.
		static constexpr double SleeveCm = 82.;
		double JetLengthCm(double Demand, double Boost) const
		{
			const double Flow = Unit(Demand);
			const double Confined = 43.+450.*Flow+119.*Unit(Boost);
			const double Expansion = 147.*Flow+94.*Unit(Boost)+42.*Coil*Flow;
			return Confined+Vacuum*Expansion+26.*Pulse*Flow;
		}
		void Apply(Environment& Air) const
		{
			Air.MaxBoost = Peak();
			Air.Recharge = Recovery();
		}

		void Tick(double Seconds,const Command& Cmd,const entry::Thermal& Flow)
		{
			const double Dt = std::clamp(Seconds,.0,.25);
			const double Air = Unit(Flow.Density);
			const double Power = Cmd.Online && !Cmd.InTunnel ? Unit(Cmd.Spool) : 0.;
			const bool Flying = Power>.0 && !Cmd.Landed;
			const bool CanSpread = Flying && !Cmd.Docking;
			const double Speed = Flow.AirspeedMps;
			const double Forward = Unit(Cmd.AxialMps/std::max(1.,Speed));
			const double Pressure = Flow.PressureKPa;
			const double Fast = Ramp(215.,890.,Pressure);
			const double AirLock = Ramp(11.,83.,Pressure);
			const double IntakeAir = Ramp(.011,.156,Air);
			const double Heated = Ramp(.025,.701,Flow.Sheath);
			const double Boost = Flying ? Unit(Cmd.Boost) : 0.;
			Vacuum = 1.-Ramp(.003,.171,Air);
			const double Demand = Flying ? Unit(Cmd.Demand) : 0.;
			const double Urgency = Rapid && Flying ? 1. : 0.;
			Load = Smooth(Load,Demand,Dt,Demand>Load ? 6.7 : 3.9);

			// The inlet admits less flow under ram pressure. At very high
			// compression the two doors close completely. The radiator clears
			// the primary fin only when dynamic pressure allows deployment.
			const double Ram = Forward*Ramp(14.,127.,Pressure);
			const double WantAir = Power*IntakeAir*(1.-std::max(Fast,Heated))*(1.-.53*Ram);
			const double WantGate = Stroke(WantAir*Unit(.31+.77*Load+.24*Boost+.31*Urgency));
			Gate.Move(CanSpread ? WantGate : 0.,WantGate>Gate.Travel ? 1.62 : 2.35,.098,Dt);
			const double Area = Exposed(Gate.Travel);
			const double Spin = Unit(.23+.46*Load+.22*Area+.12*Urgency+.16*Boost);
			Rotor.Step(CanSpread ? Power*IntakeAir*(1.-Fast)*(1.-Heated)*Spin : 0.,Dt);

			// Hot plumbing coasts down independently of thrust and continues
			// cooling on the pad. A stopped ship cannot acquire heat through
			// an obsolete throttle value or an idle reserve pump.
			const double Heat = Flying && !Cmd.Vent ? Unit(.43*Demand+.48*Boost+.32*Unit(Cmd.Core)+.16*Heated) : 0.;
			const double CoolRate = !Flying ? .69 : .168+.24*Area+.127*MeanTravel()+.29*Pump;
			Coil = Smooth(Coil,Heat,Dt,Cmd.Vent ? 2.8 : Heat>Coil ? .91 : CoolRate);
			const double Free = (1.-AirLock)*(1.-Heated);
			const double Bias = .124*std::clamp(Cmd.RudderRad*1.42,-1.,1.)*Load;
			for (int Side=0; Side<2; ++Side)
			{
				const double Use = Unit(.13+.32*Load+.62*Coil+.27*Boost+.42*Urgency+(Side ? -Bias : Bias));
				const double Target = CanSpread ? Free*Power*Use*(.09+.91*Vacuum) : 0.;
				auto& Blade = Panel[Side];
				Blade.Move(Target,Target>Blade.Travel ? .91 : 1.39,.142,Dt);
			}
			const double Work = std::max({Gate.Speed,Panel[0].Speed,Panel[1].Speed});
			Actuation = Smooth(Actuation,Work,Dt,Work>Actuation ? 18. : 7.);

			// In RAPID the pilot gives up peak boost and routes that power
			// to the coolant loop. The largest gain comes from easing off
			// between burns while the exchanger still has surface exposed.
			const double Relief = std::max(Area,MeanTravel());
			const double Coast = 1.-Ramp(.12,.77,Load);
			const double Extra = Urgency*Power*(.092+.321*Relief+.116*Coast)*(1.-.37*Heated);
			Pump = Smooth(Pump,Extra,Dt,4.4);

			// A short pressure pulse only on an accelerating crossing. A
			// jump straight into fast travel never arms the threshold.
			const double SoundMps = 302.+38.*std::sqrt(Air)-7.*Unit(Cmd.Ice);
			const bool InAir = !Cmd.Landed && !Cmd.InTunnel && Air>.001 && Speed>1.;
			Mach = InAir ? Speed/SoundMps : 0.;
			const double Bow = Ramp(.55,.93,Forward)*Ramp(.11,.78,Air);
			if (!InAir || Cmd.Docking || Bow<=0.) { Armed=false; }
			else if (Mach<.9) { Armed=true; }
			Pulse = Smooth(Pulse,0.,Dt,6.);
			if (Armed && Mach>=1.)
			{
				Armed=false;
				if (Mach<1.28) { Pulse=Bow; }
			}
			const double Moist = Bow*Unit(Cmd.Humidity)*Ramp(3.,24.,Pressure);
			const double Transonic = Ramp(.75,1.01,Mach)*(1.-Ramp(1.029,1.39,Mach));
			const double BankLoad = Ramp(12.,65.,Speed*std::abs(Cmd.BendRad))*(1.-Ramp(1.05,1.8,Mach));
			const double Veil = Moist*std::max(Transonic,.51*Pulse);
			const double Wing = Moist*std::max(.59*Transonic,BankLoad);
			Vapour = Smooth(Vapour,Veil,Dt,Veil>Vapour ? 15. : 9.);
			Sheet = Smooth(Sheet,Wing,Dt,Wing>Sheet ? 12. : 6.);
			if (!InAir || Cmd.Docking || Mach>2.45)
			{
				Vapour = Sheet = Pulse = 0.;
			}
			else if (Cmd.Humidity<=0.)
			{
				// A dry atmosphere still transmits the pressure wave.
				Vapour = Sheet = 0.;
			}
		}
	};
}
