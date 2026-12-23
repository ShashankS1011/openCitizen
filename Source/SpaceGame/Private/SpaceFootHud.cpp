#include "SpaceFootHud.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceBike.h"
#include "SpaceCharacter.h"
#include "SpaceEconomy.h"
#include "SpaceGameMode.h"
#include "SpaceHudArt.h"
#include "SpaceLog.h"
#include "SpacePaint.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceUi.h"

using namespace SpaceHudArt;
using SpaceUi::Fade;

namespace
{
	const FLinearColor White(.97f, .98f, 1.f, .98f);
	const FLinearColor Soft(.90f, .93f, .96f, .74f);   // what is said second
	const FLinearColor Warm(1.f, .72f, .32f, .98f);    // running low
	const FLinearColor Harm(1.f, .29f, .20f, .98f);
	constexpr float Edge = 64.f;                       // everything keeps this far from the sides of the view

	struct FAction
	{
		FString Verb, About;
		bool bKey = true;
		bool operator==(const FAction& O) const { return Verb == O.Verb && About == O.About && bKey == O.bKey; }
	};

	struct FMate { float Seen = 0.f, Trail = 1.f; double At = -100.; double Share = 1.; };

	struct FState
	{
		TWeakObjectPtr<const UWorld> World;
		double Now = 0.;
		float Dt = 0.f;
		uint64 Frame = 0;

		FString Raw;
		FAction Action;
		float ActionSeen = 0.f;
		double ActionAt = -100.;
		FVector Anchor = FVector::ZeroVector;
		bool bAnchored = false;
		FVector2D ActionPoint = FVector2D::ZeroVector;

		float Share = 1.f, Trail = 1.f, HealthSeen = 0.f;
		double HealthAt = -100., TrailAt = -100.;

		int32 Item = -1, Rounds = -1;
		double GunAt = -100., SwitchAt = -100., EmptyAt = -100.;
		float GunSeen = 0.f, SlotsSeen = 0.f, SightSeen = 0.f, Spread = 0.f, Kick = 0.f, Bright = 0.f, Glass = 0.f;
		uint32 Pulse = 0;

		double StruckAt = -100.;
		bool bFatal = false;
		struct FWound { FVector From; double At; };
		TArray<FWound> Wounds;
		double WokeAt = -100.;

		int32 Credits = MIN_int32, Hold = -1, Gain = 0;
		double PurseAt = -100., HoldAt = -100.;
		double GainAt = -100.;

		FString Step;
		double StepAt = -100., StillFor = 0.;
		float StepSeen = 0.f;

		float SpeechFoot = 1034.f;
		double BikeAt = -100., BikeSeen = -100.;
		bool bSurveyed = false, bDrinking = false;
		double SurveyAt = -100., DrinkAt = -100.;
		TMap<FString, FMate> Mates;
	};

	FState& State()
	{
		static FState Now;
		return Now;
	}

	FState& Begin(const UWorld* World)
	{
		FState& S = State();
		if (S.World.Get() != World) { S = FState(); S.World = World; }
		if (S.Frame != GFrameCounter && World)
		{
			S.Frame = GFrameCounter;
			S.Now = World->GetTimeSeconds();
			S.Dt = FMath::Min(World->GetDeltaSeconds(), .1f);
		}
		return S;
	}

	/** Comes up quickly and goes slowly. */
	void Ease(float& Value, const bool bOn, const float Dt, const float In = 11.f, const float Out = 5.f)
	{
		Value = FMath::FInterpTo(Value, bOn ? 1.f : 0.f, Dt, bOn ? In : Out);
		if (!bOn && Value < .01f) { Value = 0.f; }
		if (bOn && Value > .995f) { Value = 1.f; }
	}

	/** The game's own words for what can be done, cut to a verb and what it is about. */
	FAction Read(const FString& Prompt, const ASpaceGameMode& Game)
	{
		FAction Out;
		FString Words = Prompt.TrimStartAndEnd();
		if (Words.RemoveFromStart(TEXT("CALL ELEVATOR -> "))) { Out.Verb = TEXT("Call lift"); Out.About = Words; }
		else if (Words.RemoveFromStart(TEXT("ELEVATOR -> "))) { Out.Verb = TEXT("Ride"); Out.About = Words; }
		else if (Words.StartsWith(TEXT("TERMINAL OFFLINE"))) { Out.Verb = TEXT("No power"); Out.bKey = false; }
		else if (Words.StartsWith(TEXT("CLICK TERMINAL"))) { Out.Verb = TEXT("Press"); }
		else if (Words == TEXT("USE TERMINAL SCREEN")) { Out.Verb = TEXT("Use screen"); }
		else if (Words == TEXT("DOOR LOCKED")) { Out.Verb = TEXT("Locked"); Out.bKey = false; }
		else if (Words == TEXT("OPEN DOOR")) { Out.Verb = TEXT("Open"); }
		else if (Words == TEXT("CLOSE DOOR")) { Out.Verb = TEXT("Close"); }
		else if (Words.StartsWith(TEXT("Stand Up"))) { Out.Verb = TEXT("Stand up"); }
		else
		{
			FString First = Words, Rest;
			for (const TCHAR* Between : {TEXT("·"), TEXT("    "), TEXT("//"), TEXT("   /   ")})
			{
				if (Words.Split(Between, &First, &Rest)) { break; }
				First = Words;
			}
			Out.Verb = First.TrimStartAndEnd();
			Out.About = Rest.TrimStartAndEnd();
			// Whom, under what: "Talk to Mira Voss" is one verb and a name.
			for (const TCHAR* Verb : {TEXT("Talk to "), TEXT("Visit "), TEXT("Search "), TEXT("Patch up ")})
			{
				FString Whom = Out.Verb;
				if (Whom.RemoveFromStart(Verb, ESearchCase::CaseSensitive) && !Whom.IsEmpty())
				{
					Out.About = Out.About.IsEmpty() ? Whom : Whom+TEXT("   ")+Out.About;
					Out.Verb = FString(Verb).TrimEnd();
					Out.Verb.RemoveFromEnd(TEXT(" to"));
					break;
				}
			}
			// (That somebody is at work can be seen.)
			if (Out.Verb == TEXT("Talk")) { FString Whom; if (Out.About.Split(TEXT("   "), &Whom, nullptr)) { Out.About = Whom; } }
			Out.bKey = !Out.Verb.StartsWith(TEXT("Wait"));
			// Machinery: one verb, then which part, and how worn it is only where it is worn.
			FString Part = Words, State;
			const bool bLook = Part.RemoveFromStart(TEXT("Look over the ")), bMend = !bLook && Part.RemoveFromStart(TEXT("Mend the "));
			const int32 Needs = Part.Find(TEXT(" needs mending ("));
			if (bLook || bMend || Needs > 0)
			{
				if (!bLook && !bMend) { Part.RemoveFromStart(TEXT("The ")); Out.bKey = false; }
				Part.Split(TEXT(" ("), &Part, &State);
				Part.RemoveFromEnd(TEXT(" needs mending"));
				int32 Mark = INDEX_NONE;
				if (State.FindChar(TEXT('%'), Mark)) { State.LeftInline(Mark+1); } else { State.Reset(); }
				Out.Verb = bLook ? TEXT("Inspect") : bMend ? TEXT("Mend") : TEXT("Needs a multi-tool");
				Out.About = State.IsEmpty() || State == TEXT("100%") ? Part : Part+TEXT("   ")+State;
			}
		}
		Out.Verb = SpaceLog::Sentence(Out.Verb, &Game);
		Out.About = SpaceLog::Sentence(Out.About.Replace(TEXT("_"), TEXT(" ")), &Game);
		return Out;
	}

