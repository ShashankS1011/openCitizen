#pragma once

// A slip reserves water, not time. There is no travel timer. Only the
// running tap uses elapsed seconds. T is a monotonic, unpaused clock.
#include <algorithm>
#include <cmath>

namespace Rain
{
	enum class EStep { Ready, Issued, Drawing, Measured, Sealed, Delivered };
	enum class EEvent { None, Issue, Click, Start, Mismatch, Short, Spill, Level, Seal, Hand, Tea, Return };
	enum class EPost : int { Clerk, Weaver, Potter, Server, Other };
	enum class EUse : int
	{
		None, Orders, Dial, Indigo, Kiln, Garden, Press, Book, Loom, Weigh, Tea, WindPress, Wheel, Return
	};

	struct Order
	{
		int Outlet = 0;
		int Measures = 3;
		constexpr EPost Recipient() const { return static_cast<EPost>(Outlet+1); }
		constexpr bool Valid() const { return 0<=Outlet && Outlet<3 && 2<=Measures && Measures<=4; }
		constexpr bool operator==(const Order&) const = default;
	};
	inline constexpr double Pitch=.226;
	inline constexpr double Window=.43;
	inline constexpr double TurnDuration=.402;
	inline constexpr double DrainDuration=.71;
	inline constexpr double Rest=83.;
	inline constexpr double Capacity=5.71;
	inline constexpr double Flow(int Outlet) { return .648+Outlet*.072; }

	inline Order Shift(int Day,double Hours)
	{
		const int Bell=std::isfinite(Hours) ? static_cast<int>(std::floor(std::clamp(Hours,0.,23.99999)/8.)) : 0;
		const int Offset=(Day%9+9)%9;
		return {(Bell+Offset)%3,2+((Offset/3+2*Bell)%3)};
	}

	inline double Curve(double T)
	{
		T=std::clamp(T,0.,1.);
		return T*T*(3.-2.*T);
	}

