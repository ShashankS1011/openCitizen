#pragma once

#include "SpaceDailyFeel.h"
#include "SpaceRestFace.h"

// What a face does with the reasons of the day that are neither a smile nor a scowl: a load that is heavy, a friend who has fallen, a gun, a thought, a
// long shift, a yawn. Each comes in its own time and wears off, for nobody holds a strong face for long. No engine types (Tests/Characters/FaceReason.cpp).
namespace SpaceFaceReason
{
	using SpaceDaily::EFeel;
	enum EPart : std::uint8_t { BrowDown, BrowIn, BrowOuter, Wide, Squint, Cheek, Lid, Nose, Corner, Stretch, Press, Jaw, Parts };

	/** How a reason is worn. Full: each part at strength 1. Comes and Goes: seconds. Keeps: what is left of it after some three seconds. */
	struct FWorn { EFeel Kind; float Comes, Goes, Keeps; float Full[Parts]; };
	inline constexpr FWorn All[] = {
		//                                    down  in   outer wide  squint cheek lid  nose  corner stretch press jaw
		{EFeel::Sorry,  .70f, 1.6f, .70f, {.10f, .62f, .00f, .00f, .06f, .00f, .06f, .00f, .30f, .00f, .12f, .00f}},
		{EFeel::Fear,   .18f, 1.3f, .55f, {.14f, .60f, .30f, .62f, .00f, .00f, .00f, .00f, .06f, .34f, .00f, .07f}},
		{EFeel::Effort, .30f, .80f, .75f, {.60f, .00f, .00f, .00f, .50f, .36f, .10f, .30f, .00f, .18f, .55f, .00f}},
		{EFeel::Weary,  .90f, 1.8f, .85f, {.00f, .26f, .00f, .00f, .00f, .00f, .30f, .00f, .24f, .00f, .00f, .03f}},
		{EFeel::Think,  .60f, 1.0f, .80f, {.40f, .00f, .26f, .00f, .24f, .00f, .00f, .00f, .06f, .00f, .32f, .00f}},
		{EFeel::Squint, .30f, .70f, 1.0f, {.38f, .00f, .00f, .00f, .75f, .36f, .00f, .10f, .00f, .00f, .00f, .00f}},
		{EFeel::Yawn,   .30f, .60f, 1.0f, {.10f, .34f, .00f, .00f, .20f, .20f, .80f, .12f, .00f, .24f, .00f, .74f}},
	};
	inline constexpr int Count = sizeof(All)/sizeof(All[0]);

	class FFace
	{
	public:
		float Now[Parts][2] = {}; // left and right, 0 to 1
		float Mouth = 0.f;        // how much of the mouth this has: whoever speaks needs it for the words

		void Begin(std::uint32_t Seed)
		{
			SpaceRestFace::FDice D; D.S = (Seed^0x6C8E9CF5u)*2654435761u | 1u; for (int I = 0; I < 4; ++I) { D.Roll(); }
			Strong = D.Roll() < .5f ? 0 : 1; Lop = D.In(.08f, .24f); Own = D.In(.6f, .85f); // (people hide most of it; an actor would not)
		}
		/** Speaking: 0 to 1, how much of the mouth the words have. Other: a laugh or a pain that has the whole face. */
		void Step(EFeel Kind, float Strength, float Speaking, float Other, float Dt)
		{
			if (Dt <= 0.f) { return; }
			Strength = std::clamp(Strength, 0.f, 1.f);
			for (int P = 0; P < Parts; ++P) { Now[P][0] = Now[P][1] = 0.f; }
			for (int K = 0; K < Count; ++K)
			{
				const FWorn& W = All[K]; const bool bOn = Kind == W.Kind && Strength > .03f;
				Since[K] = bOn ? Since[K]+Dt : 0.f;
				float Want = bOn ? Strength*(1.f-(1.f-W.Keeps)*SpaceRestFace::Ease(1.5f, 4.5f, Since[K])) : 0.f;
				// (A yawn is a thing with a beginning and an end, however long the hand stays up.)
				if (W.Kind == EFeel::Yawn && bOn) { Want *= SpaceRestFace::Ease(.2f, 1.7f, Since[K])*(1.f-SpaceRestFace::Ease(3.f, 4.1f, Since[K])); }
				// Two steps one behind the other: it neither starts nor ends with a jerk.
				const float Rate = 3.4f/(Want > On[K] ? W.Comes : W.Goes);
				Half[K] += (Want-Half[K])*(1.f-std::exp(-Rate*Dt)); On[K] += (Half[K]-On[K])*(1.f-std::exp(-Rate*Dt));
				if (On[K] < .002f) { continue; }
				const float Size = On[K]*(W.Kind == EFeel::Yawn ? 1.f : Own)*(1.f-std::clamp(Other, 0.f, 1.f));
				for (int P = 0; P < Parts; ++P)
				{
					const float V = Size*W.Full[P]*(P >= Corner ? 1.f-std::clamp(Speaking, 0.f, 1.f) : 1.f);
					// Lids and jaw belong to both sides alike; one brow goes up on a thought, not two.
					const float Weak = P == Lid || P == Jaw ? 1.f : P == BrowOuter && W.Kind == EFeel::Think ? .1f : 1.f-Lop;
					Now[P][Strong] = std::max(Now[P][Strong], V); Now[P][1-Strong] = std::max(Now[P][1-Strong], V*Weak);
				}
			}
			Mouth = std::max({Now[Corner][Strong], Now[Stretch][Strong], Now[Press][Strong], Now[Jaw][Strong]});
		}
		bool Any() const { for (const float V : On) { if (V > .01f) { return true; } } return false; }

	private:
		float On[Count] = {}, Half[Count] = {}, Since[Count] = {};
		int Strong = 0; float Lop = .15f, Own = 1.f;
	};
}
