#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

// Distance and time in metres and seconds, in the RIGHT handed site frame.
// No engine or renderer state here. Native regression tests drive this very
// timetable, including the pedestrian right of way and red-light clearance.
namespace SpaceStreetFlow
{
	constexpr double Axle=1.49;
	constexpr double Gauge=1.051;
	constexpr double Radius=.386;
	constexpr double BodyHalf=2.35;
	constexpr double Shoulder=1.28;
	constexpr double StopBar=16.92;  // bumper stays behind the tactile crossing
	constexpr double Wait=9.5;
	constexpr double VanSpace=6.18;
	constexpr double ServiceBrake=3.03;

	struct FAt
	{
		double X=0., Y=0., Z=0.;
		double Distance(const FAt& P) const
		{
			const double U=X-P.X, V=Y-P.Y, W=Z-P.Z;
			return std::sqrt(U*U+V*V+W*W);
		}
	};

	struct FPose
	{
		FAt Point;
		double X=0., Y=0.;
		std::array<double,4> Tracks{}; // rear left/right then front left/right
		double Curve=0.;
		double Slope() const { return (Tracks[2]+Tracks[3]-Tracks[0]-Tracks[1])/(4.*Axle); }
		double Bank() const { return (Tracks[1]+Tracks[3]-Tracks[0]-Tracks[2])/(4.*Gauge); }

		double Ahead(FAt P) const { return (P.X-Point.X)*X+(P.Y-Point.Y)*Y; }
		double Right(FAt P) const { return (P.X-Point.X)*Y-(P.Y-Point.Y)*X; }
	};

	struct FKnot
	{
		FPose Pose;
		double S=0.;
		double Target=0.;
	};

	// At the end of amber, both vehicle signals show red until the last
	// vehicle has physically cleared the box. The walk indication expires
	// early enough for a person on foot to finish crossing on this phase.
	enum class ESignal : unsigned char { Red, Amber, Green };
	struct FCrossing
	{
		FAt Centre;
		int Open=0, Changes=0;
		double Time=0., Close=27.;
		bool Called[2]={false,false};

		double GreenFor() const { return Close; }
		bool Walk(int Axis) const { return Axis==Open && Time<6.3; }
		ESignal Light(int Axis) const
		{
			if (Axis!=Open || Time>=GreenFor()+3.3) { return ESignal::Red; }
			return Time<GreenFor() ? ESignal::Green : ESignal::Amber;
		}
		void Call(int Axis)
		{
			if (!Walk(Axis)) { Called[Axis]=true; }
			// A late call can end green, but never skip any part of the
			// amber / all-red clearance interval.
			if (Axis!=Open) { Close=std::min(Close,std::max(22.,Time+.03)); }
		}
		bool CrossingOnFoot(int Junction,FAt Person) const
		{
			if (std::abs(Person.Z-Centre.Z)>1.25) { return false; }
			const double X=std::abs(Person.X-Centre.X);
			const double Y=std::abs(Person.Y-Centre.Y);
			// Keep a person on the old zebra protected until the last
			// step. A local yields 1.60 m before reaching a visitor at
			// the call post, 1.18 m beyond the curb. Including the entire
			// apron here would hold both parties at red indefinitely.
			const double Along=Open==0 ? X : Y;
			const double Across=Open==0 ? Y : X;
			const double Span=Junction==1 && Open==0 ? 6. : 10.;
			const double Curb=Junction==1 && Open==1 ? 6. : 10.;
			// Even on the narrower Courts approach, the last .68 m starts
			// at 5.32 m. A van centre reaches 2.897 m, leaving .588 m
			// beyond body, pedestrian capsule and swept-yield margin.
			return Along<Span-.68 && Across>Curb && Across<Curb+4.7;
		}
		void Next(double Dt,bool bOccupied)
		{
			Time+=Dt;
			if (Time>=GreenFor()+5.25 && !bOccupied)
			{
				Time=0.;
				Open=1-Open;
				Called[Open]=false;
				Close=Called[1-Open] ? 22. : 27.;
				++Changes;
			}
		}
	};

	struct FVan
	{
		double S=0., Total=0., Speed=0., Dwell=0., Hatch=0., Clear=0.;
		bool bBrake=false, bYield=false, bTaken=false;
		int Visits=0;

		bool Open() const { return Hatch>.997 && Dwell>1.01; }
		bool Load()
		{
			if (!Open() || bTaken) { return false; }
			bTaken=true;
			return true;
		}
	};

	struct FLane
	{
		std::vector<FKnot> Samples;
		std::vector<FVan> Cars;
		int Axis=-1;
		std::array<double,2> Gates{{-1.,-1.}};
		double Length=0., Stop=-1., Cruise=0.;
		FAt Lo{},Hi{};