	struct Meter
	{
		EStep Step=EStep::Ready;
		Order Ticket;
		int Dial=0;
		int LastPaid=-1;
		int LastDay=0;
		int Served=0;
		int Errors=0;
		double TurnAt=-1.;
		double FlowAt=-1.;
		double ShutAt=-1.;
		double Level=0.;
		double WetAt=-1.;
		double WetLevel=0.;
		double PressAt=-1.;
		double NextAt=0.;
		double LastT=0.;
		bool Active() const { return Step!=EStep::Ready; }
		bool Opening() const { return Step==EStep::Drawing; }
		bool Ready(double T) const { return !Active() && T>=NextAt && T>=LastT && std::isfinite(T); }
		bool Selected() const { return Step==EStep::Issued && Ticket.Outlet==Dial; }
		bool Settled(double T) const { return T>=TurnAt+TurnDuration && T>=WetAt+DrainDuration; }
		bool HasWater() const { return Step==EStep::Measured || Step==EStep::Sealed; }
		bool CanClose() const { return Opening() && std::abs(Level-Ticket.Measures)<=Window+1.e-8; }
		double Cooldown(double T) const { return std::max(0.,NextAt-T); }
		Order Quote(int Day,double Hours) const
		{
			if (Active()) { return Ticket; }
			Order Current=Shift(Day,Hours);
			// A second visit has a different destination even within one
			// shift. The next day's work still begins with the local clock.
			if (LastPaid>=0 && LastDay==Day)
			{
				Current.Outlet=(LastPaid+1)%3;
				Current.Measures=2+(Current.Measures+Served)%3;
			}
			return Current;
		}
		EEvent Issue(double T,Order For)
		{
			if (!Ready(T) || !For.Valid()) { return EEvent::None; }
			LastT=T;
			Ticket=For;
			Step=EStep::Issued;
			Errors=0;
			Level=0.;
			return EEvent::Issue;
		}
		EEvent Turn(double T)
		{
			if (!std::isfinite(T) || T<LastT || (Step!=EStep::Issued && Step!=EStep::Ready) ||
				!Settled(T)) { return EEvent::None; }
			LastT=T;
			Dial=(Dial+1)%3;
			TurnAt=T;
			return EEvent::Click;
		}
		EEvent Drain(double T,EEvent Why)
		{
			ShutAt=T;
			WetLevel=Level;
			WetAt=T;
			Level=0.;
			Step=EStep::Issued;
			++Errors;
			return Why;
		}
		EEvent Advance(double T)
		{
			if (!std::isfinite(T) || T<LastT) { return EEvent::None; }
			LastT=T;
			if (!Opening()) { return EEvent::None; }
			Level=std::min(Capacity,(T-FlowAt)*Flow(Ticket.Outlet));
			return Level>=Capacity ? Drain(T,EEvent::Spill) : EEvent::None;
		}
		EEvent Tap(double T,int Outlet)
		{
			if (!std::isfinite(T) || T<LastT || Outlet<0 || Outlet>2) { return EEvent::None; }
			const EEvent Pending=Advance(T);
			if (Pending!=EEvent::None) { return Pending; }
			if (Opening())
			{
				if (Outlet!=Ticket.Outlet) { return EEvent::Mismatch; }
				if (!CanClose()) { return Drain(T,Level<Ticket.Measures ? EEvent::Short : EEvent::Spill); }
				ShutAt=T;
				Step=EStep::Measured;
				return EEvent::Level;
			}
			if (Step!=EStep::Issued || !Settled(T)) { return EEvent::None; }
			if (Outlet!=Ticket.Outlet || !Selected()) { return EEvent::Mismatch; }
			FlowAt=T;
			Level=0.;
			Step=EStep::Drawing;
			return EEvent::Start;
		}
		EEvent Press(double T)
		{
			if (Step!=EStep::Measured || !std::isfinite(T) || T<LastT) { return EEvent::None; }
			Step=EStep::Sealed;
			PressAt=LastT=T;
			return EEvent::Seal;
		}
		EEvent Deliver(double T,EPost To)
		{
			if (Step!=EStep::Sealed || To!=Ticket.Recipient() || !std::isfinite(T) || T<LastT)
			{
				return EEvent::None;
			}
			Step=EStep::Delivered;
			LastT=T;
			WetAt=T;
			WetLevel=Level;
			Level=0.;
			return EEvent::Hand;
		}
		// Call only after a real physical handoff has been accepted.
		EEvent Collect(double T,bool Received,int Day)
		{
			if (!Received || Step!=EStep::Delivered || !std::isfinite(T) || T<LastT) { return EEvent::None; }
			++Served;
			LastPaid=Ticket.Outlet;
			LastDay=Day;
			NextAt=T+Rest;
			LastT=T;
			Step=EStep::Ready;
			return EEvent::Tea;
		}
		EEvent Cancel()
		{
			const bool WasActive=Active();
			Step=EStep::Ready;
			Level=WetLevel=0.;
			PressAt=FlowAt=WetAt=ShutAt=-1.;
			return WasActive ? EEvent::Return : EEvent::None;
		}
		double Gauge(int Outlet,double T) const
		{
			if (Outlet!=Ticket.Outlet) { return .0; }
			if (HasWater() || Opening()) { return Level; }
			return WetLevel*(1.-Curve((T-WetAt)/DrainDuration));
		}
		double Pointer(double T) const
		{
			// The last step turns forward across 360 degrees.
			return 120.*(Dial-1.+Curve((T-TurnAt)/TurnDuration));
		}
		double Valve(int Outlet,double T) const
		{
			if (Outlet!=Ticket.Outlet || FlowAt<0.) { return 0.; }
			const double Open=Curve((T-FlowAt)/.21);
			return Opening() ? Open : Curve((ShutAt-FlowAt)/.21)*(1.-Curve((T-ShutAt)/.204));
		}
		double Stamp(double T) const
		{
			const double D=T-PressAt;
			return D<.32 ? Curve(D/.32) : 1.-Curve((D-.34)/.462);
		}
	};
}

