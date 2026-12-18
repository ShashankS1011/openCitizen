#pragma once

#include "SpaceShuttleCourse.h"

namespace Starling
{
	enum class ERun : unsigned char
	{
		Berth, Seating, Seal, Crossing, Open
	};

	struct Service
	{
		int Port=0;
		ERun Stage=ERun::Berth;
		double Time=0.;
		double Gate=1.;
		unsigned Trips=0;
		bool Reopening=false;
		static constexpr double Settle=1.61;
		static constexpr double Door=1.37;

		bool Enter(int At)
		{
			if (Port!=At || !Waiting()) { return false; }
			Stage=ERun::Seating;
			Time=0.;
			return true;
		}

		bool Waiting() const { return Stage==ERun::Berth; }
		bool Travelling() const { return Stage==ERun::Crossing; }
		bool Locked() const { return !Waiting() && Stage!=ERun::Seating; }
		int Destination() const { return Stage==ERun::Open || Waiting() ? Port : 1-Port; }
		double OpenAt(int At) const { return Port==At && !Travelling() ? Gate : 0.; }
		// An interrupted trip returns to its departure gate. If that
		// actor was unloaded, leave at the other working gate instead.
		int RecoveryGate(bool Highport,bool Meridian) const
		{
			if (Highport && Meridian) { return Port; }
			return Highport ? 0 : Meridian ? 1 : -1;
		}
		double Seconds() const
		{
			switch (Stage)
			{
			case ERun::Seating: return Settle-Time+2.*Door+Duration;
			case ERun::Seal: return Reopening ? Door*(3.-Gate)+.45+Duration : Door*(1.+Gate)+Duration;
			case ERun::Crossing: return Duration-Time+Door;
			case ERun::Open: return Door*(1.-Gate);
			default: return 0.;
			}
		}

		void Rest(int Where)
		{
			Port=Where==1 ? 1 : 0;
			Stage=ERun::Berth;
			Gate=1.;
			Reopening=false;
			Time=0.;
		}

		// The active ticket belongs to this occupant. An empty or abandoned
		// car never commits a crossing. Doors can reopen before dispatch.
		void Advance(double Dt,bool Seated,bool Clear)
		{
			if (Waiting() || !std::isfinite(Dt) || Dt<=0.) { return; }
			if (!Seated) { Rest(Port); return; }
			if (Stage==ERun::Seating)
			{
				Time=std::min(Settle,Time+Dt);
				if (Time>=Settle && Clear) { Stage=ERun::Seal; Time=0.; }
			}
			else if (Stage==ERun::Seal)
			{
				// One interruption commands a complete retraction, even if
				// the obstruction clears before the very next frame.
				Reopening |= !Clear;
				if (Reopening)
				{
					Gate=std::min(1.,Gate+Dt/Door);
					if (Gate>=1.) { Reopening=false; Time=Settle-.45; Stage=ERun::Seating; }
					return;
				}
				Gate=std::max(0.,Gate-Dt/Door);
				if (Gate<=0.) { Stage=ERun::Crossing; Time=0.; }
			}
			else if (Stage==ERun::Crossing)
			{
				Time=std::min(Duration,Time+Dt);
				if (Time>=Duration)
				{
					Port=1-Port;
					Stage=ERun::Open;
					Time=0.;
				}
			}
			else if (Stage==ERun::Open)
			{
				Gate=std::min(1.,Gate+Dt/Door);
				if (Gate>=1.) { Rest(Port); ++Trips; }
			}
		}
	};

	enum class EAction : unsigned char
	{
		Accept, Carry, Deliver, Reply, Present, Completed
	};

	// A flight cover is an envelope carried aboard both services. Its
	// itinerary advances on a completed crossing, never on a visit or a
	// balance change. The optional errand does not gate either direction.
	struct Cover
	{
		enum class EStep : unsigned char { New, Out, Back, Framed };
		EStep Step=EStep::New;
		unsigned Revision=0;
		int Origin=0;
		bool Brought=false;

		bool Done() const { return Step==EStep::Framed; }
		bool Pending() const { return Step==EStep::Out || Step==EStep::Back; }
		int Destination() const { return Step==EStep::Out ? 1-Origin : Origin; }
		bool Marked(int Desk, int Ink) const
		{
			return Done() || (Step!=EStep::New && Ink==Origin)
				|| (Step==EStep::Back && Desk!=Origin);
		}
		EAction At(int Desk) const
		{
			if (Step==EStep::New) { return EAction::Accept; }
			if (Done()) { return EAction::Completed; }
			const bool Here=Brought && Desk==Destination();
			if (Step==EStep::Out) { return Here ? EAction::Deliver : EAction::Carry; }
			return Here ? EAction::Present : EAction::Reply;
		}

		bool Exchange(int Desk,EAction What,unsigned Expected)
		{
			if ((Desk!=0 && Desk!=1) || Revision!=Expected || What!=At(Desk)) { return false; }
			switch (What)
			{
			case EAction::Accept: Origin=Desk; Step=EStep::Out; break;
			case EAction::Deliver: Step=EStep::Back; break;
			case EAction::Present: Step=EStep::Framed; break;
			default: return false;
			}
			++Revision;
			Brought=false;
			return true;
		}
		void Land(int Desk)
		{
			if (Pending() && Desk==Destination() && !Brought) { Brought=true; ++Revision; }
		}
		// Frozen v1 storage. Each pair records the issuing desk. Only
		// completed flights count. No transient seat or actor is saved.
		int Code() const
		{
			switch (Step)
			{
			case EStep::Out: return (Brought ? 3 : 1)+Origin;
			case EStep::Back: return (Brought ? 7 : 5)+Origin;
			case EStep::Framed: return 9+Origin;
			default: return 0;
			}
		}
		void Restore(double Stored)
		{
			const bool Valid=std::isfinite(Stored) && Stored>=1. && Stored<=10. && std::trunc(Stored)==Stored;
			const int Record=Valid ? int(Stored) : 0;
			Step=Record==0 ? EStep::New : Record<=4 ? EStep::Out : Record<=8 ? EStep::Back : EStep::Framed;
			Origin=Valid ? (Record-1)%2 : 0;
			Brought=Record==3 || Record==4 || Record==7 || Record==8;
			++Revision;
		}
		void Lost()
		{
			if (Pending()) { Step=EStep::New; Brought=false; ++Revision; }
		}
	};
}

