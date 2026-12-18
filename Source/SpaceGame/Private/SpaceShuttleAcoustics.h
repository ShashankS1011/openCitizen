#pragma once

#include "SpaceShuttleRun.h"
#include "SpaceFlightSound.h"

// The passenger hears the twin ducts through an insulated floor and a
// separate intake above their left shoulder. A pressure visor moves only
// while passing through the atmosphere. The story and fare have no bearing
// on the sounds or sequence of the journey.
namespace Starling
{
	struct CabinEar
	{
		double Speed=0.;     // m/s
		double Height=0.;    // m above the ground berth
		double Shield=0.;
		double Retracted=0.;
		double Right=0.;     // aim relative to the canopy centre
		double Voice=0.;
	};

	inline spaceflight::sound::Mix CabinMix(const Service& Run,const CabinEar& Ear)
	{
		if (Run.Waiting()) { return {}; }
		const double Seconds=Run.Travelling() ? Run.Time : 0.;
		const double Remaining=Run.Travelling() ? Duration-Seconds : 0.;
		const double Moving=Ease(Seconds/3.2)*Ease(Remaining/4.7);
		const double Thrust=Ease((Seconds-2.6)/8.7)*Ease((Remaining-3.2)/8.);
		const double Shift=Ease((Seconds-10.)/6.)*Ease((Remaining-9.)/8.);
		const double Coast=Run.Port==1 ? Seconds : Remaining;
		const double Pump=4.*Run.Gate*(1.-Run.Gate);
		const double Seal=Ease(1.-Run.Gate);
		const double Elevation=std::max(Ear.Height,0.);
		const double Air=Elevation<62800. ? std::exp(-Elevation/7090.) : 0.;
		const double Flow=std::clamp(Ear.Speed,0.,19000.);
		const double Climb=Ease((Flow-44.)/1400.);
		const double Pressure=Air*Flow*Flow;
		const double Wind=Pressure/(Pressure+294000.);
		const double Lift=Moving*Ease((33.-Coast)/10.)*(.54+.27*Thrust);
		const double DoorPan=std::clamp(Ear.Right,-1.,1.);
		const double Shutter=4.*Ear.Shield*(1.-Ear.Shield);
		const double Actuator=4.*Ear.Retracted*(1.-Ear.Retracted);

		spaceflight::sound::Input In;
		In.Cabin=1.;
		In.Flying=Run.Travelling();
		In.Gear=1.-Ear.Retracted;
		In.Power=.76+.16*Moving;
		In.Spool=.048+.102*Seal+.24*Moving+.21*Thrust+.17*Climb;
		In.Load=.08+.19*Moving+.21*Thrust+.16*Shift+.15*Wind;
		In.FlowMps=Flow*.674;
		In.Sheath=Ear.Shield*Wind;
		In.Shutters=std::max(Shutter,Actuator*.62);
		In.Turbulence=Wind*(.65+.18*std::cos(Seconds*.83));
		In.Incidence=.044*Wind;
		In.Density=Air;
		In.Wash=Lift*std::clamp(1.-Elevation/44.,.0,1.)*.29;
		In.Lift[0]=In.Lift[1]=Lift;
		In.Lift[2]=In.Lift[3]=Lift*.89;
		In.Room.Fitted=In.Room.Riding=true;
		In.Room.Supply=1.f;
		In.Room.Intake={.66f,static_cast<float>(-.44+.19*DoorPan)};
		In.Room.Equipment={.21f,static_cast<float>(.49+.17*DoorPan)};
		In.Room.Door={static_cast<float>(.427*Pump),static_cast<float>(DoorPan)};
		In.Room.Opening=static_cast<float>(Run.Gate*.106);
		In.Room.Voice=static_cast<float>(Ear.Voice);
		auto Mix=spaceflight::sound::Resolve(In);
		Mix.Gain*=.557f;
		return Mix;
	}
}
