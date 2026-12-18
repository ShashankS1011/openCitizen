#pragma once

#include <algorithm>
#include <array>
#include <cmath>

// Q1 runs on distance along a closed, non-uniformly sampled road.
// Coordinates here are authored metres. +X forward, -Y at the boarding curb.
namespace SpaceStreetMotion
{
	constexpr int StopCount = 4;
	constexpr int FleetSize = 3;
	constexpr int Segments = 672;
	constexpr double Floor = .346;
	constexpr double Axle = 2.369;
	constexpr double Gauge = 1.199;
	constexpr double WheelRadius = .386;
	constexpr double Rest = 7.25;

	struct FPoint
	{
		double X = 0.;
		double Y = 0.;
		double Z = 0.;
		FPoint operator-(FPoint B) const { return {X-B.X,Y-B.Y,Z-B.Z}; }
		FPoint operator+(FPoint B) const { return {X+B.X,Y+B.Y,Z+B.Z}; }
		FPoint operator*(double T) const { return {X*T,Y*T,Z*T}; }
		double Length() const { return std::sqrt(X*X+Y*Y+Z*Z); }
	};

	struct FPose
	{
		FPoint Origin;
		double Heading = 0.;

		FPoint ToLocal(FPoint SiteM) const
		{
			const FPoint V = SiteM-Origin;
			const double C=std::cos(Heading), S=std::sin(Heading);
			return {C*V.X+S*V.Y,-S*V.X+C*V.Y,V.Z};
		}
	};

	struct FRoad
	{
		std::array<FPoint, Segments+1> Points{};
		std::array<double, Segments+1> Distance{};
		std::array<double, StopCount> Stations{};

		bool Finish(const std::array<int, StopCount>& Stops)
		{
			Distance[0]=0.;
			for (int I=1; I<=Segments; ++I)
			{
				const double D=(Points[I]-Points[I-1]).Length();
				if (!std::isfinite(D) || D<.1 || D>.78 || std::abs(Points[I].Z-Points[I-1].Z)>.029
					|| std::abs(Points[I].Z-3.51)>.37 || std::abs(Points[I].X-200.)>119.
					|| std::abs(Points[I].Y-309.)>39.) { return false; }
				Distance[I]=Distance[I-1]+D;
			}
			if ((Points[0]-Points.back()).Length()>.001 || Length()<347. || Length()>365.) { return false; }
			for (int I=0; I<StopCount; ++I)
			{
				if (Stops[I]<=0 || Stops[I]>=Segments || (I && Stops[I]<=Stops[I-1])) { return false; }
				Stations[I]=Distance[Stops[I]];
				if (I && Stations[I]<Stations[I-1]+22.) { return false; }
			}
			return Wrap(Stations[0]-Stations.back())>22.;
		}

		double Length() const { return Distance.back(); }
		double Wrap(double S) const
		{
			const double T=std::fmod(S,Length());
			return T<0. ? T+Length() : T;
		}

		FPoint Position(double S) const
		{
			const double D=Wrap(S);
			const int I=static_cast<int>(std::lower_bound(Distance.begin()+1,Distance.end(),D)-Distance.begin());
			const double T=(D-Distance[I-1])/(Distance[I]-Distance[I-1]);
			return Points[I-1]+(Points[I]-Points[I-1])*T;
		}

		FPose At(double S) const
		{
			const FPoint V=Position(S+.68)-Position(S-.68);
			return {Position(S),std::atan2(V.Y,V.X)};
		}

		// The steering linkage, roof light and speed limit all use the
		// same actual curvature, including the diversion round the island.
		double Curvature(double S) const
		{
			const double D=At(S+1.25).Heading-At(S-1.25).Heading;
			return std::atan2(std::sin(D),std::cos(D))/2.5;
		}

		double Limit(double S) const
		{
			double Target=8.15;
			for (int I=0; I<5; ++I)
			{
				const double Ahead=I*2.7;
				const double C=std::abs(Curvature(S+Ahead));
				if (C>.02) { Target=std::min(Target,std::sqrt(1.92/C+Ahead*4.62)); }
			}
			return Target;
		}
	};

	struct FAccess
	{
		bool Passengers = false;
		bool Obstruction = false;
		bool Landing = false;
		bool Held() const { return Obstruction || (Passengers && Landing); }

