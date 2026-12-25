#pragma once

#include "SpaceBodyShape.h"

// Keeps the arms out of the body. The elbow swings aside first, round the line from the shoulder to the wrist; then the upper arm comes
// away from the side; the hand gives way last, and not at all where it holds on to something in the world. What it adds to a pose comes
// and goes smoothly. No engine types: Tools/qa/body runs this same code on recorded poses.
namespace SpaceBody
{
	/** The solids of a body as they lie this frame, with what every question about them needs worked out once. */
	struct FAround
	{
		const FShape& Shape;
		FX Bone[Solids]; FQ Inv[Solids]; FV Mid[Solids];
		int Near[Solids], N = 0;

		FAround(const FPose& P, const FShape& InShape) : Shape(InShape)
		{
			for (int S = 0; S < Solids; ++S) { Bone[S] = P.B[BoneOf(S)]; Inv[S] = Bone[S].R.Inv(); Mid[S] = Bone[S].At(Shape.Mid[S]); }
		}
		/** Only those a ball can touch are looked at from here on. */
		void Within(const FV& At, double R)
		{
			N = 0;
			for (int S = 0; S < Solids; ++S) { const FV G = At-Mid[S]; const double F = Shape.Round[S]+R; if (Shape.bHas[S] && G.Dot(G) < F*F) { Near[N++] = S; } }
		}
		/** How far a ball is inside; and, turning gradually from one plane to the next, the way out. */
		double Depth(const FV& At, double R, FV* Way = nullptr) const
		{
			double Deepest = 0.;
			for (int K = 0; K < N; ++K)
			{
				const int S = Near[K];
				const FV G = At-Mid[S]; const double F = Shape.Round[S]+R;
				if (G.Dot(G) > F*F) { continue; }
				const FV L = Inv[S].Turn(At-Bone[S].T); double D[Planes], Most = -1.e9; int I = 0;
				for (; I < Planes; ++I) { D[I] = Ways().N[I].Dot(L)-Shape.D[S][I]; Most = std::max(Most, D[I]); if (Most > R-Deepest) { break; } }
				if (I < Planes) { continue; }
				Deepest = R-Most;
				if (!Way) { continue; }
				FV Out;
				for (I = 0; I < Planes; ++I) { if (D[I] > Most-4.5) { const double W = 1.-(Most-D[I])/4.5; Out += Ways().N[I]*(W*W*W*W); } }
				*Way = Bone[S].R.Turn(Out).Unit();
			}
			return Deepest;
		}
	};

	/** Bones that follow the wrist. */
	inline void MoveHand(FPose& P, int Side, const FX& New)
	{
		const FX Old = P.B[Of(Hand, Side)];
		for (int I = Of(Hand, Side); I <= Of(Pinky3, Side); ++I) { P.B[I] = New*Old.To(P.B[I]); }
		P.B[Of(Hand, Side)] = New;
	}

	/** Lays an arm to a new elbow and wrist: each part keeps its own roll about its length, and goes round with the plane of the elbow. */
	inline void LayArm(FPose& P, int Side, const FV& Elbow, const FV& Wrist, const FQ& HandTurn)
	{
		const FX U = P.B[Of(Upper, Side)], F = P.B[Of(Lower, Side)], H = P.B[Of(Hand, Side)];
		const FV A0 = (F.T-U.T).Unit(), B0 = (H.T-F.T).Unit(), A1 = (Elbow-U.T).Unit(), B1 = (Wrist-Elbow).Unit();
		const FV N0 = A0.Cross(B0), N1 = A1.Cross(B1);
		const double Bent = Ease(.12, .8, std::min(N0.Size(), N1.Size()));
		const auto Turn = [&](const FV& From, const FV& To)
		{
			const FQ Swing = FQ::Between(From, To);
			if (Bent <= 0.) { return Swing; }
			const FV N = Swing.Turn(N0).Across(To).Unit(), M = N1.Across(To).Unit();
			const double Roll = std::atan2(To.Dot(N.Cross(M)), N.Dot(M))*Bent;
			return FQ::Of(To*Roll)*Swing;
		};
		P.B[Of(Upper, Side)].R = (Turn(A0, A1)*U.R).Unit();
		P.B[Of(Lower, Side)] = {(Turn(B0, B1)*F.R).Unit(), Elbow};
		MoveHand(P, Side, {HandTurn, Wrist});
	}

