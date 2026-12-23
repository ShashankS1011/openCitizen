#include "SpaceNavigatorChair.h"
#include "SpaceNavigatorDuty.h"

#include <cstdio>
#include <cstdlib>
#include <limits>

namespace nav = wyvern::navigator;
namespace
{
	int Cases = 0;
	void Check(bool Ok, const char* Detail)
	{
		if (!Ok) { std::fprintf(stderr,"Navigator chair: %s\n",Detail); std::abort(); }
		++Cases;
	}

	double Travel(const nav::Pose& A, const nav::Pose& B)
	{
		return std::hypot(A.RootX()-B.RootX(),A.RootY()-B.RootY());
	}

	void HoldSame(const nav::Pose& A, const nav::Pose& B)
	{
		Check(Travel(A,B)<1.e-6,"continuous position");
		Check(std::abs(A.Seat.BodyYaw-B.Seat.BodyYaw)<1.e-6,"continuous orientation");
		Check(std::abs(A.Seat.Sitting-B.Seat.Sitting)<1.e-6,"continuous pelvis");
		Check(std::abs(A.Panel-B.Panel)<1.e-6,"panel detent");
	}

	void RouteLog(double Dt)
	{
		using nav::Leg;
		nav::Instruments Read;
		nav::Duty Watch;
		Read.Power=Read.Parked=true;
		int Pressed=0;
		int Flying=0;
		double Eye=0.;
		const auto For=[&](double Seconds)
		{
			for (double T=0.; T<Seconds; T+=std::min(Dt,1./12.))
			{
				const auto Before=Watch.Read();
				const bool Hit=Watch.Step(Dt,Read);
				if (Read.Seated && !Read.Parked) { ++Flying; }
				const auto After=Watch.Read();
				Check(After.Reach<=1. && After.Reach>=0.,"limb range");
				Check(std::abs(After.Reach-Before.Reach)<=Dt*3.251,"limb speed");
				Check(!Hit || (After.Reach==1. && After.Focus>.999 && After.Confirm==1.),"press coincides with log");
				Check(!Hit || (Read.Power && Read.Seated && !Read.Terrain),"passive when unsafe or dark");
				Pressed+=Hit ? 1 : 0;
				Check(Pressed==After.Marks,"one tap per event");
				if (After.Reach<.22) { Eye=std::max(Eye,After.Meet); }
			}
		};
		For(2.);
		Check(Watch.HandClear() && !Pressed,"no operator");
		Read.Seated=Read.PilotLooking=true;
		For(2.45);
		Check(Pressed==1 && Watch.Read().Logged==Leg::OnBoard && Eye>.69,"return a pilot glance");
		For(3.);
		Check(Pressed==1 && Watch.Read().Meet<.01,"return to work");
		Read.PilotLooking=false;
		Read.Sealed=true;
		For(3.);
		Check(Pressed==2 && Watch.Read().Logged==Leg::Depart,"seal up");
		Read.Parked=false;
		Read.Density=.96;
		Read.SpeedMps=132.;
		For(3.);
		Check(Pressed==3 && Watch.Read().Logged==Leg::Air,"in the air");
		Read.Density=.0011;
		For(3.);
		Check(Pressed==3 && Watch.Read().Logged==Leg::Air,"atmosphere high-side hysteresis");
		Read.Density=0.;
		Read.SpeedMps=3236.;
		For(3.);
		Check(Pressed==4 && Watch.Read().Logged==Leg::Vacuum,"orbital");
		Read.Density=.0019;
		For(3.);
		Check(Pressed==4 && Watch.Read().Logged==Leg::Vacuum,"atmosphere low-side hysteresis");
		Read.Density=.5;
		Read.Sheath=.72;
		For(3.);
		Check(Pressed==5 && Watch.Read().Logged==Leg::Entry,"entry");
		Read.Guided=true;
		Read.Sheath=.07;
		For(3.);
		Check(Pressed==5 && Watch.Read().Logged==Leg::Entry,"entry takes precedence");
		Read.Sheath=0.;
		Read.SpeedMps=97.;
		For(.78);
		Check(Watch.Read().Reach>.24,"route acknowledgement in progress");
		Read.Terrain=true;
		For(1.2);
		Check(Watch.HandClear() && Pressed==5,"guard during warning");
		Read.Terrain=false;
		For(3.);
		Check(Pressed==6 && Watch.Read().Logged==Leg::Route,"resume on route");
		Read.Approach=true;
		For(3.);
		Check(Pressed==7 && Watch.Read().Logged==Leg::Final,"landing sequence");
		Read.Parked=true;
		Read.Sealed=false;
		Read.SpeedMps=0.;
		For(3.);
		Check(Pressed==8 && Watch.Read().Logged==Leg::Park,"log complete");
		Check(std::abs(Watch.FlyingSeconds()-Flying*Dt)<1.e-9 && Watch.PeakMps()==3236.,"elapsed and peak retained on ground");
		Read.Power=false;
		For(3.);
		Check(Watch.HandClear() && Pressed==8,"cabin preserving log on loss of power");
		for (int K=0; K<48; ++K)
		{
			Watch.Reset();
			Read={};
			Read.Seated=Read.Power=Read.Parked=true;
			Pressed=0;
			For(K*.05);
			Read.Seated=false;
			For(.32);
			Check(Watch.HandClear(),"withdraw to armrest before reader folds");
		}
	}

