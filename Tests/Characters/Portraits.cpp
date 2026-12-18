#include "SpacePortraitRoster.h"
#include "SpacePortraitResponse.h"
#include "SpaceAttention.h"
#include "SpaceDaylight.h"
#include "SpaceSpeech.h"
#include <cassert>
#include <cmath>
#include <set>

using namespace SpacePortraits;

static FHead Head(uint32_t Seed)
{
	const uint32_t Identity = (Seed ^ (Seed >> 4) ^ (Seed>>11)) % 16;
	return {Identity + 1, 1 + Identity/2, (Identity & 2u) != 0u};
}

static void CheckPortraitLight()
{
	for (float Shift : {-1.f,-.03f,0.f,.03f,1.f})
	{
		assert(SkinRoughness(Shift) > .02f && SkinRoughness(Shift) < .065f);
		assert(IrisGain(true,Shift) > 1.8f && IrisGain(true,Shift) < 2.2f);
		assert(IrisGain(false,Shift) == IrisGain(true,Shift,0.f));
		assert(IrisGain(true,Shift,20.f)<3.1f);
	}
	// The raw relative response used to reach .68 on the pilot and
	// exceed 1.20 indoors for the dispatcher. Exercise both endpoints.
	for (const float Nominal : {.85f,.931f,.942f,.95f,1.101f,1.2f})
	{
		float Previous = 1.2f;
		for (int Day=0; Day<=200; ++Day)
		{
			const auto Relative = SpaceDaylight::ApertureTarget(.75, .02, Day/200., .49);
			const auto Pupil = PupilControl(Nominal,Relative);
			assert(Pupil>=.85f && Pupil<=1.2f && Pupil<Previous);
			Previous = Pupil;
		}
		assert(PupilControl(Nominal,1.) > Previous+.08f);
		assert(PupilControl(Nominal,1.1) > PupilControl(Nominal,1.));
	}
	assert(IrisShoulder(.104f)==1.f);
	assert(IrisShoulder(.385f)>.70f && IrisShoulder(.385f)<.75f);
	assert(IrisShoulder(1.f)>.4f && IrisShoulder(1.f)<.45f);
	for (int i=0; i<1000; ++i)
	{
		const float A=i*.002f;
		assert(IrisShoulder(A)*A<IrisShoulder(A+.002f)*(A+.002f));
	}
	// A service counter in a daylit shop. The camera exposure and the
	// small corneal patch stay independent of this correction.
	assert(DeckGain(0.) == 1. && DeckGain(.3) == 1.);
	assert(DeckGain(.93) > .20 && DeckGain(.93) < .21);
	for (int n=0; n<=100; ++n)
	{
		const double Room = n * .01;
		assert(DeckGain(Room) >= .20 && DeckGain(Room) <= 1.);
		assert(DeckGain(Room+.01) <= DeckGain(Room));
	}
	const double Bay = IndoorWeight(.794, .25, .52, 0.);
	assert(Bay > .999 && IndoorGain(Bay) > .205 && IndoorGain(Bay) < .206);
	for (double Room : {0., .4, .6, .79, 1.})
	for (double Day : {0., .05, .3, .9})
	for (double Sky : {0., .25, .50, .75, 1.})
	for (double Sun : {0., .1, .44, .45, 1.})
	{
		const double Weight = IndoorWeight(Room, Sky, Day, Sun);
		assert(Weight >= 0. && Weight <= 1. && IndoorGain(Weight) >= .205 - 1.e-9);
		assert(IndoorGain(Weight) <= IndoorGain(Weight,.68));
		assert(IndoorGain(Weight,.68) <= 1.);
		assert(std::abs(IndoorGain(Weight,.68) - (1.-.32*Weight))<1.e-9);
		if (Room <= .4 || Day <= .05 || Sky >= .75 || Sun >= .45)
		{
			assert(Weight == 0. && IndoorGain(Weight) == 1.);
		}
		for (int I = -180; I <= 180; ++I)
		{
			const double A = I * .01745329252;
			const double Turn = IndoorYaw(A, Weight);
			assert(Turn == -IndoorYaw(-A, Weight) && Turn * A >= 0.);
			assert(std::abs(Turn) <= .36 && std::abs(A + Turn) <= std::max(1., std::abs(A)));
			if (A == 0. || Weight == 0. || std::abs(A) >= 1.) { assert(Turn == 0.); }
		}
	}
	for (double Side : {-1., -.5, 0., .5, 1.})
	{
		for (double Sun : {-1., -.5, 0., .5, 1.})
		{
			assert(SkyWeight(Side, Sun) > 0.);
			assert(std::abs(SkyWeight(Side, Sun) + SkyWeight(-Side, Sun) - 2.) < 1.e-6);
			if (Side * Sun < 0.) { assert(SkyWeight(Side, Sun) > 1.); }
		}
	}
	for (double Room : {0., .35, 1.})
	for (double Day : {0., .4, 1.})
	for (double Sky : {0., .25, .5, .75, 1.})
	for (double Key : {0., .48, .96, 1.})
	{
		const double Fill = SkyFillKey(Key, Sky, Room, Day);
		assert(Fill >= 0. && Fill <= Key);
		if (Room == 1. || Sky == 0. || Day == 0.) { assert(Fill == Key); }
		const double Cd = SpaceDaylight::Bounce(Sky, Room, Day, Fill);
		assert(Cd >= SpaceDaylight::Bounce(Sky, Room, Day, Key));
		assert(Cd <= SpaceDaylight::Bounce(Sky, Room, Day, 0.));
	}
	// Compare peak normalization at the authored corneal roughness. The
	// renderer applies the reciprocal gain to the diffuse component only.
	for (double Distance : {130., 145., 160.})
	for (double Elevation : {.32, .425, .55})
	for (double Side : {-.5, 0., .5})
	{
		const auto Peak = [Distance, Elevation, Side](double Radius, bool Low)
		{
			// Front view. Lowering the light also changes V.H.
			const double X = std::sqrt(1. - Side*Side - Elevation*Elevation);
			const double Y = Side + .225;
			const double Z = Elevation + GlintElevationOffset(Elevation, Low);
			const double View = std::sqrt(.5 * (1. + X / std::sqrt(X*X + Y*Y + Z*Z)));
			const double Alpha = .075 * .075;
			const double Area = (1. - Alpha) * Radius / Distance;
			return 1. / (Alpha*Alpha + .25*Area*(3.*Alpha + Area)/(View + .001));
		};
		assert(std::abs(GlintGain * Peak(GlintRadiusCm, true) / Peak(8.5, false) - 1.) < .05);
	}
}