	/** Eases towards a goal with no overshoot; how quickly may differ from frame to frame. */
	template <typename T> struct TEase
	{
		T At{}, Speed{};
		void Go(const T& Goal, double Rate, double Dt)
		{
			const double E = std::exp(-Rate*Dt);
			const T Off = At-Goal, C = Speed+Off*Rate;
			At = Goal+(Off+C*Dt)*E;
			Speed = (Speed-C*(Rate*Dt))*E;
		}
	};

	/** What the solve adds to an arm: a turn of the elbow round the line from shoulder to wrist, and a shift of the wrist on the chest. */
	struct FHoldArm { TEase<double> Swing; TEase<FV> Wrist; double Chosen = 0., Freed = 0.; FV Picked, Lay; }; // Picked, Lay: where on the chest the elbow was sent, and where it was laid

	class FHold
	{
	public:
		FHoldArm Arm[2];
		double Soft[2] = {0., 0.}; // cm of cloth that gives way to an arm that only hangs (SpaceBodySlack.h)
		bool bFresh = true;
		bool bComesRound = true, bEases = true;
		bool bNoBack = true; double Quick = 60., Natural = 80., Room = 9.; // an elbow does not go behind the back to get out of the chest; one that lies deep swings out this fast
		TEase<double> Round; // (how far the trunk is turned after a hand that reaches across it)
		bool bBears = true; double OwnSide = 1.7, FarSide = .9, Bearing = 15.; // (how far round a hand on a weapon may be, on its own side and on the other)
		TEase<double> Swung; // how far the weapon has come back in front of a body that cannot turn that far (radians, to their left): so much its barrel is off its mark
		double Beyond = 0.;  // (how far round it was, which way: straight behind them that is not to be told)

