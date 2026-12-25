#pragma once

#include "SpaceBodyHold.h"
#include "SpaceBodyEase.h"

// Arms that hang. The older jacket fit (SpaceShoulderPose.inl) keeps every sleeve outside of a guessed barrel round the trunk, and so everybody stood like a
// doll, the arms 15 degrees off. People who were recorded standing have them at 5. Cloth gives way before an arm does: here the arm goes back in towards
// where the recording has it, for as far as the clothes this person really wears allow (SpaceBodyShape.h), and stays there. Straight beside the hip it is the
// fingers that meet the leg first; whoever stands has the hand a little ahead of it, where the thigh curves away. Of walkers nothing but the width is touched. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FSlack
	{
	public:
		bool bFresh = true;
		double Own = 0.;                     // -1 to 1, somebody's own for good
		bool bWalks = true;                  // (walkers as well)
		double Most = .17;                   // how far ahead the arm may swing to pass the leg; the hands hang in front of the thighs with it, touching nothing, for minutes: .03 but with -PriorHandsAhead
		double Raw[2][2] = {{9., 9.}, {9., 9.}}; // the sine of how far upper arm and forearm stood off sideways before the jacket; 9: not known
		double Share[2] = {0., 0.};          // how far in they are, 0 to 1
		double Cloth = 2.;                   // cm of cloth that is pressed flat between an arm that hangs and the body
		double Soft[2] = {0., 0.};           // the same for the last solve (FHold::Soft), or it would push the elbow out again

		void Solve(FPose& P, const FShape& Shape, const FInput& In)
		{
			const double Dt = In.Dt;
			if (bFresh || In.bDead || In.bOther || Dt <= 0. || Dt > .3) { Share[0] = Share[1] = Soft[0] = Soft[1] = Ahead[0] = Ahead[1] = Goal[0] = Goal[1] = 0.; Free[0] = Free[1] = 0.; bNew = true; bFresh = false; if (In.bDead || In.bOther || Dt <= 0.) { return; } }
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.});
			const bool bMoves = In.bWalking || In.Speed > 12.f;
			FAround Body(P, Shape);
			for (int S = 0; S < 2; ++S)
			{
				const bool bCan = Raw[S][0] < 2. && !In.bAir && !In.bOwnEyes && In.Speed < 260.f && (bWalks || !bMoves) && In.Reload < 0.f;
				const double Wish = !bCan ? 0. : (1.-Ease(0., .25, In.Act))*(1.-Ease(0., .2, In.Hold[S]))*(1.-Ease(0., .2, In.OnBody[S]))*(1.-Ease(0., .2, In.Link))
					*(1.-Ease(0., .2, In.Armed))*(1.-Ease(0., .15, In.Seated))*(1.-Ease(0., .15, In.Kneel))*(1.-Ease(0., .15, In.Cover));
				Free[S] = bNew ? Wish : Free[S]+std::clamp(Wish-Free[S], -3.5*Dt, 1.6*Dt);
				Soft[S] = Cloth*Ease(0., 1., Free[S]);
				if (Free[S] <= 0.) { Share[S] = Eased[S] = Ahead[S] = Goal[S] = 0.; continue; }
				const FV A = P.B[Of(Upper, S)].T, E = P.B[Of(Lower, S)].T, W = P.B[Of(Hand, S)].T, Out = S ? Left*-1. : Left;
				const double Lu = (E-A).Size(), Lf = (W-E).Size(); const FV U = (E-A)*(1./Lu), F = (W-E)*(1./Lf);
				// (An arm that is lifted aside is meant to be.)
				const double Lifted = Ease(.42, .62, std::max(U.Dot(Out), F.Dot(Out)-.1));
				const double Hangs = std::sin((5.5+2.*Own)/57.29578), Uo = U.Dot(Out), Fo = F.Dot(Out);
				const double Tu = std::min(Uo, bMoves ? std::max(Raw[S][0], Hangs) : std::min(std::max(Raw[S][0], .3*Hangs), Hangs)), Tf = std::min(Fo, std::max(Raw[S][1], Fo-.22));
				// (The arm swings from the shoulder as one piece. Turned in from the elbow as well, the plane it bends in went round, and the forearm rolled under the hand.)
				const FV Fwd = Tall.Cross(Left).Unit(); const double On = Ease(0., 1., Free[S])*(1.-Lifted); double& G = Ahead[S];
				const auto LayAt = [&](double T, double Fore) { const FV Way = Aside(U, Out, Mix(Uo, Tu, T)); return FQ::Of(Left*Fore).Turn(Way); };
				const auto Lay = [&](double T, FV& Elbow, FV& Wrist) { const FV To = LayAt(T, G*On); Elbow = A+To*Lu; Wrist = Elbow+FQ::Between(U, To).Turn(F)*Lf; };
				Body.Within((A+W)*.5, Lu+24.);
				const auto Deep = [&](double T) { FV El, Wr; Lay(T, El, Wr); return Inside(P, Body, S, FQ::Between(U, (El-A).Unit()), Soft[S]); };
				// How far ahead the hand finds its place: the least that clears the leg, gone to slowly, and kept while it does.
				if (!bMoves)
				{
					const auto Clear = [&](double Fore) { return Inside(P, Body, S, FQ::Between(U, LayAt(1., Fore)), Soft[S]); };
					const double Now = U.Dot(Fwd), Room = std::clamp(.30-Now, 0., Most);
					if (bNew || (Again[S] -= Dt) <= 0.)
					{
						Again[S] = .4; double Best = 1.e9; const double Was = Goal[S];
						for (int K = 0; K <= 6; ++K) { const double Fore = Room*K/6., D = std::max(0., Clear(Fore)-Gives*.6)+3.*Fore+(bNew ? 0. : 2.5*std::abs(Fore-Was)); if (D < Best) { Best = D; Goal[S] = Fore; } }
					}
				}
				else { Goal[S] = 0.; }
				if (bNew) { G = Goal[S]; } else { const double Step = (bMoves ? .6 : .12)*Dt; G += std::clamp(Goal[S]-G, -Step, Step); }
				// Down at once when the cloth is full, up again slowly: a stride's worth of rubbing decides, not every frame of it.
				double& At = Share[S];
				if (bNew) { At = 0.; for (double T = 1.; T > .05; T -= .125) { if (Deep(T) <= Gives) { At = T; break; } } }
				else if (const double Is = Deep(At); Is > Gives*1.25)
				{
					double Lo = 0., Hi = At; for (int K = 0; K < 4; ++K) { const double M = .5*(Lo+Hi); (Deep(M) > Gives ? Hi : Lo) = M; }
					At = std::max(Lo, At-2.2*Dt);
				}
				else if (At < 1. && Is < Gives) { const double Next = std::min(1., At+(bMoves ? .12 : .5)*Dt+.02); if (Deep(Next) < Gives*.9) { At = std::min(Next, At+(bMoves ? .12 : .5)*Dt); } }
				Eased[S] = bNew ? At : Eased[S]+(At-Eased[S])*(1.-std::exp(-6.*Dt));
				const double T = Eased[S]*On; if (T < .002 && G*On < .002) { continue; }
				FV El, Wr; Lay(T, El, Wr);
				TurnFrom(P, Of(Upper, S), FQ::Between(U, (El-A).Unit()));
			}
			bNew = false;
		}

		/** The same link, this far out sideways, its way to the front and down kept. */
		static FV Aside(const FV& Link, const FV& Out, double To)
		{
			const double Is = Link.Dot(Out); const FV Rest = Link-Out*Is; const double L = Rest.Size();
			return L < 1.e-3 ? Link : Out*To+Rest*(std::sqrt(std::max(0., 1.-To*To))/L);
		}

	private:
		double Ahead[2] = {0., 0.}, Goal[2] = {0., 0.}, Again[2] = {0., 0.};
		static constexpr double Gives = .25; // cm, over what the last solve lets be anyway: more, and it would push the elbow out again and the forearm would roll
		/** How deep the arm lies in the clothes once it has swung by so much. Measured as FHold::Step does. */
		static double Inside(const FPose& P, const FAround& Body, int Side, const FQ& Swing, double Soft)
		{
			const FV A = P.B[Of(Upper, Side)].T; const auto Now = [&](const FV& At) { return A+Swing.Turn(At-A); };
			const FV E0 = P.B[Of(Lower, Side)].T, W0 = P.B[Of(Hand, Side)].T; const FQ& U = P.B[Of(Upper, Side)].R; const FQ& F = P.B[Of(Lower, Side)].R;
			double Deep = 0.;
			for (int K = 2; K < Stations; ++K) { const FStation& Row = Body.Shape.Arm[Side][0][K]; Deep = std::max(Deep, Body.Depth(Now(A+(E0-A)*((K+.5)/Stations)+U.Turn({0., Row.Y, Row.Z})*.5), Row.R-2.1-Soft)); }
			for (int K = 0; K < Stations; ++K) { const FStation& Row = Body.Shape.Arm[Side][1][K]; Deep = std::max(Deep, Body.Depth(Now(E0+(W0-E0)*((K+.5)/Stations)+F.Turn({0., Row.Y, Row.Z})), Row.R-.8-Soft)); }
			for (int B : {int(Index1), int(Pinky1)}) { const FV L = P.B[Of(B, Side)].T-W0; Deep = std::max({Deep, Body.Depth(Now(W0+L*.45), 1.5-.5*Soft), Body.Depth(Now(W0+L*.9), 1.4-.5*Soft)}); }
			for (int N = 0; N < 5; ++N) { const FV C = P.B[Of(Thumb1+3*N+1, Side)].T, D = P.B[Of(Thumb1+3*N+2, Side)].T; Deep = std::max({Deep, Body.Depth(Now(D), .5-.5*Soft), Body.Depth(Now(D+(D-C)*.8), .4-.5*Soft)}); }
			return Deep;
		}
		double Free[2] = {0., 0.}, Eased[2] = {0., 0.};
		bool bNew = true;
	};
}
