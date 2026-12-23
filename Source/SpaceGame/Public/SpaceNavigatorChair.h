#pragma once

#include "SpacePilotChair.h"

// Port navigator. All geometry is ship-local, metres and degrees. Reuse
// the retargeted sit and rise take, with its root travel clipped to the
// centre aisle of the smaller port station. No input drives either helm.
namespace wyvern::navigator
{
	constexpr double SeatX = 5.55, SeatY = -.76, Travel = .109;
	constexpr double Swing = 73.;
	constexpr double Stand = .839;
	// The passenger's seat has no recline. Hips stay where its take puts them.
	constexpr double Forward = chair::BenchForward - chair::SeatedForward;
	constexpr double Degree = .017453292519943295;
	constexpr double Stow = 90., Deployed = 8.;
	constexpr double SwingSec = 1.14, PanelSec = .71;
	constexpr double Approach = .335;
	constexpr double SitStart = .215;
	constexpr double SeatSec = Approach+1.445-SitStart;
	constexpr double RiseSec = chair::RiseSeconds-1.74;
	constexpr double BoardSec = SeatSec+SwingSec+PanelSec;
	constexpr double ExitSec = PanelSec+SwingSec+RiseSec;
	enum class Phase { Empty, Held, Opening, Ready, Boarding, Seated, Leaving, Clear, Parking };

	struct Pose
	{
		chair::Pose Seat;
		double Panel = Stow;
		double Aisle = 0.;
		double RootX() const { return Seat.X+Seat.BodyForward*std::cos(Degree*Seat.Yaw); }
		double RootY() const { return Seat.Y+Seat.BodyForward*std::sin(Degree*Seat.Yaw); }
		bool Riser = false;
		bool Rider = false;
	};

	inline Pose Sample(Phase Current, double Seconds, double Initial = 1.)
	{
		using chair::Ease;
		Pose P;
		auto& Q = P.Seat;
		P.Rider = Current==Phase::Boarding || Current==Phase::Seated || Current==Phase::Leaving;
		P.Riser = Current==Phase::Leaving || Current==Phase::Clear;
		// Move the monitor out of the footwell before turning, then
		// translate on the last tenth to clear the outer pressure liner.
		Q.BodyForward+=Forward*Q.Sitting;
		double Clock = 0.;
		double Panel = 0.;
		if (Current==Phase::Seated) { Panel=1.; }
		else if (Current==Phase::Opening) { Clock=Seconds/SwingSec; }
		else if (Current==Phase::Parking) { Clock=Initial-Seconds/SwingSec; }
		else if (Current==Phase::Boarding)
		{
			Clock=1.-(Seconds-SeatSec)/SwingSec;
			Panel=Ease(SeatSec+SwingSec,BoardSec,Seconds);
			const double Cut=Seconds<Approach ? SitStart*Seconds/Approach : Seconds-Approach+SitStart;
			Q=chair::Sample(Cut,false);
			Q.BodyForward+=Forward*Q.Sitting;
			const double Align=Ease(0.,Approach,Seconds);
			Q.BodyYaw=(Swing+Q.BodyYaw-Q.Yaw)*Align;
			Q.BodyForward=Stand+(Q.BodyForward-Stand)*Ease(0.,Approach+.076,Seconds);
			Q.BodyForward=std::min(Stand,Q.BodyForward);
			Q.EyeYaw=Q.BodyYaw;
		}
		else if (P.Riser)
		{
			if (Current==Phase::Clear) { Seconds=ExitSec; }
			Panel=1.-Ease(0.,PanelSec,Seconds);
			Clock=(Seconds-PanelSec)/SwingSec;
			const double Rise=std::max(0.,Seconds-PanelSec-SwingSec);
			Q=chair::Sample(1.74+Rise,true);
			Q.BodyForward+=Forward*Q.Sitting;
			Q.BodyYaw=Swing+108.*Ease(.69*RiseSec,RiseSec,Rise);
			Q.EyeYaw=Q.BodyYaw;
		}
		else if (Current==Phase::Ready) { Clock=1.; }

		P.Panel=Stow+(Deployed-Stow)*Panel;
		P.Aisle=std::clamp(Clock,0.,1.);
		Q.Drive=std::max(chair::Pulse(0.,.33,P.Aisle),.84*chair::Pulse(.22,1.,P.Aisle));
		Q.X=SeatX;
		Q.Y=SeatY+Travel*Ease(0.,.33,P.Aisle);
		Q.Yaw=Swing*Ease(.22,1.,P.Aisle);
		if (!P.Rider || Q.Sitting>=1.) { Q.BodyYaw=Q.EyeYaw=Q.Yaw; }
		if (Current==Phase::Ready || Current==Phase::Clear)
		{
			Q.BodyForward=Stand;
			Q.BodyYaw=Current==Phase::Ready ? 0. : 181.;
			Q.Sitting=Q.Tucked=Q.Hands=0.;
		}
		Q.Pedals=Q.Grasp[0]=Q.Grasp[1]=0.;
		return P;
	}