		// Players are measured at the capsule centre, other pedestrians
		// at the soles of their feet. Both are converted to feet first.
		static bool InCabin(FPoint P)
		{
			return P.Z > .185 && P.Z < 2.542 && std::abs(P.X)<3.489 && P.Y> -1.25 && P.Y<1.25;
		}
		static bool OnRoof(FPoint P)
		{
			return P.Z > 2.926 && P.Z < 4.66 && std::abs(P.X)<3.694 && std::abs(P.Y)<1.316;
		}
		void Observe(FPoint P, bool Player)
		{
			if (P.Z < -.93 || P.Z>2.84) { return; }
			const double X=std::abs(P.X);
			Passengers |= Player && InCabin(P);
			// Door leaves retract along X. The descending step is slightly
			// wider than the opening. Leave extra room for a turning capsule.
			Obstruction |= X<1.289 && P.Y<-.817 && P.Y>-2.012;
			Landing |= X<.955 && P.Y<=-2.012 && P.Y>-2.986;
			if (!Player && InCabin(P)) { Obstruction=true; }
		}
	};

	enum class EStop : unsigned char { Boarding, Closing, Retracting, Secured, Moving, Extending, Opening };

	struct FCar
	{
		int Station = 0;
		EStop Phase = EStop::Boarding;
		double Dwell = Rest;
		double Door = 1.;
		double Step = 1.;
		double Speed = 0.;
		double S = 0.;
		double Total = 0.;
		bool Waiting = false;
		bool Brake = false;
		int Calls = 0;

		void Start(const FRoad& Road, int Stop)
		{
			*this=FCar{};
			Station=Stop;
			S=Road.Stations[Stop];
		}

		int Next() const { return (Station+1)%StopCount; }
		bool Moving() const { return Phase==EStop::Moving; }
		bool Open() const { return Phase==EStop::Boarding && Door>=1. && Step>=1.; }

		void Advance(const FRoad& Road, double Dt, FAccess Access, double Gap)
		{
			if (!(Dt>0.) || !std::isfinite(Dt) || !std::isfinite(Gap)) { return; }
			const bool Hold=Access.Held();
			Waiting=Hold && !Moving();
			Brake=false;
			switch (Phase)
			{
			case EStop::Boarding:
				Dwell=std::max(Hold ? 1.82 : 0.,Dwell-Dt);
				if (Dwell<=0.) { Phase=EStop::Closing; }
				break;
			case EStop::Closing:
				if (Hold) { Phase=EStop::Opening; break; }
				Door=std::max(0.,Door-Dt/.934);
				if (Door<=0.) { Phase=EStop::Retracting; }
				break;
			case EStop::Retracting:
				if (Hold) { Phase=EStop::Extending; break; }
				Step=std::max(0.,Step-Dt/.438);
				if (Step<=0.) { Phase=EStop::Secured; }
				break;
			case EStop::Secured:
				if (Hold) { Phase=EStop::Extending; break; }
				if (Gap>.18) { Phase=EStop::Moving; }
				else { Brake=true; }
				break;
			case EStop::Moving:
			{
				// Until the first movement, the leaves still reopen for a
				// late boarder. Once clear, a pedestrian brings us to rest.
				if (Hold && Road.Wrap(S-Road.Stations[Station])<.035)
				{
					Speed=0.;
					S=Road.Stations[Station];
					Phase=EStop::Extending;
					break;
				}
				const double Remaining=Road.Wrap(Road.Stations[Next()]-S);
				const double Free=std::max(0.,std::min(Gap,Remaining));
				const double Cruise=Road.Limit(S);
				const double Limit=std::min(Cruise,std::sqrt(5.42*Free));
				const double Old=Speed;
				Speed=std::clamp(Limit,std::max(0.,Speed-3.21*Dt),Speed+2.146*Dt);
				// A pedestrian beyond the braking point may lower our eventual
				// speed limit. Show a warning only once we actually slow or pause.
				Brake=Gap<Remaining && Limit<.998*Cruise && Limit<=Old;
				const double Travel=std::min(Free,(Old+Speed)*.5*Dt);
				if (Travel>=Free) { Speed=0.; }
				S=Road.Wrap(S+Travel);
				Total+=Travel;
				if (Travel>=Remaining-1.e-6)
				{
					Station=Next();
					S=Road.Stations[Station];
					Speed=0.;
					Phase=EStop::Extending;
					++Calls;
				}
				break;
			}
			case EStop::Extending:
				Step=std::min(1.,Step+Dt/.438);
				if (Step>=1.) { Phase=EStop::Opening; }
				break;
			case EStop::Opening:
				Door=std::min(1.,Door+Dt/.934);
				if (Door>=1.) { Phase=EStop::Boarding; Dwell=Rest; }
				break;
			}
		}
	};