		bool Near(FAt P,double Range) const
		{
			const double X=P.X-std::clamp(P.X,Lo.X,Hi.X);
			const double Y=P.Y-std::clamp(P.Y,Lo.Y,Hi.Y);
			const double Z=P.Z-std::clamp(P.Z,Lo.Z,Hi.Z);
			return X*X+Y*Y+Z*Z<=Range*Range;
		}

		double Wrap(double D) const
		{
			if (D<0.) { return D+Length; }
			return D<Length ? D : D-Length;
		}
		double Forward(double Here,double To) const { return Wrap(To-Here); }
		double Offset(double Here,double To) const
		{
			double Delta=To-Here;
			if (Delta>Length*.5) { Delta-=Length; }
			else if (Delta<-Length*.5) { Delta+=Length; }
			return Delta;
		}
		bool Ready(double Expected,double Kph,int At,int Fleet,double First)
		{
			if (Samples.size()<120 || Samples.size()>4500 || Kph<14. || Kph>35. ||
				Fleet<1 || Fleet>12 || At<-1 || At>=static_cast<int>(Samples.size()) || Axis<-1 || Axis>1) { return false; }
			Cruise=Kph/3.6;
			Length=0.;
			Lo=Hi=Samples.front().Pose.Point;
			for (size_t I=0; I<Samples.size(); ++I)
			{
				FKnot& Knot=Samples[I];
				const FPose& A=Knot.Pose;
				const FPose& B=Samples[(I+1)%Samples.size()].Pose;
				const double Interval=A.Point.Distance(B.Point);
				if (!(Interval>.26 && Interval<.80) || !(std::abs(A.X*A.X+A.Y*A.Y-1.)<.002)
					|| std::abs(A.Bank())>.17 || std::abs(A.Slope())>.16) { return false; }
				Lo={std::min(Lo.X,A.Point.X),std::min(Lo.Y,A.Point.Y),std::min(Lo.Z,A.Point.Z)};
				Hi={std::max(Hi.X,A.Point.X),std::max(Hi.Y,A.Point.Y),std::max(Hi.Z,A.Point.Z)};
				Knot.S=Length;
				Length+=Interval;
				const double Cross=A.X*B.Y-A.Y*B.X;
				Knot.Pose.Curve=Cross/Interval;
				if (std::abs(Knot.Pose.Curve)>.25) { return false; }
				Knot.Target=std::min(Cruise,std::sqrt(2.22/std::max(.0001,std::abs(Knot.Pose.Curve))));
			}
			if (!(std::abs(Expected-Length)<.07) || Length/Fleet<35. || !(First>=0. && First<Length)) { return false; }
			if (Axis>=0 && (Gates[0]<0. || Gates[1]<0. || Gates[0]>=Length || Gates[1]>=Length)) { return false; }
			// Back-propagate a comfortable deceleration before each turn.
			for (int Pass=0; Pass<2; ++Pass)
			{
				for (int I=static_cast<int>(Samples.size())-1; I>=0; --I)
				{
					FKnot& K=Samples[I];
					const FKnot& After=Samples[(I+1)%Samples.size()];
					K.Target=std::min(K.Target,std::sqrt(After.Target*After.Target+4.3*Forward(K.S,After.S)));
				}
			}
			Stop=At>=0 ? Samples[At].S : -1.;
			Cars.resize(Fleet);
			for (int I=0; I<Fleet; ++I)
			{
				FVan& Car=Cars[I];
				Car.S=Wrap(First+I*Length/Fleet);
				Car.Total=Car.S;
				Car.Speed=.65*Samples[Start(Car.S)].Target;
				// Park at an actual stop on cold start if it is already due.
				if (Stop>=0. && std::abs(Offset(Car.S,Stop))<5.)
				{
					Car.S=Stop;
					Car.Dwell=Wait;
					Car.Speed=0.;
				}
			}
			return true;
		}
		size_t Start(double S) const
		{
			size_t I=std::min(Samples.size()-1,static_cast<size_t>(S*Samples.size()/Length));
			while (I && Samples[I].S>S) { --I; }
			while (I+1<Samples.size() && Samples[I+1].S<=S) { ++I; }
			return I;
		}
		FPose At(double S) const
		{
			const size_t I=Start(S);
			const FKnot& A=Samples[I];
			const FKnot& B=Samples[(I+1)%Samples.size()];
			const double T=(S-A.S)/Forward(A.S,B.S);
			auto Mix=[&](double X,double Y){ return X+T*(Y-X); };
			FPose Out;
			Out.Point={Mix(A.Pose.Point.X,B.Pose.Point.X),Mix(A.Pose.Point.Y,B.Pose.Point.Y),
				Mix(A.Pose.Point.Z,B.Pose.Point.Z)};
			Out.X=Mix(A.Pose.X,B.Pose.X);
			Out.Y=Mix(A.Pose.Y,B.Pose.Y);
			const double Scale=1./std::sqrt(Out.X*Out.X+Out.Y*Out.Y);
			Out.X*=Scale;
			Out.Y*=Scale;
			for (int K=0; K<4; ++K) { Out.Tracks[K]=Mix(A.Pose.Tracks[K],B.Pose.Tracks[K]); }
			Out.Curve=Mix(A.Pose.Curve,B.Pose.Curve);
			return Out;
		}
	};

