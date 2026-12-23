#pragma once

#include "SpaceBodyRig.h"

/**
 * How far a joint is past what a person's joint does, in degrees. What it does is not a box: how far an arm may be rolled depends on where it
 * points. So each joint has a map learned from our own captured clips (Tools/qa/body/joints.cpp): for every direction the bone can point,
 * from where to where it was rolled. Left and right share one map. Elbows and knees have hard ends besides, whatever a clip does.
 */
namespace SpaceBody
{
	enum EJoint : std::uint8_t { JCollar, JShoulder, JElbow, JWrist, JHip, JKnee, JAnkle, JNeck, JBack, Joints };
	inline const char* JointName(int J) { static const char* const N[Joints] = {"collar", "shoulder", "elbow", "wrist", "hip", "knee", "ankle", "neck", "back"}; return N[J]; }
	constexpr bool bOneOnly(int J) { return J >= JNeck; }
	constexpr int SwingCells = 30; constexpr double SwingStep = 12.; // (-180 to 180 degrees both ways)

	struct FJointMap
	{
		double Mean[4] = {0., 0., 0., 1.};
		/** For each direction the least and the most roll, in units of 1.5 degrees; least over most: never seen. */
		std::int8_t Roll[SwingCells][SwingCells][2] = {};
	};

	/** The turn of a joint against the bone it hangs from, the right side as if it were the left. */
	inline FQ JointTurn(const FPose& P, int J, int Side)
	{
		const auto Rel = [&](int Parent, int Child) { return (P.B[Parent].R.Inv()*P.B[Child].R).Unit(); };
		FQ Q;
		switch (J)
		{
		case JCollar: Q = Rel(Spine5, Of(Collar, Side)); break;
		case JShoulder: Q = Rel(Spine5, Of(Upper, Side)); break;
		case JElbow: return Rel(Of(Upper, Side), Of(Lower, Side));
		case JWrist: return Rel(Of(Lower, Side), Of(Hand, Side));
		case JHip: Q = Rel(Pelvis, Of(Thigh, Side)); break;
		case JKnee: return Rel(Of(Thigh, Side), Of(Calf, Side));
		case JAnkle: return Rel(Of(Calf, Side), Of(Foot, Side));
		case JNeck: return Rel(Spine5, Head);
		default: return Rel(Pelvis, Spine5);
		}
		return Side ? (FQ{-Q.X, -Q.Y, Q.Z, Q.W}*FQ{0., 0., 1., 0.}).Unit() : Q; // (across the trunk's own middle; the bones of the right side point backwards)
	}

	/** Where the bone points (two angles, from the joint's mean) and how it is rolled about itself, degrees. */
	inline FV SwingRoll(const FQ& Turn, const double (&Mean)[4])
	{
		FQ L = (FQ{Mean[0], Mean[1], Mean[2], Mean[3]}.Inv()*Turn).Unit(); if (L.W < 0.) { L = {-L.X, -L.Y, -L.Z, -L.W}; }
		const double N = std::sqrt(L.X*L.X+L.W*L.W);
		const FQ Roll = N > 1.e-6 ? FQ{L.X/N, 0., 0., L.W/N} : FQ{};
		const FV Swing = (L*Roll.Inv()).Vec();
		return FV{Swing.Y, Swing.Z, Roll.Vec().X}*57.29578;
	}

	inline double PastMap(const FV& At, const FJointMap& M)
	{
		const auto Cell = [](double V) { return std::clamp(int(std::floor((V+180.)/SwingStep)), 0, SwingCells-1); };
		const auto Over = [&](int A, int B)
		{
			const std::int8_t* R = M.Roll[A][B]; if (R[0] > R[1]) { return 1.e6; }
			const double Lo = R[0]*1.5-1., Hi = R[1]*1.5+1.;
			const double T = At.Z < Lo ? Lo-At.Z : At.Z > Hi ? At.Z-Hi : 0.;
			const double X = std::max(0., std::abs(At.X-(A+.5)*SwingStep+180.)-.5*SwingStep), Y = std::max(0., std::abs(At.Y-(B+.5)*SwingStep+180.)-.5*SwingStep);
			return X*X+Y*Y+T*T;
		};
		double Best = Over(Cell(At.X), Cell(At.Y));
		if (Best > 0.) { for (int A = 0; A < SwingCells; ++A) for (int B = 0; B < SwingCells; ++B) { Best = std::min(Best, Over(A, B)); } }
		return std::sqrt(Best);
	}

	/** Bend of an elbow or a knee about its hinge: 0 straight, negative the wrong way; and how far it bends sideways. Degrees. */
	inline void HingeOf(const FQ& Turn, double& Bend, double& Side)
	{
		const FV Along = Turn.Turn({1., 0., 0.});
		Bend = 57.29578*std::atan2(Along.Y, Along.X); Side = 57.29578*std::asin(std::clamp(Along.Z, -1., 1.));
	}

	/** A shoulder or a hip by what anybody can see: only from where the joints are, not from how the bones are rolled under the skin.
	 * Ahead and Out: where the upper bone points, degrees from hanging down, to the front and away from the body. Turned: which way elbow or
	 * knee point, against an arm that bends forward and a leg that bends back; plus is inward for an arm (a hand on the own belly), for a leg
	 * the knee falling outward. Sure: 0 for a straight limb, which points nowhere. */
	struct FSeen { double Ahead = 0., Out = 0., Turned = 0., Sure = 0., Bend = 0.; FV Along; };
	inline FSeen SeenOf(const FPose& P, bool bLeg, int Side)
	{
		const FV Tall = bLeg ? (P.B[Spine2].T-(P.B[Of(Thigh, 0)].T+P.B[Of(Thigh, 1)].T)*.5).Unit() : (P.B[Neck1].T-P.B[Spine2].T).Unit();
		const FV Left = (bLeg ? P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T : P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left);
		const auto In = [&](const FV& V) { return FV{V.Dot(Left)*(Side ? -1. : 1.), V.Dot(Front), V.Dot(Tall)}; }; // (out, ahead, up: the same for both sides)
		const FV A = P.B[Of(bLeg ? Thigh : Upper, Side)].T, B = P.B[Of(bLeg ? Calf : Lower, Side)].T, C = P.B[Of(bLeg ? Foot : Hand, Side)].T;
		const FV D = In(B-A).Unit(), F = In(C-B).Unit(), Bent = F.Across(D);
		FSeen S; S.Along = D; S.Bend = 57.29578*std::acos(std::clamp(D.Dot(F), -1., 1.)); S.Sure = Ease(.2, .42, Bent.Size())*Ease(.05, .3, 1.-D.X*D.X);
		S.Ahead = 57.29578*std::atan2(D.Y, -D.Z); S.Out = 57.29578*std::asin(std::clamp(D.X, -1., 1.));
		const FV Is = FV{0., bLeg ? D.Z : -D.Z, bLeg ? -D.Y : D.Y}.Across(D).Unit(), Now = Bent.Unit(); // (raised to the front first, then out to the side)
		S.Turned = S.Sure > 0. ? 57.29578*std::atan2(D.Dot(Is.Cross(Now)), Is.Dot(Now)) : 0.;
		return S;
	}

	inline double PastEnds(const FQ& Turn, int J)
	{
		if (J != JElbow && J != JKnee) { return 0.; }
		double Bend, Side; HingeOf(Turn, Bend, Side);
		const double Back = J == JElbow ? 8. : 10., Shut = J == JElbow ? 152. : 158.;
		return std::max({0., -Back-Bend, Bend-Shut, std::abs(Side)-14.});
	}
}