static void CheckExpression()
{
	const FExpression Legacy;
	assert(Legacy.SmileScale(0.f, 0.f) == 1.f && Legacy.Lift(0.f, 0.f, 0.f) == 0.f);
	for (int Hz : {12, 24, 30, 60, 120, 240})
	{
		const float Step = 1.f - std::exp(-8.8f / float(Hz));
		FExpression Pose;
		for (int i=0; i<Hz; ++i) { Pose.Update(Step, true, true, true, true, 1.f, 0.f, 0.f, 1.f); }
		assert(std::abs(Pose.Attention-.192f)<.0001f && Pose.Warmth>.999f);
		assert(Pose.SmileScale(1.f, 0.f)>Pose.SmileScale(0.f, 0.f));
		assert(Pose.SmileScale(0.f, 0.f)>.75f && Pose.SmileScale(1.f, 1.f)<1.f);
		for (float Pitch : {-.4f, -.25f, -.01f, 0.f, .15f, .4f})
		{
			for (float Blink : {0.f, .2f, .5f, .8f, 1.f})
			{
				const auto Eyes = SpaceAttention::EyePose(0.f, Pitch, .035f, Blink);
				const float Extra = Pose.Lift(Blink, Eyes.Up, Eyes.Down);
				const float Lid = Eyes.LidRaise - Eyes.LidDrop + Extra;
				assert(Extra >= 0.f && Lid < .34f && Lid >= -.225f);
				if (Blink == 1.f) { assert(Lid == 0.f); }
				if (Eyes.Down >= .625f) { assert(Extra == 0.f); }
			}
		}
		for (int i=0; i<Hz; ++i) { Pose.Update(Step, false, false, true, true, 1.f, 1.f, 0.f, 1.f); }
		assert(Pose.Attention<.0001f && Pose.Warmth<.0002f);
		Pose.Update(1.f, true, false, false, true, 0.f, 0.f, 0.f, 1.f);
		const float Rest = Pose.Attention;
		Pose.Update(1.f, true, false, false, true, 0.f, 0.f, .032f, 1.f);
		assert(Rest>0.f && Pose.Attention>Rest && Pose.Attention<.055f);
	}
}

