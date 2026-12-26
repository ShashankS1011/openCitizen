#pragma once

#include <iterator>
#include <memory>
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

	inline FPose Row(const FTake& Take, double At, double Scale);

	/** No further than a crouch. */
	inline FTake Cut(FTake Take)
	{
		for (int I = Take.Count/4; I < Take.Count; ++I) { const FPose P = Row(Take, I, 1.); if (P.Pelvis.Z >= .43 && P.Up.Z > .55) { Take.Count = I+1; break; } }
		return Take;
	}

	/** With shots going by: the same, but only as far as a crouch. (Four people one after another stood up to their full height in the open, with rounds striking the wall beside them.) */
	enum class ELow { Back, Belly, Side, Over }; // straight up from the back; off the belly; off the side; from the back over the side onto hands and knees
	inline FTake Low(const ELow From, const unsigned Taste, const bool bOther)
	{
		namespace D = SpaceFightRiseData;
		if (From == ELow::Side) { return {D::Over, int(std::size(D::Over)), bOther}; }
		if (From == ELow::Over) { return {D::BackOver, int(std::size(D::BackOver)), bOther}; }
		FTake Take = From == ELow::Belly ? FTake{D::Front, int(std::size(D::Front)), Taste%2 > 0} : Taste%2 ? FTake{D::Back1, int(std::size(D::Back1)), Taste%4 > 1} : FTake{D::Back2, int(std::size(D::Back2)), Taste%4 > 1};
		return Cut(Take);
	}

	/** How they are then: down on their heels with the feet where the take has left them, the back bent a little to what is ahead, the weapon before them. (From there the feet are the game's.) */
	inline FPose Crouched(const FTake& Take, const double Scale)
	{
		FPose P = Row(Take, Take.Count-1, Scale);
		const FPoint End{P.Pelvis.X, P.Pelvis.Y, 0.};
		P.Pelvis = P.Pelvis-End; P.Pelvis.Z = std::min(P.Pelvis.Z, .50*Scale);
		for (int I = 0; I < 2; ++I) { P.Knee[I] = P.Knee[I]-End; P.Ankle[I] = P.Ankle[I]-End; }
		P.Up = FPoint{0., .26, .97}.Unit(); P.Ahead = FPoint{0., .97, -.26}.Unit();
		P.Elbow[0] = FPoint{.24, .10, .22}*Scale; P.Elbow[1] = FPoint{-.26, -.03, .20}*Scale;
		P.Wrist[0] = FPoint{.10, .30, .12}*Scale; P.Wrist[1] = FPoint{-.20, .15, .05}*Scale;
		return P;
	}

	/** Which way somebody lies about their own length, seen from the frame their head points back in: 0 on the back, on the way to PI on the belly. */
	inline double Rolled(const FPose& Lies) { return std::atan2(Lies.Ahead.X, Lies.Ahead.Z); }

	/** The same place and pose seen from another standing place: turned by Turn about the upright, and moved. */
	inline FPose Reframed(const FPose& In, const double Turn, const FPoint& Move)
	{
		const double C = std::cos(Turn), S = std::sin(Turn);
		const auto Way = [&](const FPoint& P) { return FPoint{C*P.X-S*P.Y, S*P.X+C*P.Y, P.Z}; };
		FPose P = In;
		P.Pelvis = Way(In.Pelvis)+Move; P.Ahead = Way(In.Ahead); P.Up = Way(In.Up);
		for (int I = 0; I < 2; ++I) { P.Knee[I] = Way(In.Knee[I])+Move; P.Ankle[I] = Way(In.Ankle[I])+Move; }
		return P;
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
			const FPoint Goes = Stands.Ankle[L]-P.Ankle[L];
			Mid.Ankle[L].Z += std::sin(3.14159265358979*E)*std::min(.045, .5*std::hypot(Goes.X, Goes.Y)); // (no step where there is nowhere to go)
			const FPoint Hip = Mid.Pelvis+FPoint{L ? -.092*Scale : .092*Scale, 0., -.02*Scale};
			const FPoint Bends = (P.Knee[L]-Hip)*(1.-E)+(Stands.Knee[L]-Hip)*E+FPoint{0., .25, 0.};
			const FPoint Bent = SpaceBerth::Bend(Hip, Mid.Ankle[L], Bends, .43*Scale, .42*Scale);
			Mid.Knee[L] = Mid.Knee[L]+(Bent-Mid.Knee[L])*Soft(.74, .88, T); // (from where the film has it: a knee sprang by 25 cm in one frame)
		}
		return Mid;
	}

	/**
	 * The arm with the weapon in it, for the whole of one getting up: the filmed arm, over into how the weapon is held once the legs are under them, clear of
	 * both legs all the way and the hand off the ground. It is worked out once, as they begin: put aside look by look it sprang from one side of a thigh to the
	 * other. (Arms are told in the trunk's own axes and legs in the ground's.) Unlike SpaceFightDown::Up's, which belongs to other legs than these.
	 */
	struct FArmWay
	{
		static constexpr int Most = 128;
		FPoint Elbow[Most], Wrist[Most]; // in the trunk's axes, one after the other through the whole of it
		int Count = 0;
		double Fastest = 0.;             // rad from one to the next

		static void Axes(const FPose& P, FPoint (&X)[3])
		{
			X[0] = FPoint{P.Ahead.Y*P.Up.Z-P.Ahead.Z*P.Up.Y, P.Ahead.Z*P.Up.X-P.Ahead.X*P.Up.Z, P.Ahead.X*P.Up.Y-P.Ahead.Y*P.Up.X}.Unit(); X[1] = P.Ahead; X[2] = P.Up;
		}

		/** By: 0 the shorter way off a leg, 1 always over the outside of the right one, -1 always over the inside. */
		static void Clear(const FPose& P, const FPoint (&X)[3], FPoint& E, FPoint& W, const double Scale, const int By)
		{
			for (int Pass = 0; Pass < 3; ++Pass)
			{
				for (int L = 0; L < 2; ++L)
				{
					const FPoint Hip = P.Pelvis+X[0]*(L ? -.092*Scale : .092*Scale)+P.Up*(-.02*Scale);
					for (int Part = 0; Part < 2; ++Part)
					{
						const FPoint A = Part ? P.Knee[L] : Hip, D = (Part ? P.Ankle[L] : P.Knee[L])-A;
						const double Room = (Part ? .105 : .128)*Scale, DD = std::max(D.Dot(D), 1.e-6);
						for (const double At : {1.15, .8, .45, .1})
						{
							const FPoint On = E+(W-E)*At, Gap = On-(A+D*std::clamp((On-A).Dot(D)/DD, 0., 1.));
							const double Far = Gap.Size();
							if (Far >= Room) { continue; }
							FPoint Way = Far > 1.e-3 ? Gap*(1./Far) : FPoint{0., 0., 1.};
							double Push = Room-Far;
							if (By != 0 && L == 1)
							{
								const FPoint Aim = X[0]*(-.8*By)+X[1]*.45+FPoint{0., 0., .4};
								const FPoint N = (Aim-D*(Aim.Dot(D)/DD)).Unit();
								const double G = Gap.Dot(N); // (as far along N as takes it out of the round of the leg)
								Push = -G+std::sqrt(std::max(0., G*G+Room*Room-Far*Far)); Way = N;
							}
							W = W+Way*(Push*std::min(1., .3+At)); E = E+Way*(Push*std::max(0., .8-At));
						}
					}
				}
				W.Z = std::max(W.Z, .11*Scale); E.Z = std::max(E.Z, .06*Scale);
			}
		}

		void Plan(const FTake& Take, const FPose& Lies, const FPose& Stands, const double Secs, const double Scale)
		{
			Count = std::clamp(int(Secs*30.)+1, 8, Most);
			double Least = 1.e9;
			// (On the heap: a program may keep only some 48 KB of its own for every thread, and these are more.)
			struct FTables { FPose Ps[Most]; FPoint Xs[Most][3], E0[Most], W0[Most], E[Most], W[Most], T[Most]; };
			static thread_local std::unique_ptr<FTables> Kept;
			if (!Kept) { Kept = std::make_unique<FTables>(); }
			FPose (&Ps)[Most] = Kept->Ps; FPoint (&Xs)[Most][3] = Kept->Xs;
			FPoint (&E0)[Most] = Kept->E0, (&W0)[Most] = Kept->W0, (&E)[Most] = Kept->E, (&W)[Most] = Kept->W, (&T)[Most] = Kept->T;
			for (int I = 0; I < Count; ++I)
			{
				const double U = double(I)/(Count-1), Much = Soft(.5, .9, U);
				Ps[I] = Sample(Take, Lies, Stands, U, Scale); Axes(Ps[I], Xs[I]);
				const FPose Holds = SpaceFightDown::Up(U, Scale);
				const auto Out = [&](const FPoint& A) { return Ps[I].Pelvis+Xs[I][0]*A.X+Xs[I][1]*A.Y+Xs[I][2]*A.Z; };
				E0[I] = Out(Ps[I].Elbow[1]*(1.-Much)+Holds.Elbow[1]*Much); W0[I] = Out(Ps[I].Wrist[1]*(1.-Much)+Holds.Wrist[1]*Much);
			}
			for (const int By : {0, 1, -1})
			{
				for (int I = 0; I < Count; ++I) { E[I] = E0[I]; W[I] = W0[I]; }
				for (int Round = 0; Round < 14; ++Round)
				{
					// (How the arm lies as it begins is how it is seen lying.)
					for (int I = 1; I < Count; ++I) { Clear(Ps[I], Xs[I], E[I], W[I], Scale, By); }
					if (Round > 11) { continue; }
					// (Smoothed is what it was moved by, over some tenths of a second, not the filmed arm itself.)
					for (FPoint* Of : {E, W})
					{
						const FPoint* Raw = Of == E ? E0 : W0;
						for (int Again = 0; Again < 3; ++Again)
						{
							for (int I = 0; I < Count; ++I) { T[I] = Of[I]-Raw[I]; }
							for (int I = 1; I < Count; ++I) { Of[I] = Raw[I]+T[I-1]*.27+T[I]*.46+T[std::min(I+1, Count-1)]*.27; }
						}
					}
				}
				double Worst = 0.;
				for (int I = 1; I < Count; ++I)
				{
					const FPoint A = (W[I]-E[I]).Unit(), B = (W[I-1]-E[I-1]).Unit();
					Worst = std::max(Worst, std::acos(std::clamp(A.Dot(B), -1., 1.)));
				}
				if (Worst+(By ? .03 : 0.) >= Least) { continue; }
				Least = Worst+(By ? .03 : 0.); Fastest = Worst;
				for (int I = 0; I < Count; ++I)
				{
					const FPoint De = E[I]-Ps[I].Pelvis, Dw = W[I]-Ps[I].Pelvis;
					Elbow[I] = {De.Dot(Xs[I][0]), De.Dot(Xs[I][1]), De.Dot(Xs[I][2])}; Wrist[I] = {Dw.Dot(Xs[I][0]), Dw.Dot(Xs[I][1]), Dw.Dot(Xs[I][2])};
				}
			}
		}

		void At(const double U, FPose& P) const
		{
			if (Count < 2) { return; }
			const double F = std::clamp(U, 0., 1.)*(Count-1); const int I = std::min(int(F), Count-2); const double S = F-I;
			P.Elbow[1] = Elbow[I]*(1.-S)+Elbow[I+1]*S; P.Wrist[1] = Wrist[I]*(1.-S)+Wrist[I+1]*S;
		}
	};
}
