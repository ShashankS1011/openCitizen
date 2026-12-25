#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// What a face does when nothing is asked of it, and what makes it smile. A mood used to be worn like a mask: a third of the people smiled with their
// eyes half shut from morning to night, by themselves as well, and others scowled. A smile is an answer to something: it comes in half a second, stays a
// moment, goes slower than it came, and one corner of the mouth is always first. No engine types (Tests/Characters/RestFace.cpp).
namespace SpaceRestFace
{
	inline float Ease(float A, float B, float X) { const float T = std::clamp((X-A)/(B-A), 0.f, 1.f); return T*T*(3.f-2.f*T); }

	struct FDice
	{
		std::uint32_t S = 0x51A7F321u;
		float Roll() { S ^= S << 13; S ^= S >> 17; S ^= S << 5; return static_cast<float>(S >> 8)/16777216.f; }
		float In(float A, float B) { return A+(B-A)*Roll(); }
	};

	enum class EKind : std::uint8_t { Plain, Cheerful, Guarded, Angry };

	struct FSees
	{
		EKind Kind = EKind::Plain;
		bool bCompany = false; // in a talk, with you or with a neighbour
		bool bSpeaks = false;
		bool bMeets = false;   // their eyes are on somebody just now
		bool bTense = false;   // a weapon up, a fight: the mood is worn in full
		float Glad = 0.f, Cross = 0.f; // what they are doing gives them a reason, 0 to 1 (a hand to shake, a quarrel)
	};

	class FSmile
	{
	public:
		float Side[2] = {}; // left, right: 0 to 1 of the mouth's corner
		float Eyes = 0.f;   // how far the cheeks come up with it
		float Mood = 0.f;   // how much of a scowl is worn: that needs a reason as well
		float Rest[2] = {}, Brow[2] = {}; // how this face hangs when nothing pulls at it

		void Begin(std::uint32_t Seed)
		{
			D.S = Seed*2654435761u | 1u; for (int I = 0; I < 4; ++I) { D.Roll(); }
			First = D.Roll() < .5f ? 0 : 1; Lop = D.In(.10f, .28f); Lag = D.In(.03f, .11f);
			const float Low = D.In(0.f, .05f), Off = D.In(-.028f, .028f), Up = D.In(-.035f, .035f);
			Rest[0] = std::max(0.f, Low+Off); Rest[1] = std::max(0.f, Low-Off); Brow[0] = std::max(0.f, Up); Brow[1] = std::max(0.f, -Up);
			Next = D.In(15.f, 90.f); Age = 100.f; Pause = 0.f;
		}

		void Step(const FSees& In, float Dt)
		{
			if (Dt <= 0.f) { return; }
			const bool bWarm = In.Kind == EKind::Cheerful, bPlain = In.Kind == EKind::Plain;
			Age += Dt; Pause -= Dt; Next -= Dt; Dark -= Dt;
			// Guarded and angry people: when somebody comes up to them, looks at them or tells them something, for a few seconds. And as long as it is serious.
			const auto Darkens = [&](float Often, float Size, float Long) { if (In.Kind >= EKind::Guarded && Dark < -4.f && D.Roll() < (In.Kind == EKind::Angry ? 1.25f : 1.f)*Often) { Scowl = Size*(In.Kind == EKind::Angry ? 1.f : .8f); Dark = D.In(1.6f, 4.5f)*Long; } };
			if (In.bCompany && !bCompany) { Darkens(.8f, D.In(.6f, .95f), 1.2f); }
			else if (In.bMeets && !bMeets) { Darkens(.4f, D.In(.4f, .7f), .8f); }
			else if (In.bSpeaks && !bSpeaks) { Darkens(.45f, D.In(.45f, .9f), 1.f); }
			const auto Wants = [&](float Warm, float Plain, float Size, float Long) { if (Pause <= 0.f && !In.bTense && D.Roll() < (bWarm ? Warm : bPlain ? Plain : In.Kind == EKind::Guarded ? .2f*Plain : 0.f)) { Smile(Size*(bWarm ? 1.f : .62f), Long); } };
			if (In.bCompany && !bCompany) { Wants(.92f, .6f, D.In(.62f, .95f), 1.f); Next = D.In(6.f, 14.f); }          // well met
			else if (!In.bCompany && bCompany) { Wants(.5f, .25f, D.In(.4f, .7f), .6f); Next = D.In(25.f, 90.f); }       // and goodbye
			else if (In.bMeets && !bMeets && !In.bCompany) { Wants(.35f, .12f, D.In(.3f, .55f), .5f); }                  // eyes that met
			else if (In.bSpeaks && !bSpeaks && In.bCompany) { Wants(.35f, .12f, D.In(.4f, .8f), .7f); }                  // something said with a smile
			else if (Next <= 0.f)
			{
				if (In.bCompany) { Wants(.7f, .35f, D.In(.35f, .85f), .9f); } else { Wants(.55f, .08f, D.In(.22f, .42f), .5f); } // (at what is told; at a thought)
				Next = In.bCompany ? D.In(7.f, 18.f) : D.In(35.f, 110.f);
			}
			if (In.Glad > .1f && !bGlad && !In.bTense) { Smile((.3f+.65f*In.Glad)*(In.Kind >= EKind::Guarded ? .55f : 1.f), .45f); }
			bGlad = In.Glad > .1f;
			bCompany = In.bCompany; bMeets = In.bMeets; bSpeaks = In.bSpeaks;
			const float Trace = bWarm && In.bCompany ? .10f : 0.f;
			Kept += (Trace-Kept)*(1.f-std::exp(-1.2f*Dt));
			for (int S = 0; S < 2; ++S)
			{
				const bool bLeads = S == First; // (the stronger corner comes first and goes last)
				const float Up = Ease(0.f, Coming, Age-(bLeads ? 0.f : Lag)), Off = Ease(0.f, bLeads ? Going : .86f*Going, Age-Coming-Stays);
				Side[S] = std::max(Kept, Size*Up*(1.f-Off))*(bLeads ? 1.f : 1.f-Lop);
			}
			const float Both = .5f*(Side[0]+Side[1]);
			Eyes = Both*Ease(.2f, .8f, Both); // (a small smile is the mouth's alone)
			const float Wear = In.bTense ? 1.f : std::max(Dark > 0.f ? Scowl : 0.f, In.Cross);
			Mood += (Wear-Mood)*(1.f-std::exp(-(In.bTense ? 6.f : Wear > Mood ? 4.5f : 1.3f)*Dt)); // (comes in half a second, goes in two)
		}