static void CheckBlink()
{
	for (int Hz=20; Hz<=240; ++Hz)
	for (float Alternate : {1.f, .25f, 1.4f, 2.f})
	{
		float Before = 0.f;
		float LegacyPeak = 0.f;
		float Time = 0.f;
		bool Closed = false;
		for (int Frame=0; Time < BlinkDuration; ++Frame)
		{
			const float Step = std::min(.05f, (Frame%2 ? Alternate : 1.f) / Hz);
			Time += Step;
			const float Now = EvaluateBlinkEnvelope(Time, Step, Before, false);
			const float Offset = BlinkOffset(Now, .03f, false);
			assert(Now >= 0.f && Now <= 1.f && Offset >= 0.f && Offset <= .03f);
			if (Closed) { assert(Now <= Before); }
			else { assert(Now >= Before); }
			if (Now == 1.f)
			{
				assert(Offset == 0.f);
				Closed = true;
			}
			Before = Now;
			LegacyPeak = std::max(LegacyPeak, EvaluateBlinkEnvelope(Time, Step, Before, true));
		}
		assert(Closed && Before == 0.f);
		if (Alternate == 1.f && (Hz == 24 || Hz == 25)) { assert(LegacyPeak < .94f); }
	}
}

static void CheckConversation()
{
	using namespace SpaceSpeech;
	FTrack Line;
	// Keep the initial nod on the first vowel. The hand needs time to
	// travel, so place its stroke on the next stressed syllable.
	Line.Build(401, .01f, 7u, [](int I) { return I == 10 ? 1.f : (I == 58 ? .67f : 0.f); });
	assert(Line.Count == 1 && Line.Accents[0].At < .11f);
	const auto Legacy = Line.Sample(.58f);
	assert(!Legacy.bConversation && Legacy.Turn == 0.f && Legacy.Lean == 0.f);
	assert(Stroke(Legacy, false, false, false).Weight == 0.f);
	auto Cue = Line.Sample(.58f, true);
	Listen(Cue, -.4f, Line.LineSeed, true);
	assert(std::abs(Cue.StrokeAt - .58f) < 1.e-5f);
	assert(Stroke(Cue, false, false, false).Weight == 0.f); // prop or work contact
	Cue.bHandsFree = true;
	for (bool Alternate : {false,true})
	{
		Cue.Variation = Alternate ? 0x40000u : 0;
		const auto Agree = Stroke(Cue, false, false, false);
		assert(Agree.Hands == EHands::Left && Agree.Take == ETake::Agree && Agree.Time == 8.30f);
		const auto Disagree = Stroke(Cue, false, true, true);
		assert(Disagree.Take == ETake::Disagree && Disagree.Time == 1.4f);
		const auto Explain = Stroke(Cue, false, true, false);
		assert(Explain.Hands == EHands::Both && Explain.Take == ETake::BenchR);
		assert(Explain.Time == (Alternate ? 12.73f : 15.f));
		const auto Sit = Stroke(Cue, true, true, false);
		assert(Sit.Hands == EHands::Seated && Sit.Time == (Alternate ? 7.13f : 16.9f));
		assert(Stroke(Cue, true, false, false).Time == 7.03f);
		assert(LeftArm(Sit.Hands, .1f) < .3f && LeftArm(Sit.Hands, .7f) == 1.f);
		assert(Agree.Weight > .76f && Sit.Weight < Agree.Weight);
	}
	Cue.HandDuration = .88f;
	assert(Stroke(Cue, true, true, false).Weight == 0.f);
	assert(FitsPosture(EHands::Seated, true) && !FitsPosture(EHands::Seated, false));
	assert(!FitsPosture(EHands::Both, true) && FitsPosture(EHands::Both, false));
	Cue.Turn = .052f;
	FCue Idle;
	Idle.bHandsFree = true;
	auto Release = Follow(Cue, Idle, 1.f/30.f);
	assert(Release.Turn > .03f && Release.Turn < Cue.Turn);
	assert(!Follow(Cue, {}, 1.f/30.f).HasPosture()); // Immediate release to a task
	for (int I = 0; I < 30; ++I) { Release = Follow(Release, Idle, 1.f/30.f); }
	assert(!Release.HasPosture());

	struct FSample
	{
		int Clip = 0;
		float Time = 0.f;
		float Weight = 0.f;
		EHands Hands = EHands::Legacy;
	};
	// The same bilateral asset has two very different hand positions.
	// A line change must not seek from one to the other under load.
	const FSample Old = {3,12.73f,.84f,EHands::Both};
	FSample Jump = {3,15.f,.8f,EHands::Both};
	Transition(Jump, Old, 1.f/30.f);
	assert(Jump.Time > 12.73f && Jump.Time < 12.75f && Jump.Weight < Old.Weight);
	for (int Hz : {12, 24, 30, 60, 120, 240})
	{
		const float Dt = 1.f / Hz;
		FSample Last;
		bool First = false, Second = false;
		for (int I = 0; I < 3*Hz; ++I)
		{
			const float T = I * Dt;
			auto Voice = Line.Sample(T, true);
			Listen(Voice, T-4.f, Line.LineSeed, true);
			Voice.bHandsFree = true;
			const auto Action = Stroke(Voice, false, false, false);
			FSample Next = {1, Action.Time, Action.Weight, Action.Hands};
			// Interrupt mid-accent with a different, already audible line.
			if (T >= .60f) { Next = {2, 12.f + T, .84f, EHands::Both}; }
			if (T > 1.7f) { Next = {}; }
			Transition(Next, Last, Dt);
			assert(std::abs(Next.Weight - Last.Weight) <= 2.66f * Dt);
			if (Next.Clip != Last.Clip) { assert(Last.Weight <= .001f); }
			First |= Next.Clip == 1 && Next.Weight > .70f;
			Second |= Next.Clip == 2 && Next.Weight > .80f;
			Last = Next;
		}
		assert(First && Second && Last.Weight == 0.f);
	}
	for (uint32_t Seed = 1; Seed <= 32; ++Seed)
	{
		FCue Last;
		bool Nod = false, Shift = false, Look = false;
		for (int I = 0; I <= 1800; ++I)
		{
			FCue Next;
			Listen(Next, I / 60.f, Seed * 2654435761u, true);
			Next.bHandsFree = true;
			const auto Now = Follow(Last, Next, 1.f/60.f);
			assert(std::abs(Now.Pitch - Last.Pitch) < .012f && std::abs(Now.Yaw - Last.Yaw) < .009f);
			assert(std::abs(Now.Roll) < .055f && std::abs(Now.Lean) < .04f);
			assert(std::abs(Now.Glance) <= .68f && std::abs(Now.Glance - Last.Glance) < .11f);
			if (I < 90) { Nod |= Now.Pitch < -.05f; }
			Shift |= std::abs(Now.Shift) > .02f;
			Look |= std::abs(Now.Glance) > .59f;
			Last = Now;
		}
		assert(Nod && Shift && Look);
	}
}

