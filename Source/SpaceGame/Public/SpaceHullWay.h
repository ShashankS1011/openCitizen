#pragma once

#include <algorithm>
#include <cmath>
#include <vector>

/**
 * The way on foot round a ship that stands there: her outline from above, taken as one body without hollows, with a little room about it.
 * In her own metres, forward and right. No engine types (Tests/Characters/HullWay.cpp).
 */
namespace SpaceHullWay
{
	struct P { double X = 0., Y = 0.; };
	using Shape = std::vector<P>;

	inline double Turn(const P& O, const P& A, const P& B) { return (A.X-O.X)*(B.Y-O.Y)-(A.Y-O.Y)*(B.X-O.X); }
	inline double Far(const P& A, const P& B) { return std::hypot(A.X-B.X, A.Y-B.Y); }

	/** The outermost of them, in turn. */
	inline Shape Around(Shape In)
	{
		std::sort(In.begin(), In.end(), [](const P& A, const P& B) { return A.X < B.X || (A.X == B.X && A.Y < B.Y); });
		if (In.size() < 3) { return In; }
		Shape Out(2*In.size());
		size_t K = 0;
		for (size_t I = 0; I < In.size(); ++I) { while (K >= 2 && Turn(Out[K-2], Out[K-1], In[I]) <= 1.e-9) { --K; } Out[K++] = In[I]; }
		for (size_t I = In.size()-1, Low = K+1; I-- > 0;) { while (K >= Low && Turn(Out[K-2], Out[K-1], In[I]) <= 1.e-9) { --K; } Out[K++] = In[I]; }
		Out.resize(K-1);
		return Out;
	}

	/** The same with this much room about it. */
	inline Shape Grown(const Shape& Of, double Room)
	{
		Shape Out;
		for (const P& Each : Of) for (int I = 0; I < 8; ++I) { const double A = (I+.5)*.7853981634, R = Room/std::cos(.3926990817); Out.push_back({Each.X+R*std::cos(A), Each.Y+R*std::sin(A)}); }
		return Around(Out);
	}

	/** How deep inside, metres; less than nothing outside. */
	inline double Depth(const Shape& Of, const P& A)
	{
		double Out = 1.e9;
		for (size_t I = 0; I < Of.size(); ++I) { const P& B = Of[I]; const P& C = Of[(I+1)%Of.size()]; Out = std::min(Out, Turn(B, C, A)/std::max(1.e-6, Far(B, C))); }
		return Of.size() < 3 ? -1.e9 : Out;
	}

	/** The nearest place on her edge. */
	inline P Edge(const Shape& Of, const P& A)
	{
		P Out = A; double Best = 1.e18;
		for (size_t I = 0; I < Of.size(); ++I)
		{
			const P& B = Of[I]; const P& C = Of[(I+1)%Of.size()];
			const double L = std::max(1.e-9, Far(B, C)), T = std::clamp(((A.X-B.X)*(C.X-B.X)+(A.Y-B.Y)*(C.Y-B.Y))/(L*L), 0., 1.);
			const P At{B.X+(C.X-B.X)*T, B.Y+(C.Y-B.Y)*T};
			if (const double D = Far(A, At); D < Best) { Best = D; Out = At; }
		}
		return Out;
	}

	/** Whether the straight way from A to B goes through her. */
	inline bool Crosses(const Shape& Of, const P& A, const P& B)
	{
		if (Of.size() < 3) { return false; }
		double From = 0., To = 1.;
		for (size_t I = 0; I < Of.size(); ++I)
		{
			const P& C = Of[I]; const P& D = Of[(I+1)%Of.size()];
			const double L = std::max(1.e-6, Far(C, D)), a = Turn(C, D, A)/L-.02, b = Turn(C, D, B)/L-.02; // (along her edge is not through her)
			if (a <= 0. && b <= 0.) { return false; }
			if (a < 0.) { From = std::max(From, a/(a-b)); } else if (b < 0.) { To = std::min(To, a/(a-b)); }
		}
		return From < To;
	}

	/** The corners to go by from A to B, along the edge of Of, by the shorter side. Both ends outside, or on it. */
	inline Shape Round(const Shape& Of, const P& A, const P& B)
	{
		Shape All = Of;
		// (Whoever stands within the edge comes out to it first.)
		const P From = Depth(Of, A) > -1.e-3 ? Edge(Of, A) : A, To = Depth(Of, B) > -1.e-3 ? Edge(Of, B) : B;
		const P Mid = [&] { P M; for (const P& Each : Of) { M.X += Each.X/Of.size(); M.Y += Each.Y/Of.size(); } return M; }();
		const auto Outward = [&](const P& At) { const double L = std::max(1.e-6, Far(At, Mid)); return P{At.X+(At.X-Mid.X)/L*.01, At.Y+(At.Y-Mid.Y)/L*.01}; };
		const P S = Outward(From), E = Outward(To);
		All.push_back(S); All.push_back(E);
		const Shape Ring = Around(All);
		int Is = -1, Ie = -1;
		for (int I = 0; I < int(Ring.size()); ++I) { if (Far(Ring[I], S) < 1.e-9) { Is = I; } if (Far(Ring[I], E) < 1.e-9) { Ie = I; } }
		Shape Best;
		if (Far(From, A) > .05) { Best.push_back(From); }
		if (Is >= 0 && Ie >= 0 && Is != Ie)
		{
			Shape Way[2]; double Long[2] = {0., 0.};
			for (int Side = 0; Side < 2; ++Side)
			{
				P Last = S;
				for (int I = Is, N = int(Ring.size()); I != Ie;)
				{
					I = (I+(Side ? N-1 : 1))%N;
					Long[Side] += Far(Last, Ring[I]); Last = Ring[I];
					if (I != Ie) { Way[Side].push_back(Ring[I]); }
				}
			}
			const Shape& Short = Way[Long[1] < Long[0]];
			// (Corners a step apart are one corner.)
			for (const P& Each : Short) { if (Best.empty() || Far(Best.back(), Each) > .35) { Best.push_back(Each); } }
		}
		if (Far(To, B) > .05) { Best.push_back(To); }
		return Best;
	}
}
