#pragma once

// The two anchor frames are the actual game-world decks, in metres.
// Integrate the arrival in elapsed game time rather than by accumulating
// velocities on a ride that crosses several hundred kilometres.
#include <algorithm>
#include <cmath>

namespace Starling
{
	inline constexpr double Duration = 84.;
	inline constexpr double HalfTurn = 3.14159265358979323846;

	inline double Ease(double T)
	{
		T = std::clamp(T,0.,1.);
		return T*T*T*(10. + T*(6.*T-15.));
	}

	struct V
	{
		double X=0.,Y=0.,Z=0.;
		V operator+(V B) const { return {X+B.X,Y+B.Y,Z+B.Z}; }
		V operator-(V B) const { return {X-B.X,Y-B.Y,Z-B.Z}; }
		V operator*(double T) const { return {X*T,Y*T,Z*T}; }
		double Dot(V B) const { return X*B.X+Y*B.Y+Z*B.Z; }
		V Cross(V B) const { return {Y*B.Z-Z*B.Y,Z*B.X-X*B.Z,X*B.Y-Y*B.X}; }
		double Length() const { return std::sqrt(Dot(*this)); }
		V Unit() const { return (*this)*(1./std::max(Length(),1.e-15)); }
		V Turn(V Axis,double A) const
		{
			const double C=std::cos(A);
			return (*this)*C+Axis.Cross(*this)*std::sin(A)+Axis*(Dot(Axis)*(1.-C));
		}
		double AngleTo(V Other,V Plane) const
		{
			return std::atan2(Cross(Other).Dot(Plane),Dot(Other));
		}
	};

	struct Frame
	{
		V Origin; // m
		V Ahead;  // cabin +Y, away from the platform
		V Up;
	};

	struct Sample
	{
		Frame Cabin;
		double Shield=0.;
		double Lift=0.;
	};

	inline Sample Course(const Frame& Station, const Frame& Coast, double Elapsed, bool ToOrbit)
	{
		if (Elapsed<=0.) { return {ToOrbit ? Coast : Station}; }
		if (Elapsed>=Duration) { return {ToOrbit ? Station : Coast}; }
		const double T=ToOrbit ? Duration-Elapsed : Elapsed;
		const double Out=Ease(T/13.);
		const double In=Ease((Duration-T)/27.);
		const double Arc=Ease((T-8.)/51.);
		// The first and last stretches lie entirely within the egress boxes
		// checked on both hulls. Only bank after the surrounding deck is clear.
		const V Orbit=Station.Origin + Station.Ahead*(318.*Out) - Station.Up*(460.*Out*Out);
		const V Bay=Coast.Origin + Coast.Ahead*(349.*In) + Coast.Up*(790.*In*In);
		// Interpolate altitude independently of bearing so the flight never
		// cuts through the planet. The arc is independent of the selected coast.
		const V Direction=(Orbit.Unit()*(1.-Arc)+Bay.Unit()*Arc).Unit();
		const V P=Direction*(Orbit.Length()*(1.-Arc)+Bay.Length()*Arc);
		// Parallel transport the forward axis along the arc. Resolve its
		// bearings once in the departure frame, free of +/-180 degree wraps.
		const Frame& A=ToOrbit ? Coast : Station;
		const Frame& B=ToOrbit ? Station : Coast;
		const V Normal=A.Up.Cross(B.Up);
		const bool Coaxial=Normal.Length()<1.e-9;
		const V Axis=Coaxial ? A.Up.Cross(A.Ahead).Unit() : Normal.Unit();
		const V Tangent=Axis.Cross(A.Up).Unit();
		const double Sweep=std::atan2(Normal.Length(),A.Up.Dot(B.Up));
		const V Goal=B.Ahead.Turn(Axis,-Sweep)*-1.;
		const double Launch=ToOrbit ? 14. : 8.;
		const double Approach=ToOrbit ? 26. : 32.;
		const double PitchOut=Ease((Elapsed-Launch)/17.);
		const double PitchIn=Ease((Duration-Elapsed-7.)/19.);
		const double First=A.Ahead.AngleTo(Tangent,A.Up)*PitchOut;
		const double Last=Tangent.AngleTo(Goal,A.Up)*Ease((Elapsed-(Duration-Approach-16.))/16.);
		// A half-turn over clear sky brings the aft collar to the terminal.
		const double Pivot=Ease((Elapsed-(Duration-Approach+1.))/(Approach-8.));
		const double ArcAngle=(ToOrbit ? 1.-Arc : Arc)*Sweep;
		const V Flat=A.Ahead.Turn(A.Up,First+Last+HalfTurn*Pivot).Turn(Axis,ArcAngle).Unit();
		const V Zenith=A.Up.Turn(Axis,ArcAngle).Unit();
		const double Pitch=-(.356+.489*(1.-Arc))*PitchOut*PitchIn;
		const V Ahead=(Flat*std::cos(Pitch)+Zenith*std::sin(Pitch)).Unit();
		const double Bank=.097*std::sin(2.*HalfTurn*Pivot)
			+ .063*std::sin(2.*HalfTurn*PitchOut);
		const V Up=(Zenith*std::cos(Pitch)-Flat*std::sin(Pitch)).Turn(Ahead,Bank).Unit();
		// The two cheek visors cover only the sides during atmospheric transit.
		const double Shield=Ease((T-31.)/6.)*Ease((59.-T)/8.);
		const double Gear=Ease((T-2.)/5.)*Ease((Duration-T-3.)/7.);
		return {{P,Ahead,Up},Shield,Gear};
	}
}