static void CheckWardNeighbours()
{
	const FPost Dock{0.,0.,0.};
	const FPost Counter{2170.,-30.,0.};
	auto Hair = [](uint32_t S){ return FHead{1+(S&7), 1+(S&7), true, 1+(S%4)}; };
	FRoster Shop;
	assert(Shop.Select(Dock,17u,Hair) == 17u);
	const auto Clerk = Shop.Select(Counter,21u,Hair);
	assert(Hair(Clerk).Hair!=Hair(17u).Hair);
	assert(Hair(Clerk).Face!=Hair(17u).Face);
	assert(Shop.Select({14500.,0.,0.},21u,Hair)==21u);

	using SpaceCallVoice::FVoice;
	// Mos Karris scrapper and trader had the same voice, their pitch
	// multipliers differed by less than two parts in a thousand.
	assert(FVoice(1313,true).Cast==FVoice(1397,true).Cast);
	const auto First = Shop.Voice(Dock,1313,true);
	const auto Other = Shop.Voice(Counter,1397,true);
	assert(First==1313u && FVoice(First,true).Cast!=FVoice(Other,true).Cast);
	assert(Shop.Voice(Dock,1313,false)==1313u);
	assert(Shop.Voice({16000.,0.,0.},1397,true)==1397u);
	FRoster OldSave;
	assert(OldSave.Voice(Dock,1313,true,10157u)==10157u);
	assert(OldSave.Voice(Counter,1397,true)==Other);

	int EqualBefore=0, EqualAfter=0, SameSeed=0;
	for (unsigned Port=0; Port<125; ++Port)
	{
		FRoster A, B;
		int LastOld=-1, LastNew=-1;
		for (unsigned I=0; I<40; ++I)
		{
			const bool High = Port&1;
			const FPost Post{462.*I,120.*(I%3),0.};
			const unsigned Original = 1u+Port*501u+I*84u;
			const auto Chosen = A.Voice(Post,Original,High);
			assert(B.Voice(Post,Original,High)==Chosen);
			assert(Chosen);
			const auto Now = FVoice(Chosen,High).Cast;
			const auto Old = FVoice(Original,High).Cast;
			assert((Now>=4)==(Old>=4));
			EqualBefore += Old==LastOld;
			EqualAfter += Now==LastNew;
			SameSeed += Original==Chosen;
			LastOld=Old;
			LastNew=Now;
		}
	}
	assert(EqualBefore>2000 && EqualAfter*50<EqualBefore);
	assert(SameSeed>=125);
}