	bool Place(const APlayerController& Player, const float W, const FVector& World, FVector2D& Out)
	{
		const APlayerCameraManager* Lens = Player.PlayerCameraManager;
		if (!Lens) { return false; }
		const FVector Local = Lens->GetCameraRotation().UnrotateVector(World-Lens->GetCameraLocation());
		if (Local.X < 5.) { return false; }
		const double Scale = W*.5/FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(Lens->GetFOVAngle(), 5.f, 170.f))*.5);
		Out = FVector2D(W*.5+Scale*Local.Y/Local.X, 540.-Scale*Local.Z/Local.X);
		return true;
	}

	/** A slim bar: a dark bed that is just there, what was lost still showing, what is left. */
	void Slim(const FSpacePaint& Paint, const float X, const float Y, const float Wide, const float High, const float Share, const float Trail, const FLinearColor& Colour, const float Alpha)
	{
		Shade(Paint, X, Y, Wide, High, .36f*Alpha, 20.f);
		Round(Paint, X-1.f, Y-1.f, Wide+2.f, High+2.f, High*.5f+1.f, FLinearColor(0.f, .006f, .012f, .42f*Alpha));
		Round(Paint, X, Y, Wide, High, High*.5f, FLinearColor(1.f, 1.f, 1.f, .15f*Alpha));
		if (Trail > Share+.004f) { Round(Paint, X, Y, FMath::Max(Wide*Trail, High), High, High*.5f, Fade(Harm, .78f*Alpha)); }
		if (Share > .004f) { Round(Paint, X, Y, FMath::Max(Wide*Share, High), High, High*.5f, Fade(Colour, Alpha)); }
	}

	/** A stroke of the sight: light, on a slightly wider dark one, so that it holds on sky and on shadow alike. */
	void Tick(const FSpacePaint& Paint, const FVector2D& A, const FVector2D& B, const FLinearColor& Colour, const float Thick)
	{
		const FVector2D Way = (B-A).GetSafeNormal()*.7;
		Paint.Line(A-Way, B+Way, FLinearColor(0.f, .004f, .008f, .42f*Colour.A), Thick+1.7f);
		Paint.Line(A, B, Colour, Thick);
	}

	/** Light or colour that is strongest along an arc and gone at its rims and ends. */
	void Glow(const FSpacePaint& Paint, const float X, const float Y, const float Radius, const float Deep, const float MiddleDeg, const float SpanDeg, const FLinearColor& Colour)
	{
		constexpr int32 Steps = 22;
		const auto At = [&](const int32 I, const float R)
		{
			const float A = FMath::DegreesToRadians(MiddleDeg+SpanDeg*(static_cast<float>(I)/Steps-.5f));
			return FVector2D(X+FMath::Sin(A)*R, Y-FMath::Cos(A)*R);
		};
		const auto Strong = [&](const int32 I)
		{
			const float T = FMath::Abs(static_cast<float>(I)/Steps*2.f-1.f);
			return Fade(Colour, FMath::Square(1.f-T*T));
		};
		FLinearColor Clear = Colour;
		Clear.A = 0.f;
		for (int32 I = 0; I < Steps; ++I)
		{
			const auto Band = [&](const float R0, const float R1, const bool bOutward)
			{
				const FLinearColor A = bOutward ? Strong(I) : Clear, B = bOutward ? Strong(I+1) : Clear, C = bOutward ? Clear : Strong(I), D = bOutward ? Clear : Strong(I+1);
				Paint.Triangle(At(I, R0), At(I+1, R0), At(I, R1), A, B, C);
				Paint.Triangle(At(I+1, R0), At(I+1, R1), At(I, R1), B, D, C);
			};
			Band(Radius-Deep*.22f, Radius, false);
			Band(Radius, Radius+Deep, true);
		}
	}

	// --- the parts ------------------------------------------------------------------------------

	/** A sharp sliver on a ring round the sight: full in its middle, nothing at its points. */
	void Crescent(const FSpacePaint& Paint, const FVector2D& Middle, const float Radius, const float Deep, const float MiddleDeg, const float SpanDeg, const FLinearColor& Colour)
	{
		constexpr int32 Steps = 30;
		const float Soft = .8f/Paint.Unit;
		const auto At = [&](const int32 I, const int32 Row)
		{
			const double Share = static_cast<double>(I)/Steps, A = FMath::DegreesToRadians(MiddleDeg-90.+(Share-.5)*SpanDeg), Full = FMath::Sin(UE_DOUBLE_PI*Share);
			const double R = Radius+(Row < 2 ? -Deep*.10*Full : Deep*Full)+(Row == 0 ? -Soft : Row == 3 ? Soft : 0.);
			return Middle+FVector2D(FMath::Cos(A), FMath::Sin(A))*R;
		};
		FLinearColor Clear = Colour;
		Clear.A = 0.f;
		for (int32 I = 0; I < Steps; ++I)
		{
			for (int32 Row = 0; Row < 3; ++Row)
			{
				const FLinearColor& Low = Row == 0 ? Clear : Colour;
				const FLinearColor& High = Row == 2 ? Clear : Colour;
				Paint.Triangle(At(I, Row), At(I+1, Row), At(I, Row+1), Low, Low, High);
				Paint.Triangle(At(I+1, Row), At(I+1, Row+1), At(I, Row+1), Low, High, High);
			}
		}
	}

	void DrawWounds(const FSpacePaint& Paint, const float W, const APlayerController& Player, const ASpaceCharacter& Walker, FState& S)
	{
		const float Share = static_cast<float>(Walker.HealthShare());
		const float Sting = static_cast<float>(FMath::Square(FMath::Clamp(1.-Walker.SinceHurt()/.55, 0., 1.)));
		// Badly hurt, the corners stay dark red and move with the pulse.
		const float Low = FMath::SmoothStep(0.f, 1.f, (.42f-Share)/.34f);
		const float Beat = .5f+.5f*FMath::Pow(FMath::Abs(FMath::Sin(static_cast<float>(S.Now)*3.4f)), 6.f);
		const float Deep = FMath::Clamp(.24f*Sting+Low*(.30f+.13f*Beat), 0.f, .62f);
		if (Deep > .004f)
		{
			// A ring of colour from outside the corners inwards: no straight band is ever seen.
			constexpr int32 Steps = 48;
			const FVector2D Middle(W*.5, 540.);
			const auto Rim = [&](const int32 I, const float Out)
			{
				const float A = UE_TWO_PI*I/Steps;
				return Middle+FVector2D(FMath::Cos(A)*W*.5*Out, FMath::Sin(A)*540.*Out);
			};
			const FLinearColor Blood(.30f, .008f, .004f, Deep), Clear(.30f, .008f, .004f, 0.f), Half(.30f, .008f, .004f, Deep*.26f);
			for (int32 I = 0; I < Steps; ++I)
			{
				const auto Ring = [&](const float R0, const float R1, const FLinearColor& C0, const FLinearColor& C1)
				{
					Paint.Triangle(Rim(I, R0), Rim(I+1, R0), Rim(I, R1), C0, C0, C1);
					Paint.Triangle(Rim(I+1, R0), Rim(I+1, R1), Rim(I, R1), C0, C1, C1);
				};
				Ring(.80f, 1.06f, Clear, Half);
				Ring(1.06f, 1.46f, Half, Blood);
			}
		}
		// Where it came from: a short glow on a ring round the sight.
		S.Wounds.RemoveAll([&S](const FState::FWound& Each) { return S.Now-Each.At > 1.25; });
		if (const APlayerCameraManager* Lens = Player.PlayerCameraManager)
		{
			const FVector Up = Walker.GetActorUpVector();
			const FVector Ahead = FVector::VectorPlaneProject(Lens->GetCameraRotation().Vector(), Up).GetSafeNormal();
			for (const FState::FWound& Each : S.Wounds)
			{
				const FVector To = FVector::VectorPlaneProject(Each.From-Walker.GetActorLocation(), Up).GetSafeNormal();
				if (To.IsNearlyZero() || Ahead.IsNearlyZero()) { continue; }
				const float Turn = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2((Ahead^To)|Up, Ahead|To)));
				const float Age = static_cast<float>(S.Now-Each.At);
				const float Seen = FMath::Clamp(Age/.04f, 0.f, 1.f)*FMath::Square(FMath::Clamp((1.25f-Age)/.95f, 0.f, 1.f));
				const float In = 1.f-FMath::Pow(1.f-FMath::Clamp(Age/.12f, 0.f, 1.f), 3.f), R = FMath::Lerp(206.f, 188.f, In);
				Glow(Paint, W*.5f, 540.f, R+10.f, 34.f, Turn, 62.f, Fade(Harm, .30f*Seen));
				Crescent(Paint, FVector2D(W*.5, 540.), R, 7.5f, Turn, 50.f, Fade(Harm, .95f*Seen));
			}
		}
		// Coming round.
		const float Dark = 1.f-FMath::SmoothStep(.35f, 2.4f, static_cast<float>(S.Now-S.WokeAt));
		if (Dark > .003f) { Paint.Rect(-2.f, -2.f, W+4.f, 1084.f, FLinearColor(0.f, 0.f, 0.f, Dark)); }
	}

	void DrawSight(const FSpacePaint& Paint, const float W, const ASpaceCharacter& Walker, FState& S)
	{
		const FVector2D Middle(W*.5, 540.);
		const bool bGun = Walker.Held() != ESpaceItem::Hands && !Walker.IsSurveying();
		const bool bBusy = Walker.IsReloading() || Walker.IsEquipping();
		const bool bShow = !Walker.IsCarrying() && !Walker.IsDown() && !Walker.Drink().IsSipping() && !Walker.IsSurveying();
		// Behind the rifle's own sight the mark is the sight's: a ring and a dot in its window, level with the barrel.
		const bool bGlass = bShow && Walker.Held() == ESpaceItem::Rifle && Walker.IsAiming() && !Walker.IsReloading() && Walker.ViewBlendAlpha() < .1f;
		S.Glass = FMath::FInterpTo(S.Glass, bGlass ? 1.f : 0.f, S.Dt, bGlass ? 14.f : 22.f);
		if (S.Glass > .5f)
		{
			const FLinearColor Lit(1.f, .30f, .06f, FMath::Clamp(2.f*S.Glass-1.f, 0.f, 1.f));
			Paint.Arc(Middle.X, Middle.Y, 17.f, Fade(Lit, .16f), 5.5f);
			Paint.Arc(Middle.X, Middle.Y, 17.f, Fade(Lit, .92f), 1.7f);
			Paint.Disc(Middle.X, Middle.Y, 4.6f, Fade(Lit, .20f));
			Paint.Disc(Middle.X, Middle.Y, 1.9f, Lit);
			for (int32 Side = 0; Side < 4; ++Side)
			{
				const FVector2D Way(FMath::Cos(UE_HALF_PI*Side), FMath::Sin(UE_HALF_PI*Side));
				Paint.Line(Middle+Way*17.f, Middle+Way*(Side == 1 ? 26.f : 21.f), Fade(Lit, .92f), 1.7f);
			}
		}

		// How far the shot may stray, as the gap between the strokes: walking opens it, aiming closes it, each shot kicks it.
		const float Speed = static_cast<float>(Walker.GetVelocity().Size());
		if (Walker.RecoilPulseCounter() != S.Pulse) { S.Pulse = Walker.RecoilPulseCounter(); S.Kick = FMath::Min(S.Kick+5.5f, 15.f); }
		S.Kick = FMath::FInterpTo(S.Kick, 0.f, S.Dt, 9.f);
		const float Wanted = Walker.IsAiming() ? 4.5f : 9.f+FMath::Clamp(Speed/600.f, 0.f, 1.f)*11.f;
		S.Spread = FMath::FInterpTo(S.Spread, Wanted, S.Dt, 12.f);
		Ease(S.SightSeen, bShow && bGun && !bBusy && S.Glass <= .5f, S.Dt, 14.f, 12.f);
		if (S.SightSeen > 0.f)
		{
			const float Gap = S.Spread+S.Kick, Long = Walker.Held() == ESpaceItem::Pistol ? 6.f : 8.f;
			for (int32 Side = 0; Side < 4; ++Side)
			{
				const FVector2D Way(FMath::Cos(UE_HALF_PI*Side), FMath::Sin(UE_HALF_PI*Side));
				Tick(Paint, Middle+Way*Gap, Middle+Way*(Gap+Long), Fade(White, .92f*S.SightSeen), 1.7f);
			}
		}
		// Empty-handed there is only a point, and that only when there is something to point at.
		const bool bNear = S.bAnchored && S.ActionSeen > .05f;
		Ease(S.Bright, bShow && S.Glass <= .5f && !bBusy && (bGun || bNear), S.Dt, 10.f, 4.f);
		const float Point = S.Glass > .5f || !bShow ? 0.f : FMath::Lerp(Walker.ViewBlendAlpha() < .5f ? .42f : 0.f, .95f, S.Bright);
		if (Point > .01f)
		{
			Paint.Disc(Middle.X, Middle.Y, 2.5f, FLinearColor(0.f, .004f, .008f, .40f*Point));
			Paint.Disc(Middle.X, Middle.Y, 1.45f, Fade(White, Point));
		}
		// A change of magazine goes round the sight, so that the eye need not leave it.
		if (Walker.IsReloading() && bShow)
		{
			const float Share = static_cast<float>(Walker.ReloadShare());
			Paint.Arc(Middle.X, Middle.Y, 15.f, FLinearColor(0.f, .004f, .008f, .36f), 4.2f);
			Paint.Arc(Middle.X, Middle.Y, 15.f, Fade(White, .20f), 2.f);
			Paint.Arc(Middle.X, Middle.Y, 15.f, Fade(White, .94f), 2.f, 0.f, 360.f*Share);
		}

		// Struck: four strokes that jump out from the sight. In red, and further, if it was the last they could take.
		const float Age = static_cast<float>(S.Now-S.StruckAt), Last = S.bFatal ? .42f : .24f;
		if (Age < Last)
		{
			const float Seen = 1.f-FMath::Square(Age/Last), Out = 1.f-FMath::Pow(1.f-FMath::Clamp(Age/.09f, 0.f, 1.f), 3.f);
			const float From = FMath::Lerp(5.f, S.bFatal ? 13.f : 9.5f, Out)+(S.Glass > .5f ? 13.f : 0.f), Long = S.bFatal ? 11.f : 7.5f;
			for (int32 Side = 0; Side < 4; ++Side)
			{
				const double A = UE_HALF_PI*Side+UE_DOUBLE_PI*.25;
				const FVector2D Way(FMath::Cos(A), FMath::Sin(A));
				Tick(Paint, Middle+Way*From, Middle+Way*(From+Long), Fade(S.bFatal ? Harm : White, Seen), S.bFatal ? 2.5f : 2.f);
			}
		}
	}

	void DrawAction(const FSpacePaint& Paint, const float W, const APlayerController& Player, const ASpaceCharacter& Walker, const ASpaceGameMode& Game, FState& S)
	{
		const FString Raw = Walker.IsSurveying() || Walker.Drink().IsSipping() || Walker.IsDown() ? FString() : Walker.FocusPrompt();
		const bool bHeld = Walker.IsInSmartObjectSlot() || Walker.IsCarrying(); // what stands for as long as one sits or carries
		if (Raw != S.Raw)
		{
			S.Raw = Raw;
			if (!Raw.IsEmpty())
			{
				const FAction Next = Read(Raw, Game);
				if (!(Next == S.Action) || S.ActionSeen <= 0.f) { S.ActionAt = S.Now; if (!bHeld) { S.bAnchored = false; } }
				S.Action = Next;
			}
		}
		const ASpaceNpc* Person = Cast<ASpaceNpc>(Walker.FocusTarget());
		const APlayerCameraManager* Lens = Player.PlayerCameraManager;
		if (!Raw.IsEmpty() && !bHeld && Lens)
		{
			const FVector Eye = Lens->GetCameraLocation(), Along = Lens->GetCameraRotation().Vector();
			if (Person)
			{
				// Beside the shoulder, never over the face.
				S.Anchor = Person->IsOutOfIt() ? Person->FloorPoint()+Person->GetActorUpVector()*35. : Person->TalkPoint()-Person->GetActorUpVector()*17.;
				S.bAnchored = true;
			}
			else
			{
				const FVector To = (S.Anchor-Eye).GetSafeNormal();
				if (!S.bAnchored || (To|Along) < .965)
				{
					FHitResult Hit;
					FCollisionQueryParams Query(FName(TEXT("PromptAt")), false, &Walker);
					const double Far = 260.+FVector::Dist(Eye, Walker.InteractionHeadCm());
					const bool bHit = Walker.GetWorld()->LineTraceSingleByChannel(Hit, Eye+Along*20., Eye+Along*Far, ECC_Visibility, Query);
					S.Anchor = bHit ? Hit.ImpactPoint : Eye+Along*Far*.7;
					S.bAnchored = true;
				}
			}
		}
		if (bHeld) { S.bAnchored = false; }
		// While seated or carrying, said once and not again until the player shows signs of wanting out.
		bool bWanted = !Raw.IsEmpty();
		if (bHeld && bWanted)
		{
			for (const FKey& Key : {EKeys::W, EKeys::A, EKeys::S, EKeys::D, EKeys::SpaceBar, EKeys::Escape})
			{
				if (Player.IsInputKeyDown(Key)) { S.ActionAt = FMath::Max(S.ActionAt, S.Now-2.); }
			}
			bWanted = S.Now-S.ActionAt < 4.;
		}
		// In a fight the hands have other work: people are not to be talked to over a sight.
		if (Walker.IsAiming() && !bHeld) { bWanted = false; }
		// Nor while that person is in the middle of a sentence: the words are what counts then.
		if (Person && Walker.HeardFresh() > .02 && Walker.HeardFrom().Equals(Person->Name(), ESearchCase::IgnoreCase)) { bWanted = false; }
		Ease(S.ActionSeen, bWanted, S.Dt, 13.f, 9.f);

		double Fresh = 0.;
		const FString Answer = SpaceLog::Answer(Fresh);
		const float Told = static_cast<float>(Fresh);
		if (Told > .01f && !Answer.IsEmpty())
		{
			// What came of the last press: under the sight, small, soon gone.
			const TArray<FString> Lines = Broken(Paint, Answer, 21.f, 560.f, FSpacePaint::Regular, 2);
			float Widest = 0.f, Y = 640.f;
			for (const FString& Line : Lines) { Widest = FMath::Max(Widest, Paint.Measure(Line, 21.f)); }
			Shade(Paint, W*.5f-Widest*.5f, Y, Widest, 28.f*Lines.Num(), .40f*Told, 64.f);
			for (const FString& Line : Lines)
			{
				Words(Paint, Line, W*.5f, Y, 21.f, Fade(White, .94f*Told), FSpacePaint::Centre, FSpacePaint::Regular);
				Y += 28.f;
			}
		}
		if (S.ActionSeen <= .004f) { return; }

		const float Seen = S.ActionSeen;
		const FString Letter = Game.Menu().UsingPad() ? TEXT("A") : TEXT("F");
		constexpr float CapSize = 29.f, Verb = 24.f, About = 20.f;
		const float CapWide = S.Action.bKey ? CapSize : 0.f, Gap = S.Action.bKey ? 13.f : 0.f;
		const float VerbWide = Paint.Measure(S.Action.Verb, Verb, FSpacePaint::Medium), AboutWide = S.Action.About.IsEmpty() ? 0.f : Paint.Measure(S.Action.About, About, FSpacePaint::Medium);
		const float Wide = CapWide+Gap+FMath::Max(VerbWide, AboutWide);
		float X, Y;
		FVector2D At;
		if (!bHeld && S.bAnchored && Place(Player, W, S.Anchor, At))
		{
			const double Away = Person && Lens ? FMath::Clamp(9000./FMath::Max(FVector::Dist(S.Anchor, Lens->GetCameraLocation()), 60.), 34., 128.) : 30.;
			X = static_cast<float>(At.X+Away);
			Y = static_cast<float>(At.Y);
			// Clear of the sight itself.
			if (FMath::Abs(Y-540.f) < 34.f && X < W*.5f+30.f && X+Wide > W*.5f-30.f) { X = W*.5f+30.f; }
			S.ActionPoint = FVector2D(X, Y);
		}
		else if (!bHeld && S.bAnchored) { X = static_cast<float>(S.ActionPoint.X); Y = static_cast<float>(S.ActionPoint.Y); }
		else { X = W*.5f-Wide*.5f; Y = 968.f; }
		X = FMath::Clamp(X, Edge, W-Edge-Wide)+10.f*(1.f-Seen);
		Y = FMath::Clamp(Y, 150.f, bHeld ? 990.f : 780.f);

		Shade(Paint, X, Y-CapSize*.5f, Wide, CapSize+(S.Action.About.IsEmpty() ? 0.f : 25.f), .50f*Seen, 58.f);
		if (S.Action.bKey) { Cap(Paint, Letter, X, Y, CapSize, Seen); }
		const float TextX = X+CapWide+Gap;
		Words(Paint, S.Action.Verb, TextX, Y-Verb*.60f, Verb, Fade(White, Seen));
		if (!S.Action.About.IsEmpty()) { Words(Paint, S.Action.About, TextX, Y+Verb*.62f, About, Fade(White, .88f*Seen), FSpacePaint::Left, FSpacePaint::Medium); }
	}

	void DrawHealth(const FSpacePaint& Paint, const ASpaceCharacter& Walker, const ASpaceGameMode& Game, FState& S)
	{
		const float Share = static_cast<float>(FMath::Clamp(Walker.HealthShare(), 0., 1.));
		if (FMath::Abs(Share-S.Share) > .0005f)
		{
			if (Share < S.Share) { S.TrailAt = S.Now+.45; }
			S.Share = Share;
			S.HealthAt = S.Now;
		}
		if (S.Now > S.TrailAt) { S.Trail = FMath::FInterpConstantTo(S.Trail, Share, S.Dt, .55f); }
		S.Trail = FMath::Max(S.Trail, Share);
		Ease(S.HealthSeen, Share < .995f || S.Now-S.HealthAt < 1.6, S.Dt, 14.f, 3.2f);
		float Y = 1012.f;
		if (S.HealthSeen > 0.f)
		{
			const FLinearColor Colour = FMath::Lerp(Harm, White, FMath::SmoothStep(.26f, .40f, Share));
			Slim(Paint, Edge, Y, 268.f, 5.f, Share, S.Trail, Colour, S.HealthSeen);
			Y -= 34.f;
		}
		// Those of the crew who are out with the player, while they are in a fight or hurt.
		for (const ASpaceNpc* Mate : Game.Followers())
		{
			if (!IsValid(Mate)) { continue; }
			FMate& Of = S.Mates.FindOrAdd(Mate->Name());
			const double Hale = Mate->HealthShare();
			if (Hale < Of.Share-.001) { Of.At = S.Now; }
			Of.Share = Hale;
			if (S.Now-Of.At > .45) { Of.Trail = FMath::FInterpConstantTo(Of.Trail, static_cast<float>(Hale), S.Dt, .5f); }
			Of.Trail = FMath::Max(Of.Trail, static_cast<float>(Hale));
			Ease(Of.Seen, Mate->IsFighting() || Hale < .985 || Mate->IsOutOfIt(), S.Dt, 8.f, 2.5f);
			if (Of.Seen <= 0.f) { continue; }
			Slim(Paint, Edge, Y, 132.f, 3.5f, static_cast<float>(Hale), Of.Trail, Hale < .35 ? Harm : White, .9f*Of.Seen);
			Words(Paint, Mate->Name(), Edge+146.f, Y-9.f, 16.f, Fade(Hale < .35 ? Harm : Soft, 1.15f*Of.Seen), FSpacePaint::Left, FSpacePaint::Regular);
			Y -= 27.f*Of.Seen;
		}
	}

	void DrawGun(const FSpacePaint& Paint, const float W, const ASpaceCharacter& Walker, const ASpaceGameMode& Game, FState& S)
	{
		const int32 Item = static_cast<int32>(Walker.Held()), Rounds = Walker.RoundsLeft();
		const int32 Packs = Game.Pack().Count(TEXT("charge_pack"));
		const int32 Full = FMath::Max(Walker.MagazineSize(), 1);
		if (S.Item != Item)
		{
			if (S.Item >= 0) { S.SwitchAt = S.GunAt = S.Now; }
			S.Item = Item;
		}
		if (S.Rounds != Rounds) { if (S.Rounds >= 0) { S.GunAt = S.Now; } S.Rounds = Rounds; }
		const bool bArmed = Item > 0 && !Walker.IsSurveying();
		const bool bLow = bArmed && Rounds <= FMath::Max(Full/4, 5);
		if (Walker.IsAiming() || Walker.IsReloading()) { S.GunAt = S.Now; }
		// Down the rifle's sight the count is on the gun itself (SpaceGunCounter). It is not said twice.
		static const bool bPriorCounter = FParse::Param(FCommandLine::Get(), TEXT("PriorGunCounter"));
		const bool bOnGun = !bPriorCounter && Item == 2 && Walker.IsAiming() && Walker.ViewBlendAlpha() < .2f && !bLow && !Walker.IsReloading() && S.Now-S.SwitchAt > 1.7;
		Ease(S.GunSeen, bArmed && !Walker.IsDown() && !bOnGun && (bLow || S.Now-S.GunAt < 4.5), S.Dt, 12.f, bOnGun ? 5.f : 3.f);
		Ease(S.SlotsSeen, S.Now-S.SwitchAt < 1.7 && !Walker.IsDown(), S.Dt, 15.f, 6.f);
		const float Right = W-Edge;
		if (S.GunSeen > 0.f)
		{
			const float A = S.GunSeen;
			const bool bRifle = Item == 2;
			const FLinearColor Ink = Rounds == 0 ? Harm : bLow ? Warm : White;
			const FString Count = FString::FromInt(Rounds), Spare = FString::FromInt(Packs);
			constexpr float Big = 54.f, Small = 25.f;
			const float SpareWide = FMath::Max(Paint.Measure(Spare, Small), 12.f), CountWide = Paint.Measure(TEXT("00"), Big, FSpacePaint::Light);
			const float GunWide = bRifle ? 122.f : 62.f, GunHigh = GunHeight(bRifle, GunWide);
			const float CountRight = Right-SpareWide-15.f, GunRight = CountRight-FMath::Max(CountWide, Paint.Measure(Count, Big, FSpacePaint::Light))-26.f;
			Shade(Paint, GunRight-GunWide, 962.f, Right-GunRight+GunWide, 54.f, .44f*A, 76.f);
			Gun(Paint, bRifle, GunRight-GunWide, 988.f+(bRifle ? GunHigh*.06f : 0.f), GunWide, Fade(White, .92f*A));
			Words(Paint, Count, CountRight, 952.f, Big, Fade(Ink, A), FSpacePaint::Right, FSpacePaint::Light);
			// Magazines left: beside a small one, level with the foot of the figure.
			Words(Paint, Spare, Right, 979.f, Small, Fade(Packs == 0 ? Warm : White, .84f*A), FSpacePaint::Right, FSpacePaint::Regular);
			// How much of this one is left, under the gun it is in.
			Slim(Paint, GunRight-GunWide, 1022.f, Right-GunRight+GunWide, 2.5f, static_cast<float>(Rounds)/Full, 0.f, Ink, .85f*A);
			// Empty: the one time the key is worth saying, and where the eye is.
			if (Rounds == 0 && !Walker.IsReloading())
			{
				const float Seen = A*FMath::SmoothStep(0.f, .2f, static_cast<float>(S.Now-S.GunAt));
				const FString Say = Packs > 0 ? TEXT("Reload") : TEXT("No magazines left");
				const float Wide = Paint.Measure(Say, 20.f, FSpacePaint::Medium)+(Packs > 0 ? 37.f : 0.f);
				float X = W*.5f-Wide*.5f;
				Shade(Paint, X, 590.f, Wide, 24.f, .42f*Seen, 48.f);
				if (Packs > 0) { X += Cap(Paint, TEXT("R"), X, 602.f, 25.f, Seen)+12.f; }
				Words(Paint, Say, X, 590.f, 20.f, Fade(Packs > 0 ? White : Warm, Seen));
			}
		}
		if (S.SlotsSeen > 0.f)
		{
			// The change itself: what is carried, in a row over the figure, the one now in hand bright.
			const float A = S.SlotsSeen, Y = 884.f;
			float X = Right;
			Shade(Paint, Right-250.f, Y-20.f, 250.f, 54.f, .60f*A, 72.f);
			for (int32 I = 2; I >= 0; --I)
			{
				if (I > 0 && Walker.Carries(static_cast<ESpaceItem>(I)) < 0) { continue; }
				const bool bOn = I == Item;
				const float Wide = I == 2 ? 82.f : I == 1 ? 40.f : 46.f;
				X -= Wide;
				const FLinearColor Colour = Fade(White, (bOn ? 1.f : .72f)*A);
				if (I > 0) { Gun(Paint, I == 2, X, Y, Wide, Colour); }
				else { Words(Paint, TEXT("Hands"), X+Wide*.5f, Y-12.f, 19.f, Colour, FSpacePaint::Centre); }
				Words(Paint, FString::FromInt(I+1), X+Wide*.5f, Y+19.f, 17.f, Fade(White, (bOn ? 1.f : .76f)*A), FSpacePaint::Centre, FSpacePaint::Medium);
				X -= 27.f;
			}
		}
	}

	void DrawWork(const FSpacePaint& Paint, const float W, const ASpaceCharacter& Walker, const ASpaceGameMode& Game, FState& S)
	{
		// Work in hand on the ship's machinery: what, and how sound it is so far.
		const ASpaceShip* Ship = Game.PlayerShip();
		if (Ship && Ship->IsMending())
		{
			const float Share = static_cast<float>(Ship->MendingHealth()), Wide = 300.f, X = W*.5f-Wide*.5f, Y = 660.f;
			Shade(Paint, X, Y, Wide, 66.f, .46f, 60.f);
			Words(Paint, Ship->MendingWhat(), X, Y, 20.f, White);
			Words(Paint, FString::Printf(TEXT("%.0f%%"), Share*100.f), X+Wide, Y, 20.f, White, FSpacePaint::Right);
			Slim(Paint, X, Y+34.f, Wide, 4.f, Share, 0.f, White, 1.f);
			Words(Paint, FString::Printf(TEXT("Spares %d    Splices %d"), Game.Pack().Count(TEXT("spares")), Game.Pack().Count(TEXT("splice"))), X, Y+46.f, 16.f, Soft, FSpacePaint::Left, FSpacePaint::Regular);
		}
		const bool bReading = Walker.IsSurveying();
		if (bReading != S.bSurveyed) { S.bSurveyed = bReading; S.SurveyAt = S.Now; }
		if (bReading)
		{
			const double Amount = Walker.SurveyProgress();
			Paint.Arc(W*.5f, 540.f, 17.f, FLinearColor(0.f, .004f, .008f, .34f), 4.f);
			Paint.Arc(W*.5f, 540.f, 17.f, Fade(White, .45f), 1.6f);
			if (Amount > 0.) { Paint.Arc(W*.5f, 540.f, 17.f, Fade(Warm, .98f), 2.8f, 0.f, static_cast<float>(360.*Amount)); }
			if (Walker.bThirdPerson) { Words(Paint, Walker.ScannerStatus(), W*.5f, 578.f, 20.f, White, FSpacePaint::Centre, FSpacePaint::Regular); }
			const float Hint = 1.f-FMath::SmoothStep(3.5f, 4.3f, static_cast<float>(S.Now-S.SurveyAt));
			if (Hint > 0.f)
			{
				const float Wide = 262.f;
				float X = W*.5f-Wide*.5f;
				Shade(Paint, X, 960.f, Wide, 26.f, .4f*Hint, 56.f);
				X += Cap(Paint, TEXT("LMB"), X, 973.f, 25.f, Hint)+10.f;
				Words(Paint, TEXT("Read"), X, 961.f, 19.f, Fade(White, Hint));
				X = W*.5f+34.f;
				X += Cap(Paint, TEXT("R"), X, 973.f, 25.f, Hint)+10.f;
				Words(Paint, TEXT("Notes"), X, 961.f, 19.f, Fade(White, Hint));
			}
		}
		const SpaceRefreshment::FPortion& Portion = Walker.Drink();
		const bool bOut = !Portion.CanReceive() && Portion.bOut;
		if (bOut != S.bDrinking) { S.bDrinking = bOut; S.DrinkAt = S.Now; }
		if (bOut)
		{
			const float Seen = (1.f-FMath::SmoothStep(4.f, 5.f, static_cast<float>(S.Now-S.DrinkAt)))*(Portion.IsSipping() ? 0.f : 1.f);
			if (Seen > 0.f)
			{
				const FString Name = Walker.DrinkName();
				const float Wide = Paint.Measure(Name, 20.f, FSpacePaint::Medium)+140.f;
				float X = W*.5f-Wide*.5f;
				Shade(Paint, X, 960.f, Wide, 26.f, .4f*Seen, 56.f);
				X += Words(Paint, Name, X, 961.f, 20.f, Fade(White, Seen))+26.f;
				X += Cap(Paint, TEXT("LMB"), X, 973.f, 25.f, Seen)+10.f;
				Words(Paint, TEXT("Sip"), X, 961.f, 20.f, Fade(White, Seen));
			}
		}
	}
}

