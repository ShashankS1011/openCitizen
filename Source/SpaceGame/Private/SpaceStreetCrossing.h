#pragma once

#include "SpaceStreetMotion.h"

namespace SpaceStreetMotion
{
	// A crossing is measured along the rail, even on the hairpin. The
	// boarding trough and the pavement above the shop are different floors.
	struct FFootway
	{
		double S=0.;
		double Side=0.;
		FPose Track;
		bool Near=false;

		static FFootway Locate(const FRoad& Road,FPoint Where)
		{
			FFootway Spot;
			if (std::abs(Where.X-200.)>125. || std::abs(Where.Y-309.)>44. || std::abs(Where.Z-3.5)>1.25)
			{
				return Spot;
			}
			double Best=7.2*7.2;
			int Sample=-1;
			// Coarse nearest station, followed by the longitudinal residual.
			// The chord on a bend would put a waiting walker on the rail.
			for (int I=0;I<Segments;I+=8)
			{
				const auto D=Road.Points[I]-Where;
				const double R=D.X*D.X+D.Y*D.Y;
				if (R<Best) { Best=R; Sample=I; }
			}
			if (Sample<0) { return Spot; }
			double S=Road.Distance[Sample];
			for (int I=0;I<4;++I) { S+=Road.At(S).ToLocal(Where).X; }
			Spot.Track=Road.At(S);
			const auto Local=Spot.Track.ToLocal(Where);
			Spot.Side=Local.Y;
			Spot.S=Road.Wrap(S+Local.X);
			Spot.Near=std::abs(Local.Z)<.84 && std::abs(Local.Y)<4.2 && std::abs(Local.X)<1.12;
			return Spot;
		}

		bool CanPause() const { return !Near || std::abs(Side)>2.18; }

		bool Crossing(FPoint To,unsigned Seed) const
		{
			const double A=std::abs(Side);
			// Stagger the wait by up to half a pace. Never freeze walkers
			// who have committed to the crossing, including after a hitch.
			if (!Near || A<2.13 || A>2.67+(Seed%11)*.048) { return false; }
			const auto P=Track.ToLocal(To);
			const double Remaining=Side<0. ? -P.Y : P.Y;
			return Remaining<1.96 && A-Remaining>.23 && A-Remaining>.22*std::abs(P.X);
		}

		bool Wait(const FRoad& Road,const FCar& Car) const
		{
			const double Ahead=Road.Wrap(S-Car.S);
			if (Ahead<4.74 || Road.Length()-Ahead<4.65) { return true; }
			if (Ahead>36.) { return false; }
			// A car about to stop short or dwelling at a platform leaves
			// a gap. At 1.25 m/s a pedestrian needs about four seconds
			// to put both feet beyond the far rail. Predict acceleration
			// as well as current speed, capped at the local speed limit.
			const double StopAt=Road.Wrap(Road.Stations[Car.Next()]-Car.S);
			if (Ahead>StopAt+4.93) { return false; }
			const double Delay=Car.Phase==EStop::Boarding ? Car.Dwell+1.37 :
				Car.Phase==EStop::Closing ? Car.Door*.934+.438 :
				Car.Phase==EStop::Retracting ? Car.Step*.438 : 0.;
			const double Time=std::max(0.,4.13-Delay);
			const double Speed=std::max(Car.Speed,Road.Limit(Car.S));
			const double Ramp=std::min(Time,(Speed-Car.Speed)/2.146);
			const double Distance=Car.Speed*Ramp+1.073*Ramp*Ramp+(Time-Ramp)*Speed;
			return Ahead<4.83+Distance;
		}
	};
}