int main()
{
	CheckWardNeighbours();
	CheckConversation();
	CheckPortraitLight();
	CheckExpression();
	CheckBlink();
	const FPost A = {0., 0., 0.};
	FRoster Market;
	assert(Market.Select(A, 4, Head) == 4);
	const uint32_t Neighbour = Market.Select({600., 100., 0.}, 4, Head);
	assert(Head(Neighbour).Family != Head(4).Family);
	assert(Head(Neighbour).bUpper == Head(4).bUpper);
	assert(Market.Select({300., 7600., 0.}, 4, Head) == 4);
	assert(Market.Select(A, 0, Head) == 0);
	auto Single = [](uint32_t) { return FHead{76, 88, true}; };
	assert(Market.Select(A, 18, Single) == 18);
	assert(Market.Select(A, 66, Single) == 66);
	std::set<uint32_t> Before, After;
	FRoster Band, Reload;
	for (uint32_t I = 1; I <= 16; ++I)
	{
		const FPost At{173.*I, -412., 0.};
		const uint32_t Original = I*16u*16u;
		const uint32_t Choice = Band.Select(At,Original,Head);
		Before.insert(Head(Original).Face);
		After.insert(Head(Choice).Face);
		assert(Head(Choice).bUpper == Head(Original).bUpper);
		assert(Choice == Reload.Select(At, Original, Head));
	}
	assert(After.size() > Before.size());
}