	enum class EFootway { Free,Wait,Walk };

	struct FTraffic
	{
		std::array<FCrossing,2> Signals{};
		std::vector<FLane> Lanes;
		std::vector<FAt> Walkers;

		// The camera can see a moving van to 205 m. Add enough margin
		// to wake the network before a walking passenger turns a corner.
		bool Nearby(FAt P,double Range=228.) const
		{
			for (const FLane& Lane : Lanes)
			{
				if (Lane.Near(P,Range)) { return true; }
			}
			return false;
		}

		// Queue on the approach only. Once the foot is in the street
		// it must be able to reach the far side if the walk light ends.
		EFootway Pedestrian(FAt Here,FAt Way)
		{
			const double X=Way.X-Here.X,Y=Way.Y-Here.Y;
			const int Axis=std::abs(X)>std::abs(Y) ? 0 : 1;
			const double Travel=Axis==0 ? X : Y;
			if (std::abs(Travel)<.48) { return EFootway::Free; }
			for (int J=0; J<2; ++J)
			{
				auto& Signal=Signals[J];
				if (std::abs(Here.Z-Signal.Centre.Z)>1.55) { continue; }
				const double Dx=Here.X-Signal.Centre.X,Dy=Here.Y-Signal.Centre.Y;
				const double Start=Axis==0 ? Dx : Dy;
				const double Across=std::abs(Axis==0 ? Dy : Dx);
				const double Curb=J==1 && Axis==0 ? 6. : 10.;
				const double Stripe=J==1 && Axis==1 ? 8.25 : 12.25;
				if (std::abs(Start)<Curb+.21 || std::abs(Start)>Curb+1.56 ||
					std::abs(Across-Stripe)>1.97 || Start*Travel>=.0) { continue; }
				const double End=Start+Travel;
				if (Start*End>.0 && std::abs(End)>Curb+.21) { continue; }
				if (Signal.Walk(Axis)) { return EFootway::Walk; }
				Signal.Call(Axis);
				return EFootway::Wait;
			}
			return EFootway::Free;
		}

		// Hard contact envelope extended by a pedestrian capsule. A lateral
		// crossing or a person stopping directly beside the loading hatch
		// must not pull the vehicle across them, even in a slow frame.
		static bool Inside(const FPose& Pose,FAt At,double Margin=.0)
		{
			const double Z=At.Z-Pose.Point.Z;
			return Z>=-2.03 && Z<=3.11 && std::abs(Pose.Ahead(At))<BodyHalf+.49+Margin
				&& std::abs(Pose.Right(At))<Shoulder+.46+Margin;
		}

		static double YieldAt(const FLane& Lane,const FVan& Car,const FPose& Pose,FAt At)
		{
			// Broad phase, followed by a short sweep of the curved path.
			// Clearance behind the rear bumper is irrelevant to forward motion.
			const double X=Pose.Ahead(At);
			if (X<-BodyHalf-.67 || std::abs(At.Z-Pose.Point.Z)>4.9) { return 100.; }
			if (Inside(Pose,At,.03)) { return 0.; }
			const double Limit=std::max(4.4,Car.Speed*Car.Speed*.22+Car.Speed*.55+1.85);
			if (X>Limit+3.9 || std::abs(Pose.Right(At))>Limit+2.4) { return 100.; }
			// Test wheelbase-sized groups first. A vehicle cannot get near
			// a person between samples if both endpoint distances exceed 5m.
			const double Near=std::max(0.,Pose.Point.Distance(At)-5.1);
			for (double Start=Near; Start<Limit; Start+=2.5)
			{
				const FPose Mid=Lane.At(Lane.Wrap(Car.S+Start+1.25));
				if (!Inside(Mid,At,1.95)) { continue; }
				for (int I=1; I<=6; ++I)
				{
					const double D=Start+I*(2.5/6.);
					if (Inside(Lane.At(Lane.Wrap(Car.S+D)),At,.095)) { return std::max(.0,D-.65); }
				}
			}
			return 100.;
		}