	// The ship owns the reservation in its smart-object registry. Never
	// let a second person complete, cancel or inherit someone else's move.
	class Chair
	{
	public:
		int Person() const { return Who; }
		Phase State() const { return At; }
		Pose Read() const { return Sample(At,Elapsed,From); }
		bool InAisle() const { return At!=Phase::Empty && At!=Phase::Held && At!=Phase::Seated; }
		bool Reserved(int Id) const { return Id>=0 && Id==Who; }
		bool Ready(int Id) const { return Reserved(Id) && (At==Phase::Ready || At==Phase::Clear); }
		bool Seated(int Id) const { return Reserved(Id) && At==Phase::Seated; }
		bool Reserve(int Id,bool Hold=false)
		{
			if (Id<0 || At!=Phase::Empty) { return false; }
			Who=Id;
			return Set(Hold ? Phase::Held : Phase::Opening);
		}
		bool Approach(int Id)
		{
			if (!Reserved(Id)) { return false; }
			return At==Phase::Held ? Set(Phase::Opening) : At==Phase::Opening || At==Phase::Ready;
		}
		bool Board(int Id) { return Reserved(Id) && At==Phase::Ready && Set(Phase::Boarding); }
		bool StandUp(int Id) { return Seated(Id) && Set(Phase::Leaving); }
		bool Release(int Id)
		{
			if (!Reserved(Id) || Read().Rider) { return false; }
			Who=-1;
			From=Read().Aisle;
			return Set(From>0. ? Phase::Parking : Phase::Empty);
		}
		void Reset() { *this=Chair{}; }
		void Tick(double Dt)
		{
			if (!std::isfinite(Dt) || Dt<=0.) { return; }
			Elapsed+=std::min(.083333333333333,Dt);
			switch (At)
			{
				case Phase::Opening: if (Elapsed>=SwingSec) { Set(Phase::Ready); } break;
				case Phase::Boarding: if (Elapsed>=BoardSec) { Set(Phase::Seated); } break;
				case Phase::Leaving: if (Elapsed>=ExitSec) { Set(Phase::Clear); } break;
				case Phase::Parking: if (Elapsed>=From*SwingSec) { Set(Phase::Empty); } break;
				default: Elapsed=0.; break;
			}
		}
	private:
		bool Set(Phase Next) { At=Next; Elapsed=0.; return true; }
		Phase At = Phase::Empty;
		int Who = -1;
		double Elapsed = 0., From = 1.;
	};

	// Looking over the left shoulder. Begin to turn the shoulders after
	// reading the outboard controls. Orbit round the eye's neck pivot
	// and shift clear of the pilot's headrest and P02's raised tablet.
	constexpr double AimYaw = -147.*Degree;
	constexpr double AimPitch = -10.*Degree;
	constexpr double Limit = -161.*Degree;
	struct Glance
	{
		double X, Y, Z;
		double Amount;
	};

	inline Glance OffsetCm(double Yaw)
	{
		const double T=chair::Ease(1.05,2.39,-Yaw);
		if (T<=0.) { return {}; }
		return {(17.2*(std::cos(Yaw)-1.)-4.9)*T,(10.8*std::sin(Yaw)-17.9)*T,9.9*T,T};
	}

	struct Recenter
	{
		double StartYaw = 0., StartPitch = 0., Time = 0., Duration = 0.;
		bool Held = false;
		void Cancel() { *this={}; }
		void Turn(double& Yaw,double& Pitch,double Dt)
		{
			if (!Held)
			{
				Held=true;
				StartYaw=Yaw;
				StartPitch=Pitch;
				Time=0.;
				Duration=.19+.207*std::hypot(AimYaw-Yaw,AimPitch-Pitch);
			}
			Time=std::min(Duration,Time+std::clamp(Dt,0.,1./12.));
			const double Right=chair::Ease(0.,Duration,Time);
			Yaw=StartYaw+(AimYaw-StartYaw)*Right;
			Pitch=StartPitch+(AimPitch-StartPitch)*Right;
		}
		bool Step(double& Yaw,double& Pitch,double Dt)
		{
			if (Held || Duration<=0.)
			{
				if (!Held && Yaw>=-1.45) { return false; }
				Held=false;
				Time=0.;
				StartYaw=Yaw;
				StartPitch=Pitch;
				Duration=.235+.146*std::hypot(Yaw,Pitch);
			}
			Time+=std::clamp(Dt,0.,1./12.);
			const double Left=1.-chair::Ease(0.,Duration,Time);
			Yaw=StartYaw*Left;
			Pitch=StartPitch*Left;
			if (Left<=0.) { Cancel(); }
			return true;
		}
	};
}