	inline double FreeRoad(const FRoad& Road, double S, const FPoint* Feet, int Count)
	{
		// Half-metre lookahead samples, inflated by the pedestrian radius
		// and a small reaction distance, cover an emergency stop at 8 m/s.
		for (int J=0; J<=36; ++J)
		{
			const double D=.446*J;
			const auto Pose=Road.At(S+D);
			for (int I=0; I<Count; ++I)
			{
				const FPoint P=Pose.ToLocal(Feet[I]);
				if (P.X< -4.438 || P.X>4.638 || std::abs(P.Y)>1.869) { continue; }
				// Someone just behind the bumper should not stop a car
				// moving away. A person on the swept side of a curve will
				// still be seen by the following sample.
				if (P.X< -4.2 && J==0) { continue; }
				return std::max(0.,D-.47);
			}
		}
		return 1000.;
	}

	// A walking route may end at a car's nose when that pedestrian's
	// ordinary path sweep is blocked. Find the closest clear shoulder
	// without assuming that the nose, the road, and the curb are parallel.
	// This is a walking target, never permission for a car to move.
	inline bool Shoulder(const FRoad& Road, double S, const FPoint& At, const FPoint& Intent, bool Boarding,
		int Alternate, FPoint& Target)
	{
		const FPose Car=Road.At(S);
		const FPoint P=Car.ToLocal(At);
		if (P.Z<-.84 || P.Z>3.26 || std::abs(P.X)>6.2 || std::abs(P.Y)>3.) { return false; }
		if (Boarding)
		{
			FAccess Access;
			Access.Observe(P,false);
			if (!Access.Obstruction && !Access.Landing) { return false; }
		}
		else if (FreeRoad(Road,S,&At,1)>.19) { return false; }

		double Closest=S;
		for (int I=0; I<3; ++I)
		{
			Closest+=std::clamp(Road.At(Closest).ToLocal(At).X,-6.,6.);
		}
		const auto Lane=Road.At(Closest);
		const FPoint Local=Lane.ToLocal(At);
		const double Lateral=Lane.ToLocal(At+Intent).Y-Local.Y;
		const int Forward = P.X<0. ? -1 : 1;
		// At an open door leave by that door. On the road, keep a walker
		// crossing to the far side, but turn aside someone standing still.
		const int Side = Boarding ? -1 : (std::abs(Lateral)>.28 ? Lateral : Local.Y)<0. ? -1 : 1;
		for (int J=0; J<2; ++J)
		{
			const int Sign = Boarding || ((Alternate+J)&1)==0 ? Side : -Side;
			for (int I=0; I<=6; ++I)
			{
				const double Out=Sign*(2.47+.286*I);
				const double Along=Boarding ? (Alternate%2==0 ? Forward : -Forward)*1.645-P.X
					: Alternate<2 ? .0 : Forward*1.5;
				const auto AtLane=Road.At(Closest+Along);
				Target=AtLane.Origin+FPoint{-Out*std::sin(AtLane.Heading),Out*std::cos(AtLane.Heading),0.};
				const auto T=Car.ToLocal(Target);
				FAccess Check;
				Check.Observe(T,false);
				if (!Check.Obstruction && !Check.Landing && FreeRoad(Road,S,&Target,1)>12.) { return true; }
			}
		}
		return false;
	}

	inline double FollowingGap(const FRoad& Road, const FCar& Car, const FCar& Ahead)
	{
		// The minimum radius is 6.92 m. The tangent bodies need additional
		// chord room through a hairpin, even when both vehicles are halted.
		return std::max(0.,Road.Wrap(Ahead.S-Car.S)-10.837);
	}
}