	void Sweep(nav::Phase At, double Duration)
	{
		auto Prev=nav::Sample(At,0.);
		for (double Time=.001; Time<=Duration+.001; Time+=.001)
		{
			const auto P=nav::Sample(At,Time);
			const auto& Q=P.Seat;
			Check(P.Rider,"body engaged");
			Check(Q.Pedals==0. && Q.Grasp[0]==0. && Q.Grasp[1]==0.,"hands off helm");
			Check(Q.BodyForward>=.14-1.e-9 && Q.BodyForward<=nav::Stand+.00001,"aisle limit");
			Check(P.Panel<=90. && P.Panel>=8.,"visor travel");
			Check(P.Panel>=89.999 || P.Aisle==0.,"visor guards turn");
			Check(P.Aisle>=.999 || Q.Sitting==1.,"occupant seated before swivel");
			Check(Q.Yaw<=73.001 && Q.Yaw>=0.,"runner stops");
			Check(std::abs(Q.Yaw-Prev.Seat.Yaw)<.125,"controlled pivot speed");
			Check(std::abs(Q.BodyYaw-Prev.Seat.BodyYaw)<.48,"controlled body turn");
			Check(Travel(P,Prev)<.00161,"foot speed");
			// Check the port pressure wall with the full backrest and
			// tall cushions. Keep a free path along the main aisle.
			const double A=nav::Degree*Q.Yaw;
			Check(Q.Y-.33*std::sin(A)-.32*std::cos(A)>-1.219,"side wall clearance");
			Check(Q.X+.665*std::cos(A)+.326*std::sin(A)<6.312,"pilot seat clearance");
			Check(Q.Y+.65*std::sin(A)+.326*std::cos(A)<.105,"aisle clearance");
			Prev=P;
		}
	}
}