		void Advance(FLane& Lane,FVan& Car,double Dt)
		{
			if (Car.Dwell>0.)
			{
				Car.Dwell=std::max(0.,Car.Dwell-Dt);
				Car.Hatch=std::clamp(std::min(Wait-Car.Dwell,Car.Dwell)*1.24,0.,1.);
				Car.bBrake=true;
				Car.bYield=false;
				return;
			}
			const FPose Pose=Lane.At(Car.S);
			const double Target=Lane.Samples[Lane.Start(Car.S)].Target;
			double Run=100.;
			double Goal=Target;
			const double Service=Lane.Stop>=0. ? Lane.Forward(Car.S,Lane.Stop) : 100.;
			if (Service>.00001) { Run=std::min(Run,Service); }

			double Free=100.;
			for (const FVan& Next : Lane.Cars)
			{
				if (&Car==&Next) { continue; }
				const double Gap=Lane.Forward(Car.S,Next.S);
				Free=std::min(Free,Gap-VanSpace);
				// A comfortable time gap prevents queues accordioning in traffic.
				const double Match=Next.Speed+std::max(0.,Gap-VanSpace)*.59;
				Goal=std::min(Goal,Match);
			}
			Run=std::min(Run,Free);
			if (Lane.Axis>=0)
			{
				for (int I=0; I<2; ++I)
				{
					const double To=Lane.Offset(Car.S,Lane.Gates[I]);
					if (To<StopBar-.024 || To>54.) { continue; }
					const double Left=std::max(.0,To-StopBar);
					const ESignal Signal=Signals[I].Light(Lane.Axis);
					// If a car is already committed when the lamp turns
					// amber, let it clear before releasing opposing traffic.
					const bool CanBrake=Left>=.16*Car.Speed*Car.Speed;
					const bool bFull=Free<To+13.8;
					if (bFull || Signal==ESignal::Red || (Signal==ESignal::Amber && CanBrake))
					{
						Run=std::min(Run,Left);
					}
				}
			}
			double Safe=100.;
			for (FAt Person : Walkers)
			{
				if (std::abs(Person.X-Pose.Point.X)<31. && std::abs(Person.Y-Pose.Point.Y)<31.)
				{
					Safe=std::min(Safe,YieldAt(Lane,Car,Pose,Person));
				}
			}
			Car.bYield=Safe<=Run && Safe<36.;
			if (Safe<.12) { Car.Clear=.54; }
			Car.Clear=std::max(0.,Car.Clear-Dt);
			if (Car.Clear>0.) { Safe=0.; }
			Run=std::max(.0,std::min(Run,Safe));
			Goal=std::min(Goal,std::sqrt(2.*ServiceBrake*Run));
			const double Before=Car.Speed;
			Car.Speed=std::clamp(Goal,Before-3.63*Dt,Before+1.88*Dt);
			const double Step=std::min(Run,.5*(Before+Car.Speed)*Dt);
			if (Step>=Run-.000001) { Car.Speed=.0; }
			Car.bBrake=Car.Speed<.22 || Car.Speed<Before-.25*Dt;
			Car.Total+=Step;
			Car.S=Lane.Wrap(Car.S+Step);
			if (Service>.00001 && Service-Step<.00001 && Lane.Stop>=0.)
			{
				Car.S=Lane.Stop;
				Car.Dwell=Wait;
				Car.Speed=.0;
				Car.bTaken=false;
				++Car.Visits;
			}
		}

		void Step(double Dt)
		{
			bool Occupied[2]={false,false};
			for (FLane& Lane : Lanes)
			{
				for (FVan& Car : Lane.Cars)
				{
					Advance(Lane,Car,Dt);
					if (Lane.Axis<0) { continue; }
					for (int I=0; I<2; ++I)
					{
						if (std::abs(Lane.Offset(Car.S,Lane.Gates[I]))<StopBar-.05) { Occupied[I]=true; }
					}
				}
			}
			for (int K=0; K<2; ++K)
			{
				FCrossing& Cross=Signals[K];
				for (FAt Person : Walkers)
				{
					if (Cross.CrossingOnFoot(K,Person)) { Occupied[K]=true; break; }
				}
				Cross.Next(Dt,Occupied[K]);
			}
		}

		void Tick(double Delta)
		{
			while (Delta>.0000001)
			{
				const double Dt=std::min(Delta,1./34.);
				Step(Dt);
				Delta-=Dt;
			}
		}
	};
}

