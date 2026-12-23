#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// The body as the last solves see it: 55 bones in the body's own space (+X to its left, +Y ahead, +Z up, cm).
// No engine types: the clipping check (Tools/qa/body) runs this very code on poses recorded in the game (-BodyTape).
namespace SpaceBody
{
	struct FV
	{
		double X = 0., Y = 0., Z = 0.;
		FV operator+(const FV& B) const { return {X+B.X, Y+B.Y, Z+B.Z}; }
		FV operator-(const FV& B) const { return {X-B.X, Y-B.Y, Z-B.Z}; }
		FV operator-() const { return {-X, -Y, -Z}; }
		FV operator*(double S) const { return {X*S, Y*S, Z*S}; }
		FV& operator+=(const FV& B) { X += B.X; Y += B.Y; Z += B.Z; return *this; }
		double Dot(const FV& B) const { return X*B.X+Y*B.Y+Z*B.Z; }
		FV Cross(const FV& B) const { return {Y*B.Z-Z*B.Y, Z*B.X-X*B.Z, X*B.Y-Y*B.X}; }
		double Size() const { return std::sqrt(Dot(*this)); }
		FV Unit(const FV& Else = {0.,0.,1.}) const { const double L = Size(); return L > 1.e-7 ? *this*(1./L) : Else; }
		FV Across(const FV& N) const { return *this-N*Dot(N); }
		FV Capped(double Most) const { const double L = Size(); return L > Most ? *this*(Most/L) : *this; }
	};

	struct FQ
	{
		double X = 0., Y = 0., Z = 0., W = 1.;
		FQ operator*(const FQ& B) const
		{
			return {W*B.X+X*B.W+Y*B.Z-Z*B.Y, W*B.Y-X*B.Z+Y*B.W+Z*B.X, W*B.Z+X*B.Y-Y*B.X+Z*B.W, W*B.W-X*B.X-Y*B.Y-Z*B.Z};
		}
		FQ Inv() const { return {-X, -Y, -Z, W}; }
		FQ Unit() const { const double L = std::sqrt(X*X+Y*Y+Z*Z+W*W); return L > 1.e-9 ? FQ{X/L, Y/L, Z/L, W/L} : FQ{}; }
		FV Turn(const FV& V) const { const FV A{X, Y, Z}, T = A.Cross(V)*2.; return V+T*W+A.Cross(T); }
		/** As a rotation vector, the short way round. */
		FV Vec() const
		{
			const double S = std::sqrt(X*X+Y*Y+Z*Z), Sign = W < 0. ? -1. : 1.;
			if (S < 1.e-9) { return FV{X, Y, Z}*(2.*Sign); }
			return FV{X, Y, Z}*(Sign*2.*std::atan2(S, W*Sign)/S);
		}
		static FQ Of(const FV& R)
		{
			const double A = R.Size();
			if (A < 1.e-9) { return FQ{.5*R.X, .5*R.Y, .5*R.Z, 1.}.Unit(); }
			const double S = std::sin(.5*A)/A;
			return {R.X*S, R.Y*S, R.Z*S, std::cos(.5*A)};
		}
		/** The shortest turn from one direction to another. */
		static FQ Between(const FV& From, const FV& To)
		{
			const FV A = From.Unit(), B = To.Unit();
			const double D = A.Dot(B);
			if (D < -.999999)
			{
				const FV Side = (std::abs(A.X) < .8 ? FV{1.,0.,0.} : FV{0.,1.,0.}).Across(A).Unit();
				return {Side.X, Side.Y, Side.Z, 0.};
			}
			const FV C = A.Cross(B);
			return FQ{C.X, C.Y, C.Z, 1.+D}.Unit();
		}
	};
	inline FQ Part(const FQ& Q, double T) { return FQ::Of(Q.Vec()*T); }
	inline FQ Mix(const FQ& A, const FQ& B, double T) { return (Part(B*A.Inv(), T)*A).Unit(); }
	inline FV Mix(const FV& A, const FV& B, double T) { return A+(B-A)*T; }
	inline double Mix(double A, double B, double T) { return A+(B-A)*T; }
	inline double Ease(double T) { T = std::clamp(T, 0., 1.); return T*T*(3.-2.*T); }
	inline double Ease(double A, double B, double V) { return Ease((V-A)/(B-A)); }