int main()
{
	using nav::Phase;
	const auto Aisle=nav::Sample(Phase::Ready,0.);
	Check(std::abs(Aisle.RootX()-5.795)<.003 && std::abs(Aisle.RootY()-.151)<.003,"approach mark");
	HoldSame(Aisle,nav::Sample(Phase::Boarding,0.));
	HoldSame(nav::Sample(Phase::Boarding,nav::BoardSec),nav::Sample(Phase::Seated,0.));
	HoldSame(nav::Sample(Phase::Seated,0.),nav::Sample(Phase::Leaving,0.));
	HoldSame(nav::Sample(Phase::Leaving,nav::ExitSec),nav::Sample(Phase::Clear,0.));
	Sweep(Phase::Boarding,nav::BoardSec);
	Sweep(Phase::Leaving,nav::ExitSec);
	// Right wrist from the upper pad to a point one finger length
	// before the signed log tab. Check the measured range of shoulders
	// through the entire trajectory, including strong bends in the elbow.
	double PreviousX=-10., PreviousZ=69.;
	for (int Sample=0; Sample<=100; ++Sample)
	{
		const double T=Sample*.01;
		const auto Add=nav::WristArcCm(T);
		const double X=-2.8+42.23*T+Add.X;
		const double Y=32.1-26.114*T+Add.Y;
		const double Z=74.85+45.407*T+Add.Z;
		Check(X>PreviousX && Z>PreviousZ,"continuous upward and forward touch");
		for (double Sx : {-2.2,4.,8.3})
		for (double Sy : {14.3,18.,22.9})
		for (double Sz : {101.2,106.4,111.})
		{
			const double Distance=std::hypot(X-Sx,Y-Sy,Z-Sz);
			Check(Distance>20. && Distance<55.,"avoid shoulder fold and a straight arm");
		}
		PreviousX=X;
		PreviousZ=Z;
	}
	Check(nav::Sample(Phase::Boarding,0.).Seat.ClipWeight>.999,"enter on standing take, before bench idle");
	const auto Look=nav::OffsetCm(nav::AimYaw);
	Check(std::abs(700.+Look.X-663.5)<.2 && std::abs(Look.Y+23.8)<.2 && std::abs(Look.Z-9.9)<.1,
		"pilot sight line between headrest and display");
	Check(nav::OffsetCm(-1.03).Amount==0. && nav::OffsetCm(1.94).Amount==0.,"unchanged instrument and side views");
	for (double Dt : {1./144.,1./60.,1./30.,1./19.})
	{
		nav::Recenter Head;
		double X=nav::AimYaw, Y=nav::AimPitch;
		double Time=0.;
		for (int I=0; I<110 && X<0.; ++I)
		{
			const double Prev=X;
			Check(Head.Step(X,Y,Dt),"release owns only a shoulder turn");
			Check(X<=0. && X>=Prev && X-Prev<6.5*Dt,"controlled yaw speed");
			Check(Y<=0. && Y>=nav::AimPitch,"no pitch reversal");
			Time+=Dt;
		}
		Check(X==0. && Y==0. && Time>.60 && Time<.67,"repeatable hand-back");
		Check(!Head.Step(X,Y,Dt),"no second snap after a full release");
		X=nav::AimYaw;
		Head.Step(X,Y,Dt);
		Head.Cancel();
		X=-.8;
		Check(!Head.Step(X,Y,Dt) && X==-.8,"new look overrides return");
		for (const double Initial : {-2.79,-1.411,0.,.24,1.97})
		for (const double StartHeight : {-.934,0.,.997})
		{
			Head.Cancel();
			X=Initial;
			Y=StartHeight;
			for (double Clock=0.; Clock<1.5; Clock+=Dt)
			{
				const double Prev=std::hypot(nav::AimYaw-X,nav::AimPitch-Y);
				Head.Turn(X,Y,Dt);
				const double After=std::hypot(nav::AimYaw-X,nav::AimPitch-Y);
				Check(Head.Held && After<=Prev+1.e-7 && Prev-After<6.5*Dt,"eased turn from free look");
			}
			Check(std::abs(X-nav::AimYaw)<.0001 && std::abs(Y-nav::AimPitch)<.0001,"glance reaches target");
			Check(Head.Step(X,Y,Dt) && !Head.Held,"release gives way");
			for (int I=0; I<145 && Head.Duration>0.; ++I) { Head.Step(X,Y,Dt); }
			Check(X==0. && Y==0.,"glance recentres");
			Head.Turn(X,Y,Dt);
			Head.Turn(X,Y,Dt);
			const double Mid=X;
			Check(Head.Step(X,Y,Dt) && X>=Mid && X<=0.,"release during turn stays reversible");
			Head.Turn(X,Y,Dt);
			Check(Head.Held && X<0.,"resume in mid-turn");
		}
	}
	for (double Dt : {.00694,.016667,.033,.05,.2})
	{
		RouteLog(Dt);
		nav::Chair Gear;
		Check(Gear.Reserve(64,true) && !Gear.InAisle() && !Gear.Ready(64),"keep pilot entry open");
		Gear.Tick(30.);
		Check(!Gear.Approach(12) && !Gear.Board(64) && Gear.Release(64),"cancel held station");
		Check(Gear.Reserve(2,true) && Gear.Approach(2) && Gear.InAisle(),"request at front bulkhead");
		Gear.Tick(Dt);
		const double Progress=Gear.Read().Aisle;
		Check(Gear.Approach(2) && Progress==Gear.Read().Aisle,"repeated approach does not rewind");
		Check(Gear.Release(2),"cancel moving station");
		while (Gear.InAisle()) { Gear.Tick(Dt); }
		auto Reach = [&](Phase To)
		{
			for (int I=0; I<1200 && Gear.State()!=To; ++I)
			{
				const auto Before=Gear.Read();
				Gear.Tick(Dt);
				const auto After=Gear.Read();
				Check(std::abs(Before.Seat.Yaw-After.Seat.Yaw)<10.6,"bounded on a hitch");
				Check(!Gear.Reserve(15) && !Gear.Release(15),"second traveller refused");
			}
			Check(Gear.State()==To,"reached detent");
		};
		Check(!Gear.Reserve(-1) && Gear.Reserve(0),"valid person zero");
		Gear.Tick(-1.);
		Gear.Tick(std::numeric_limits<double>::infinity());
		Check(Gear.Read().Aisle==0.,"invalid time ignored");
		Gear.Tick(Dt);
		const auto At=Gear.Read().Aisle;
		Check(Gear.Release(0) && Gear.Read().Aisle==At,"cancel on runner");
		while (Gear.InAisle()) { Gear.Tick(Dt); }
		Check(Gear.Reserve(74) && !Gear.Board(74),"wait for aisle turn");
		Reach(Phase::Ready);
		Check(Gear.Ready(74) && !Gear.Board(12) && Gear.Board(74),"board by invitation");
		Check(!Gear.Release(74) && !Gear.StandUp(74),"no mid-motion release");
		Reach(Phase::Seated);
		Check(Gear.Seated(74) && !Gear.InAisle() && !Gear.Release(74),"seated");
		Check(!Gear.StandUp(75) && Gear.StandUp(74),"exit by invitation");
		Reach(Phase::Clear);
		Check(Gear.Ready(74) && !Gear.Board(74) && Gear.Release(74),"aisle handed back");
		while (Gear.InAisle()) { Gear.Tick(Dt); }
		Check(Gear.State()==Phase::Empty && Gear.Person()==-1 && Gear.Reserve(9),"ready for next guest");
		Gear.Reset();
		Check(!Gear.Reserved(9) && !Gear.InAisle(),"forced reset");
	}
	std::printf("Navigator chair passed %d checks\n",Cases);
}