bool SpaceFootHud::Prior()
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFootHud"));
	return bPrior;
}

void SpaceFootHud::Struck(const bool bFatal)
{
	FState& S = State();
	// (A shot that merely lands does not wipe out the mark of the one that killed.)
	if (!bFatal && S.bFatal && S.Now-S.StruckAt < .3) { return; }
	S.StruckAt = S.World.IsValid() ? S.World->GetTimeSeconds() : S.Now;
	S.bFatal = bFatal;
}

void SpaceFootHud::Hurt(const FVector& FromCm)
{
	FState& S = State();
	const double Now = S.World.IsValid() ? S.World->GetTimeSeconds() : S.Now;
	for (FState::FWound& Each : S.Wounds)
	{
		if (FVector::DistSquared(Each.From, FromCm) < FMath::Square(250.)) { Each.At = Now; Each.From = FromCm; return; }
	}
	if (S.Wounds.Num() > 5) { S.Wounds.RemoveAt(0); }
	S.Wounds.Add({FromCm, Now});
}

void SpaceFootHud::Woke()
{
	FState& S = State();
	S.WokeAt = S.World.IsValid() ? S.World->GetTimeSeconds() : S.Now;
	S.Wounds.Reset();
}

void SpaceFootHud::Draw(const FSpacePaint& Paint, const float W, const APlayerController& Player, const ASpaceCharacter& Walker, const ASpaceGameMode& Game)
{
	FState& S = Begin(Walker.GetWorld());
	S.StillFor = Walker.GetVelocity().SizeSquared() < 100. ? S.StillFor+S.Dt : 0.;
	DrawWounds(Paint, W, Player, Walker, S);
	DrawSight(Paint, W, Walker, S);
	DrawWork(Paint, W, Walker, Game, S);
	DrawAction(Paint, W, Player, Walker, Game, S);
	DrawHealth(Paint, Walker, Game, S);
	DrawGun(Paint, W, Walker, Game, S);
	// Someone speaking to the player. (What a panel or a lift has to say of itself it says on its own screen.)
	const FString& Who = Walker.HeardFrom();
	const bool bThing = Who == TEXT("TERMINAL") || Who == TEXT("LIFT") || Who == TEXT("ELEVATOR");
	if (Walker.HeardFresh() > 0. && !bThing)
	{
		// As low as it goes, clear of what the hands hold; over the row of keys when there is one.
		const bool bRow = Walker.IsSurveying() || (!Walker.Drink().CanReceive() && Walker.Drink().bOut) || ((Walker.IsInSmartObjectSlot() || Walker.IsCarrying()) && S.ActionSeen > .01f);
		S.SpeechFoot = FMath::FInterpTo(S.SpeechFoot, bRow ? 934.f : 1034.f, S.Dt, 9.f);
		Speech(Paint, W*.5f, S.SpeechFoot, Who, Walker.HeardWords(), static_cast<float>(FMath::SmoothStep(0., 1., Walker.HeardFresh())));
	}
}