	/** A bone: where it is and how it is turned. */
	struct FX
	{
		FQ R; FV T;
		FV At(const FV& P) const { return R.Turn(P)+T; }
		FV Local(const FV& P) const { return R.Inv().Turn(P-T); }
		FX operator*(const FX& Child) const { return {(R*Child.R).Unit(), At(Child.T)}; } // (this one is the parent)
		FX To(const FX& Of) const { return {(R.Inv()*Of.R).Unit(), Local(Of.T)}; }        // Of, as this one sees it
	};

	enum EBone : std::uint8_t
	{
		Pelvis, Spine1, Spine2, Spine3, Spine4, Spine5, Neck1, Neck2, Head,
		SideL, // the 23 of the left side from here, then the same of the right
		Collar = 0, Upper, Lower, Hand, Thumb1, Thumb2, Thumb3, Index1, Index2, Index3, Middle1, Middle2, Middle3, Ring1, Ring2, Ring3, Pinky1, Pinky2, Pinky3,
		Thigh, Calf, Foot, Ball, PerSide,
		Count = SideL+2*PerSide
	};
	constexpr int Of(int Bone, int Side) { return SideL+Side*PerSide+Bone; } // Side: 0 left, 1 right

	inline const char* BoneName(int I)
	{
		static const char* const Names[Count] = {"pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head",
			"clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "thumb_01_l", "thumb_02_l", "thumb_03_l", "index_01_l", "index_02_l", "index_03_l", "middle_01_l", "middle_02_l", "middle_03_l",
			"ring_01_l", "ring_02_l", "ring_03_l", "pinky_01_l", "pinky_02_l", "pinky_03_l", "thigh_l", "calf_l", "foot_l", "ball_l",
			"clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "thumb_01_r", "thumb_02_r", "thumb_03_r", "index_01_r", "index_02_r", "index_03_r", "middle_01_r", "middle_02_r", "middle_03_r",
			"ring_01_r", "ring_02_r", "ring_03_r", "pinky_01_r", "pinky_02_r", "pinky_03_r", "thigh_r", "calf_r", "foot_r", "ball_r"};
		return Names[I];
	}
	/** The bone each one hangs from, among these. */
	inline int Above(int I)
	{
		if (I < SideL) { return I-1; }
		const int B = (I-SideL)%PerSide, S = I-B;
		switch (B)
		{
		case Collar: return Spine5;
		case Upper: case Lower: case Hand: return I-1;
		case Thumb1: case Index1: case Middle1: case Ring1: case Pinky1: return S+Hand;
		case Thigh: return Pelvis;
		default: return I-1;
		}
	}

	struct FPose { FX B[Count]; };

	/** What the solves have to know about somebody, besides the pose. Plain numbers, written to the tape as they stand. */
	struct FInput
	{
		float Dt = 0.f;
		float Speed = 0.f;               // over the ground, cm/s
		float Hold[2] = {0.f, 0.f};      // how much each hand is where it is for a reason in the world (a table, a cup at the lips), 0 to 1
		float OnBody[2] = {0.f, 0.f};    // how much it is meant to lie on their own body (a pocket, folded arms)
		float Link = 0.f;                // how much one thing is in both hands
		float Armed = 0.f, Aim = 0.f, Cover = 0.f, Reload = -1.f;
		float Seated = 0.f, Kneel = 0.f, Act = 0.f; // Act: an everyday act has the arms
		float Effort = 0.f;
		std::uint8_t bWalking = 0, bAir = 0, bDead = 0, bOther = 0; // bOther: a ship's seat, a climb, a ride: hands off
		std::uint8_t From[2] = {0, 0}, To[2] = {0, 0}, Item[2] = {0, 0}, bOwnEyes = 0, Pockets = 0; // Pockets: a bit for each hand
		float T[2] = {1.f, 1.f};
		float Butt = 0.f;                // of a weapon with a stock: how far behind the grip it ends, cm (negative)
		float Gun[7] = {0.f, 0.f, 0.f, 1.f, 0.f, 0.f, 0.f};          // the weapon in the right hand: turn, place
		float World[3] = {0.f, 0.f, 0.f}, WorldTurn[4] = {0.f, 0.f, 0.f, 1.f}; // the body in the world, from where the tape began
	};
}
