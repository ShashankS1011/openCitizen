// A resident's face, eyes and gestures share a clock with the voice. Pure C++ so
// the cooked speech banks can be auditioned and checked outside the editor.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace SpaceSpeech
{
	// Bytes 0..2 retain the original jaw, rounding and lip seal. Only the
	// selected take becomes floats. The rest of a bank remains on disk.
	constexpr int PoseSize(std::uint32_t Magic)
	{
		return Magic == 0x324f5653u ? 8 : (Magic == 0x314f5653u ? 3 : 0);
	}

	struct FViseme
	{
		float Spread = 0.f;
		float Tip = 0.f;
		float Dental = 0.f;
		float Bite = 0.f;
		float Accent = 0.f;
		bool Timed = false;

		static FViseme Read(const std::uint8_t* Frame)
		{
			return {Frame[3]/255.f,Frame[4]/255.f,Frame[5]/255.f,Frame[6]/255.f,Frame[7]/255.f,true};
		}

		float Salience(float Opening) const
		{
			// Give a stressed, narrow vowel a chance to carry the gesture.
			// Keep pauses and bilabial closures silent.
			return Timed ? std::clamp(Opening * (.76f + .61f*Accent),0.f,1.f) : Opening;
		}

		static FViseme Between(const FViseme& A, const FViseme& B, float Alpha)
		{
			if (!A.Timed || !B.Timed) { return {}; }
			const float T = std::clamp(Alpha,0.f,1.f);
			const float Smooth = T*T*(3.f-2.f*T);
			const auto Mix = [Smooth](float X, float Y) { return X+(Y-X)*Smooth; };
			return {Mix(A.Spread,B.Spread), Mix(A.Tip,B.Tip), Mix(A.Dental,B.Dental),
				Mix(A.Bite,B.Bite), Mix(A.Accent,B.Accent),true};
		}
	};

	// The same time and turn identity drive the larger facial expressions.
	// A replay preserves the accent pattern without a second interruption.
	struct FTurnTime
	{
		float Time = -1.f;
		float Gap = 0.f;
		float Cut = 0.f;
		float Wait = 0.f;
		std::uint32_t Variant = 0u;
	};

	struct FCue
	{
		float Yaw = 0.f;       // signed radians, in the speaker's frame
		float Pitch = 0.f;
		float Roll = 0.f;
		float Glance = 0.f;   // signed, temporary release of eye contact
		float Brow = 0.f;
		float HandTime = 0.f;
		float HandDuration = 0.f;
		float HandStrength = 0.f;
		bool bAnswer = false;
		float StrokeAt = 0.f; // time of the stressed vowel within this movement
		float Energy = 0.f;
		std::uint32_t Variation = 0;
		float Turn = 0.f;     // independent ribcage angles, in mesh space
		float Lean = 0.f;
		float Shift = 0.f;
		bool bConversation = false;
		bool bHandsFree = false;
		bool bAddressed = false;
		bool bLeadRight = false;
		std::uint8_t Opening = 0;
		FTurnTime Face;

		bool HasPosture() const { return std::abs(Turn) + std::abs(Lean) + std::abs(Shift) > .0002f; }
	};

	inline float Ramp(float P)
	{
		const float T = std::clamp(P, 0.f, 1.f);
		return T * T * (3.f - 2.f * T);
	}

	inline float Pulse(float T, float Rise, float Fall)
	{
		return Ramp(1.f + T / Rise) * Ramp(1.f - T / Fall);
	}

	// Release eye contact briefly while considering the last line. The eyes
	// go first, then the head, then the shoulders. Keep listening between
	// these events. A street partner already supplies their own reply nod.
	inline void Listen(FCue& Out, float Wait, std::uint32_t Seed, bool bDirect)
	{
		Out.bConversation = true;
		if (!std::isfinite(Wait) || Wait <= .10f) { return; }
		const float Span = 7.4f + .19f * ((Seed >> 12) & 15u);
		const float T = std::fmod(Wait, Span);
		const auto Cycle = static_cast<std::uint32_t>(std::min(Wait / Span, 1.e8f));
		Seed = (Seed ^ (Cycle * 0x9e3779b9u)) * 1664525u + 1013904223u;
		const float Side = Seed & 0x4000u ? 1.f : -1.f;
		const float TiltAt = .78f + .036f * ((Seed >> 16) & 15u);
		const float Tilt = Pulse(T - TiltAt, .65f, 1.17f);
		const float Acknowledge = T - .57f - .031f * ((Seed >> 20) & 7u);
		if (bDirect && (Cycle == 0 || (Seed & 4u)))
		{
			Out.Pitch += .021f * Pulse(Acknowledge + .19f, .25f, .20f)
				- .068f * Pulse(Acknowledge, .21f, .34f);
			Out.Brow += .24f * Pulse(Acknowledge + .16f, .23f, .53f);
		}
		const float Break = T - 2.92f - .12f * ((Seed >> 24) & 15u);
		const float Look = Pulse(Break, .31f, .58f);
		Out.Glance += .68f * Side * Pulse(Break + .15f, .17f, .33f);
		Out.Yaw += Side * (.036f * Tilt + .065f * Look);
		Out.Pitch -= .029f * Look;
		Out.Roll += Side * (.052f * Tilt - .022f * Look);
		Out.Turn += Side * (.052f * Tilt + .045f * Pulse(Break - .12f, .42f, .81f));
		Out.Lean -= .036f * Pulse(T - TiltAt - .13f, .78f, 1.44f);
		Out.Shift -= Side * .026f * Tilt;
	}

	// A reply is an event. Capture how long the other person waited once, at
	// selection, before the audio clock resets. Replaying a recording doesn't
	// trigger the reaction. A different line can use the same stress markers.
	struct FReply
	{
		std::uint32_t Style = 0;
		float Cut = 0.f;
		float Wait = 0.f;
		bool Direct = false;
		bool Friendly = false;
		bool Guarded = false;
		std::uint8_t Opening = 0;

		static FReply Next(const FReply* Last, std::uint32_t Speaker, float Pause, bool Warm, bool Wary)
		{
			FReply Out;
			Out.Direct = true;
			Out.Friendly = Warm;
			Out.Guarded = Wary;
			Out.Style = (Speaker >> 7) * 2654435761u;
			// Neighbouring people often share the high bits of a voice seed.
			// Vary the first accent independently of the leading shoulder.
			Out.Opening = static_cast<std::uint8_t>(((Speaker * 0x9e3779b9u) >> 8) % 3u);
			if (Last && Last->Direct && std::isfinite(Pause))
			{
				Out.Style = Last->Style + 0x9e3779b9u;
				Out.Opening = static_cast<std::uint8_t>((Last->Opening + 1u) % 3u);
				Out.Cut = Ramp((-Pause - .08f)/.45f);
				Out.Wait = Ramp((Pause - .81f)/1.9f);
			}
			return Out;
		}

		void Apply(FCue& Out, float Time, float Duration, std::uint32_t Line) const
		{
			if (!Direct || !Out.bConversation || !std::isfinite(Time)) { return; }
			Out.bAddressed = true;
			Out.bLeadRight = (Style & 1u) != 0;
			Out.Opening = Opening;
			Out.Variation ^= Style;
			const float Side = Style & 0x400u ? -1.f : 1.f;
			// Eyes return immediately. A cut-off brings the head back slightly
			// before the next word, a delayed answer draws the shoulders in.
			const float T = Time - .19f;
			const float Start = Pulse(T, .19f, .38f);
			const float Body = Pulse(T - .13f, .29f, .61f);
			Out.Glance *= Ramp((Time - .20f)/.32f);
			Out.Brow += Start * (.07f + .25f*Cut + .12f*Wait);
			Out.Pitch += (.046f*Cut - .03f*Wait)*Start;
			Out.Roll += Side * (.023f*Cut + .044f*Wait)*Pulse(T-.06f, .23f, .64f);
			Out.Lean += (.043f*Cut - .047f*Wait)*Body;
			Out.Shift += Side * .022f * Body;

			// Carry a stance across syllables instead of returning to neutral
			// after every nod. Settle the shoulders behind the end of the line.
			const float Hold = Ramp((Time-.06f)/.67f)*Ramp((Duration+.86f-Time)/1.11f);
			Out.Turn += Side * (Guarded ? .072f : .046f)*Hold;
			Out.Lean += (Guarded ? .031f : Friendly ? -.024f : -.01f)*Hold;
			Out.Shift -= Side * .023f*Hold;
			Out.Roll -= Side * (Friendly ? .034f : .017f)*Hold;

			// The floor passes back to the player. A wary resident waits for
			// an answer instead of always nodding agreement.
			const float Gap = Time - Duration;
			const std::uint32_t Phase = Line ^ Style;
			Out.Face = {Time,Gap,Cut,Wait,Phase};
			const float Beat = Gap - .56f - .04f * ((Phase >> 8) & 7u);
			if (Guarded || (!Friendly && (Phase & 2u)))
			{
				const float Check = Pulse(Beat, .45f, .85f);
				Out.Brow += (Guarded ? .09f : .20f)*Check;
				Out.Pitch += (Guarded ? .038f : .021f)*Check;
				Out.Roll += Side * .038f*Check;
				Out.Lean += (Guarded ? .024f : -.026f)*Pulse(Beat-.13f, .55f, 1.20f);
			}
			Listen(Out, Gap, Phase, !Guarded && (Friendly || !(Phase & 2u)));
			Out.Brow = std::min(Out.Brow, 1.f);
		}
	};

	// Calibrated on the retargeted Social takes at 30 Hz. The two standing
	// one-hand takes contain a large change of footing. Their idle arm stays
	// on the base pose. The bilateral takes transfer above the hips only.
	enum class EHands : std::uint8_t { Legacy, Left, Right, Both, Seated };
	enum class ETake : std::uint8_t { Agree, Disagree, BenchL, BenchR };
	inline bool FitsPosture(EHands Hands, bool bSeated)
	{
		return Hands == EHands::Legacy || (Hands == EHands::Seated) == bSeated;
	}
	struct FStroke
	{
		ETake Take = ETake::Agree;
		EHands Hands = EHands::Legacy;
		float Time = 0.f;
		float Weight = 0.f;
		float Lift = 0.f; // radians about +X, scaled by the final arm weight
		float Sweep = 0.f; // inward arc of the right arm about mesh up
	};

	inline FStroke Stroke(const FCue& Cue, bool bSeated, bool bExplain, bool bOppose, bool Vary = true)
	{
		if (!Cue.bConversation || !Cue.bHandsFree || Cue.HandDuration < 1.17f ||
			Cue.HandTime <= 0.f || Cue.HandTime >= Cue.HandDuration) { return {}; }
		const bool bAlternate = (Cue.Variation & 0x40000u) != 0;
		const bool bSeatedAside = bSeated && !bExplain && !bOppose && Cue.bAddressed && Cue.bLeadRight;
		const bool Personal = Vary && Cue.bAddressed && !bSeated && !bOppose;
		const bool Right = Personal ? Cue.bLeadRight != Cue.bAnswer : Cue.bLeadRight;
		const bool Explain = bExplain && !Cue.bAnswer;
		const bool Offer = Personal && Explain && Cue.Opening == 1;
		FStroke Out;
		float Peak;
		if (bSeated)
		{
			Out.Hands = EHands::Seated;
			Out.Take = bExplain || bOppose || bSeatedAside ? ETake::BenchR : ETake::BenchL;
			Peak = bSeatedAside ? 15.f : Out.Take == ETake::BenchL ? 7.03f : (bAlternate ? 7.13f : 16.9f);
		}
		else if (bExplain && !bOppose && (!Personal || (Explain && Cue.Opening == 0)))
		{
			Out.Hands = EHands::Both;
			Out.Take = ETake::BenchR;
			Peak = bAlternate ? 12.73f : 15.f;
		}
		else if (Offer && Right && Cue.Energy > .48f)
		{
			// The right palm rises in a single broad sweep. Keep the
			// elbow close enough that it passes beside the speaker's face.
			Out.Hands = EHands::Right;
			Out.Take = ETake::BenchL;
			Out.Sweep = -.42f;
			Peak = 11.53f;
		}
		else if (Offer && !Right)
		{
			Out.Hands = EHands::Left;
			Out.Take = ETake::BenchR;
			Peak = bAlternate ? 12.73f : 15.f;
		}
		else if (Cue.bAddressed && Right && !bOppose)
		{
			// A shorter right-hand beat from the same take, with the other
			// shoulder at rest. The original beckon swings too far sideways.
			Out.Hands = EHands::Right;
			Out.Take = ETake::BenchR;
			Peak = bAlternate ? 15.f : 12.73f;
		}
		else
		{
			Out.Hands = EHands::Left;
			Out.Take = bOppose ? ETake::Disagree : ETake::Agree;
			Peak = bOppose ? 1.40f : 8.30f;
		}
		const float Lead = std::clamp(Cue.StrokeAt, .46f, std::min(.84f, Cue.HandDuration - .60f));
		const float Phase = Cue.HandTime - Lead;
		const float Rate = (Out.Sweep != 0.f ? .69f : .84f) + .014f * ((Cue.Variation >> 20) & 7u);
		const float Linger = Cue.bAddressed ? .10f + .023f * ((Cue.Variation >> 23) & 7u) : 0.f;
		const float Tail = std::min(Cue.HandDuration - Lead, .78f + .10f * Cue.Energy + Linger);
		const float Envelope = Ramp(1.f + Phase / std::min(.55f, Lead)) * Ramp((Tail - Phase) / .71f);
		Out.Time = Peak + (Phase - Linger * Ramp(Phase/.56f)) * Rate;
		Out.Weight = Envelope * ((bSeated ? .61f : .74f) + .16f * Cue.Energy);
		if (Cue.bAddressed)
		{
			// Preserve the capture's elbow bend, wrist and fingers. The
			// seated aside already opens at chest level on the lower base.
			Out.Lift = bOppose ? .30f : Out.Hands == EHands::Left ? .18f : .24f;
			Out.Weight = Envelope * ((bSeated ? .64f : .81f) + .11f * Cue.Energy);
			if (Personal)
			{
				// Even quiet beats should clear the caption at arm's length.
				// Let the broadest stroke settle below the eye line.
				Out.Weight = Envelope * (.858f + .062f * Cue.Energy);
				if (Out.Sweep != 0.f) { Out.Lift = .094f; Out.Weight *= .94f; }
				else if (Out.Hands == EHands::Right) { Out.Lift = .304f; Out.Weight *= 1.019f; }
				else if (Out.Hands == EHands::Left) { Out.Lift = Offer ? .284f : .207f; }
			}
			if (bSeated) { Out.Lift = bSeatedAside ? .06f : Out.Take == ETake::BenchL ? .24f : .16f; }
			if (bSeatedAside) { Out.Weight *= .89f; }
		}
		return Out;
	}

	// The resting sitter's right hand lies across the left. Lift it first
	// when opening the hands. Re-clasp in the reverse order on release.
	inline float LeftArm(EHands Hands, float Weight)
	{
		return Hands == EHands::Right ? 0.f : Hands == EHands::Seated ? .18f + .82f * Ramp(Weight / .64f) : 1.f;
	}

	// A new line can interrupt a listening tilt at any point. Let the head
	// settle faster than the trunk, without damping lip sync or eye darts.
	inline FCue Follow(const FCue& Last, FCue Next, float Dt)
	{
		if (Next.bConversation && Last.bConversation)
		{
			const float Head = std::exp(-20.f * std::max(Dt, 0.f));
			Next.Yaw += (Last.Yaw - Next.Yaw) * Head;
			Next.Pitch += (Last.Pitch - Next.Pitch) * Head;
			Next.Roll += (Last.Roll - Next.Roll) * Head;
		}
		if (Next.bHandsFree && Last.bHandsFree && (Next.bConversation || Last.HasPosture()))
		{
			const float Body = std::exp(-10.f * std::max(Dt, 0.f));
			Next.Turn += (Last.Turn - Next.Turn) * Body;
			Next.Lean += (Last.Lean - Next.Lean) * Body;
			Next.Shift += (Last.Shift - Next.Shift) * Body;
		}
		return Next;
	}

	// One upper-body sample even on interruption. Ease the old take down
	// before moving to a different stroke, then limit the new take's attack.
	// Contact, movement and higher-priority overlays bypass this entirely.
	template<class FSample>
	void Transition(FSample& Next, const FSample& Previous, float Dt)
	{
		const float Step = std::clamp(Dt, 0.f, .10f) * 2.65f;
		const float From = Previous.Hands == EHands::Legacy ? 0.f : Previous.Weight;
		const bool Cut = Next.Clip != Previous.Clip || Next.Hands != Previous.Hands
			|| Next.Time < Previous.Time - .04f || Next.Time > Previous.Time + .23f;
		if (From > .001f && (Cut || Next.Weight < From - Step))
		{
			Next = Previous;
			Next.Weight = std::max(0.f, From - Step);
			// Let the captured wrist continue its arc while the arm drops.
			Next.Time += (From - Next.Weight) * .12f;
		}
		else
		{
			Next.Weight = std::min(Next.Weight, From + Step);
		}
	}

	struct FTrack
	{
		struct FAccent
		{
			float At = 0.f;
			float Size = 0.f;
			float Side = 1.f;
			float Break = 0.f;
			float HandStart = 0.f;
			float HandEnd = 0.f;
			float StrokeAt = 0.f;
			std::uint32_t Variation = 0;
			bool bAnswer = false;
		};

		static constexpr int Capacity = 24;
		FAccent Accents[Capacity];
		int Count = 0;
		float Duration = 0.f;
		std::uint32_t LineSeed = 0;
		FReply Reply;

		// Select peaks with distinct attacks, favouring the first stressed vowel
		// after a pause. Look ahead in the audio track so the arms can lead speech.
		template<typename FJawAt>
		void Build(int Frames, float Step, std::uint32_t Seed, FJawAt JawAt)
		{
			Count = 0;
			Duration = 0.f;
			LineSeed = Seed;
			Reply = {};
			if (Frames < 3 || !std::isfinite(Step) || Step < .001f || Step > .25f) { return; }
			Duration = (Frames - 1) * Step;
			const int Separation = std::max(1, static_cast<int>(.98f / Step));
			const int LookAhead = std::max(1, static_cast<int>(.66f / Step));
			const int Pre = std::max(1, static_cast<int>(.12f / Step));
			const int Hold = std::max(1, static_cast<int>(.055f / Step));
			// Many short acknowledgements read better with a glance or a nod alone.
			const bool bHands = Duration > 3.2f || (Duration > 1.8f && (Seed % 5u) >= 2u);
			int Last = -Separation;
			float LastHand = -1.f;
			bool bAnswer = false;
			for (int I = 1; I < Frames - 1 && Count < Capacity; ++I)
			{
				if (I - Last < Separation || JawAt(I) < .35f) { continue; }
				int Pick = -1;
				float Best = .30f;
				float Quiet = 0.f;
				for (int J = I; J < std::min(I + LookAhead, Frames - 1); ++J)
				{
					const float V = JawAt(J);
					if (V < .35f || V < JawAt(J - 1) || V < JawAt(J + 1)) { continue; }
					int Before = J - 1;
					while (Before > 0 && J - Before < Pre && JawAt(Before) > .12f) { --Before; }
					int Start = Before;
					while (Start > 0 && Before - Start < 3 * Pre && JawAt(Start) < .12f) { --Start; }
					const float Gap = (Before - Start) * Step;
					const float Attack = V - JawAt(std::max(0, J - Pre));
					const float Width = JawAt(std::min(Frames - 1, J + Hold));
					const float Strength = .64f * V + .17f * Attack + .19f * Width + std::min(.22f, Gap);
					if (Strength <= Best) { continue; }
					Best = Strength;
					Pick = J;
					Quiet = Gap;
				}
				if (Pick < 0) { continue; }
				Last = Pick;
				Seed = Seed * 1664525u + 1013904223u;
				FAccent& Key = Accents[Count++];
				Key = {};
				Key.At = Pick * Step;
				Key.Size = std::clamp(Best * (.62f + .37f * ((Seed >> 16) / 65535.f)), .20f, 1.f);
				Key.Side = (Seed & 0x800u) ? 1.f : -1.f;
				if (Key.At > .92f && Key.At < Duration - .42f)
				{
					Key.Break = Ramp((Quiet - .07f) / .16f);
				}
				// Separate gesture strokes. Never wrap or switch a take at full weight.
				const float Begin = std::max(0.f, Key.At - .53f);
				const float End = std::min(Duration + .10f, Begin + 1.72f + .62f * Key.Size);
				if (bHands && Begin >= LastHand + .24f && End - Begin > .72f && (Count == 1 || Best > .53f))
				{
					Key.HandStart = Begin;
					Key.HandEnd = End;
					Key.StrokeAt = Key.At - Begin;
					Key.Variation = Seed;
					// A vowel in the first few frames gives the hands no
					// preparation. Aim at the next stressed syllable instead.
					if (Key.StrokeAt < .46f)
					{
						float Peak = .29f;
						const float Through = std::min(Begin + .84f, End - .60f);
						for (int J = Pick + 1; J < Frames - 1 && J * Step <= Through; ++J)
						{
							if (J * Step < Begin + .46f) { continue; }
							const float V = JawAt(J);
							const float Rank = V - .41f * (J * Step - Begin - .46f);
							if (Rank > Peak && V >= JawAt(J-1) && V >= JawAt(J+1))
							{
								Peak = Rank;
								Key.StrokeAt = J * Step - Begin;
							}
						}
					}
					Key.bAnswer = bAnswer;
					bAnswer = !bAnswer;
					LastHand = End;
				}
				I = Pick;
			}
		}

		FCue Sample(float Time, bool bPerform = false) const
		{
			FCue Out;
			Out.bConversation = bPerform;
			if (Time <= 0.f || Time >= Duration + .32f) { return Out; }
			const float Ease = Ramp(Time / .26f) * Ramp((Duration + .32f - Time) / .46f);
			for (int I = 0; I < Count; ++I)
			{
				const FAccent& Key = Accents[I];
				const float T = Time - Key.At;
				const float Weight = Key.Size * Ease;
				const float Raise = Pulse(T + .175f, .22f, .21f);
				const float Stress = Pulse(T - .045f, .216f, .29f);
				const float Turn = Pulse(T, .42f, .53f);
				Out.Pitch += Weight * (.041f * Raise - .071f * Stress);
				Out.Yaw += Weight * Key.Side * .036f * Turn;
				Out.Roll += Weight * Key.Side * .043f * Pulse(T + .075f, .31f, .52f);
				Out.Brow += Weight * Pulse(T + .075f, .22f, .29f);
				// Brief anticipatory glance away during a breath. Look back before the gesture resolves.
				Out.Glance += Ease * Key.Break * Key.Side * Pulse(T + .34f, .14f, .31f);
				if (bPerform)
				{
					// The chest initiates the turn, then settles behind the
					// nod. The gaze solver can still hold a stable eye line.
					const float Lead = Weight * Key.Side * Pulse(T + .09f, .51f, .71f);
					Out.Turn += .057f * Lead;
					Out.Shift -= .019f * Lead;
					Out.Lean -= .023f * Weight * Pulse(T - .08f, .44f, .60f);
					Out.Yaw += .048f * Weight * Key.Side * Key.Break * Pulse(T + .22f, .22f, .35f);
				}
				if (Time > Key.HandStart && Time < Key.HandEnd)
				{
					Out.HandTime = Time - Key.HandStart;
					Out.HandDuration = Key.HandEnd - Key.HandStart;
					Out.HandStrength = (.42f + .38f * Key.Size) * Ramp(Out.HandTime / .38f)
						* Ramp((Key.HandEnd - Time) / .51f);
					Out.bAnswer = Key.bAnswer;
					Out.StrokeAt = Key.StrokeAt;
					Out.Energy = Key.Size;
					Out.Variation = Key.Variation;
				}
			}
			return Out;
		}
	};
}