		void Solve(FPose& P, const FShape& Shape, const FInput& In)
		{
			if (In.bDead || In.bOther) { bFresh = true; for (FHoldArm& A : Arm) { A = {}; } Round = Swung = {}; Beyond = 0.; return; }
			if (bComesRound) { ComeRound(P, Shape, In); }
			const FX Trunk = P.B[Spine4];
			// (The bone's own axes point anywhere: up is along the back, left from shoulder to shoulder.)
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.});
			FArm A[2];
			for (int Side = 0; Side < 2; ++Side)
			{
				FArm& M = A[Side];
				M.S = P.B[Of(Upper, Side)].T; M.E0 = P.B[Of(Lower, Side)].T; M.W0 = P.B[Of(Hand, Side)].T;
				M.Lu = (M.E0-M.S).Size(); M.Lf = (M.W0-M.E0).Size(); M.Most = std::max((M.Lu+M.Lf)*.9985, (M.W0-M.S).Size());
				M.E = M.E0; M.W = M.W0;
				M.Free = std::clamp(1.-double(In.Hold[Side]), 0., 1.);
				M.bPocket = (In.Pockets>>Side)&1;
			}
			FAround Body(P, Shape);
			// (A weapon half taken hold of is already held as one: a palm short of its grip shows at once.)
			const double Link = Ease(In.Armed > .5f ? std::min(1.f, 2.5f*In.Link) : In.Link);
			for (int Side = 0; Side < 2; ++Side)
			{
				FArm& M = A[Side];
				Body.Within((M.S+M.W0)*.5, M.Lu+8.); Search(Body, Side, M, Tall, Left, Trunk.R);
				// (A hand on its grip or on a counter is worth less than an arm out of the chest: where no elbow helps, it comes away from there, a weapon with both hands on it.)
				const double Stuck = bBears && In.Reload < 0.f && M.Free < .99 && M.Sunk > 30. ? Ease(In.Armed > .5f ? 30. : 45., In.Armed > .5f ? 130. : 170., Sunken(Body, Side, M, M.E, M.W)) : 0.;
				double& Freed = Arm[Side].Freed;
				Freed = In.Dt > 0.f && In.Dt < .3f && !bFresh ? Freed+std::clamp(Stuck-Freed, -4.*In.Dt, 9.*In.Dt) : Stuck;
			}
			if (Link > .5) { Arm[0].Freed = Arm[1].Freed = std::max(Arm[0].Freed, Arm[1].Freed); }
			for (int Side = 0; Side < 2; ++Side) { A[Side].Free = std::max(A[Side].Free, Arm[Side].Freed); }
			for (int Pass = 0; Pass < 8; ++Pass)
			{
				double Moved = 0.;
				for (int Side = 0; Side < 2; ++Side) { Body.Within((A[Side].S+A[Side].W)*.5, A[Side].Lu+19.); Moved += Step(P, Body, Side, Pass, A[Side], A[1-Side], Soft[Side]); }
				if (Pass > 0 && In.Armed > .5f && In.Reload < 0.f && Link < .99 && A[1].Free > .01) { Moved += Hang(P, Body, In, A[1], (1.-Link)*A[1].Free); }
				if (Link > .01)
				{
					// What is held in both hands goes as one.
					const FV Both = (A[0].W-A[0].W0+A[1].W-A[1].W0)*(.5*std::min(A[0].Free, A[1].Free));
					const FV Go = Both*Common(A, Both);
					for (FArm& M : A) { M.W = M.Reach(Mix(M.W, M.W0+Go, Link)); M.E = M.Circle(M.W, M.E); }
				}
				if (Moved < .03) { break; }
			}
			FV Shift[2];
			for (int Side = 0; Side < 2; ++Side)
			{
				FArm& M = A[Side]; FHoldArm& H = Arm[Side];
				// (On an arm that is nearly straight a turn of the elbow moves little and wrings the upper arm: only for one that lies deep.)
				const double Bow = M.Radius(M.W), Round = std::max(Ease(1.5, 9., Bow), Ease(.6, 4., Bow)*Ease(4., 25., M.Sunk));
				double Swing = std::clamp(M.Angle(M.W, M.Circle(M.W, M.E0), M.E), -2.6, 2.6)*Round;
				// (No elbow stuck out at the height of the shoulder unless the pose itself has it there: a little of an arm in the vest looks better.)
				const FV Hangs = M.Circle(M.W, M.E0);
				const auto Height = [&](double Turn) { return (M.Turned(M.W, Hangs, Turn)-M.S).Dot(Tall); };
				const double Most = std::max(-12., Height(0.))+4.;
				for (int I = 0; I < 12 && Height(Swing) > Most; ++I) { Swing *= .86; }
				const FV Wrist = Trunk.R.Inv().Turn((M.W-M.W0).Capped(16.));
				if (bFresh || In.Dt <= 0.f || In.Dt > .3f) { H.Swing = {Swing, 0.}; H.Wrist = {Wrist, {}}; }
				else
				{
					// (Where the solve has the elbow, a pose that swings it does not take it along through the chest.)
					if (const double Ours = Ease(.2, .8, std::abs(H.Swing.At)); bNoBack && Ours > 0.)
					{
						double Slid = M.Angle(M.W, Hangs, M.S+Trunk.R.Turn(H.Lay))-H.Swing.At;
						Slid += Slid > 3.14159 ? -6.28319 : Slid < -3.14159 ? 6.28319 : 0.;
						H.Swing.At += Slid*Ours;
					}
					// (And the shorter way round.)
					if (bNoBack) { while (Swing-H.Swing.At > 3.14159) { H.Swing.At += 6.28319; } while (Swing-H.Swing.At < -3.14159) { H.Swing.At -= 6.28319; } }
					double Fast = std::abs(Swing) > std::abs(H.Swing.At) ? Mix(20., bNoBack ? Quick : 20., Ease(30., 200., M.Sunk)) : 9.;
					// (Nor does it linger where it was sent once that is the worse place.)
					if (bNoBack && std::abs(Swing-H.Swing.At) > .15) { Body.Within((M.S+M.W)*.5, M.Lu+8.); Fast = std::max(Fast, Mix(9., Quick, Ease(30., 200., Sunken(Body, Side, M, M.Turned(M.W, Hangs, H.Swing.At), M.W)))); }
					H.Swing.Go(Swing, Fast, In.Dt);
					H.Wrist.Go(Wrist, Wrist.Size() > H.Wrist.At.Size() ? 22. : 9., In.Dt);
				}
				H.Lay = Trunk.R.Inv().Turn(M.Turned(M.W, Hangs, H.Swing.At)-M.S);
				// (What was given before a hand took hold of something is taken back as it does.)
				Shift[Side] = Trunk.R.Turn(H.Wrist.At)*(In.Hold[Side] > 0.f ? M.Free : 1.);
			}
			if (Link > .001)
			{
				const FV Both = (Shift[0]+Shift[1])*(.5*std::min(A[0].Free, A[1].Free)), Go = Both*Common(A, Both);
				for (FV& V : Shift) { V = Mix(V, Go, Link); }
			}
			for (int Side = 0; Side < 2; ++Side)
			{
				FArm& M = A[Side];
				if (std::abs(Arm[Side].Swing.At) < .002 && Shift[Side].Size() < .02) { continue; }
				// (What takes an arm further out than it was comes in softly towards its full length, or the elbow would snap straight and spring open.)
				FV To = M.W0+Shift[Side];
				if (const double Was = (M.W0-M.S).Size(), Is = (To-M.S).Size(), Room = std::max(M.Most-Was, .05); bEases && Is > Was) { To = M.S+(To-M.S)*(Mix(Is, Was+Room*(1.-std::exp(-(Is-Was)/Room)), M.Free*(1.-Link))/Is); }
				const FV W = M.Reach(To), E = M.Turned(W, M.Circle(W, M.E0), Arm[Side].Swing.At);
				// A free hand goes round with the forearm a little; one that holds something keeps its turn.
				const double Loose = 1.-std::max({double(In.Hold[Side]), Link, .4*In.OnBody[Side]});
				LayArm(P, Side, E, W, (Part(FQ::Between(M.W0-M.E0, W-E), .8*Loose)*P.B[Of(Hand, Side)].R).Unit());
			}
			bFresh = false;
		}

	private:
		struct FArm
		{
			FV S, E0, W0, E, W;
			double Lu = 1., Lf = 1., Free = 1., Most = 2., Sunk = 0.;
			bool bPocket = false;

			FV Reach(const FV& To) const
			{
				const FV L = To-S;
				return S+L.Unit()*std::clamp(L.Size(), std::min(std::abs(Lu-Lf)+1., (W0-S).Size()), Most);
			}
			double Along(const FV& To) const { const double D = std::max((To-S).Size(), 1.); return std::clamp((Lu*Lu+D*D-Lf*Lf)/(2.*D), -Lu, Lu); }
			double Radius(const FV& To) const { const double C = Along(To); return std::sqrt(std::max(0., Lu*Lu-C*C)); }
			/** The elbow nearest to the one wished for that fits both bones. */
			FV Circle(const FV& To, const FV& Wish) const
			{
				const FV Dir = (To-S).Unit();
				return S+Dir*Along(To)+(Wish-S).Across(Dir).Unit((FV{0.,-1.,-.3}).Across(Dir).Unit())*Radius(To);
			}
			FV Turned(const FV& To, const FV& Elbow, double Angle) const
			{
				const FV Dir = (To-S).Unit(), Mid = S+Dir*Along(To);
				return Mid+FQ::Of(Dir*Angle).Turn(Elbow-Mid);
			}
			double Angle(const FV& To, const FV& From, const FV& Into) const
			{
				const FV Dir = (To-S).Unit(), A = (From-S).Across(Dir), B = (Into-S).Across(Dir);
				return std::atan2(Dir.Dot(A.Cross(B)), A.Dot(B));
			}
		};

		/** How much of a shift both arms can follow. */
		static double Common(const FArm (&A)[2], const FV& Go)
		{
			for (double K = 1.; K > .05; K -= .125) { bool bBoth = true; for (const FArm& M : A) { bBoth &= (M.W0+Go*K-M.S).Size() <= M.Most+1.e-6; } if (bBoth) { return K; } }
			return 0.;
		}

		double Sunken(const FAround& Body, int Side, const FArm& M, const FV& E, const FV& W) const
		{
			double Sum = 0.;
			for (int K = 2; K < Stations; ++K) { const double D = Body.Depth(M.S+(E-M.S)*((K+.5)/Stations), Body.Shape.Arm[Side][0][K].R-2.2-Soft[Side]); Sum += D*std::min(D, 6.); }
			for (int K = 0; K < Stations; ++K) { const double D = Body.Depth(E+(W-E)*((K+.5)/Stations), Body.Shape.Arm[Side][1][K].R-1.-Soft[Side]); Sum += D*std::min(D, 6.); }
			return Sum;
		}

		/** Pushing only ever finds the nearest way out. Where that leads through the body the elbow has to go round: every angle is tried. */
		void Search(const FAround& Body, int Side, FArm& M, const FV& Tall, const FV& Left, const FQ& Chest)
		{
			double& Chosen = Arm[Side].Chosen;
			if (M.Radius(M.W) < 2.) { Chosen = 0.; return; }
			const double Now = M.Sunk = Sunken(Body, Side, M, M.E, M.W);
			if (Now < 14. && std::abs(Chosen) < .01) { return; }
			const double Out = Side ? -1. : 1.;
			const double High = std::max(-12., (M.E0-M.S).Dot(Tall));
			double Best = 1.e9, At = 0.;
			// (A pose that has the arm in the chest does not say where the elbow should be. An elbow hangs, a little out and to the front.)
			const FV Ahead = Tall.Cross(Left), Along = (M.W-M.S).Unit(), Easy = (Left*(Out*.5)-Tall*.7+Ahead*.35).Across(Along).Unit();
			const double Bends = Ease(3., 10., (M.E0-M.S).Across(Along).Size()); // (a straight arm has no elbow to send anywhere)
			const double Wrong = Bends*Natural*Ease(14., 150., Now);
			// (By its place on the chest: while the pose itself swings the arm across, the same turn from it is another place, and the choice jumped from side to side.)
			const double Before = bNoBack && std::abs(Chosen) > .01 && !bFresh ? M.Angle(M.W, M.E0, M.S+Chest.Turn(Arm[Side].Picked)) : Chosen;
			for (int I = -12; I <= 12; ++I)
			{
				const double Turn = I*.19;
				const FV E = M.Turned(M.W, M.E0, Turn), To = E-M.S;
				// Near the pose, near what was chosen before, no elbow lifted above its shoulder or drawn across the chest.
				const double Cost = (I ? Sunken(Body, Side, M, E, M.W) : Now)+9.*Turn*Turn+5.*std::abs(Turn-Before)
					+6.*std::max(0., To.Dot(Tall)-High)+2.5*std::max(0., -Out*To.Dot(Left)-3.)
					// (Behind the back and to the other side is where no elbow goes; it was the nearer way out as soon as a pose had the arm past the middle of the chest.)
					+(bNoBack ? 1.4*Bends*(1.-Ease(-6., 6., To.Dot(Tall)))*std::max(0., Room-Out*To.Dot(Left))*std::max(0., -To.Dot(Ahead)-2.)+Wrong*(1.-To.Across(Along).Unit().Dot(Easy)) : 0.);
				if (Cost < Best) { Best = Cost; At = Turn; }
			}
			Chosen = At;
			M.E = M.Turned(M.W, M.E0, At);
			Arm[Side].Picked = Chest.Inv().Turn(M.E-M.S);
		}

		/** A hand that is busy far over on the other side takes its shoulder along: from square on, the upper arm would have to go through the ribs, wherever the elbow is. */
		void ComeRound(FPose& P, const FShape& Shape, const FInput& In)
		{
			double Want = 0.;
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.});
			for (int Side = 0; Side < 2; ++Side)
			{
				const double Out = Side ? -1. : 1.;
				if (In.Hold[Side] < .02f || Out*(P.B[Of(Hand, Side)].T-P.B[Of(Upper, Side)].T).Dot(Left) > -12.) { continue; }
				FArm M; M.S = P.B[Of(Upper, Side)].T; M.E0 = P.B[Of(Lower, Side)].T; M.W0 = P.B[Of(Hand, Side)].T;
				M.Lu = (M.E0-M.S).Size(); M.Lf = (M.W0-M.E0).Size(); M.Most = std::max((M.Lu+M.Lf)*.9985, (M.W0-M.S).Size()); M.E = M.E0; M.W = M.W0;
				FAround Body(P, Shape); Body.Within((M.S+M.W0)*.5, M.Lu+8.);
				double Least = 1.e9;
				for (int I = -6; I <= 6; ++I) { Least = std::min(Least, Sunken(Body, Side, M, M.Turned(M.W, M.E0, I*.38), M.W)+6.*std::abs(I*.38)); }
				Want += -Out*Ease(12., 110., Least)*(.46+.42*Ease(24., 52., -Out*(M.W0-M.S).Dot(Left)))*Ease(In.Hold[Side]); // (the right shoulder comes forward as the chest turns left)
			}
			Want *= 1.-std::min(1., 2.5*In.Link); // (a weapon in both hands turns with the chest as it is)
			// Unless it points where nobody can point it from there: then the chest goes after it, as far as a chest goes.
			const double Bears = bBears && In.Armed > .5f && In.Reload < 0.f ? Ease(.1, .6, std::max(In.Aim, std::min(In.Link, In.Hold[1]))) : 0.;
			if (Bears > 0.) { Want += std::clamp(1.1*Past(P, In), -.9, .9)*Bears; }
			Want = std::clamp(Want, -1.05, 1.05);
			if (bFresh || In.Dt <= 0.f || In.Dt > .3f) { Round = {Want, 0.}; } else { Round.Go(Want, Mix(std::abs(Want) > std::abs(Round.At) ? 9. : 5., Bearing, Bears), In.Dt); }
			// (Only as far as the other hand still reaches what it holds.)
			double Turn = -Round.At;
			for (int S = 0; S < 2; ++S)
			{
				if (In.Hold[S] < .3f) { continue; }
				const FV A = P.B[Of(Upper, S)].T-P.B[Spine3].T, W = P.B[Of(Hand, S)].T-P.B[Spine3].T;
				const double Long = std::max((P.B[Of(Lower, S)].T-P.B[Of(Upper, S)].T).Size()+(P.B[Of(Hand, S)].T-P.B[Of(Lower, S)].T).Size()-.6, (W-A).Size());
				for (int I = 0; I < 12 && (W-FQ::Of(Tall*Turn).Turn(A)).Size() > Long; ++I) { Turn *= .75; }
			}
			if (std::abs(Turn) < .002 && Bears <= 0. && std::abs(Swung.At) < .002) { Swung = {}; return; }
			FX Hands[2] = {P.B[Of(Hand, 0)], P.B[Of(Hand, 1)]};
			static const double Part4[4] = {.2, .28, .3, .22};
			for (int I = 0; I < 4; ++I)
			{
				const FX Was = P.B[Spine2+I]; const FQ Q = FQ::Of(Tall*(Turn*Part4[I]));
				for (int B = Spine2+I; B < Count; ++B) { if (B >= SideL && (B-SideL)%PerSide >= Thigh) { continue; } P.B[B] = {(Q*P.B[B].R).Unit(), Was.T+Q.Turn(P.B[B].T-Was.T)}; }
			}
			for (int I = 0; I < 2; ++I)
			{
				const FX Was = P.B[Neck1+2*I]; const FQ Q = FQ::Of(Tall*(Turn*-.45)); // (they go on looking at it)
				for (int B = Neck1+2*I; B <= Head; ++B) { P.B[B] = {(Q*P.B[B].R).Unit(), Was.T+Q.Turn(P.B[B].T-Was.T)}; }
			}
			{
				// What is left of it: the weapon and the hands on it come back in front of them, and the barrel is off its mark for as long.
				const double Left1 = Bears > 0. ? Past(P, In)*Bears : 0.;
				if (bFresh || In.Dt <= 0.f || In.Dt > .3f) { Swung = {Left1, 0.}; } else { Swung.Go(Left1, Bearing, In.Dt); }
				if (std::abs(Swung.At) > .002)
				{
					const FQ Q = FQ::Of((P.B[Neck1].T-P.B[Spine2].T).Unit()*Swung.At); const FV O = P.B[Spine4].T;
					for (int S = 0; S < 2; ++S) { if (S == 1 || In.Link > .5f) { Hands[S] = {(Q*Hands[S].R).Unit(), O+Q.Turn(Hands[S].T-O)}; } }
				}
			}
			for (int S = 0; S < 2; ++S)
			{
				if (In.Hold[S] < .01f) { continue; }
				const FX Is = P.B[Of(Hand, S)]; const double H = Ease(In.Hold[S]);
				const FV A = P.B[Of(Upper, S)].T, E = P.B[Of(Lower, S)].T, W = Mix(Is.T, Hands[S].T, H);
				FArm M; M.S = A; M.E0 = E; M.W0 = Is.T; M.Lu = (E-A).Size(); M.Lf = (Is.T-E).Size(); M.Most = (M.Lu+M.Lf)*.9995;
				const FV To = M.Reach(W); LayArm(P, S, M.Circle(To, E), To, Mix(Is.R, Hands[S].R, H));
			}
		}

		/** How far past what a chest and its arms can do the hands on a weapon are, round the body: radians, to their left. */
		double Past(const FPose& P, const FInput& In)
		{
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Ahead = Tall.Cross(Left);
			double Most = 0.;
			for (int S = 0; S < 2; ++S)
			{
				if (S == 0 && In.Link < .5f) { continue; }
				const FV G = P.B[Of(Hand, S)].T-P.B[Spine4].T;
				double At = std::atan2(G.Dot(Left), G.Dot(Ahead));
				if (std::abs(At) > 2.4 && Beyond*At < 0.) { At += At < 0. ? 6.28319 : -6.28319; }
				const double Own = S ? -1. : 1., Over = Own*At > 0. ? std::max(0., Own*At-OwnSide)*Own : std::min(0., Own*At+FarSide)*Own;
				if (std::abs(Over) > std::abs(Most)) { Most = Over; }
			}
			if (std::abs(Most) > .3) { Beyond = Most; }
			return Most;
		}
		/** A weapon in one hand goes with it: where it lies in a leg or the hip, the hand carries it clear. */
		static double Hang(const FPose& P, FAround& Body, const FInput& In, FArm& M, double Share)
		{
			const FX Gun = P.B[Of(Hand, 1)]*FX{FQ{In.Gun[0], In.Gun[1], In.Gun[2], In.Gun[3]}, {In.Gun[4], In.Gun[5], In.Gun[6]}};
			const bool bLong = In.Butt < -8.f;
			const double From = bLong ? In.Butt : -3., To = bLong ? 46. : 16.;
			const FV Shift = M.W-M.W0, Along = Gun.R.Turn({1., 0., 0.});
			const auto At = [&](double X) { return Gun.At({X, 0., bLong ? 5. : 4.})+Shift; };
			Body.Within(At(.5*(From+To)), .5*(To-From)+4.);
			double Most = 0.; FV Out;
			for (int I = 0; I < 9; ++I)
			{
				FV Way; const double Deep = Body.Depth(At(From+(To-From)*(I+.5)/9.), bLong ? 2.6 : 1.6, &Way);
				// (Aside, never on along the barrel.)
				if (const FV Side = Way.Across(Along); Deep > Most && Side.Size() > .3) { Most = Deep; Out = Side.Unit(); }
			}
			if (Most <= .3) { return 0.; }
			const FV Was = M.W;
			M.W = M.Reach(M.W+Out*(std::min(Most, 9.)*.6*Share));
			M.E = M.Circle(M.W, M.E);
			return (M.W-Was).Size();
		}

		/** One round of pushing. */
		static double Step(const FPose& P, const FAround& Body, int Side, int Pass, FArm& M, const FArm& Other, double Soft)
		{
			const FQ U = P.B[Of(Upper, Side)].R, F = P.B[Of(Lower, Side)].R;
			const FV H0 = M.W0, OldE = M.E, OldW = M.W;
			// The hand gives way only once the elbow has done what it can.
			const double Loose = M.Free*(Pass < 2 ? .2 : 1.);
			const FQ TurnU = FQ::Between(M.E0-M.S, M.E-M.S), TurnF = FQ::Between(M.W0-M.E0, M.W-M.E);
			const double RoomU = .5;
			FV Way;
			for (int K = 2; K < Stations; ++K)
			{
				const double T = (K+.5)/Stations; const FStation& Row = Body.Shape.Arm[Side][0][K];
				const double Deep = Body.Depth(M.S+(M.E-M.S)*T+TurnU.Turn(U.Turn({0., Row.Y, Row.Z}))*RoomU, Row.R-2.1-Soft, &Way);
				if (Deep <= 0.) { continue; }
				const FV Aside = Way.Across((M.E-M.S).Unit())*(Deep*.7/std::max(T, .4));
				M.E += Aside;
				// A nearly straight arm has no elbow to swing: all of it goes round the shoulder, and so does one that stays stuck.
				M.W += Aside*(Loose*std::max(1.6*(1.-Ease(4., 13., M.Radius(M.W))), Pass > 3 ? .5 : 0.));
			}
			const auto Shove = [&](double T, const FV& Dir, double Deep)
			{
				const double We = 1.-T, Ww = T*Loose, Sum = We*We+Ww*Ww+.08;
				M.E += Dir*(Deep*We/Sum); M.W += Dir*(Deep*Ww/Sum);
			};
			for (int K = 0; K < Stations; ++K)
			{
				const double T = (K+.5)/Stations; const FStation& Row = Body.Shape.Arm[Side][1][K];
				const FV At = M.E+(M.W-M.E)*T+TurnF.Turn(F.Turn({0., Row.Y, Row.Z}));
				const double Deep = Body.Depth(At, Row.R-.8-Soft, &Way);
				if (Deep > 0.) { Shove(T, Way, Deep*.75); }
				// The other arm: each gives half.
				for (int Seg = 0; Seg < 2; ++Seg)
				{
					const FV A = Seg ? Other.E : Other.S, B = Seg ? Other.W : Other.E;
					const double R = Row.R+Body.Shape.Arm[1-Side][Seg][2].R-1.6;
					const FTouch Touch = FromLimb(A, B, 0., 0., At);
					if (Touch.Out < R && Touch.Out > .01) { Shove(T, Touch.Way, (R-Touch.Out)*.4); }
				}
			}
			if (Loose > 0. && !M.bPocket)
			{
				const FV Shift = M.W-H0;
				double Most = 0.; FV Out;
				const auto Try = [&](const FV& At, double R) { FV To; const double Deep = Body.Depth(At+Shift, R-.5*Soft, &To); if (Deep > Most) { Most = Deep; Out = To; } };
				for (int B : {int(Index1), int(Pinky1)}) { const FV L = P.B[Of(B, Side)].T-H0; Try(H0+L*.45, 1.5); Try(H0+L*.9, 1.4); }
				for (int N = 0; N < 5; ++N) { const FV A = P.B[Of(Thumb1+3*N+1, Side)].T, B = P.B[Of(Thumb1+3*N+2, Side)].T; Try(B, .5); Try(B+(B-A)*.8, .4); }
				if (Most > 0.) { M.W += Out*(Most*.7*Loose); }
			}
			M.W = M.Reach(M.W);
			M.E = M.Circle(M.W, M.E);
			return (M.E-OldE).Size()+(M.W-OldW).Size();
		}
	};
}