	private:
		void Smile(float InSize, float Long)
		{
			Size = std::min(InSize, 1.f); Coming = D.In(.32f, .6f); Stays = D.In(1.f, 3.6f)*Long; Going = D.In(1.f, 2.f); Age = 0.f;
			Pause = Coming+Stays+Going+D.In(3.f, 7.f);
		}
		FDice D;
		int First = 0;
		float Lop = .2f, Lag = .06f, Next = 30.f, Age = 100.f, Pause = 0.f, Kept = 0.f, Dark = -9.f, Scowl = 0.f, Size = 0.f, Coming = .4f, Stays = 1.f, Going = 1.4f;
		bool bCompany = false, bMeets = false, bSpeaks = false, bGlad = false;
	};

	/** Eyes with nothing to look at in particular: they jump and rest, and they are where the head is turning to before it is there. */
	class FGaze
	{
	public:
		float Yaw = 0.f, Pitch = 0.f; // radians, off straight ahead; right and up
		bool bBlinks = false;         // they jumped far: mostly somebody blinks on that

		void Begin(std::uint32_t Seed) { D.S = (Seed^0x9E3779B9u)*2654435761u | 1u; for (int I = 0; I < 4; ++I) { D.Roll(); } Rest = D.In(.3f, 2.f); }
		/** How fast the head turns, radians a second; bHeld: their eyes are on somebody, who has them. */
		void Step(float HeadYaw, float HeadPitch, bool bHeld, float Dt)
		{
			bBlinks = false;
			if (Dt <= 0.f) { return; }
			Rest -= Dt;
			if (Rest <= 0.f)
			{
				// Mostly near where they looked; now and then at something else, and after that back again.
				const float Was = At[0]; const bool bFar = !bHeld && std::abs(Was) < .08f && D.Roll() < .4f;
				const float Way = D.Roll() < .5f ? -1.f : 1.f;
				At[0] = bFar ? Way*D.In(.10f, .26f) : D.In(-.045f, .045f); At[1] = bFar ? D.In(-.10f, .05f) : D.In(-.03f, .02f);
				Rest = bFar ? D.In(.5f, 1.6f) : D.In(.6f, 3.f);
				bBlinks = std::abs(At[0]-Was) > .13f && D.Roll() < .45f;
			}
			const float Free = bHeld ? 0.f : 1.f;
			const float Ahead[2] = {std::clamp(HeadYaw*.16f, -.34f, .34f), std::clamp(HeadPitch*.12f, -.16f, .16f)};
			for (int I = 0; I < 2; ++I)
			{
				Lead[I] += (Ahead[I]-Lead[I])*(1.f-std::exp(-18.f*Dt));
				Now[I] += (At[I]-Now[I])*(1.f-std::exp(-55.f*Dt)); // (a jump of the eye takes a twentieth of a second)
			}
			On += std::clamp(Free-On, -5.f*Dt, 5.f*Dt);
			Yaw = On*std::clamp(Now[0]*(1.f-Ease(.05f, .2f, std::abs(Lead[0])))+Lead[0], -.42f, .42f); Pitch = On*std::clamp(Now[1]+Lead[1], -.25f, .2f);
		}

	private:
		FDice D;
		float At[2] = {}, Now[2] = {}, Lead[2] = {}, Rest = 1.f, On = 0.f;
	};
}
