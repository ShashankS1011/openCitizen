#pragma once

#include "SpaceSpeech.h"

// Changes in expression around a spoken reply. Keep the viseme clock,
// blink envelope and gaze solver independent of the slower face muscles.
namespace SpaceReplyFace
{
	struct FContour
	{
		float Smile = 1.f;
		float Cheek = 1.f;
		float InnerBrow = 1.f;
		float OuterL = 0.f;
		float OuterR = 0.f;
		float CornerL = 0.f;
		float CornerR = 0.f;
		float Intake = 0.f;

		static FContour At(const SpaceSpeech::FTurnTime& Turn, float Brow, float Glance, bool Warm, bool Guarded)
		{
			using SpaceSpeech::Pulse;
			using SpaceSpeech::Ramp;
			if (Turn.Time < 0.f) { return {}; }
			const float T = Turn.Time;
			const float Gap = Turn.Gap;
			const float Stress = std::clamp(Brow,0.f,1.f);
			const float Away = std::min(1.f,std::abs(Glance));
			const float Side = Turn.Variant & 0x1000000u ? -1.f : 1.f;
			const float Delay = .025f*((Turn.Variant>>12)&7u);
			const float Strength = .78f + .014f*((Turn.Variant>>5)&15u);
			const float Start = Pulse(T-.20f,.20f,.53f);
			const float Interrupt = Turn.Cut*Start;
			const float Weigh = Turn.Wait*Pulse(T-.30f,.28f,.68f);
			const float Land = Pulse(Gap-.09f,.34f,.62f);
			const float Ask = Pulse(Gap-.37f-Delay,.45f,1.04f);
			const float Rest = Ramp((Gap-.61f)*.83f);
			// The brow responds first. The outer arch follows one side of a
			// question and eases away during the wait for a response.
			FContour Out;
			const float Lift = Strength*(Guarded ? .56f : 1.f) *
				(.086f*Stress + .052f*Start + .078f*Interrupt + .042f*Weigh + .113f*Ask);
			const float Tilt = Side*(.25f + .24f*Ask + .19f*Weigh);
			Out.OuterL = Lift*(1.f+Tilt);
			Out.OuterR = Lift*(1.f-Tilt);
			Out.InnerBrow = (Guarded ? .90f : .70f) + .11f*Start + .12f*Stress - .09f*Rest;

			// The cheeks lead the turn of the mouth. While talking the
			// corners release between accents, then briefly lift on a warm
			// handoff. An interruption suppresses the initial smile.
			const float Hello = Pulse(T-.47f-Delay,.45f,.82f);
			const float Glow = Pulse(Gap-.25f-Delay,.41f,1.16f);
			const float Ease = .28f*Hello + .33f*Glow + .22f*Stress;
			const float Balance = .20f*Interrupt + .18f*Away + .10f*Weigh;
			if (!Guarded)
			{
				Out.Smile = std::clamp(.67f + Ease - Balance - .15f*Rest,.41f,1.f);
				Out.Cheek = std::clamp(.70f + .26f*Start + .22f*Land + .19f*Stress - .12f*Rest - .15f*Away,.46f,1.f);
				const float Corner = Strength*(Warm ? .085f : .036f)*(.67f*Hello + Glow)*(1.f-.74f*Interrupt);
				Out.CornerL = Corner*(1.f+Side*.36f);
				Out.CornerR = Corner*(1.f-Side*.36f);
			}
			Out.Intake = .041f*Pulse(Gap-.19f,.23f,.62f) + .023f*Weigh + .024f*Away;
			return Out;
		}

		// Filter across line cuts, a repeat during a word and the end of
		// the conversation. No changes to the base pose outside a turn.
		void Follow(const FContour& Goal, float Dt)
		{
			const float Step = std::clamp(Dt,0.f,.065f);
			const float Quick = 1.f-std::exp(-15.5f*Step);
			const float Slow = 1.f-std::exp(-8.6f*Step);
			OuterL += Quick*(Goal.OuterL-OuterL);
			OuterR += Quick*(Goal.OuterR-OuterR);
			InnerBrow += Quick*(Goal.InnerBrow-InnerBrow);
			Cheek += Quick*(Goal.Cheek-Cheek);
			Smile += Slow*(Goal.Smile-Smile);
			CornerL += Slow*(Goal.CornerL-CornerL);
			CornerR += Slow*(Goal.CornerR-CornerR);
			Intake += Slow*(Goal.Intake-Intake);
		}

		// Keep pressed lips and the narrow opening of rounded vowels intact.
		static float CornerShare(float Press, float Round)
		{
			return 1.f-std::clamp(1.4f*Press + .85f*Round,0.f,1.f);
		}
	};
}