void SpaceFootHud::DrawBike(const FSpacePaint& Paint, const float W, const ASpaceBike& Bike)
{
	FState& S = Begin(Bike.GetWorld());
	if (S.Now-S.BikeSeen > .5) { S.BikeAt = S.Now; }
	S.BikeSeen = S.Now;
	// One instrument, its speed, and how to get off for the first few seconds.
	Shade(Paint, W*.5f-50.f, 958.f, 100.f, 60.f, .40f, 80.f);
	Words(Paint, FString::Printf(TEXT("%.0f"), Bike.SpeedMps()*3.6), W*.5f, 946.f, 54.f, White, FSpacePaint::Centre, FSpacePaint::Light);
	Words(Paint, TEXT("km/h"), W*.5f, 1006.f, 16.f, Soft, FSpacePaint::Centre, FSpacePaint::Regular);
	const float Seen = 1.f-FMath::SmoothStep(5.f, 6.f, static_cast<float>(S.Now-S.BikeAt));
	if (Seen <= 0.f) { return; }
	float X = Edge;
	Shade(Paint, X, 994.f, 300.f, 26.f, .40f*Seen, 56.f);
	for (const TPair<const TCHAR*, const TCHAR*>& Each : {TPair<const TCHAR*, const TCHAR*>(TEXT("F"), TEXT("Get off")), TPair<const TCHAR*, const TCHAR*>(TEXT("Shift"), TEXT("Boost"))})
	{
		X += Cap(Paint, Each.Key, X, 1007.f, 25.f, Seen)+10.f;
		X += Words(Paint, Each.Value, X, 995.f, 19.f, Fade(White, Seen))+28.f;
	}
}

