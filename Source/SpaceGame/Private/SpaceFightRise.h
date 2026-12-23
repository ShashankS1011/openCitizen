#pragma once

#include <iterator>
#include "SpaceFightLie.h"
#include "SpaceFightRiseData.h"

/**
 * Getting up as people were filmed doing it: from the back, from the side, off the belly (SpaceFightRiseData.h). It goes on from however they
 * lay, and ends in two short steps into the way they stand. They come up a pace from where they lay, on whichever side their feet were: whoever
 * uses it moves their place there when it is done (Ends). In metres, as in SpaceDowned. No engine types.
 */
namespace SpaceFightRise
{
	using SpaceBerth::FPoint;
	using SpaceBerth::FPose;
	using SpaceFightLie::Soft;

	struct FTake { const short (*Rows)[SpaceFightRiseData::Wide]; int Count; bool bOther; double Secs() const { return (Count-1)/15.; } };

	/** Which one, by how they lie; Taste picks among those that fit. */
	inline FTake Pick(const SpaceFightLie::FHow& How, const unsigned Taste)
	{
		namespace D = SpaceFightRiseData;
		if (How.Kind == SpaceFightLie::Curled) { return {D::Side, int(std::size(D::Side)), How.bOther}; }
		return Taste%2 ? FTake{D::Back1, int(std::size(D::Back1)), Taste%4 > 1} : FTake{D::Back2, int(std::size(D::Back2)), Taste%4 > 1};
	}

	inline FPose Row(const FTake& Take, const double At, const double Scale)
	{
		const int I = std::clamp(int(At), 0, Take.Count-2);
		const double U = std::clamp(At-I, 0., 1.);
		const short* R[4] = {Take.Rows[std::max(I-1, 0)], Take.Rows[I], Take.Rows[I+1], Take.Rows[std::min(I+2, Take.Count-1)]};
		double V[SpaceFightRiseData::Wide];
		for (int K = 0; K < SpaceFightRiseData::Wide; ++K)
		{
			const double A = R[1][K], B = R[2][K], P = (B-R[0][K])*.5, Q = (R[3][K]-A)*.5, U2 = U*U, U3 = U2*U;
			V[K] = ((2*U3-3*U2+1)*A+(U3-2*U2+U)*P+(3*U2-2*U3)*B+(U3-U2)*Q)*.001;
		}
		const auto Point = [&V](const int N) { return FPoint{V[N*3], V[N*3+1], V[N*3+2]}; };
		FPose Out;
		Out.Pelvis = Point(0)*Scale; Out.Up = Point(1).Unit();
		const FPoint Fore = Point(2); Out.Ahead = (Fore-Out.Up*Fore.Dot(Out.Up)).Unit();
		for (int L = 0; L < 2; ++L) { Out.Knee[L] = Point(3+L)*Scale; Out.Ankle[L] = Point(5+L)*Scale; Out.Elbow[L] = Point(7+L)*Scale; Out.Wrist[L] = Point(9+L)*Scale; }
		return Take.bOther ? SpaceFightLie::Mirror(Out) : Out;
	}

	/** For somebody with the weapon in the right hand: the way round in which it is the left they push themselves up with. */
	inline bool bPushesLeft(const FTake& Take)
	{
		double Low[2] = {9., 9.};
		for (int I = Take.Count/5; I < Take.Count*3/5; ++I)
		{
			const FPose P = Row(Take, I, 1.);
			const FPoint Left{P.Ahead.Y*P.Up.Z-P.Ahead.Z*P.Up.Y, P.Ahead.Z*P.Up.X-P.Ahead.X*P.Up.Z, P.Ahead.X*P.Up.Y-P.Ahead.Y*P.Up.X};
			for (int L = 0; L < 2; ++L) { Low[L] = std::min(Low[L], (P.Pelvis+Left*P.Wrist[L].X+P.Ahead*P.Wrist[L].Y+P.Up*P.Wrist[L].Z).Z); }
		}
		return Low[0] <= Low[1];
	}

	/** Where they come to stand, from where they stood when they fell. */
	inline FPoint Ends(const FTake& Take, const double Scale) { FPoint At = Row(Take, Take.Count-1, Scale).Pelvis; At.Z = 0.; return At; }

	/** T from 0 to 1. Lies: how they lie as it begins. Stands: how they stand when it is over, about Ends. */
	inline FPose Sample(const FTake& Take, const FPose& Lies, FPose Stands, const double T, const double Scale)
	{
		constexpr double Last = .84; // (the filmed part; then the two steps)
		const double At = std::clamp(T/Last, 0., 1.)*(Take.Count-1);
		FPose P = Row(Take, At, Scale);
		if (T < .16) { P = SpaceFightDown::Between(Lies, P, Soft(0., .16, T)); }
		if (T <= .74) { return P; }
		const FPoint End = Ends(Take, Scale);
		Stands.Pelvis = Stands.Pelvis+End;
		for (int L = 0; L < 2; ++L) { Stands.Ankle[L] = Stands.Ankle[L]+End; Stands.Knee[L] = Stands.Knee[L]+End; }
		FPose Mid = SpaceFightDown::Between(P, Stands, Soft(.74, 1., T));
		// One foot after the other, each of them off the ground as it goes.
		for (int L = 0; L < 2; ++L)
		{
			const double From = L == (Take.bOther ? 1 : 0) ? .80 : .90, U = std::clamp((T-From)/.10, 0., 1.), E = U*U*(3.-2.*U);
			Mid.Ankle[L] = P.Ankle[L]*(1.-E)+Stands.Ankle[L]*E;
			Mid.Ankle[L].Z += std::sin(3.14159265358979*E)*.045;
			const FPoint Hip = Mid.Pelvis+FPoint{L ? -.092*Scale : .092*Scale, 0., -.02*Scale};
			const FPoint Bends = (P.Knee[L]-Hip)*(1.-E)+(Stands.Knee[L]-Hip)*E+FPoint{0., .25, 0.};
			Mid.Knee[L] = SpaceBerth::Bend(Hip, Mid.Ankle[L], Bends, .43*Scale, .42*Scale);
		}
		return Mid;
	}
}
