#pragma once

#include "SpacePilotChair.h"

// A flight log kept on the port chart reader. The passenger can mark
// changes of flight phase, but never writes to the pilot's controls.
namespace wyvern::navigator
{
	enum class Leg { None, OnBoard, Depart, Air, Vacuum, Entry, Route, Final, Park };
	constexpr double TabU = 746./896., TabV = 456./504.;

	struct Offset { double X, Y, Z; };
	inline Offset WristArcCm(double Reach)
	{
		// Move forward and out from the pad first, clearing the elbow
		// and shoulder. Then come in over the lower edge of the case.
		const double Bend=chair::Ease(.35,.97,Reach);
		const double Weight=4.*Reach*(1.-Reach);
		return {(9.5-6.6*Bend)*Weight,(11.5-8.1*Bend)*Weight,(-6.4+7.6*Bend)*Weight};
	}

	struct Instruments
	{
		bool Seated = false;
		bool Power = false;
		bool Parked = false;
		bool Sealed = false;
		bool Guided = false;
		bool Approach = false;
		bool PilotLooking = false;
		bool Terrain = false;
		bool Watch = false; // one of the crew, there to work it and not along for the ride
		double SpeedMps = 0.;
		double Density = 0.;
		double Sheath = 0.;
	};

	struct Task
	{
		double Reach = 0.;
		double Focus = 0.;
		double Meet = 0.;
		double Confirm = 0.;
		int Marks = 0;
		Leg Logged = Leg::None;
		Leg Current = Leg::None;
		bool Pending() const { return Current!=Leg::None && Current!=Logged; }
	};

	class Duty
	{
	public:
		Task Read() const { return Visible; }
		bool HandClear() const { return Visible.Reach<=0.; }
		double FlyingSeconds() const { return Flying; }
		double PeakMps() const { return Fastest; }
		void Reset() { *this=Duty{}; }

		// True for the frame in which the fingertip hits the target.
		bool Step(double Dt,const Instruments& Input)
		{
			if (!std::isfinite(Dt) || Dt<=0.) { return false; }
			const double T=std::min(Dt,1./12.);
			auto& Out=Visible;
			if (!Input.Seated || !Input.Power || Input.Terrain)
			{
				// Retract before the reader folds. Preserve the log across
				// temporary power losses and avoid reaching during an alert.
				Moving=false;
				Clock=Held=Steady=0.;
				Out.Reach=std::max(0.,Out.Reach-T*3.25);
				Out.Focus=std::max(0.,Out.Focus-T*2.5);
				Out.Meet=std::max(0.,Out.Meet-T*3.);
				Out.Confirm=0.;
			}
			if (!Input.Seated) { return false; }
			if (!Input.Parked)
			{
				Flying+=Dt;
				Fastest=std::max(Fastest,Input.SpeedMps);
			}
			if (!Input.Power || Input.Terrain) { return false; }
			// The transition bands stop repeated sign-offs in thin air
			// and on the cooling tail of a high speed entry.
			if (Input.Density<.0007 || Input.Density>.0023) { Gas=Input.Density>.0023; }
			if (Input.Sheath<.043 || Input.Sheath>.17) { Hot=Input.Sheath>.17; }
			const Leg Next=Input.Parked
				? (Flying>.05 ? Leg::Park : Input.Sealed ? Leg::Depart : Leg::OnBoard)
				: Input.Approach ? Leg::Final : Hot ? Leg::Entry : Input.Guided ? Leg::Route
				: Gas ? Leg::Air : Leg::Vacuum;
			if (Out.Current!=Next)
			{
				Out.Current=Next;
				Steady=0.;
			}
			Steady+=T;
			Held=Input.PilotLooking ? Held+T : 0.;
			Cool=std::max(0.,Cool-T);
			Out.Confirm=std::max(0.,Out.Confirm-1.3*T);
			if (!Moving && !HandClear())
			{
				Out.Reach=std::max(0.,Out.Reach-T*3.25);
				Out.Focus=std::max(0.,Out.Focus-T*2.5);
				return false;
			}
			// On watch the chart is worked every few seconds, a few keys at a time, whether or not the leg has changed.
			Idle=Input.Watch && !Moving ? Idle+T : 0.;
			const bool Due=Input.Watch && Idle>Pause;
			if (!Moving && (Out.Pending() || Due) && Steady>.255 && Cool<=0.)
			{
				Clock=0.;
				Moving=true;
				Taps=Due && !Out.Pending() ? 1+(++Turns*7)%4 : 0;
				Pause=3.4+1.3*((Turns*5)%6);
			}
			bool Pressed=false;
			if (Moving)
			{
				const double Before=Clock;
				Clock+=T;
				constexpr double In=.776, Return=.68;
				const double Contact=.193+.46*Taps;
				Out.Reach=chair::Ease(.125,In,Clock)*(1.-chair::Ease(In+Contact,In+Contact+Return,Clock));
				Out.Focus=chair::Ease(0.,.27,Clock)*(1.-chair::Ease(In+Contact+.27,In+Contact+Return,Clock));
				if (Taps>0 && Clock>In+.10 && Clock<In+Contact)
				{
					// Back a couple of centimetres and down again for each key.
					const double Key=(Clock-In-.10)/.46;
					if (Key<Taps) { const double S=std::sin(3.141592653589793*(Key-std::floor(Key))); Out.Reach-=.055*S*S; }
				}
				if (Before<In && Clock>=In && Out.Pending() && Steady>.16)
				{
					Out.Logged=Out.Current;
					Out.Confirm=1.;
					++Out.Marks;
					Pressed=true;
				}
				if (Clock>=In+Contact+Return)
				{
					Cool=.88;
					Moving=false;
				}
			}
			// Reply to a real glance and then resume scanning. Do not
			// stare for as long as the player's free-look button is held.
			const double Target=chair::Ease(.24,.69,Held)*(1.-chair::Ease(2.52,3.22,Held))*(1.-Out.Focus);
			Out.Meet+=(Target-Out.Meet)*(1.-std::exp(-T*11.));
			return Pressed;
		}

	private:
		Task Visible;
		double Clock=0., Cool=0., Steady=0., Held=0., Flying=0., Fastest=0.;
		double Idle=0., Pause=4.2;
		int Taps=0, Turns=0;
		bool Gas=false, Hot=false, Moving=false;
	};
}