void SpaceFootHud::DrawPurse(const FSpacePaint& Paint, const float W, const ASpaceGameMode& Game)
{
	FState& S = Begin(Game.GetWorld());
	const int32 Credits = Game.Books().Credits(), Hold = Game.Books().HoldUsed();
	if (S.Credits == MIN_int32) { S.Credits = Credits; S.Hold = Hold; }
	if (Credits != S.Credits)
	{
		S.Gain = S.Now-S.GainAt < 2.5 ? S.Gain+Credits-S.Credits : Credits-S.Credits;
		S.Credits = Credits;
		S.PurseAt = S.GainAt = S.Now;
	}
	if (Hold != S.Hold) { S.Hold = Hold; S.HoldAt = S.Now; }
	const auto Seen = [&S](const double Since)
	{
		const float Age = static_cast<float>(S.Now-Since);
		return FMath::SmoothStep(0.f, .22f, Age)*(1.f-FMath::SmoothStep(3.6f, 4.5f, Age));
	};
	float Y = 58.f;
	if (const float A = Seen(S.PurseAt); A > .004f)
	{
		const FString Now = FString::FormatAsNumber(Credits)+TEXT(" cr"), Change = (S.Gain > 0 ? TEXT("+") : TEXT("\u2212"))+FString::FormatAsNumber(FMath::Abs(S.Gain));
		const float Wide = Paint.Measure(Now, 24.f, FSpacePaint::Medium);
		Shade(Paint, W-Edge-Wide-70.f, Y, Wide+70.f, 28.f, .34f*A, 92.f);
		Words(Paint, Now, W-Edge, Y, 24.f, Fade(White, A), FSpacePaint::Right);
		Words(Paint, Change, W-Edge-Wide-16.f, Y+3.f, 20.f, Fade(S.Gain > 0 ? FLinearColor(.56f, .94f, .66f, .96f) : Soft, A), FSpacePaint::Right, FSpacePaint::Regular);
		Y += 36.f;
	}
	if (const float A = Seen(S.HoldAt); A > .004f)
	{
		const FString Now = FString::Printf(TEXT("Hold  %d / %d t"), Hold, Game.Books().HoldSize());
		const float Wide = Paint.Measure(Now, 19.f);
		Shade(Paint, W-Edge-Wide, Y, Wide, 24.f, .36f*A, 54.f);
		Words(Paint, Now, W-Edge, Y, 19.f, Fade(Soft, 1.2f*A), FSpacePaint::Right, FSpacePaint::Regular);
	}
}

void SpaceFootHud::Errand(const FSpacePaint& Paint, const ASpaceCharacter& Walker, const FString& Title, const FString& Step, const bool bLit, const bool bStays,
	const TFunctionRef<void(float X, float Y)> Picture, float* OutAlpha)
{
	FState& S = Begin(Walker.GetWorld());
	// (A distance that counts down is the same step.)
	FString Plain;
	for (const TCHAR C : Step) { if (!FChar::IsDigit(C) && C != TEXT('.')) { Plain += C; } }
	if (S.Step != Plain) { S.Step = Plain; S.StepAt = S.Now; }
	Ease(S.StepSeen, bStays || bLit || S.Now-S.StepAt < 7. || S.StillFor > 4., S.Dt, 7.f, 2.6f);
	if (OutAlpha) { *OutAlpha = S.StepSeen; }
	if (S.StepSeen <= .02f) { return; }
	const float A = S.StepSeen, Wide = 58.f+FMath::Max(Paint.Measure(Title, 20.f, FSpacePaint::Medium), Paint.Measure(Step, 19.f));
	Shade(Paint, ErrandX, ErrandY, Wide, 50.f, .46f*A, 66.f);
	if (A > .5f) { Picture(ErrandX+21.f, ErrandY+25.f); } // (the emblems are drawn solid)
	Words(Paint, Title, ErrandX+58.f, ErrandY, 20.f, Fade(White, A));
	Words(Paint, Step, ErrandX+58.f, ErrandY+27.f, 19.f, Fade(bLit ? FLinearColor(.56f, .90f, 1.f, 1.f) : Soft, bLit ? A : 1.15f*A), FSpacePaint::Left, FSpacePaint::Regular);
}

void SpaceFootHud::Waypoint(const FSpacePaint& Paint, const float W, const float X, const float Y, const FString& Name, const FString& Far, const FString& Way, const bool bTurn)
{
	constexpr float Side = 78.f, Top = 118.f, Foot = 880.f;
	const FVector2D Middle(W*.5, 540.), Want(X, Y);
	FVector2D At(FMath::Clamp(X, Side, W-Side), FMath::Clamp(Y, Top, Foot));
	const bool bOff = X < Side || X > W-Side;
	const float Near = 1.f-FMath::SmoothStep(110.f, 260.f, static_cast<float>(FVector2D::Distance(At, Middle)));
	const float A = bOff ? .85f : FMath::Lerp(.72f, 1.f, Near);
	Shade(Paint, static_cast<float>(At.X)-7.f, static_cast<float>(At.Y)-7.f, 14.f, 32.f, .30f*A, 30.f);
	const FLinearColor Ink = Fade(White, A), Dark(0.f, .004f, .008f, .45f*A);
	const auto Diamond = [&](const float R, const FLinearColor& Colour)
	{
		const FVector2D Points[] = {At+FVector2D(0., -R), At+FVector2D(R, 0.), At+FVector2D(0., R), At+FVector2D(-R, 0.)};
		Solid(Paint, Points, Colour);
	};
	if (bOff)
	{
		// Out of sight to one side: a small point that way.
		const float Sign = X < Side ? -1.f : 1.f;
		const FVector2D Points[] = {At+FVector2D(Sign*9., 0.), At+FVector2D(-Sign*3., -8.), At+FVector2D(-Sign*3., 8.)};
		Solid(Paint, Points, Ink);
	}
	else
	{
		Diamond(9.2f, Dark);
		Diamond(7.6f, Ink);
		if (!bTurn) { Diamond(3.8f, FLinearColor(0.f, .01f, .02f, .85f*A)); }
	}
	const FSpacePaint::EAlign Align = !bOff ? FSpacePaint::Centre : X < Side ? FSpacePaint::Left : FSpacePaint::Right;
	const float TextX = static_cast<float>(At.X)+(!bOff ? 0.f : X < Side ? -9.f : 9.f);
	Words(Paint, Way.IsEmpty() ? Far : Way+TEXT("   ")+Far, TextX, static_cast<float>(At.Y)+13.f, 17.f, Fade(White, .95f*A), Align);
	if (Near > .01f && !bOff)
	{
		const float Wide = Paint.Measure(Name, 20.f, FSpacePaint::Medium);
		Shade(Paint, static_cast<float>(At.X)-Wide*.5f, static_cast<float>(At.Y)-40.f, Wide, 24.f, .36f*Near, 46.f);
		Words(Paint, Name, static_cast<float>(At.X), static_cast<float>(At.Y)-40.f, 20.f, Fade(White, Near), FSpacePaint::Centre);
	}
}
